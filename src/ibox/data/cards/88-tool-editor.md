# 编辑器（VS Code / Cursor）

## 用编辑器打开当前文件夹
- id: code-open
- 别名: 用vscode打开,code .,在编辑器打开,cursor打开
- 作用: 在 VS Code 或 Cursor 里打开当前文件夹或某个文件
- 风险: 修改
- 工具: code
- 格: 日常

### 通用
- 命令: code, cursor
- 用法: `code .` / `code <文件>` / `cursor .`
- 示例: `code .`
- 拆解: `.` 当前文件夹; `-r` 在已打开的窗口里打开; `-d 文件1 文件2` 并排对比两个文件; `-g 文件:行号` 跳到指定行
- 撤销: 关掉窗口即可
- 踩坑: 提示找不到 code 时，在 VS Code 里按 Ctrl+Shift+P 运行「Shell Command: Install 'code' command in PATH」

## 装了哪些扩展
- id: code-extensions
- 别名: vscode扩展,扩展列表,插件列表,code --list-extensions
- 作用: 列出装过的扩展和版本（换电脑、排查冲突时用）
- 风险: 只读
- 工具: code
- 格: 状态

### 通用
- 命令: code
- 用法: `code --list-extensions --show-versions`
- 示例: `code --list-extensions --show-versions`
- 拆解: `--list-extensions` 扩展 ID 列表; `--show-versions` 带上版本号; Cursor 用 `cursor --list-extensions`
- 踩坑: 扩展目录在 `~\.vscode\extensions`，Cursor 在 `~\.cursor\extensions`

## 安装或卸载扩展
- id: code-install-ext
- 别名: 安装扩展,卸载扩展,装插件,code --install-extension
- 作用: 用命令装或卸一个编辑器扩展
- 风险: 修改
- 工具: code
- 格: 日常

### 通用
- 命令: code
- 用法: `code --install-extension <扩展ID>` / `code --uninstall-extension <扩展ID>`
- 示例: `code --install-extension <扩展ID>`
- 拆解: `<扩展ID>` 形如 ms-python.python，在扩展页的标识符里; 卸载换成 --uninstall-extension
- 撤销: `code --uninstall-extension <扩展ID>`
- 踩坑: 装完要重载窗口才生效

## 编辑器用户配置在哪
- id: code-settings
- 别名: vscode设置,vscode配置文件,cursor设置,快捷键配置
- 作用: 找到编辑器的用户配置目录（备份、迁移、排查设置）
- 风险: 只读
- 工具: code
- 格: 配置

### win
- 命令: Get-ChildItem
- 用法: `Get-ChildItem "$env:APPDATA\Code\User"`
- 示例: `Get-ChildItem "$env:APPDATA\Code\User" -Filter *.json`
- 拆解: `%APPDATA%\Code\User` VS Code 用户配置目录，里面是设置和快捷键两个 JSON; Cursor 在 `%APPDATA%\Cursor\User`
- 踩坑: 项目里的 .vscode 文件夹会覆盖用户级设置

## 编辑器版本与诊断
- id: code-version
- 别名: vscode版本,code --version,cursor版本,编辑器卡顿
- 作用: 看版本号，查看进程占用和扩展状态
- 风险: 只读
- 工具: code
- 格: 定位

### 通用
- 命令: code, cursor
- 用法: `code --version` / `code --status`
- 示例: `code --version`
- 拆解: 第一行版本; 第二行提交编号; 第三行架构; `--status` 要编辑器开着，显示每个进程的 CPU 和内存
- 踩坑: 卡顿时先用 `code --disable-extensions` 启动，判断是不是扩展导致的
