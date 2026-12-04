# 文件与磁盘

## 列出文件夹里的文件
- id: list-files
- 别名: 列文件,看目录内容,看隐藏文件,ls,dir
- 作用: 列出当前文件夹里的文件（包括隐藏的）
- 风险: 只读
- 格: 日常

### win
- 命令: Get-ChildItem
- 用法: `Get-ChildItem [路径] [-Force]`
- 示例: `Get-ChildItem -Force`
- 拆解: `Get-ChildItem` 列目录内容（ls、dir 都是它的别名）; `-Force` 连隐藏和系统文件一起列
- 踩坑: PowerShell 里的 `ls` 不认 `-la` 这类 mac 参数；Mode 列里 h 表示隐藏、a 表示存档

### mac
- 命令: ls
- 用法: ls -la <路径>
- 示例: `ls -la`
- 踩坑: 默认不显示 `.` 开头的隐藏文件，必须 `-a`

## 查看有哪些磁盘 / 分区
- id: volumes
- 别名: 分区,看分区,有几个盘,盘符,文件系统类型
- 作用: 列出所有分区：盘符、文件系统、容量
- 风险: 只读
- 格: 状态

### win
- 命令: Get-Volume
- 用法: `Get-Volume`
- 示例: `Get-Volume | Sort-Object DriveLetter`
- 拆解: `Get-Volume` 列卷（分区格式化后的样子）; `FileSystem` NTFS / FAT32 / exFAT; `SizeRemaining` 剩余字节
- 踩坑: 没有盘符的小分区是 EFI、恢复分区，别去动

### mac
- 命令: diskutil
- 用法: diskutil list
- 示例: `diskutil list`

## 查看文件详细信息（大小、修改时间）
- id: file-info
- 别名: 文件详情,文件属性,文件元信息,修改时间,文件大小
- 作用: 看文件大小、创建和修改时间、属性
- 风险: 只读
- 格: 状态

### win
- 命令: Get-Item
- 用法: `Get-Item <文件> | Format-List *`
- 示例: `Get-Item <文件> | Select-Object FullName, Length, CreationTime, LastWriteTime, Attributes`
- 拆解: `Length` 字节数; `CreationTime` 创建时间; `LastWriteTime` 最后修改时间; `Attributes` 只读、隐藏、存档等标志
- 踩坑: 复制文件后创建时间会变成复制那一刻，修改时间不变

### mac
- 命令: stat
- 用法: stat -f "格式串" <文件>
- 示例: `stat -f "%N size=%z" <文件>`

## 看磁盘还剩多少空间
- id: disk-free
- 别名: 看磁盘,磁盘空间,磁盘占用,剩多少空间,c盘满了,disk
- 作用: 看每个盘已用多少、还剩多少
- 风险: 只读
- 格: 状态
- 常用: 是

### win
- 命令: Get-PSDrive
- 用法: `Get-PSDrive -PSProvider FileSystem`
- 示例: `Get-PSDrive -PSProvider FileSystem`
- 拆解: `Get-PSDrive` 列 PowerShell 能访问的「驱动器」; `-PSProvider FileSystem` 只要磁盘，不要注册表、环境变量那些
- 踩坑: Used / Free 单位是 GB；网络盘可能显示为空

### mac
- 命令: df
- 用法: df -h
- 示例: `df -h`

## 找出哪个文件夹最占空间
- id: folder-size
- 别名: 文件夹大小,看目录占用,文件夹有多大,哪个文件夹最大,folder size
- 作用: 统计当前目录下每个子文件夹的大小，找出占空间的
- 风险: 只读
- 格: 状态

### win
- 命令: Get-ChildItem, Measure-Object
- 用法: `(Get-ChildItem <文件夹> -Recurse -File | Measure-Object Length -Sum).Sum / 1MB`
- 示例: `Get-ChildItem -Directory | ForEach-Object { [pscustomobject]@{ 文件夹 = $_.Name; MB = [math]::Round((Get-ChildItem $_.FullName -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1MB) } } | Sort-Object MB -Descending`
- 拆解: `-Directory` 只取子文件夹; `-Recurse -File` 逐层找出里面所有文件; `Measure-Object Length -Sum` 把大小加起来; `/ 1MB` 换算成 MB
- 踩坑: 大文件夹会很慢；没权限的子目录被跳过。想一眼看全盘用 WinDirStat 这类图形工具

