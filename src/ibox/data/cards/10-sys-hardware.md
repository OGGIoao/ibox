# 硬件与系统信息

## 查看 CPU 架构（Intel 还是 ARM）
- id: arch
- 别名: 看架构,芯片架构,系统架构,arch,x64还是arm
- 作用: 看处理器是哪一类架构（决定该下载 x64 还是 ARM64 安装包）
- 风险: 只读
- 格: 状态

### win
- 命令: $env:PROCESSOR_ARCHITECTURE
- 用法: `$env:PROCESSOR_ARCHITECTURE`
- 示例: `$env:PROCESSOR_ARCHITECTURE` → AMD64 或 ARM64
- 拆解: `$env:` 读环境变量的前缀; `PROCESSOR_ARCHITECTURE` 系统启动时写好的架构名
- 踩坑: 在 32 位 PowerShell 里会显示 x86，即使系统本身是 64 位

### mac
- 命令: uname
- 用法: uname [选项]
- 示例: `uname -m` → arm64（架构）; `uname -a` → 内核名+主机+版本+架构全信息
- 踩坑: 只报"架构代号"不报具体型号；要型号用 `sysctl`/`system_profiler`

## 查看 CPU 型号
- id: cpu-model
- 别名: 看cpu型号,cpu信息,cpu model,处理器型号,几核
- 作用: 查出 CPU 的具体型号、核心数和线程数
- 风险: 只读
- 格: 状态

### win
- 命令: Get-CimInstance
- 用法: `Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors`
- 示例: `Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors` → 型号、物理核心、逻辑处理器
- 拆解: `Get-CimInstance` 向 WMI 要一类硬件对象; `Win32_Processor` 处理器这一类; `Select-Object` 只留想看的列
- 踩坑: 老教程里的 `wmic cpu get name` 在新版 Windows 11 上已被移除，优先用 Get-CimInstance

### mac
- 命令: sysctl
- 用法: sysctl [-n] 键名
- 示例: `sysctl -n machdep.cpu.brand_string` → Apple M5 Pro; `sysctl hw.memsize` → 内存字节数
- 踩坑: 仅 macOS/BSD；Linux 读 `/proc`

## 查看整机硬件配置
- id: hw-overview
- 别名: 硬件信息,系统报告,机器配置,电脑配置,硬件详情
- 作用: 一次看全型号、系统、内存等整机配置（「关于本机」的命令行版）
- 风险: 只读
- 格: 状态
- 常用: 是

### win
- 命令: Get-ComputerInfo
- 用法: `Get-ComputerInfo -Property CsManufacturer, CsModel, OsName, CsTotalPhysicalMemory`
- 示例: `Get-ComputerInfo -Property CsManufacturer, CsModel, OsName, CsTotalPhysicalMemory`
- 拆解: `Get-ComputerInfo` 汇总系统与硬件信息; `-Property` 只取这几项，省得等全量; `CsTotalPhysicalMemory` 内存总字节数
- 踩坑: 不加 -Property 输出很长、首次要等几秒；图形版是 `msinfo32`

### mac
- 命令: system_profiler
- 用法: system_profiler <数据类型>
- 示例: `system_profiler SPHardwareDataType` → 芯片/内存/序列号
- 踩坑: 不加参数会输出极长（所有数据类型）；指定类型才实用

## 看内存够不够用
- id: memory
- 别名: 看内存,内存占用,内存不够,内存压力,内存还剩多少,memory
- 作用: 看内存总量、还剩多少可用
- 风险: 只读
- 格: 状态
- 常用: 是

### win
- 命令: Get-CimInstance
- 用法: `Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory, TotalVisibleMemorySize`
- 示例: `Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory, TotalVisibleMemorySize`
- 拆解: `Win32_OperatingSystem` 操作系统对象，里面带内存统计; `FreePhysicalMemory` 可用物理内存（KB）; `TotalVisibleMemorySize` 系统能用的总内存（KB）
- 踩坑: 单位是 KB 不是 MB；想看曲线用任务管理器「性能 → 内存」

### mac
- 命令: vm_stat
- 用法: vm_stat [间隔秒]
- 示例: `vm_stat` → 关注 free/speculative 与 pageout 计数
- 踩坑: 单位是"页(16384 或 4096 字节)"不是 MB，要换算；高 pageout 说明内存吃紧

## 看 CPU 功耗与温度
- id: power
- 别名: 功耗,耗电,看温度,cpu温度,电源监控
- 作用: 看 CPU 的功耗和温度
- 风险: 只读
- 格: 坑

### win
- 用法: Windows 没有通用的温度命令；用 HWiNFO、LibreHardwareMonitor 这类工具读传感器
- 示例: `Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature` → 部分电脑能读到（单位 0.1 开尔文），多数会报「不支持」
- 拆解: `root/wmi` 驱动提供的 WMI 命名空间; `MSAcpi_ThermalZoneTemperature` 主板 ACPI 温区，不是 CPU 核心温度
- 踩坑: 网上的「一行命令查温度」大多依赖主板支持；读到的也只是温区温度，而且要管理员

### mac
- 命令: powermetrics
- 用法: sudo powermetrics [--samplers 项] [-n 次数]
- 示例: `sudo powermetrics -n 1` → 只采一次 CPU/GPU 功耗
- 踩坑: 要 sudo 密码；不加 -n 会持续刷新

## 看磁盘读写速度
- id: disk-io
- 别名: 磁盘io,磁盘读写,disk io,硬盘读写速度
- 作用: 看磁盘此刻每秒读写多少数据
- 风险: 只读
- 格: 状态

