"""Read Spring MVC annotations without compiling or executing the project."""
import json
import os
import re
import stat
from itertools import islice, product
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote


class Route(NamedTuple):
    path: str
    verb: str
    handler: str
    file: Path
    line: int


MAPPINGS = {name + "Mapping": name.upper() for name in ("Get", "Post", "Put", "Patch", "Delete")}
VERBS = set(MAPPINGS.values()) | {"HEAD", "OPTIONS", "TRACE", "ANY"}
# Keep strings intact so that quotes, commas, braces and fake annotations inside them are inert.
TOKEN = re.compile(
    r'//[^\n]*|/\*.*?(?:\*/|\Z)|"""(?:\\.|(?!""")[^\\])*(?:"""|\Z)'
    r'|"(?:\\.|[^"\\\n])*"?|\'(?:\\.|[^\'\\\n])*\'?'
    r'|@(?:[\w$]+\.)*[\w$]+|[\w$]+|\S', re.S
)


def closing(words, start):
    left = words[start]
    right = ")" if left == "(" else "}"
    depth = 1
    for i in range(start + 1, len(words)):
        if words[i] == left:
            depth += 1
        elif words[i] == right:
            depth -= 1
            if not depth:
                return i
    return len(words)


def split_args(words):
    start = depth = 0
    for i, word in enumerate(words):
        if word in ("{", "("):
            depth += 1
        elif word in ("}", ")"):
            depth -= 1
        elif word == "," and not depth:
            yield words[start:i]
            start = i + 1
    if start < len(words):
        yield words[start:]


def path_value(expr, constants):
    parts = []
    qualified = "." in expr
    length = 0
    for token in expr:
        if token == "+":
            continue
        if token.startswith('"'):
            try:
                token = json.loads(token)
            except ValueError:
                token = token.strip('"')
        elif not qualified:
            token = constants.get(token, token)
        length += len(token)
        if length > 8192:
            raise ValueError("Mapping path too long")
        parts.append(token)
    return "".join(parts)


def mapping(name, args, constants):
    paths, methods = [], []
    for arg in split_args(args):
        key = "value"
        if arg[1:2] == ["="]:
            key, arg = arg[0], arg[2:]
        values = list(split_args(arg[1:-1])) if arg[:1] == ["{"] else [arg]
        if key in ("path", "value"):
            paths.extend(path_value(value, constants) for value in values)
        elif key == "method":
            methods.extend(value[-1] for value in values if value and value[-1] in VERBS)
    if name in MAPPINGS:
        methods = [MAPPINGS[name]]
    return list(dict.fromkeys(paths)) or [""], list(dict.fromkeys(methods))


def parse(source, file):
    """Track class scopes, consuming annotation arguments and method bodies as units."""
    if "Mapping" not in source:
        return
    words, lines = [], []
    line, cursor = 1, 0
    for match in TOKEN.finditer(source):
        word = match.group()
        if word.startswith(("//", "/*")):
            continue
        line += source.count("\n", cursor, match.start())
        cursor = match.start()
        words.append(word)
        lines.append(line)

    constants = {}
    for i, word in enumerate(words):
        if (word == "String" and i + 4 < len(words) and words[i + 2] == "="
                and words[i + 3].startswith('"') and words[i + 4] == ";"
                and "final" in words[max(0, i - 3):i]):
            key = words[i + 1]
            if len(words[i + 3]) <= 8192:
                constants[key] = key if key in constants else path_value([words[i + 3]], {})

    owners = []
    annotations = {}
    pending = None
    i = 0
    while i < len(words):
        word = words[i]
        if word.startswith("@") and word != "@interface":
            name = word[1:].split(".")[-1]
            args = []
            if words[i + 1:i + 2] == ["("]:
                end = closing(words, i + 1)
                args = words[i + 2:end]
                i = end
            if name in MAPPINGS or name == "RequestMapping":
                annotations["mapping"] = mapping(name, args, constants)
            else:
                annotations[name] = True
        elif word in ("class", "interface", "record", "enum", "@interface") and i + 1 < len(words):
            pending = words[i + 1]
        elif word == "(":
            if not pending and owners and owners[-1] and "mapping" in annotations:
                owner, prefixes, defaults = owners[-1]
                paths, methods = annotations.pop("mapping")
                for base, path, verb in product(prefixes, paths, methods or defaults or ["ANY"]):
                    combined = base.rstrip("/") + "/" + path.lstrip("/") if path else base
                    url = "/" + combined.lstrip("/")
                    yield Route(url, verb, owner + "." + words[i - 1], file, lines[i - 1])
            i = closing(words, i)
        elif word in ("{", "}", ";"):
            if word == "{" and pending:
                controller = ("RestController" in annotations or "Controller" in annotations
                              or pending.endswith("Controller") or "mapping" in annotations)
                prefixes, defaults = annotations.get("mapping", ([""], []))
                owners.append((pending, prefixes, defaults)
                              if controller and "FeignClient" not in annotations else None)
            elif word == "{":
                i = closing(words, i)
            elif word == "}" and owners:
                owners.pop()
            annotations.clear()
            pending = None
        i += 1