### mac
- 命令: du
- 用法: du -sh <路径>
- 示例: `du -sh * | sort -h`

## 找出最大的文件
- id: big-files
- 别名: 找大文件,最大的文件,大文件,占空间的文件
- 作用: 在一个目录里找出体积最大的文件
- 风险: 只读
- 格: 清理

### win
- 命令: Get-ChildItem
- 用法: `Get-ChildItem <文件夹> -Recurse -File | Sort-Object Length -Descending | Select-Object -First 20`
- 示例: `Get-ChildItem -Recurse -File -ErrorAction SilentlyContinue | Sort-Object Length -Descending | Select-Object -First 20 FullName, @{n='MB';e={[math]::Round($_.Length/1MB,1)}}`
- 拆解: `Sort-Object Length -Descending` 按字节从大到小; `@{n='MB';e={…}}` 临时算一列 MB
- 踩坑: 在用户目录跑就够了，从 C:\ 根开始会非常慢

## C 盘空间都去哪了（清理前先看）
- id: disk-cleanup
- 别名: 清理c盘,c盘清理,释放空间,临时文件,磁盘清理
- 作用: 量一量最常见的几个「占空间大户」：临时文件、下载、更新缓存、回收站
- 风险: 只读
- 格: 清理

### win
- 命令: Get-ChildItem, Measure-Object
- 用法: 看清楚哪个大，再用「磁盘清理」或「设置 → 系统 → 存储」去清
- 示例: `$env:TEMP, "$HOME\Downloads", "$env:SystemRoot\SoftwareDistribution\Download", "$env:LOCALAPPDATA\pip\cache", "$env:LOCALAPPDATA\npm-cache" | ForEach-Object { [pscustomobject]@{ 位置 = $_; GB = [math]::Round((Get-ChildItem $_ -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1GB, 2) } }`
- 拆解: `$env:TEMP` 当前用户的临时文件; `SoftwareDistribution\Download` Windows 更新下载的安装包; `pip\cache`、`npm-cache` 开发工具的下载缓存; `/ 1GB` 换算成 GB
- 撤销: 这一步只量不删；真正清理用系统自带的「磁盘清理」（cleanmgr），它只列可安全删除的项目
- 踩坑: 别手动删 C:\Windows\WinSxS 和 Installer 文件夹；休眠文件 hiberfil.sys 也常有十几 GB，关休眠用 `powercfg /h off`（修改）

## 按名字找文件
- id: find-files
- 别名: 找文件,搜索文件,按名找,按名字查找文件,find file
- 作用: 按名称或类型逐层查找文件
- 风险: 只读
- 格: 日常
- 常用: 是

### win
- 命令: Get-ChildItem
- 用法: `Get-ChildItem -Path <起点> -Recurse -Filter <模式>`
- 示例: `Get-ChildItem -Recurse -Filter *.pdf -ErrorAction SilentlyContinue | Select-Object -First 50 FullName`
- 拆解: `-Recurse` 逐层往下找; `-Filter *.pdf` 交给文件系统先筛，比 -Include 快; `-ErrorAction SilentlyContinue` 没权限的目录不报红字
- 踩坑: 从 C:\ 根开始搜会非常慢；用了 Everything 的话 `es.exe` 秒出

### mac
- 命令: find
- 用法: find <起点> -name "模式"
- 示例: `find . -name "*.pdf"`

## 在文件内容里搜一段文字
- id: grep-text
- 别名: 搜索文件内容,搜索文件里的内容,文件里找字,grep,findstr,全文搜索
- 作用: 在一批文件里找包含某段文字的行
- 风险: 只读
- 格: 日常

### win
- 命令: Select-String
- 用法: `Select-String -Path <文件或通配> -Pattern <文字>`
- 示例: `Get-ChildItem -Recurse -Filter *.py | Select-String -Pattern "TODO" -SimpleMatch | Select-Object -First 50`
- 拆解: `Select-String` PowerShell 的 grep; `-Pattern` 要找的内容（默认按正则）; `-SimpleMatch` 按字面找，不当正则
- 踩坑: 默认不区分大小写；中文文件若是 GBK 编码会搜不到，用 `-Encoding Default`；装了 ripgrep 的话 `rg TODO` 更快

