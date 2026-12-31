# REST Services

[English](README.md) · 简体中文

REST Services 是 Winc 的 **Java 接口搜索插件**，适用于使用 Spring MVC 的 Java 项目，包括 Spring Boot 应用。插件从已保存的 `.java` 文件中读取 Spring 注解。按 URL、HTTP 请求方式、Controller 类名或方法名搜索，回车即可跳转到对应的 Java 方法，无需编译或启动项目。

## 安装

1. 安装 Winc 0.4.0 或更高版本（支持 macOS 和 Windows）和 Python 3.9 或更高版本。macOS 用 `python3 --version` 检查，Windows 用 `python --version` 检查。确保 Winc 能通过 PATH 启动对应命令。插件只用 Python 标准库。
2. 在 Winc 的「设置 → 插件 → 添加插件」中选择 ZIP，或直接选择本仓库文件夹。升级时选择替换 ID 为 `nekonuo.java-routes` 的旧版插件。
3. 启用 **REST Services**，确认 Python 启动权限和文件权限。
4. 打开本地 Java 项目文件夹。点击标签栏的搜索图标，或使用下列快捷键打开 **REST Services**。

| macOS | Windows |
| --- | --- |
| ⌥ + ⌘ + R | Ctrl + Alt + R |

**文件权限**　Winc 0.4.0 在仅授予工作区文件权限时，首次打开某个文件可能导致标签栏崩溃。从 1.0.1 起，插件申请「所有文件」权限，让 Winc 使用常规的标签页打开流程。此权限允许访问项目外的文件。插件只扫描当前本地项目目录，跳转前还会核对目标是其中仍然存在的 Java 文件，拒绝通过链接改指的路径。

## 搜索示例

假设 `OrderController` 上有 `@RequestMapping("/api/orders")`，方法 `detail` 上有 `@GetMapping("/{id}")`。

| 输入 | 匹配方式 |
| --- | --- |
| `GET /api/orders/42` | 用实际订单号找到 `GET /api/orders/{id}` |
| `https://localhost:8080/api/orders/42?view=full` | 忽略主机名、端口、查询参数和片段 |
| `orders/42` | 匹配部分路径，保留路径变量的位置 |
| `ordercontroller detail` | 用空格组合多个关键词，忽略大小写 |
| `POST` | 查看 POST 和未限定请求方式的 ANY 接口 |

输入时实时筛选。用 ↑ ↓ 选择，回车或点击结果打开源码，Esc 清空。每页显示 40 条结果，超过一页时可用「上一页」「下一页」翻页。每条结果显示请求方式、路径、处理方法和文件位置。打开页面时开始扫描，收到 Java 文件保存或变更通知后重新扫描，也可点击「刷新」。

## 识别范围

- 读取主工作区和附加本地文件夹里已保存的 UTF-8 Java 源码，递归扫描多个模块，跳过符号链接、Windows 目录联接、`node_modules` 等依赖目录，以及 `target`、`build`、`out`、`.gradle`、`.idea`、`.git` 等构建输出和工具目录。索引只放在内存中。插件不修改项目文件，也不发送网络请求。
- 识别 `@RestController`、`@Controller`、名称以 Controller 结尾或具有类级映射的类型，排除直接标注 `@FeignClient` 的类型。支持 `@RequestMapping` 及 Get、Post、Put、Patch、Delete 五种快捷映射，组合类与方法上的 `value`、`path`、路径数组和请求方式。
- 静态分析可识别同文件内简单的 `final String` 字面量和拼接。跨文件常量和配置占位符会保留在结果中。不会计算运行时前缀、继承关系或自定义组合注解。匹配实际 URL 时，将整个路径段的 `{变量}` 当作一个非空段，忽略变量的正则限制。
- 文件超过 2 MiB、单个文件展开超过 10,000 条接口或无法读取时，界面会提示跳过数量。暂不支持 SSH 远程目录和未保存的编辑。

## 项目结构

| 路径 | 用途 |
| --- | --- |
| `plugin.json` | Winc 插件清单：插件 ID `nekonuo.java-routes`、版本、权限、页面、标签栏按钮和快捷键 |
| `main.py` | 页面界面与 Winc 消息处理 |
| `routes.py` | Java 注解解析、目录扫描和搜索 |
| `locales/` | 英文和简体中文界面文案 |
| `CHANGELOG.md` | 版本更新记录 |
| `README.md`、`README.zh-CN.md` | 说明文档 |
| `LICENSE` | MIT 许可证 |

## 本地验证

从仓库根目录运行：

- `winc plugin check .` 检查插件清单和目录结构。
- `winc plugin pack .` 生成可安装的 ZIP。

手工验证：在 Winc 中打开本地 Spring 项目，打开 **REST Services**，搜索 `GET /api/orders/42` 之类的接口并按回车，应打开新标签并定位到处理方法所在行。回到搜索页，点击同一文件中的另一条结果，应在已打开的源码标签中定位到对应方法。

## 许可证

MIT，见 [LICENSE](LICENSE)。
