# 进程、服务与自启

## 看哪个程序最占 CPU / 内存
- id: top-procs
- 别名: 看进程,哪个程序最占cpu,最占内存的进程,进程监控,吃内存,电脑卡,哪个程序最占内存
- 作用: 找出最占内存或 CPU 的程序
- 风险: 只读
- 格: 状态
- 常用: 是

### win
- 命令: Get-Process
- 用法: `Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 Name, Id, WorkingSet64, CPU`
- 示例: `Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 Name, Id, WorkingSet64, CPU`
- 拆解: `Get-Process` 列出正在运行的进程; `Sort-Object WorkingSet64 -Descending` 按占用的物理内存从大到小; `Select-Object -First 10` 只留前十; `CPU` 开机以来累计用了多少秒 CPU
- 踩坑: 只是一次快照；CPU 列是累计秒数不是百分比。实时看用任务管理器（Ctrl+Shift+Esc）

### mac
- 命令: top, ps
- 用法: `ps aux -m | head`
- 示例: `ps aux -m | head` → 按内存排序的前几行；`top -o cpu` 交互式按 CPU 排
- 踩坑: top 会占住终端，q 退出

## 列出正在运行的程序
- id: list-procs
- 别名: 查进程,进程列表,看pid,进程快照,pid,tasklist
- 作用: 列出所有进程（名字、PID、内存）
- 风险: 只读
- 格: 状态

### win
- 命令: Get-Process, tasklist
- 用法: `Get-Process [名字]`
- 示例: `Get-Process | Sort-Object Name | Select-Object Name, Id, WorkingSet64`
- 拆解: `Id` 就是 PID，系统给这一次运行分配的编号; `WorkingSet64` 占用的物理内存字节数
- 踩坑: 名字不带 .exe；按名字查不到会报红字，加 `-ErrorAction SilentlyContinue` 可静默；CMD 里用 `tasklist`

### mac
- 命令: ps
- 用法: ps aux ; ps -o pid,ppid,comm -p <PID>
- 示例: `ps aux | head`

## 查进程的程序文件在哪、谁启动了它
- id: proc-path
- 别名: 进程路径,程序文件位置,父进程,谁启动的,进程命令行
- 作用: 看一个进程的 exe 路径、完整命令行和父进程（判断可疑进程的第一步）
- 风险: 只读
- 格: 定位

### win
- 命令: Get-CimInstance
- 用法: `Get-CimInstance Win32_Process -Filter "Name='<程序名.exe>'" | Select-Object ProcessId, ParentProcessId, ExecutablePath, CommandLine`
- 示例: `Get-CimInstance Win32_Process -Filter "Name='explorer.exe'" | Select-Object ProcessId, ParentProcessId, ExecutablePath, CommandLine`
- 拆解: `Win32_Process` 比 Get-Process 多了命令行和父进程; `-Filter` 在 WMI 端先筛，快; `ParentProcessId` 父进程 PID，再查它就知道谁启动的
- 踩坑: 名字要带 .exe；别的用户或系统进程的 CommandLine 要管理员才读得到

## 结束卡死的程序
- id: kill-proc
- 别名: 杀进程,杀掉进程,关掉程序,kill process,强制结束,结束进程,taskkill
- 作用: 结束一个卡住或不想要的程序（按 PID 或名字）
- 风险: 修改
- 格: 日常

### win
- 命令: Stop-Process, taskkill
- 用法: `Stop-Process -Id <PID>` 或 `Stop-Process -Name <名字>`
- 示例: `Stop-Process -Id <PID>` → PID 先用「列出正在运行的程序」查
- 拆解: `Stop-Process` 结束进程; `-Id` 按 PID 精确结束一个; `-Name` 按名字结束全部同名进程
- 撤销: 结束后无法恢复，只能重新打开程序；未保存的内容会丢
- 踩坑: Stop-Process 直接强制结束，没有「先温和请求退出」这一步；`taskkill /PID 1234` 不加 /F 会先礼貌请求退出

### mac
- 命令: kill
- 用法: kill <PID> ; kill -9 <PID>
- 示例: `kill <PID>` 优雅退出; `kill -9 <PID>` 强杀
- 踩坑: `-9` 是最后手段，会跳过清理

## 查看后台服务状态
- id: services
- 别名: 查看服务,服务列表,后台服务,服务状态
- 作用: 列出 Windows 服务：在不在运行、开机怎么启动
- 风险: 只读
- 格: 状态

