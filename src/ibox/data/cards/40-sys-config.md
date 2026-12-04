# 环境变量、PATH 与注册表

## 查看 PATH（终端去哪些地方找命令）
- id: show-path
- 别名: 看path,path在哪,path是什么,路径变量,command not found
- 作用: PATH 是一个环境变量：终端按它的顺序去这些文件夹里找命令
- 风险: 只读
- 格: 定位

### win
- 命令: $env:PATH
- 用法: `$env:PATH -split ';'`
- 示例: `$env:PATH -split ';'`
- 拆解: `$env:PATH` 当前进程的 PATH; `-split ';'` 按分号拆成一行一个目录，排在前面的优先
- 踩坑: 这里是「系统 PATH + 用户 PATH」拼起来的结果；改了之后要新开终端才看得到

### mac
- 命令: echo
- 用法: echo $PATH | tr ':' '\n'
- 示例: `echo $PATH | tr ':' '\n'`

## 把文件夹加进 PATH
- id: path-add
- 别名: 加到path,添加path,把文件夹加到path,配置path
- 作用: 让终端在任何位置都能直接运行某个文件夹里的程序
- 风险: 修改
- 格: 配置

### win
- 命令: [Environment]::SetEnvironmentVariable
- 用法: `[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') + ';<文件夹>', 'User')`
- 示例: `[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') + ';<文件夹>', 'User')`
- 拆解: `GetEnvironmentVariable('Path','User')` 先取出用户 PATH 原值; `+ ';<文件夹>'` 在末尾追加; `'User'` 只改当前用户，不需要管理员
- 撤销: 改前先备份：`[Environment]::GetEnvironmentVariable('Path','User') | Set-Content "$HOME\path-backup.txt"`；反悔时把备份写回
- 踩坑: 千万别用 `setx PATH`，超过 1024 字符会被截断、还会把系统 PATH 混进用户 PATH；改完要新开终端

### mac
- 命令: export
- 用法: 在 ~/.zshrc 里写 export PATH="<文件夹>:$PATH"
- 示例: `echo 'export PATH="$HOME/bin:$PATH"' >> ~/.zshrc`

## 查看环境变量
- id: env-list
- 别名: 查看环境变量,环境变量列表,看变量,printenv
- 作用: 列出当前终端里所有环境变量，或看某一个的值
- 风险: 只读
- 格: 状态

### win
- 命令: Get-ChildItem
- 用法: `Get-ChildItem Env: | Sort-Object Name` / `$env:<变量名>`
- 示例: `Get-ChildItem Env: | Sort-Object Name`
- 拆解: `Env:` PowerShell 把环境变量做成一个「盘」; `$env:JAVA_HOME` 直接读某一个
- 踩坑: 这里看到的是当前进程的；永久值在「用户」和「系统」两处，用 `[Environment]::GetEnvironmentVariable('名字','User')` 看

### mac
- 命令: env
- 用法: env | sort
- 示例: `env | sort`

## 设置环境变量
- id: env-var
- 别名: 设置环境变量,导出变量,临时变量,加环境变量,永久环境变量
- 作用: 设一个环境变量：只在这个窗口有效，或永久保存
- 风险: 修改
- 格: 配置

### win
- 命令: $env:, [Environment]::SetEnvironmentVariable
- 用法: 当前窗口：`$env:名字 = "值"`；永久：`[Environment]::SetEnvironmentVariable("名字", "值", "User")`
- 示例: `[Environment]::SetEnvironmentVariable("<名字>", "<值>", "User")`
- 拆解: `$env:名字 = 值` 只影响这个窗口和它启动的程序; `SetEnvironmentVariable` 写进注册表，永久; `"User"` 当前用户，`"Machine"` 全机器（要管理员）
- 撤销: 删掉永久变量：`[Environment]::SetEnvironmentVariable("<名字>", $null, "User")`
- 踩坑: 永久设置后已打开的程序看不到，要重开；VS Code 这类程序要整个退出再开

### mac
- 命令: export
- 用法: export VAR=值
- 示例: `export <名字>=<值>`

