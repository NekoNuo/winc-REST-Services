# REST Services

English · [简体中文](README.zh-CN.md)

REST Services is a Winc plugin for **Java projects that use Spring MVC**, including Spring Boot applications. It reads Spring annotations in saved `.java` files. Search by URL, HTTP method, controller class or method name, then press Enter to jump to the Java method. You can search without compiling the project or starting the server.

## Install

Use Winc 0.4.0 or later and Python 3.9 or later on PATH. Check with `python3 --version` on macOS or `python --version` on Windows. No third-party packages are needed.

1. In **Settings → Plugins → Add Plugin**, choose the ZIP or the `plugins/java-routes` folder. To upgrade, replace the existing plugin with ID `nekonuo.java-routes`.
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

Use ↑ and ↓ to select a result, Enter or click to open the method, and Esc to clear. Each page shows up to 40 results. Opening the page or receiving Java save or change notifications triggers a scan. **Refresh** scans again on demand.

## Scope and privacy

- Reads saved UTF-8 Java files in local workspace folders and their submodules. Skips symlinks, Windows junctions, common build outputs and dependency folders. Keeps the index in memory, writes no project files and makes no network requests.
- Looks for `@Controller`, `@RestController`, names ending in Controller and types with class-level mappings. Excludes direct `@FeignClient` declarations. Combines class and method paths for `@RequestMapping`, `@GetMapping`, `@PostMapping`, `@PutMapping`, `@PatchMapping` and `@DeleteMapping`, including path arrays and HTTP methods.
- Resolves simple same-file `final String` literals and concatenations. External constants and configuration placeholders remain symbolic. Runtime prefixes, inheritance, custom composed annotations, unsaved buffers and SSH folders are outside the index. A whole-segment variable matches one nonempty segment without evaluating its regex.
- The page reports skipped files and folders, including unreadable files, files larger than 2 MiB and files expanding to over 10,000 endpoints.

## Development

Run `python3 -B -m unittest discover -s tests -p test_java_routes.py` and `winc plugin check plugins/java-routes` from the repository root. Build an installable ZIP with `winc plugin pack plugins/java-routes`.

Open `tests/fixtures/java-routes` in Winc with `OrderController.java` closed. Search for `GET /api/orders/42` and press Enter. A new tab should open at line 9. Return to the search page, search for `DELETE /api/orders/42` and click the result. The same source tab should show line 17.
