# 权限与安全

## 我是不是管理员
- id: am-i-admin
- 别名: 是不是管理员,管理员权限,提权了吗,以管理员身份运行
- 作用: 看当前终端有没有管理员权限，以及当前用户属于哪些组
- 风险: 只读
- 格: 状态

### win
- 命令: whoami
- 用法: `whoami /groups | findstr /i "S-1-16-12288"` 有输出就是管理员终端
- 示例: `([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)`
- 拆解: `WindowsIdentity::GetCurrent()` 当前这个进程的身份; `IsInRole(…Administrator)` 是否以管理员身份运行，True / False
- 踩坑: 账户是管理员不等于终端有管理员权限（UAC）；要提权就右键「以管理员身份运行」，或 `Start-Process powershell -Verb RunAs`

### mac
- 命令: id
- 用法: id -Gn
- 示例: `id -Gn` → 含 admin 即可 sudo

## 查看文件夹权限（谁能读写）
- id: acl-view
- 别名: 查看权限,文件权限,谁能访问,icacls,acl
- 作用: 看一个文件或文件夹允许哪些用户读、写、完全控制
- 风险: 只读
- 格: 状态

### win
- 命令: icacls, Get-Acl
- 用法: `icacls <路径>`
- 示例: `icacls .`
- 拆解: `(F)` 完全控制; `(M)` 修改; `(RX)` 读取和执行; `(OI)(CI)` 这条规则会继承给里面的文件和子文件夹; `(I)` 这条是从上层继承来的
- 踩坑: 「拒绝访问」不全是权限问题，也可能是文件被占用或被杀软拦截

## 给文件夹授权
- id: acl-grant
- 别名: 授权访问,添加权限,修改权限,拒绝访问怎么办
- 作用: 给某个用户加上对文件夹的访问权限
- 风险: 修改
- 格: 配置

### win
- 命令: icacls
- 用法: `icacls <路径> /grant <用户名>:(OI)(CI)M`
- 示例: `icacls <路径> /save "$HOME\acl-backup.txt" /t` → 先把现有权限存下来
- 拆解: `/grant` 增加权限; `用户名:(OI)(CI)M` 给这个用户「修改」权限并向下继承; `/save … /t` 把整棵目录的权限导出备份
- 撤销: `icacls <上一级目录> /restore "$HOME\acl-backup.txt"` 恢复备份的权限
- 踩坑: `/reset` 和 `/setowner` 会改掉整棵树的权限，ibox 只给复制；系统目录别动

## 获取文件所有权
- id: take-own
- 别名: 获取所有权,takeown,文件删不掉,所有者
- 作用: 把文件或文件夹的所有者改成自己（处理旧系统留下的删不掉的文件）
- 风险: 危险
- 格: 坑

### win
- 命令: takeown, icacls
- 用法: `takeown /f <路径> /r /d y`，然后 `icacls <路径> /grant <用户名>:F /t`
- 示例: `takeown /f <路径> /r /d y`
- 拆解: `/f` 目标; `/r` 包含里面所有内容; `/d y` 遇到无权列出的目录时默认回答「是」
- 撤销: 先导出原权限：`icacls <路径> /save "$HOME\acl-backup.txt" /t`；所有者改回系统要用 `icacls <路径> /setowner "NT SERVICE\TrustedInstaller" /t`
- 踩坑: 千万别对 C:\Windows、Program Files 下的东西用，会破坏系统更新

## 检查程序的数字签名
- id: signature
- 别名: 数字签名,签名验证,是不是官方的,authenticode,发布者
- 作用: 看一个 exe/dll 是谁签名的、签名是否有效（判断下载的程序真伪）
- 风险: 只读
- 格: 状态

### win
- 命令: Get-AuthenticodeSignature
- 用法: `Get-AuthenticodeSignature <文件>`
- 示例: `Get-AuthenticodeSignature <文件> | Select-Object Status, @{n='签名者';e={$_.SignerCertificate.Subject}}`
- 拆解: `Status` Valid 有效 / NotSigned 没签名 / HashMismatch 文件被改过; `SignerCertificate.Subject` 签名证书上的公司名
- 踩坑: 系统自带的很多文件用目录签名，这里会显示 NotSigned，这是正常的；有签名只说明「是谁发的」，不等于安全