## 查一个命令到底是什么
- id: what-is-cmd
- 别名: 命令类型,看命令是什么,命令来源,是别名还是程序
- 作用: 看一个命令名是别名、函数、cmdlet 还是外部程序
- 风险: 只读
- 格: 定位

### win
- 命令: Get-Command
- 用法: `Get-Command <命令>`
- 示例: `Get-Command ls, where, curl, sc` → 看它们在 PowerShell 5.1 里其实是什么
- 拆解: `Get-Command` 按终端的查找规则解析名字; `CommandType` Alias 别名 / Cmdlet / Function / Application 外部程序
- 踩坑: Windows PowerShell 5.1 里 `curl` 是 Invoke-WebRequest、`where` 是 Where-Object、`sc` 是 Set-Content——照抄 Linux 教程会出事

### mac
- 命令: type
- 用法: type -a <名称>
- 示例: `type -a ls`

## 查命令装在哪
- id: cmd-path
- 别名: 找命令位置,命令在哪个位置,命令路径,程序在哪,which,where.exe
- 作用: 看命令对应的程序文件在哪个位置（装了多个版本时尤其有用）
- 风险: 只读
- 格: 定位

### win
- 命令: where.exe, Get-Command
- 用法: `where.exe <命令>` / `Get-Command <命令> -All`
- 示例: `where.exe python`
- 拆解: `where.exe` 按 PATH 顺序列出所有同名程序，第一行就是会被运行的那个; `.exe` 必须写，单写 where 是 Where-Object
- 踩坑: 出现 `WindowsApps\python.exe` 是微软商店的「占位」程序，会打开商店而不是运行 Python

### mac
- 命令: which
- 用法: which -a <命令>
- 示例: `which -a python3`

## 查看注册表里的值
- id: reg-query
- 别名: 查看注册表,注册表查询,reg query,读注册表
- 作用: 读注册表某个键下的值（很多软件设置和系统开关存在这里）
- 风险: 只读
- 格: 配置

### win
- 命令: Get-ItemProperty, reg
- 用法: `Get-ItemProperty <键路径>` / `reg query <键路径>`
- 示例: `Get-ItemProperty 'HKCU:\Environment'`
- 拆解: `HKCU:` 当前用户的配置; `HKLM:` 整台机器的配置; `Get-ItemProperty` 读这个键下所有值
- 踩坑: PowerShell 写 `HKCU:\…`（带冒号），reg.exe 写 `HKCU\…`（不带）；32 位程序的设置在 `WOW6432Node` 下

## 修改注册表（先备份）
- id: reg-change
- 别名: 修改注册表,注册表添加,reg add,导出注册表,备份注册表
- 作用: 新增或修改注册表里的一个值；动手前先把整个键导出备份
- 风险: 修改
- 格: 配置

### win
- 命令: reg, Set-ItemProperty
- 用法: 备份 `reg export <键路径> <备份.reg>`；修改 `reg add <键路径> /v <值名> /t REG_DWORD /d <数据> /f`
- 示例: `reg export <键路径> "$HOME\reg-backup.reg"`
- 拆解: `reg export` 把整个键存成 .reg 文件; `reg add /v` 值名; `/t` 类型（REG_SZ 文本、REG_DWORD 数字）; `/d` 数据; `/f` 不再询问
- 撤销: 双击备份的 .reg 文件或 `reg import <备份.reg>` 恢复
- 踩坑: HKLM 下的键要管理员；删除用 `reg delete`，无法撤销，ibox 只给复制

## 查看 Windows 功能开关
- id: windows-features
- 别名: windows功能,可选功能,启用或关闭windows功能,hyper-v开没开
- 作用: 看 WSL、Hyper-V、沙盒等 Windows 可选功能有没有启用
- 风险: 只读
- 格: 状态

### win
- 命令: Get-WindowsOptionalFeature, dism
- 用法: `dism /online /get-features /format:table`
- 示例: `dism /online /get-features /format:table`
- 拆解: `/online` 针对正在运行的这套系统; `/get-features` 列出可选功能; `/format:table` 表格输出
- 踩坑: 需要管理员；开关功能用 `Enable-WindowsOptionalFeature`，通常要重启