### mac
- 命令: grep
- 用法: grep -rn "文字" <目录>
- 示例: `grep -rn "TODO" .`

## 看文件开头或末尾几行
- id: head-tail
- 别名: 看文件开头,看日志最后几行,文件末尾,head,tail,看文件内容
- 作用: 不打开编辑器，直接看文件前几行或后几行
- 风险: 只读
- 格: 日常

### win
- 命令: Get-Content
- 用法: `Get-Content <文件> -TotalCount 20` / `Get-Content <文件> -Tail 20`
- 示例: `Get-Content <文件> -Tail 20`
- 拆解: `Get-Content` 读文本（cat、type 是它的别名）; `-TotalCount 20` 前 20 行; `-Tail 20` 最后 20 行
- 踩坑: 中文乱码时加 `-Encoding UTF8`；想一直跟着新内容看用 `-Wait`（会占住终端）

### mac
- 命令: head, tail
- 用法: head -n 20 <文件> ; tail -n 20 <文件>
- 示例: `tail -n 20 <文件>`

## 实时盯着日志看
- id: tail-follow
- 别名: 实时看日志,跟踪日志,tail -f,日志滚动
- 作用: 文件有新内容就立刻显示出来（看程序日志时用）
- 风险: 只读
- 格: 日常

### win
- 命令: Get-Content
- 用法: `Get-Content <文件> -Tail 20 -Wait`
- 示例: `Get-Content <文件> -Tail 20 -Wait` → Ctrl+C 退出
- 拆解: `-Tail 20` 先显示最后 20 行; `-Wait` 不退出，等新内容
- 踩坑: 会一直占住终端，ibox 只给复制

## 新建文件夹或空文件
- id: make-item
- 别名: 新建文件夹,新建文件,创建目录,mkdir,新建文本文件
- 作用: 用命令新建文件夹或一个空文件
- 风险: 修改
- 格: 日常

### win
- 命令: New-Item, mkdir
- 用法: `New-Item -ItemType Directory <名字>` / `New-Item -ItemType File <名字>`
- 示例: `New-Item -ItemType Directory -Path <文件夹名>`
- 拆解: `New-Item` 新建一项; `-ItemType Directory` 文件夹，`File` 文件; `-Force` 已存在时也不报错（文件会被清空！）
- 撤销: 新建的空文件夹用 `Remove-Item <名字>` 删掉
- 踩坑: 对已存在的文件加 `-Force` 会把它清空；`mkdir a\b\c` 会自动把中间层一起建好

### mac
- 命令: mkdir, touch
- 用法: mkdir -p <路径> ; touch <文件>
- 示例: `mkdir -p <文件夹名>`

## 复制、移动、重命名文件
- id: copy-move
- 别名: 复制文件,移动文件,重命名文件,拷贝文件,改文件名,cp,mv
- 作用: 复制、移动或重命名文件和文件夹
- 风险: 修改
- 格: 日常

### win
- 命令: Copy-Item, Move-Item, Rename-Item
- 用法: `Copy-Item <源> <目标> [-Recurse]` / `Move-Item <源> <目标>` / `Rename-Item <文件> <新名字>`
- 示例: `Copy-Item <源> <目标> -Recurse`
- 拆解: `Copy-Item` 复制（cp、copy）; `Move-Item` 移动（mv、move）; `Rename-Item` 只改名字不挪位置; `-Recurse` 连同文件夹里的内容
- 撤销: 复制的：删掉副本；移动的：再 Move-Item 回原位；改名的：再 Rename-Item 改回
- 踩坑: 目标已存在同名文件时会报错，加 `-Force` 会直接覆盖且不能撤销；大量文件用 `robocopy` 更稳（可断点续传）

### mac
- 命令: cp, mv
- 用法: cp -R <源> <目标> ; mv <源> <目标>
- 示例: `cp -R <源> <目标>`

## 删除文件或文件夹
- id: remove-item
- 别名: 删除文件,删除文件夹,rm,del,删掉目录
- 作用: 用命令删除文件或整个文件夹（不进回收站）
- 风险: 危险
- 格: 清理

