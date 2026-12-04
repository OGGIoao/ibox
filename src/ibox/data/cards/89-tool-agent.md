# AI 编程助手（claude / codex）

## 版本与安装位置
- id: agent-version
- 别名: claude版本,codex版本,claude装在哪,ai助手版本
- 作用: 看 Claude Code、Codex CLI 的版本和装在哪
- 风险: 只读
- 工具: claude
- 格: 定位

### 通用
- 命令: claude, codex
- 用法: `claude --version` / `codex --version` / `where.exe claude`
- 示例: `claude --version; where.exe claude`
- 拆解: `--version` 版本号; `where.exe` 看它是 npm 全局装的（%APPDATA%\npm）还是原生安装
- 踩坑: 同时有 npm 版和原生版时，PATH 里排前面的那个生效

## 升级 AI 助手
- id: agent-update
- 别名: 升级claude,更新codex,claude update,codex升级
- 作用: 把 Claude Code / Codex CLI 升到最新版
- 风险: 修改
- 工具: claude
- 格: 日常

### 通用
- 命令: claude, npm
- 用法: `claude update`；npm 装的：`npm install -g @anthropic-ai/claude-code@latest` / `npm install -g @openai/codex@latest`
- 示例: `claude update`
- 拆解: `claude update` 用自带的更新器; npm 装的用 `npm install -g 包名@latest`
- 撤销: 回到旧版：`npm install -g <包名>@<旧版本号>`
- 踩坑: 升级前关掉正在运行的会话

## 看连了哪些 MCP 服务
- id: agent-mcp
- 别名: mcp列表,claude mcp,mcp服务器,claude连了什么
- 作用: 列出 Claude Code 配置的 MCP 服务器及连接状态
- 风险: 修改
- 工具: claude
- 格: 状态

### 通用
- 命令: claude
- 用法: `claude mcp list`
- 示例: `claude mcp list`
- 拆解: `mcp list` 各作用域（用户 / 项目 / 本地）的 MCP 服务器; 每一条显示命令和是否连上
- 撤销: 不改配置；检查连接时会临时启动每个服务，结束后自动退出
- 踩坑: 每个 MCP 服务都是一个会运行的程序，只加信得过的

## 在当前目录启动 AI 助手
- id: agent-start
- 别名: 启动claude,打开codex,claude code,开始对话
- 作用: 在项目目录里开一个 Claude Code 或 Codex 会话
- 风险: 修改
- 工具: claude
- 格: 日常

### 通用
- 命令: claude, codex
- 用法: `claude` / `claude -c`（接着上次） / `codex`
- 示例: `claude -c`
- 拆解: `claude` 新会话; `-c` 继续这个目录最近一次会话; `-p "问题"` 只问一句就退出
- 撤销: 它改过的文件用 git 查看和撤回（先确认在 git 仓库里）
- 踩坑: 交互程序，ibox 只给复制；先在 git 仓库里提交一次，方便回退它做的改动