### win
- 命令: Get-Service, Get-CimInstance
- 用法: `Get-Service [名字]`
- 示例: `Get-Service | Where-Object Status -eq Running | Sort-Object DisplayName | Select-Object Name, DisplayName`
- 拆解: `Get-Service` 列出服务; `Where-Object Status -eq Running` 只留正在运行的; `Name` 服务名（命令里用它）; `DisplayName` 界面上显示的名字
- 踩坑: 启动方式（自动/手动/禁用）在 `Get-CimInstance Win32_Service` 的 StartMode 列；Name 与 DisplayName 不一样

### mac
- 命令: launchctl
- 用法: launchctl list
- 示例: `launchctl list | head`

## 启动、停止服务或改成开机自启
- id: service-control
- 别名: 启动服务,停止服务,服务开机自启,禁用服务,重启服务
- 作用: 启停一个 Windows 服务，或修改它的启动方式
- 风险: 修改
- 格: 日常

### win
- 命令: Start-Service, Stop-Service, Set-Service
- 用法: `Start-Service <服务名>` / `Stop-Service <服务名>` / `Set-Service <服务名> -StartupType Automatic|Manual|Disabled`
- 示例: `Set-Service <服务名> -StartupType Manual` → 不再开机自启，需要时再手动启动
- 拆解: `Set-Service` 改服务设置; `-StartupType` 启动方式; `Manual` 手动，`Automatic` 开机自启，`Disabled` 禁止启动
- 撤销: 改之前先记下原值：`(Get-Service <服务名>).StartType`，反悔时用 Set-Service 改回去
- 踩坑: 要用「以管理员身份运行」的 PowerShell；禁用系统服务可能导致功能失灵，不认识的服务先搜一下再动

## 查看开机自启动的程序
- id: autostart
- 别名: 开机自启,开机自启动,开机启动项,自启动,启动项,登录就打开
- 作用: 列出一登录就自动打开的程序（注册表 Run 键与启动文件夹）
- 风险: 只读
- 格: 状态

### win
- 命令: Get-CimInstance
- 用法: `Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location, User`
- 示例: `Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location, User`
- 拆解: `Win32_StartupCommand` 系统汇总的启动项; `Command` 启动时执行的命令行; `Location` 登记在哪（注册表键或启动文件夹）
- 踩坑: 不含计划任务和服务形式的自启；更全的盘点用 iBox 的「根系探测器」；关自启用任务管理器「启动应用」页最稳

### mac
- 命令: osascript
- 用法: 系统设置 → 通用 → 登录项
- 示例: `osascript -e 'tell application "System Events" to get the name of every login item'`

## 查看定时任务
- id: schtasks-list
- 别名: 定时任务,计划任务,任务计划程序,scheduled task
- 作用: 列出计划任务：什么时候触发、上次运行结果
- 风险: 只读
- 格: 状态

### win
- 命令: Get-ScheduledTask, schtasks
- 用法: `Get-ScheduledTask | Where-Object State -ne Disabled | Select-Object TaskPath, TaskName, State`
- 示例: `Get-ScheduledTask | Where-Object { $_.TaskPath -notlike '\Microsoft\*' } | Select-Object TaskPath, TaskName, State`
- 拆解: `Get-ScheduledTask` 列出计划任务; `-notlike '\Microsoft\*'` 排除系统自带的那一大堆，剩下多半是软件装的; `State` Ready 等待触发 / Running / Disabled
- 踩坑: 上次运行时间和结果在 `Get-ScheduledTaskInfo`；CMD 写法 `schtasks /query /fo LIST /v`

## 新建或删除定时任务
- id: schtasks-change
- 别名: 新建定时任务,删除定时任务,每天自动运行,禁用计划任务
- 作用: 建一个按时运行的任务，或停用、删除已有任务
- 风险: 修改
- 格: 日常

### win
- 命令: schtasks, Register-ScheduledTask, Disable-ScheduledTask
- 用法: `schtasks /create /tn <任务名> /tr <要运行的程序> /sc daily /st 09:00`；停用 `Disable-ScheduledTask -TaskName <任务名>`
- 示例: `Disable-ScheduledTask -TaskName <任务名>` → 先停用观察几天，确认没影响再删
- 拆解: `/tn` 任务名; `/tr` 要运行的命令; `/sc daily` 每天; `/st` 开始时间
- 撤销: `Enable-ScheduledTask -TaskName <任务名>` 恢复；删除前用 `Export-ScheduledTask -TaskName <任务名>` 导出 XML 备份
- 踩坑: 删除用 `schtasks /delete /tn <任务名>`，无法撤销，ibox 只给复制；系统任务（\Microsoft\ 下）不要动