### win
- 命令: Remove-Item
- 用法: `Remove-Item <路径> [-Recurse]`
- 示例: `Remove-Item <路径> -Recurse -WhatIf` → 先加 -WhatIf 演练，看清会删哪些再去掉它
- 拆解: `Remove-Item` 删除（rm、del 是别名）; `-Recurse` 连同文件夹里所有内容; `-WhatIf` 只说会做什么，不真做
- 撤销: 命令行删除不进回收站，删前先复制一份：`Copy-Item <路径> <备份位置> -Recurse`
- 踩坑: 路径里有空格要加引号，否则可能删到别的东西；想进回收站就在资源管理器里删

### mac
- 命令: rm
- 用法: rm <文件> ; rm -r <目录>
- 示例: `rm -ri <目录>` → -i 每个都问一遍

## 压缩成 zip / 解压 zip
- id: zip
- 别名: 压缩成zip,解压zip,打包文件,解压缩,压缩文件夹,unzip
- 作用: 把文件夹打成 zip，或把 zip 解开
- 风险: 修改
- 格: 日常

### win
- 命令: Compress-Archive, Expand-Archive, tar
- 用法: `Compress-Archive -Path <文件夹> -DestinationPath <包.zip>` / `Expand-Archive <包.zip> -DestinationPath <目标文件夹>`
- 示例: `Expand-Archive <包.zip> -DestinationPath <目标文件夹>`
- 拆解: `Compress-Archive` 打包; `Expand-Archive` 解包; `-DestinationPath` 输出到哪; `tar -xf 包.zip` 系统自带的 tar 也能解 zip，而且更快
- 撤销: 产物是新文件或新文件夹，不要了删掉即可；原文件不受影响
- 踩坑: Compress-Archive 单文件超过 2GB 会失败，大包用 `tar -a -cf 包.zip 文件夹`；解压到已有目录加 `-Force` 会覆盖同名文件

### mac
- 命令: zip, unzip, ditto
- 用法: zip -r 包.zip 文件夹 ; unzip 包.zip
- 示例: `ditto -c -k --keepParent <文件夹> <包.zip>`

## 计算文件哈希（校验下载是否完整）
- id: file-hash
- 别名: 计算文件哈希,文件指纹,sha256,md5,校验文件,hash
- 作用: 算出文件的 SHA256 指纹，与官网公布的值对照，确认下载没坏、没被换
- 风险: 只读
- 格: 日常

### win
- 命令: Get-FileHash, certutil
- 用法: `Get-FileHash <文件> [-Algorithm SHA256|MD5]`
- 示例: `Get-FileHash <文件> -Algorithm SHA256`
- 拆解: `Get-FileHash` 读全文件算哈希; `-Algorithm SHA256` 默认就是它，MD5 只用于老网站对照
- 踩坑: 官网的值有大小写之分也没关系；CMD 里用 `certutil -hashfile 文件 SHA256`

### mac
- 命令: shasum
- 用法: shasum -a 256 <文件>
- 示例: `shasum -a 256 <文件>`

## 对比两个文件
- id: diff-files
- 别名: 对比两个文件,比较文件,文件差异,fc
- 作用: 看两个文本文件哪些行不一样
- 风险: 只读
- 格: 日常

### win
- 命令: Compare-Object, fc.exe
- 用法: `Compare-Object (Get-Content <文件1>) (Get-Content <文件2>)`
- 示例: `fc.exe /n <文件1> <文件2>`
- 拆解: `fc.exe` 系统自带的逐行对比; `/n` 显示行号; `Compare-Object` 列出只在一边出现的行（<= 左边独有，=> 右边独有）
- 踩坑: PowerShell 里 `fc` 是 Format-Custom 的别名，必须写 `fc.exe`；有 git 的话 `git diff --no-index 文件1 文件2` 更好看

### mac
- 命令: diff
- 用法: diff <文件1> <文件2>
- 示例: `diff -u <文件1> <文件2>`

## 查看下载文件的「来自网络」标记
- id: download-mark
- 别名: 来自网络标记,下载标记,zone.identifier,mark of the web,被阻止的文件
- 作用: 看系统有没有给文件打「从网上下载」的标记（打不开下载的程序、宏被禁用时常是它）
- 风险: 只读
- 格: 状态

