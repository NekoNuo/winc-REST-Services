"""Winc page for searching Spring controllers in local workspace folders."""
import itertools
import json
from pathlib import Path
import sys
import threading

# -I keeps the workspace and PYTHONPATH off the import path.
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from routes import scan, search


PAGE_SIZE = 40
COLORS = {"GET": "green", "POST": "blue", "PUT": "yellow", "DELETE": "red", "PATCH": "magenta"}
requests = itertools.count(1)


def read_message(stream):
    length = None
    remaining = 8192
    while remaining:
        line = stream.readline(remaining)
        if line in (b"\n", b"\r\n"):
            if length is None or length > 100 << 20:
                return None
            data = stream.read(length)
            if len(data) != length:
                return None
            try:
                return json.loads(data)
            except (ValueError, RecursionError):
                return None
        if not line.endswith(b"\n"):
            return None
        remaining -= len(line)
        key, _, value = line.partition(b":")
        if key.lower() == b"content-length":
            value = value.strip()
            if length is not None or not value.isdigit() or len(value) > 9:
                return None
            length = int(value)


def send(method, params):
    message = {"jsonrpc": "2.0", "method": method, "params": params}
    if method in ("winc/focus", "winc/reveal"):
        message["id"] = next(requests)
    data = json.dumps(message, ensure_ascii=False).encode("utf-8", errors="replace")
    sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n" % len(data) + data)
    sys.stdout.buffer.flush()


def local(place):
    if place and not place.get("remote") and place.get("path"):
        path = Path(place["path"])
        if path.is_absolute():
            # Pin the project directory before indexing, in case a link changes before Enter.
            try:
                return path.resolve()
            except (OSError, RuntimeError):
                return None