### mac
- 命令: codesign
- 用法: codesign -dv --verbose=2 <应用>
- 示例: `codesign -dv --verbose=2 /Applications/Safari.app`

## 查看杀毒软件（Defender）状态
- id: defender-status
- 别名: 杀毒软件状态,defender,实时保护开没开,病毒库版本
- 作用: 看 Microsoft Defender 的实时保护、病毒库更新时间
- 风险: 只读
- 格: 状态

### win
- 命令: Get-MpComputerStatus
- 用法: `Get-MpComputerStatus`
- 示例: `Get-MpComputerStatus | Select-Object AMServiceEnabled, RealTimeProtectionEnabled, AntivirusSignatureLastUpdated`
- 拆解: `RealTimeProtectionEnabled` 实时保护是否开启; `AntivirusSignatureLastUpdated` 病毒库最后更新时间
- 踩坑: 装了第三方杀软时 Defender 会被动关闭，这里显示 False 是正常的

## 用 Defender 扫描一个文件
- id: defender-scan
- 别名: 扫描病毒,扫毒,查毒,病毒扫描
- 作用: 用系统自带的 Defender 扫描一个下载的文件或文件夹
- 风险: 修改
- 格: 日常

### win
- 命令: Start-MpScan
- 用法: `Start-MpScan -ScanType CustomScan -ScanPath <路径>`
- 示例: `Start-MpScan -ScanType CustomScan -ScanPath <路径>`
- 拆解: `-ScanType CustomScan` 只扫指定位置; `-ScanPath` 要扫的文件或文件夹
- 撤销: 扫描本身不改文件；发现威胁时 Defender 会隔离，可在「Windows 安全中心 → 保护历史记录」里还原
- 踩坑: 扫描结果看 `Get-MpThreatDetection`

## 查看证书
- id: cert-store
- 别名: 查看证书,证书列表,根证书,证书过期
- 作用: 列出当前用户或本机的证书（排查 HTTPS 报证书错误、企业代理证书）
- 风险: 只读
- 格: 状态

### win
- 命令: Get-ChildItem
- 用法: `Get-ChildItem Cert:\CurrentUser\My` / `Get-ChildItem Cert:\LocalMachine\Root`
- 示例: `Get-ChildItem Cert:\CurrentUser\Root | Sort-Object NotAfter | Select-Object Subject, NotAfter -First 20`
- 拆解: `Cert:` PowerShell 的证书「盘」; `CurrentUser\Root` 当前用户信任的根证书; `NotAfter` 到期时间
- 踩坑: 公司代理或抓包工具会装自己的根证书，Python、Node 不一定读系统证书库

## 查看 BitLocker 加密状态
- id: bitlocker-status
- 别名: bitlocker,磁盘加密,恢复密钥,设备加密
- 作用: 看每个盘有没有加密（重装系统、换主板前必须先确认恢复密钥）
- 风险: 只读
- 格: 坑

### win
- 命令: manage-bde, Get-BitLockerVolume
- 用法: `manage-bde -status`
- 示例: `manage-bde -status`
- 拆解: `Protection Status` Protection On 表示已加密并启用保护; `Conversion Status` 加密进度
- 踩坑: 需要管理员；家庭版的「设备加密」也是 BitLocker，恢复密钥在 Microsoft 账户网页里（account.microsoft.com/devices/recoverykey）

## 查看 PowerShell 执行策略
- id: execution-policy
- 别名: 执行策略,禁止运行脚本,无法加载文件,ps1不能运行
- 作用: 看为什么 .ps1 脚本被拦（「因为在此系统上禁止运行脚本」）
- 风险: 只读
- 格: 坑

### win
- 命令: Get-ExecutionPolicy
- 用法: `Get-ExecutionPolicy -List`
- 示例: `Get-ExecutionPolicy -List`
- 拆解: `-List` 按作用域列出：MachinePolicy / UserPolicy 来自组策略，Process 当前窗口，CurrentUser 当前用户，LocalMachine 全机; `Restricted` 不许运行任何脚本; `RemoteSigned` 本地脚本可运行，下载的要签名
- 踩坑: 只给自己放开用 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`（修改）；别设成 Unrestricted / Bypass
