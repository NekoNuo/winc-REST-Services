# REST Services

English · [简体中文](README.zh-CN.md)

REST Services is a Winc plugin for **Java projects that use Spring MVC**, including Spring Boot applications. It reads Spring annotations in saved `.java` files. Search by URL, HTTP method, controller class or method name, then press Enter to jump to the Java method. You can search without compiling the project or starting the server.

## Install

Use Winc 0.4.0 or later on macOS or Windows, and Python 3.9 or later on PATH. Check with `python3 --version` on macOS or `python --version` on Windows. No third-party packages are needed.

1. In **Settings → Plugins → Add Plugin**, choose the ZIP or this repository folder. To upgrade, replace the existing plugin with ID `nekonuo.java-routes`.
2. Enable **REST Services** and review the Python and file permissions.
3. Open a local Java project folder and select **REST Services** on the tab bar. The shortcut is **Option + Command + R** on macOS and **Ctrl + Alt + R** on Windows.

**File permissions**  Winc 0.4.0 can crash when a plugin with workspace-only permission opens a file in a new tab. Since version 1.0.1, the plugin requests All Files to use Winc's normal tab handling. This grants access beyond the project. The plugin scans local project folders only and rechecks each selected Java file before navigation, rejecting missing files and redirected paths.

## Search

| Query | Matches |
| --- | --- |
| `GET /api/orders/42` | The exact path first, then a template such as `GET /api/orders/{id}` |
| `https://localhost:8080/api/orders/42?view=full` | The URL path, ignoring host, port, query and fragment |
| `orders/42` | A partial path with a concrete order ID |
| `OrderController detail` | Both terms in the path, class or method name, ignoring case |
| `POST` | POST and unrestricted ANY mappings |

Use ↑ and ↓ to select a result, Enter or click to open the method, and Esc to clear. Each page shows up to 40 results; use **Previous** and **Next** to move between pages. Each result shows the HTTP method, path, handler and file location. Opening the page or receiving Java save or change notifications triggers a scan. **Refresh** scans again on demand.

## Scope and privacy

- Reads saved UTF-8 Java files in the main workspace and any additional local folders, including submodules. Skips symlinks, Windows junctions, dependency folders such as `node_modules`, and build output such as `target`, `build`, `out`, `.gradle`, `.idea` and `.git`. Keeps the index in memory, writes no project files and makes no network requests.
- Looks for `@Controller`, `@RestController`, names ending in Controller and types with class-level mappings. Excludes direct `@FeignClient` declarations. Combines class and method paths for `@RequestMapping`, `@GetMapping`, `@PostMapping`, `@PutMapping`, `@PatchMapping` and `@DeleteMapping`, including path arrays and HTTP methods.
- Resolves simple same-file `final String` literals and concatenations. External constants and configuration placeholders remain symbolic. Runtime prefixes, inheritance, custom composed annotations, unsaved buffers and SSH folders are outside the index. A whole-segment variable matches one nonempty segment without evaluating its regex.
- The page reports skipped files and folders, including unreadable files, files larger than 2 MiB and files expanding to over 10,000 endpoints.

## Project layout

| Path | Purpose |
| --- | --- |
| `plugin.json` | Winc manifest: plugin ID `nekonuo.java-routes`, version, permissions, page, tab button and shortcuts |
| `main.py` | Page UI and Winc RPC handling |
| `routes.py` | Java annotation parsing, folder scanning and search |
| `locales/` | English and Simplified Chinese UI strings |
| `CHANGELOG.md` | Release notes |
| `README.md`, `README.zh-CN.md` | Documentation |
| `LICENSE` | MIT license |

## Development

From the repository root:

- `winc plugin check .` validates the manifest and plugin structure.
- `winc plugin pack .` builds an installable ZIP.

To check by hand, open a local Spring project in Winc and open **REST Services**. Search for a route such as `GET /api/orders/42` and press Enter; a new tab should open at the handler line. Return to the search page, click another result for the same file; the open source tab should jump to that handler line.

## License

MIT. See [LICENSE](LICENSE).
