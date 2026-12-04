# 启动、驱动与日志

## 看系统错误日志
- id: event-errors
- 别名: 系统日志,错误日志,事件查看器,蓝屏原因,系统报错
- 作用: 看最近的系统错误和严重事件（死机、蓝屏、服务崩溃后先看这里）
- 风险: 只读
- 格: 状态

### win
- 命令: Get-WinEvent, wevtutil
- 用法: `Get-WinEvent -FilterHashtable @{LogName='System'; Level=1,2} -MaxEvents 20`
- 示例: `Get-WinEvent -FilterHashtable @{LogName='System'; Level=1,2} -MaxEvents 20 | Select-Object TimeCreated, Id, ProviderName, Message`
- 拆解: `-FilterHashtable` 在日志服务那边先筛，快; `LogName='System'` 系统日志（程序崩溃看 Application）; `Level=1,2` 1 严重 2 错误; `-MaxEvents 20` 最新 20 条
- 踩坑: 错误日志在任何电脑上都有一堆，大多无害；对照出问题的时间点看才有意义

## 看上次为什么关机或重启
- id: shutdown-reason
- 别名: 为什么重启,意外关机,自动重启,开关机记录,关机记录
- 作用: 看最近的开关机记录：正常关机、自动更新重启，还是意外断电
- 风险: 只读
- 格: 状态

### win
- 命令: Get-WinEvent
- 用法: `Get-WinEvent -FilterHashtable @{LogName='System'; Id=41,1074,6006,6008} -MaxEvents 10`
- 示例: `Get-WinEvent -FilterHashtable @{LogName='System'; Id=41,1074,6006,6008} -MaxEvents 10 | Select-Object TimeCreated, Id, Message`
- 拆解: `1074` 某个程序或用户发起了关机/重启（会写明是谁）; `6006` 正常关机; `6008` 上次是意外关机; `41` 没有正常关机就重新启动了（断电、死机、蓝屏）
- 踩坑: 41 号事件只说明「没正常关」，原因要结合时间点前后的其他错误看

## 查看蓝屏记录
- id: bsod-dumps
- 别名: 蓝屏记录,蓝屏文件,minidump,bugcheck
- 作用: 看有没有蓝屏转储文件，以及最近的蓝屏代码
- 风险: 只读
- 格: 定位

### win
- 命令: Get-ChildItem, Get-WinEvent
- 用法: `Get-ChildItem "$env:SystemRoot\Minidump"`
- 示例: `Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-WER-SystemErrorReporting'} -MaxEvents 5 -ErrorAction SilentlyContinue | Select-Object TimeCreated, Message`
- 拆解: `WER-SystemErrorReporting` 蓝屏后系统写下的报告，Message 里有 bugcheck 代码; `Minidump` 转储文件所在目录，用 WinDbg 打开分析
- 踩坑: 没有结果是好事；Minidump 目录需要管理员才能列出

## 列出已安装的驱动
- id: drivers
- 别名: 驱动列表,查看驱动,驱动版本,第三方驱动,pnputil
- 作用: 列出装进系统的第三方驱动包：发布者、版本、日期
- 风险: 只读
- 格: 状态

### win
- 命令: pnputil, Get-CimInstance
- 用法: `pnputil /enum-drivers`
- 示例: `pnputil /enum-drivers`
- 拆解: `/enum-drivers` 列出驱动仓库里的第三方驱动; `Published Name` 系统给它的编号（oemNN.inf），删除时要用它; `Original Name` 厂商原来的文件名
- 踩坑: 设备没工作时先看「设备管理器」里有没有黄色感叹号；要看设备用 `pnputil /enum-devices /problem`

## 删除一个驱动包
- id: driver-remove
- 别名: 删除驱动,卸载驱动,清理旧驱动
- 作用: 从驱动仓库删除一个第三方驱动（清理残留、回退出问题的驱动）
- 风险: 危险
- 格: 清理