SKIP = {".git", ".svn", ".hg", ".gradle", ".idea", "node_modules", "build", "out", "target"}
MAX_BYTES = 2 * 1024 * 1024
MAX_ROUTES_PER_FILE = 10000


def is_link(entry):
    if os.name == "nt":
        # Junctions can point outside the workspace even when is_symlink() is false.
        attrs = entry.stat(follow_symlinks=False).st_file_attributes
        return bool(attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return entry.is_symlink()


def read_routes(file):
    with file.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return None
    if b"Mapping" not in data:
        return []
    # Two path arrays can expand to far more endpoints than the file size suggests.
    items = parse(data.decode("utf-8-sig"), file)
    routes = list(islice(items, MAX_ROUTES_PER_FILE + 1))
    return routes if len(routes) <= MAX_ROUTES_PER_FILE else None


def scan(roots, cancelled):
    routes = set()
    skipped = 0
    pending = list(roots)
    while pending and not cancelled.is_set():
        try:
            with os.scandir(pending.pop()) as entries:
                for entry in entries:
                    if cancelled.is_set():
                        break
                    try:
                        if is_link(entry):
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            if entry.name not in SKIP:
                                pending.append(entry.path)
                        elif entry.name.endswith(".java") and entry.is_file(follow_symlinks=False):
                            found = read_routes(Path(entry.path))
                            if found is None:
                                skipped += 1
                            else:
                                routes.update(found)
                    except (OSError, ValueError):
                        skipped += 1
        except OSError:
            skipped += 1
    return sorted(routes), skipped


def path_rank(path, wanted):
    if path == wanted:
        return 0
    if wanted in path:
        return 2
    if "{" not in path:
        return None
    # Match one segment per variable, without running regular expressions from source files.
    parts, actual = path.strip("/").split("/"), wanted.strip("/").split("/")
    full = len(parts) == len(actual)
    for start in range(len(parts) - len(actual) + 1):
        literal = False
        for offset, value in enumerate(actual):
            part = parts[start + offset]
            if part == value:
                literal = True
            elif not (value and part.startswith("{") and part.endswith("}")):
                break
        else:
            if full or literal:
                return 1 if full else 2
    return None


def search(routes, query):
    terms = query.casefold().split()
    verbs = {term.upper() for term in terms if term.upper() in VERBS}
    paths, names = [], []
    for term in terms:
        if term.upper() in VERBS:
            continue
        if term.startswith(("http://", "https://")):
            term = "/" + term.split("://", 1)[1].partition("/")[2]
        if "/" in term:
            path = unquote(re.split(r"[?#]", term, 1)[0]).casefold().rstrip("/") or "/"
            paths.append(path)
        else:
            names.append(term)

    matches = []
    for route in routes:
        if verbs and route.verb not in verbs and route.verb != "ANY":
            continue
        path = route.path.casefold().rstrip("/") or "/"
        if any(term not in path and term not in route.handler.casefold() for term in names):
            continue
        ranks = [path_rank(path, wanted) for wanted in paths]
        if None not in ranks:
            matches.append((max(ranks, default=0), route))
    return [route for _, route in sorted(matches, key=lambda pair: pair[0])]
