# PowerShell 与 Windows Terminal

## 查看 PowerShell 版本
- id: ps-version
- 别名: powershell版本,ps版本,pwsh还是powershell,psversiontable
- 作用: 看当前是 Windows PowerShell 5.1 还是新版 PowerShell 7（很多语法差异的根源）
- 风险: 只读
- 工具: powershell
- 格: 定位

### win
- 命令: $PSVersionTable
- 用法: `$PSVersionTable`
- 示例: `$PSVersionTable.PSVersion; $PSVersionTable.PSEdition`
- 拆解: `PSVersion` 5.1 是系统自带版; `PSEdition` Desktop 表示 Windows PowerShell，Core 表示 PowerShell 7（pwsh）
- 踩坑: 5.1 不支持 `&&`、`??`、三元运算符；新版要单独装，命令是 `pwsh`

## 查看终端配置文件
- id: view-profile
- 别名: 看配置文件,查看profile,终端配置,打开配置文件,看shell配置
- 作用: 看 PowerShell 启动时自动执行的配置文件（$PROFILE）
- 风险: 只读
- 工具: powershell
- 格: 配置

### win
- 命令: Get-Content
- 用法: `Get-Content $PROFILE`
- 示例: `$PROFILE; Test-Path $PROFILE`
- 拆解: `$PROFILE` 配置文件的完整路径; `Test-Path` 它到底存不存在（默认不存在）
- 踩坑: ibox 运行命令时用 -NoProfile，所以这里看不到你的配置内容；自己终端里 `Get-Content $PROFILE` 查看，`notepad $PROFILE` 编辑

### mac
- 命令: cat
- 用法: cat ~/.zshrc
- 示例: `cat ~/.zshrc`

## 检查终端配置文件有没有写错
- id: syntax-check
- 别名: 检查语法,配置语法检查,脚本语法,ps1语法检查
- 作用: 只解析配置文件或脚本的语法、不执行，改完先跑一遍防止改坏
- 风险: 只读
- 工具: powershell
- 格: 坑

### win
- 用法: `[System.Management.Automation.Language.Parser]::ParseFile(<文件>, [ref]$null, [ref]$errs) | Out-Null; $errs`
- 示例: `$errs = $null; [void][System.Management.Automation.Language.Parser]::ParseFile($PROFILE, [ref]$null, [ref]$errs); $errs`
- 拆解: `Parser::ParseFile` 用 PowerShell 自己的语法分析器读文件，不执行; `[ref]$errs` 把语法错误放进这个变量; 没有输出 = 没有语法错误
- 踩坑: 只查语法不查逻辑；配置文件不存在时会报找不到文件

### mac
- 命令: zsh
- 用法: zsh -n ~/.zshrc
- 示例: `zsh -n ~/.zshrc`

## 让改过的终端配置立刻生效
- id: reload-profile
- 别名: 重载配置,生效配置,加载配置,应用配置
- 作用: 改完 $PROFILE 后，不用重开窗口就让它生效
- 风险: 修改
- 工具: powershell
- 格: 配置

### win
- 用法: `. $PROFILE`
- 示例: `. $PROFILE`
- 拆解: `.` 点加空格：在当前窗口里执行，定义的函数和别名留下来; `$PROFILE` 配置文件路径
- 撤销: 已经执行的设置留在当前窗口，关掉窗口即恢复
- 踩坑: 若提示「禁止运行脚本」，是执行策略拦截，不是文件写错（见「查看 PowerShell 执行策略」）

### mac
- 命令: source
- 用法: source ~/.zshrc
- 示例: `source ~/.zshrc`

## 给命令起短名
- id: alias
- 别名: 起别名,命令别名,自定义短名,设别名,set-alias
- 作用: 给常用命令起一个短名字；带参数的要写成函数
- 风险: 修改
- 工具: powershell
- 格: 配置

### win
- 命令: Set-Alias
- 用法: `Set-Alias <短名> <命令>`；带参数：`function gs { git status @args }`
- 示例: `function gs { git status @args }`
- 拆解: `Set-Alias` 只能把一个名字指向另一个命令; `function … { … @args }` 能带固定参数，`@args` 把你多打的参数原样传进去
- 撤销: 只在当前窗口有效，关掉即消失；写进 $PROFILE 的删掉那一行
- 踩坑: 不要覆盖系统已有的名字（如 `r`、`h`、`sc`）；永久生效要写进 $PROFILE

### mac
- 命令: alias
- 用法: alias ll='ls -la'
- 示例: `alias gs='git status'`

## 查看和搜索命令历史
- id: history
- 别名: 历史命令,命令历史,上一条命令,history,搜索历史命令
- 作用: 找回以前敲过的命令（包括关掉窗口之前的）
- 风险: 只读
- 工具: powershell
- 格: 日常

### win
- 命令: Get-History, Get-Content
- 用法: 本窗口：`Get-History`；所有窗口：读 PSReadLine 的历史文件
- 示例: `Get-Content (Get-PSReadLineOption).HistorySavePath -Tail 30`
- 拆解: `Get-PSReadLineOption` 读命令行编辑器的设置; `HistorySavePath` 历史文件位置，跨窗口保存; `-Tail 30` 最近 30 条
- 踩坑: 交互时按 Ctrl+R 反向搜索最快；PowerShell 5.1 里单敲 `r` 会重新执行上一条命令，别手滑

### mac
- 命令: history
- 用法: history | tail -n 30
- 示例: `history | tail -n 30`

