# Changelog

## 1.0.2

- Renamed the plugin and its search tab to REST Services. The plugin ID and keyboard shortcuts stay the same.
- Clarified that the plugin searches Spring MVC endpoints in Java source files.

## 1.0.1

- Avoid a Winc 0.4.0 crash when Enter or a click opens a controller in a new tab. The normal tab opening path requires the All Files permission. The plugin checks the selected Java file against the current project folders before opening it.

## 1.0.0

- Search local Java Spring endpoints by URL, HTTP method, class and method name on Windows and macOS.
- Open the selected handler with Enter or a click. Refresh the index from saved sources.