class Page:
    def __init__(self):
        self.lock = threading.Lock()
        self.target = {}
        self.workspace = None
        self.folders = []
        self.task = None
        self.query = ""
        self.routes = []
        self.hits = []
        self.visible = {}
        self.selected = self.skipped = 0

    def show(self):
        field = {"type": "input", "id": "find", "placeholder": self.tr["hint"], "value": self.query,
                 "keys": ["up", "down", "enter", "escape"]}
        bar = {"type": "box", "direction": "row", "gap": 8, "children": [
            {"type": "box", "children": [field]},
            {"type": "button", "id": "refresh", "icon": "winc:refresh", "text": self.tr["refresh"]},
        ]}
        results = {"type": "box", "id": "results", "grow": True, "children": []}
        send("winc/render", {**self.target, "width": "wide", "nodes": [bar, results]})
        send("winc/focus", {**self.target, "id": "find", "at": "end"})
        self.refresh()

    def refresh(self, delay=0):
        if self.task:
            self.task.cancel()
            self.task = None
        self.routes = self.hits = []
        self.visible.clear()
        self.selected = self.skipped = 0
        if not self.target:
            return
        roots = {folder for folder in [self.workspace, *self.folders] if folder}

        def index():
            routes, skipped = scan(roots, task.finished)
            with self.lock:
                if self.task is task:
                    self.task = None
                    self.routes, self.skipped = routes, skipped
                    self.filter(self.query)

        if roots:
            task = self.task = threading.Timer(delay, index)
            task.daemon = True
            task.start()
        self.update()

    def filter(self, value):
        self.query = value
        self.hits = search(self.routes, value) if value.strip() else self.routes
        self.selected = 0
        self.update()

    def row(self, i, route):
        key = f"route:{i}"
        self.visible[key] = route
        root = next(folder for folder in [self.workspace, *self.folders]
                    if folder and folder in route.file.parents)
        location = route.file.relative_to(root)
        if self.folders:
            location = root.name / location
        title = {"type": "text", "mono": True, "spans": [
            {"text": f"{route.verb:<7} ", "bold": True, "fg": "ansi:" + COLORS.get(route.verb, "cyan")},
            {"text": route.path[:1024], "bold": True},
        ]}
        detail = {"type": "text", "spans": [
            {"text": route.handler[:256]}, {"text": f"   {location}:{route.line}", "dim": True},
        ]}
        return {"type": "box", "id": key, "click": True, "selected": i == self.selected,
                "gap": 2, "children": [title, detail]}

    def update(self):
        self.visible.clear()
        nodes = []
        if self.skipped:
            nodes.append({"type": "text", "tone": "warning", "text": self.tr["skipped"].format(self.skipped)})
        if self.hits:
            total = len(self.hits)
            start = self.selected // PAGE_SIZE * PAGE_SIZE
            stop = min(total, start + PAGE_SIZE)
            count = self.tr["count"].format(start + 1, stop, total)
            controls = [{"type": "text", "text": count + "    " + self.tr["keys"], "muted": True}]
            if total > PAGE_SIZE:
                for key, disabled in (("previous", start == 0), ("next", stop == total)):
                    controls.append({"type": "button", "id": key, "compact": True,
                                     "text": self.tr[key], "disabled": disabled})
            nodes.append({"type": "box", "direction": "row", "gap": 8, "children": controls})
            nodes.extend(self.row(i, self.hits[i]) for i in range(start, stop))
        else:
            if self.task:
                status = "scanning"
            elif not self.workspace and not self.folders:
                status = "folder"
            else:
                status = "none" if self.routes else "empty"
            nodes.append({"type": "text", "muted": True, "text": self.tr[status]})
        node = {"type": "box", "id": "results", "grow": True, "gap": 4, "children": nodes}
        send("winc/update", {**self.target, "id": "results", "node": node})

    def move(self, position):
        if self.hits:
            self.selected = max(0, min(position, len(self.hits) - 1))
            self.update()
            send("winc/reveal", {**self.target, "id": f"route:{self.selected}"})

    def open_route(self, route):
        # Winc 0.4.0 needs scope=all for normal tab creation. Enforce workspace scope here.
        file = route.file
        in_project = any(root in file.parents for root in (self.workspace, *self.folders) if root)
        try:
            valid = (in_project and file.suffix == ".java"
                     and file.resolve(strict=True) == file and file.is_file())
        except (OSError, RuntimeError):
            valid = False
        if valid:
            send("winc/openFile", {"path": str(file), "line": route.line, "view": "text"})
        else:
            send("winc/notify", {"message": self.tr["unavailable"]})

    def handle(self, method, p):
        if method == "winc/initialize":
            locale = "zh-CN" if (p.get("locale") or "").startswith("zh") else "en-US"
            self.tr = json.loads((HERE / "locales" / (locale + ".json")).read_text(encoding="utf-8"))
            self.workspace = local(p.get("workspace"))
            self.folders = list(filter(None, map(local, p.get("folders") or [])))
        elif method == "winc/workspaceChanged":
            self.workspace = local(p)
            self.refresh()
        elif method == "winc/foldersChanged":
            self.folders = list(filter(None, map(local, p.get("folders") or [])))
            self.refresh()
        elif method == "winc/pageOpened" and p.get("page") == "routes":
            self.target = {key: p[key] for key in ("page", "tab") if key in p}
            self.show()
        elif not self.target:
            return
        elif method in ("winc/documentSaved", "winc/filesChanged"):
            files = p.get("files") or [p]
            if p.get("rescan") or any(str(f.get("path", "")).endswith(".java") for f in files):
                self.refresh(0.35)
        elif p.get("page") != "routes" or p.get("tab") != self.target.get("tab"):
            return
        elif method == "winc/pageClosed":
            self.target = {}
            self.refresh()
        elif method == "winc/input" and p.get("id") == "find":
            self.filter(p["value"])
        elif method in ("winc/click", "winc/key", "winc/submit"):
            action = p.get("id")
            if action == "find":
                action = "enter" if method == "winc/submit" else p.get("key")
            if action == "refresh":
                self.refresh()
            elif action == "escape":
                send("winc/setInput", {**self.target, "id": "find", "value": ""})
                self.filter("")
            elif action in ("up", "down"):
                self.move(self.selected + (1 if action == "down" else -1))
            elif action in ("previous", "next"):
                page = self.selected // PAGE_SIZE + (1 if action == "next" else -1)
                self.move(page * PAGE_SIZE)
            else:
                if action == "enter":
                    action = f"route:{self.selected}"
                route = self.visible.get(action)
                if route:
                    self.open_route(route)


def main():
    page = Page()
    while True:
        message = read_message(sys.stdin.buffer)
        if not isinstance(message, dict) or message.get("method") == "winc/exit":
            return
        with page.lock:
            page.handle(message.get("method"), message.get("params") or {})


if __name__ == "__main__":
    main()