### win
- 命令: pnputil
- 用法: `pnputil /delete-driver <oemNN.inf> /uninstall`
- 示例: `pnputil /delete-driver <oemNN.inf> /uninstall`
- 拆解: `oemNN.inf` 用「列出已安装的驱动」查到的 Published Name; `/uninstall` 同时从正在使用它的设备上卸下
- 撤销: 先导出备份：`pnputil /export-driver <oemNN.inf> "$HOME\driver-backup"`；恢复用 `pnputil /add-driver "$HOME\driver-backup\*.inf" /install`
- 踩坑: 删错显卡、网卡、存储驱动可能导致黑屏或开不了机；先建系统还原点

## 检查并修复系统文件
- id: sfc-dism
- 别名: 修复系统文件,sfc,dism,系统文件损坏,sfc scannow
- 作用: 检查 Windows 系统文件是否损坏，并用官方组件修复
- 风险: 修改
- 格: 撤销

### win
- 命令: sfc, dism
- 用法: 先 `dism /online /cleanup-image /restorehealth`，再 `sfc /scannow`
- 示例: `sfc /scannow`
- 拆解: `dism … /restorehealth` 先修好「修复用的源文件」（可能要联网）; `sfc /scannow` 逐个比对系统文件，损坏的替换掉; `dism … /scanhealth` 只检查不修
- 撤销: 修复只把系统文件换回官方版本，一般不需要撤销；担心的话先建还原点
- 踩坑: 要管理员；要跑 10–30 分钟；日志在 `C:\Windows\Logs\CBS\CBS.log`

## 查看开机启动管理器
- id: boot-config
- 别名: 启动项配置,bcdedit,双系统启动,启动管理器
- 作用: 看启动管理器里有哪些系统、默认进哪一个
- 风险: 只读
- 格: 配置

### win
- 命令: bcdedit
- 用法: `bcdedit /enum`
- 示例: `bcdedit /enum`
- 拆解: `{bootmgr}` 启动管理器本身; `{current}` 当前这套系统; `default` 默认启动哪一项; `timeout` 选择菜单等几秒
- 踩坑: 需要管理员；改动用 `bcdedit /set`，改错可能开不了机，ibox 只给复制；改前 `bcdedit /export <备份文件>`

## 关机、重启、休眠
- id: power-off
- 别名: 关机,重启电脑,休眠,注销,定时关机,shutdown
- 作用: 用命令关机、重启、休眠或定时关机
- 风险: 危险
- 格: 日常

### win
- 命令: shutdown, Stop-Computer, Restart-Computer
- 用法: 关机 `shutdown /s /t 0`；重启 `shutdown /r /t 0`；60 分钟后关机 `shutdown /s /t 3600`；取消定时 `shutdown /a`
- 示例: `shutdown /s /t 3600`
- 拆解: `/s` 关机; `/r` 重启; `/t 3600` 倒计时秒数; `/a` 取消还没到点的关机
- 撤销: 倒计时没结束前 `shutdown /a` 取消；时间到了就无法撤回，先保存所有文件
- 踩坑: 立即关机不会等你保存，ibox 只给复制；休眠用 `shutdown /h`

### mac
- 命令: shutdown
- 用法: sudo shutdown -h now ; sudo shutdown -r now
- 示例: `sudo shutdown -h +60`

## 查看系统还原点
- id: restore-points
- 别名: 还原点,系统还原,创建还原点,回滚系统
- 作用: 看有哪些系统还原点（装驱动、改注册表之前最好先建一个）
- 风险: 只读
- 格: 撤销

### win
- 命令: Get-ComputerRestorePoint, Checkpoint-Computer
- 用法: 查看 `Get-ComputerRestorePoint`；新建 `Checkpoint-Computer -Description "<说明>"`
- 示例: `Get-ComputerRestorePoint`
- 拆解: `Get-ComputerRestorePoint` 列出还原点; `Checkpoint-Computer` 立刻新建一个（要管理员，24 小时内只能建一个）
- 踩坑: 需要管理员；系统保护默认可能关着，没有任何还原点时在「创建还原点」窗口里打开