## 上一个命令成功了吗
- id: last-exit
- 别名: 上一个命令执行成功没有,退出码,lastexitcode,返回值
- 作用: 看上一条命令是成功还是失败，外部程序返回了什么退出码
- 风险: 只读
- 工具: powershell
- 格: 坑

### win
- 用法: `$?` 看上一条是否成功；`$LASTEXITCODE` 看外部程序的退出码
- 示例: `$?; $LASTEXITCODE`
- 拆解: `$?` True 成功 / False 失败（对 cmdlet 和外部程序都有效）; `$LASTEXITCODE` 只记录外部程序（git、python）的退出码，0 表示成功
- 踩坑: 要在出问题的那条命令之后紧接着看，中间再跑别的命令就被覆盖了；ibox 运行时是新开的终端，这里看不到你窗口里的值

### mac
- 用法: `echo $?`
- 示例: `echo $?`

## 把命令输出保存到文件
- id: save-output
- 别名: 命令输出保存到文件,输出重定向,导出结果,tee
- 作用: 把命令结果写进文件，同时可以继续在屏幕上看
- 风险: 修改
- 工具: powershell
- 格: 日常

### win
- 命令: Out-File, Tee-Object
- 用法: `<命令> | Out-File <文件> -Encoding utf8` / `<命令> | Tee-Object <文件>`
- 示例: `Get-Process | Out-File "$HOME\procs.txt" -Encoding utf8`
- 拆解: `Out-File` 写进文件; `-Encoding utf8` 5.1 默认是 UTF-16，不加的话别的工具读出来是乱码; `Tee-Object` 写文件的同时照样显示在屏幕上; `>>` 追加
- 撤销: 产物是新文件；如果覆盖了已有文件则无法恢复，写之前 `Test-Path <文件>` 看一眼
- 踩坑: 在 5.1 里 `>` 等于 `Out-File`（UTF-16 编码）；要追加用 `-Append`

## 清屏、看当前目录、切换目录
- id: shell-basics
- 别名: 清屏,当前在哪个目录,切换目录,pwd,cd,cls
- 作用: 终端最基础的三件事：清屏、看我在哪、换到别的文件夹
- 风险: 只读
- 工具: powershell
- 格: 日常

### win
- 命令: Clear-Host, Get-Location, Set-Location
- 用法: `cls` 清屏；`pwd` 当前目录；`cd <路径>` 切换；`cd ..` 上一级；`cd ~` 回用户目录
- 示例: `Get-Location`
- 拆解: `cls` Clear-Host 的别名; `pwd` Get-Location 的别名; `cd` Set-Location 的别名; `~` 用户目录 C:\Users\你的名字
- 踩坑: 切到别的盘直接 `cd D:\` 即可（CMD 里要 `cd /d`）；路径有空格要加引号

### mac
- 用法: `clear` / `pwd` / `cd <路径>`
- 示例: `pwd`

## 拷贝当前路径
- id: copy-path
- 别名: 拷贝路径,复制路径,复制当前目录,set-clipboard
- 作用: 把当前目录或命令结果放进剪贴板
- 风险: 修改
- 工具: powershell
- 格: 日常

### win
- 命令: Set-Clipboard
- 用法: `(Get-Location).Path | Set-Clipboard` / `<命令> | Set-Clipboard`
- 示例: `(Get-Location).Path | Set-Clipboard`
- 拆解: `(Get-Location).Path` 当前目录的完整路径; `Set-Clipboard` 放进剪贴板（会覆盖剪贴板里原来的内容）
- 撤销: 剪贴板原内容会被替换，无法找回；Win+V 剪贴板历史开着的话可以从那里找
- 踩坑: 在资源管理器里按住 Shift 右键 →「复制为路径」也行

### mac
- 命令: pbcopy
- 用法: pwd | pbcopy
- 示例: `pwd | pbcopy`

## Windows Terminal 设置文件在哪
- id: wt-settings
- 别名: windows terminal设置,wt配置,终端字体,终端配色,settings.json
- 作用: 找到 Windows Terminal 的 settings.json（改默认终端、字体、配色、快捷键）
- 风险: 只读
- 工具: wt
- 格: 配置

### win
- 命令: Get-ChildItem
- 用法: `Get-ChildItem "$env:LOCALAPPDATA\Packages\Microsoft.WindowsTerminal_*\LocalState\settings.json"`
- 示例: `Get-ChildItem "$env:LOCALAPPDATA\Packages\Microsoft.WindowsTerminal_*\LocalState\settings.json" | Select-Object FullName, LastWriteTime`
- 拆解: `Packages\Microsoft.WindowsTerminal_*` 商店版的数据目录; `LocalState\settings.json` 设置文件，改前复制一份
- 踩坑: 在 Windows Terminal 里按 Ctrl+, 打开设置界面，左下角「打开 JSON 文件」最省事

## 在 Windows Terminal 里新开标签或分屏
- id: wt-open
- 别名: 新开标签,终端分屏,wt命令,在这里打开终端
- 作用: 用命令在当前目录新开一个终端标签或分屏
- 风险: 修改
- 工具: wt
- 格: 日常

### win
- 命令: wt
- 用法: `wt -w 0 nt -d .`（当前窗口新标签） / `wt -w 0 sp -d .`（分屏）
- 示例: `wt -w 0 sp -d .`
- 拆解: `-w 0` 用当前这个窗口; `nt` 新标签（new-tab）; `sp` 分屏（split-pane）; `-d .` 起始目录设为当前目录
- 撤销: 关掉新开的标签即可
- 踩坑: 快捷键：Alt+Shift+加号 / 减号 分屏，Ctrl+Shift+T 新标签