### win
- 命令: Get-Counter
- 用法: `Get-Counter '\PhysicalDisk(_Total)\Disk Bytes/sec' -SampleInterval 1 -MaxSamples 3`
- 示例: `Get-Counter '\PhysicalDisk(_Total)\Disk Bytes/sec' -SampleInterval 1 -MaxSamples 3`
- 拆解: `Get-Counter` 读性能计数器; `\PhysicalDisk(_Total)\Disk Bytes/sec` 所有物理盘合计的每秒字节数; `-MaxSamples 3` 采三次就停
- 踩坑: 中文系统上计数器名也是英文才稳；不加 -MaxSamples 会一直采下去

### mac
- 命令: iostat
- 用法: iostat [间隔] [次数]
- 示例: `iostat 1 3` → 每秒看一次，共三次
- 踩坑: 首次采样是"开机至今均值"，看第二次起才是实时

## 查看系统版本
- id: os-version
- 别名: 看系统版本,系统版本,windows版本,版本号,winver
- 作用: 查看系统名称、版本和构建号
- 风险: 只读
- 格: 状态

### win
- 命令: Get-CimInstance
- 用法: `Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber`
- 示例: `Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber` → Windows 11 家庭中文版 / 10.0.26200
- 拆解: `Caption` 系统名称; `Version` 内核版本号（Win11 仍是 10.0）; `BuildNumber` 构建号，区分具体更新
- 踩坑: Windows 11 的版本号也以 10.0 开头，看构建号 ≥ 22000 才是 11；`winver` 会弹窗而不是输出

### mac
- 命令: sw_vers
- 用法: sw_vers
- 示例: `sw_vers` → ProductName/Version/Build 三行

## 看电脑开机多久了
- id: uptime
- 别名: 开机多久,已运行多久,运行时间,上次开机时间
- 作用: 看系统上次启动的时间和已运行多久
- 风险: 只读
- 格: 状态

### win
- 命令: Get-CimInstance
- 用法: `(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime`
- 示例: `(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime`
- 拆解: `Get-Date` 现在的时间; `LastBootUpTime` 上次启动时间; `-` 两个时间相减得到一段时长
- 踩坑: 开着「快速启动」时关机再开机不算重启，时长会比你以为的长；要真重启选「重启」

### mac
- 命令: uptime
- 用法: uptime
- 示例: `uptime` → 运行天数 + 3 个负载数（1/5/15 分钟）

## 查看显卡型号
- id: gpu-model
- 别名: 显卡型号,看显卡,gpu型号,独显还是集显
- 作用: 列出电脑里的显卡、驱动版本（不依赖 NVIDIA 工具）
- 风险: 只读
- 格: 状态

### win
- 命令: Get-CimInstance
- 用法: `Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, AdapterRAM`
- 示例: `Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion, AdapterRAM`
- 拆解: `Win32_VideoController` 显示适配器; `DriverVersion` 驱动版本; `AdapterRAM` 显存字节数（超过 4GB 时会封顶显示错）
- 踩坑: AdapterRAM 是 32 位字段，大显存显示不准；N 卡看显存用 `nvidia-smi`

### mac
- 命令: system_profiler
- 用法: `system_profiler SPDisplaysDataType`
- 示例: `system_profiler SPDisplaysDataType`

## 查看内存条和硬盘型号
- id: hw-parts
- 别名: 内存条型号,硬盘型号,内存频率,固态型号,几根内存条
- 作用: 看每根内存条的容量与频率、每块硬盘的型号和介质（SSD/HDD）
- 风险: 只读
- 格: 状态

### win
- 命令: Get-CimInstance, Get-PhysicalDisk
- 用法: `Get-CimInstance Win32_PhysicalMemory | Select-Object Manufacturer, Capacity, Speed` 与 `Get-PhysicalDisk`
- 示例: `Get-PhysicalDisk | Select-Object FriendlyName, MediaType, BusType, Size`
- 拆解: `Get-PhysicalDisk` 列物理磁盘; `MediaType` SSD 还是 HDD; `BusType` 接口（NVMe / SATA / USB）; `Size` 字节数
- 踩坑: MediaType 有时显示 Unspecified（虚拟机、部分 RAID）；内存条看 `Win32_PhysicalMemory`，Capacity 单位是字节

## 电池健康报告
- id: battery-report
- 别名: 电池健康,电池损耗,电池容量,battery report
- 作用: 生成电池报告：设计容量、当前满电容量、充放电历史
- 风险: 修改
- 格: 状态

### win
- 命令: powercfg
- 用法: `powercfg /batteryreport /output "$HOME\battery-report.html"`
- 示例: `powercfg /batteryreport /output "$HOME\battery-report.html"` → 在用户目录生成 HTML，用浏览器打开
- 拆解: `powercfg` 电源管理工具; `/batteryreport` 生成电池报告; `/output` 报告存到哪
- 撤销: 报告只是一个新文件，不要了删掉 `battery-report.html` 即可
- 踩坑: 台式机没有电池会报错；看「FULL CHARGE CAPACITY ÷ DESIGN CAPACITY」就是健康度

## 查看主板与 BIOS 信息
- id: bios-info
- 别名: bios版本,主板型号,序列号,uefi还是legacy
- 作用: 看主板型号、BIOS 版本和整机序列号（报修、升级 BIOS 前用）
- 风险: 只读
- 格: 状态

### win
- 命令: Get-CimInstance
- 用法: `Get-CimInstance Win32_BIOS | Select-Object Manufacturer, SMBIOSBIOSVersion, SerialNumber`
- 示例: `Get-CimInstance Win32_BIOS | Select-Object Manufacturer, SMBIOSBIOSVersion, SerialNumber`
- 拆解: `Win32_BIOS` 固件信息; `SMBIOSBIOSVersion` BIOS 版本号; `SerialNumber` 整机序列号
- 踩坑: 主板型号在 `Win32_BaseBoard`；组装机的序列号常是「To be filled by O.E.M.」
