# 命令卡

命令卡承接按任务查做法的核心路径。每张卡给出完整命令、逐段拆解、反悔方法和常见坑，并标明风险。卡库以 Windows 为主，部分卡附 macOS 做法。

在 PowerShell 输入以下命令进入卡片功能。

```powershell
ibox how
ibox how 端口被谁占用
ibox how 磁盘还剩多少 -c
ibox how -l
ibox learn
ibox learn 网络
ibox learn --due
ibox --platform mac 看CPU型号
ibox tools
ibox card check
```

`-c` 复制最佳匹配的示例，`-l` 列出卡片。`learn` 按分类浏览卡片，`--due` 显示按查看历史推荐的复习项。

浏览卡片时按 `n` 下一张、`p` 上一张、`c` 复制、`r` 运行、`t` 切换平台、`/` 搜索、`q` 退出。

搜索只用本地文字匹配。说法足够明确时直接打开那张卡（只读卡会顺带运行）；有几张都像时列出候选让你选，选中后才记为你的说法；一张都不像时说明没找到，并把这句话记进配置目录的 `misses.jsonl`，作为补卡依据。

## 风险与执行

| 风险 | 含义 | 按 `r` 时 |
| --- | --- | --- |
| 只读 | 只看不改 | 直接运行，显示真实输出 |
| 修改 | 改设置、装软件、写文件，能撤回 | 先原样显示命令和反悔方法，输入 `y` 才执行 |
| 危险 | 删除、格式化、改权限等难以撤回 | 只给复制，由你自己在终端执行 |

风险取「卡片声明」和「命令文本推断」两者中更高的一档。命令里还留有 `<占位符>`、需要交互输入（如 `python` 进入解释器）、或工具没装时，只给复制。自定义卡一律只给复制。每次真正运行记一行到配置目录的 `runs.jsonl`。

`ibox tools` 列出本机开发工具的安装情况和版本，`ibox tools install <id>` 用 winget 安装缺的工具，安装前同样要输入 `y` 确认。

## 自己加卡

`ibox card dir` 显示自定义卡目录。在那里放 Markdown 文件，同一个 `id` 可以覆盖内置卡。格式参照 [内置卡](../src/ibox/data/cards)，字段说明在 [cards.py](../src/ibox/cards.py) 顶部。没写 `风险` 的自定义卡按「修改」处理。写完运行 `ibox card check`，它还会列出各风险档的数量和每个工具的七格覆盖（定位、配置、状态、日常、撤销、清理、坑）。

```markdown
# 我的分类

## 查看端口被谁占用
- id: port-owner
- 别名: 端口占用,查端口,谁占了端口
- 作用: 查看哪个程序占用了某个网络端口
- 风险: 只读
- 格: 状态

### win
- 命令: Get-NetTCPConnection
- 用法: Get-NetTCPConnection -LocalPort <端口>
- 示例: Get-NetTCPConnection -LocalPort 3000
- 拆解: `-LocalPort` 只看本机这一端的端口号; `OwningProcess` 列是占用它的进程编号

### mac
- 命令: lsof
- 用法: lsof -i :<端口>
- 示例: lsof -i :3000
```