### win
- 命令: Get-Item, Get-Content
- 用法: `Get-Content <文件> -Stream Zone.Identifier`
- 示例: `Get-Content <文件> -Stream Zone.Identifier` → ZoneId=3 表示来自互联网，HostUrl 是下载地址
- 拆解: `-Stream Zone.Identifier` 读 NTFS 附加数据流里的这一条; `ZoneId=3` 互联网区域; `HostUrl` 下载来源
- 踩坑: 没有这个流会报错，说明文件没被标记；复制到 FAT32/exFAT 的 U 盘标记会丢

### mac
- 命令: xattr
- 用法: xattr -l <文件>
- 示例: `xattr -l <文件>` → com.apple.quarantine

## 解除下载文件的阻止标记
- id: download-unblock
- 别名: 解除阻止,unblock,解除锁定,允许运行下载的脚本
- 作用: 去掉「来自网络」标记，让确认可信的下载文件正常运行
- 风险: 修改
- 格: 日常

### win
- 命令: Unblock-File
- 用法: `Unblock-File <文件>`
- 示例: `Unblock-File <文件>`
- 拆解: `Unblock-File` 删除文件的 Zone.Identifier 数据流
- 撤销: 想恢复标记可以写回：`Set-Content <文件> -Stream Zone.Identifier -Value "[ZoneTransfer]","ZoneId=3"`
- 踩坑: 只对确认可信的文件解除——这个标记正是系统在提醒你「文件来自网络」

### mac
- 命令: xattr
- 用法: xattr -d com.apple.quarantine <文件>
- 示例: `xattr -d com.apple.quarantine <文件>`

## 创建链接（让一个文件出现在两个地方）
- id: link
- 别名: 建软链,软链接,symlink,硬链接,目录联接,mklink
- 作用: 建符号链接、硬链接或目录联接，让同一份数据出现在两个路径
- 风险: 修改
- 格: 日常

### win
- 命令: New-Item
- 用法: `New-Item -ItemType SymbolicLink|HardLink|Junction -Path <新路径> -Target <原位置>`
- 示例: `New-Item -ItemType Junction -Path <新路径> -Target <原文件夹>` → 目录联接不需要管理员
- 拆解: `SymbolicLink` 符号链接，可跨盘，需管理员或开发者模式; `HardLink` 硬链接，同一 NTFS 盘内的文件; `Junction` 目录联接，本机文件夹用
- 撤销: 删链接本身用 `(Get-Item <新路径>).Delete()`，不会删到原文件夹里的内容
- 踩坑: 对目录联接用 `Remove-Item -Recurse` 在老版本 PowerShell 上会删到目标里的文件；桌面 .lnk 快捷方式不是链接

### mac
- 命令: ln
- 用法: ln -s 源 目标
- 示例: `ln -s <原位置> <新路径>`

## 查看文件的硬链接和文件编号
- id: hardlink-list
- 别名: 硬链接列表,文件编号,file id,同一个文件的其他路径
- 作用: 列出同一份数据的所有硬链接路径，看文件在 NTFS 里的编号
- 风险: 只读
- 格: 定位

### win
- 命令: fsutil
- 用法: `fsutil hardlink list <文件>` / `fsutil file queryfileid <文件>`
- 示例: `fsutil hardlink list <文件>`
- 拆解: `fsutil` 文件系统工具; `hardlink list` 列出指向同一数据的所有名字; `file queryfileid` 文件在这块盘上的唯一编号（MFT 记录）
- 踩坑: 只在 NTFS 上有意义；WinSxS 里大量文件是系统目录的硬链接，所以它「看起来」很大

## 查看和修改文件属性（只读、隐藏）
- id: attrib
- 别名: 隐藏文件,只读属性,取消只读,文件属性标志,attrib
- 作用: 看或改文件的只读、隐藏、系统属性
- 风险: 修改
- 格: 日常

### win
- 命令: attrib
- 用法: `attrib <文件>` 查看；`attrib -r <文件>` 去掉只读；`attrib +h <文件>` 设为隐藏
- 示例: `attrib -r <文件>`
- 拆解: `+` 加上属性，`-` 去掉; `r` 只读; `h` 隐藏; `s` 系统
- 撤销: 反着做一次：`attrib +r <文件>`
- 踩坑: 只读属性挡不住管理员和程序强写；同时有 s 和 h 的文件要一起去掉：`attrib -s -h <文件>`
