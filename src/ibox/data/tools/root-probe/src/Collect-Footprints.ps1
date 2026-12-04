<#
  根系探测器｜收集器
  把电脑上"软件可能留下足迹"的位置全部读一遍，整理成统一格式的记录。
  全程只读：注册表一律以只读方式打开，不改、不删任何文件，不需要管理员权限。

  每条记录（schema 2）：
    kind       种类：uninstall / regkey / run / startup / service / driver / task / contextmenu /
               association / protocol / shortcut / folder / path / appx / wsl / hosts / firewall
    name       名字
    location   精确的登记位置：注册表键的完整路径、文件或文件夹的完整路径、计划任务的完整路径
    valueName  登记在某个注册表"值"上时，值的名字（比如 Run 键下的一项）
    command    登记的原始命令行（隐私处理后）
    host       命令经由的宿主程序（rundll32.exe、msiexec.exe、svchost.exe 等），否则为空
    target     真正被运行或指向的文件（穿过宿主之后）
    exists     目标还在不在；signer / sig  签名者与签名状态
    details    给人看的登记内容（中文标签 → 值）
    extra      给认亲和命令生成用的机器字段
#>

$script:SchemaVersion = 2
$script:SigCache = @{}
$script:UserName = $env:USERNAME
$script:UserProfile = $env:USERPROFILE
$script:WinDir = ($env:SystemRoot + '\').ToLowerInvariant()
$script:ProbeNotes = New-Object System.Collections.ArrayList
$script:Keywords = @()

# —— 隐私：报告会被截图分享 ——
function Hide-Private([string]$text) {
  if (-not $text) { return $text }
  $t = $text
  if ($script:UserProfile) { $t = $t -ireplace [regex]::Escape($script:UserProfile), '%USERPROFILE%' }
  if ($script:UserName -and $script:UserName.Length -ge 3) { $t = $t -ireplace ('(?<![A-Za-z0-9])' + [regex]::Escape($script:UserName) + '(?![A-Za-z0-9])'), '<用户>' }
  $t = $t -replace 'S-1-5-21-[\d-]+', 'S-1-5-21-…'
  return $t
}

function Add-ProbeNote([string]$section, [string]$message) {
  [void]$script:ProbeNotes.Add([ordered]@{ section = $section; message = (Hide-Private $message) })
}

# —— 注册表：直接用 .NET 只读打开，比 PowerShell 的注册表驱动器快得多 ——
$script:Hives = @{
  'HKCU' = [Microsoft.Win32.Registry]::CurrentUser
  'HKLM' = [Microsoft.Win32.Registry]::LocalMachine
  'HKCR' = [Microsoft.Win32.Registry]::ClassesRoot
}

function Open-RegKey([string]$path) {
  # 路径写成 "HKCU\Software\..."；OpenSubKey 的第二个参数 $false 表示只读
  $parts = $path -split '\\', 2
  $root = $script:Hives[$parts[0]]
  if (-not $root -or $parts.Count -lt 2) { return $null }
  try { return $root.OpenSubKey($parts[1], $false) } catch { return $null }
}

function Get-SubKeyNames([string]$path) {
  $k = Open-RegKey $path
  if (-not $k) { return @() }
  try { return $k.GetSubKeyNames() } catch { return @() } finally { $k.Close() }
}

function Get-RegValue([string]$path, [string]$name = '') {
  $k = Open-RegKey $path
  if (-not $k) { return $null }
  try { return $k.GetValue($name) } catch { return $null } finally { $k.Close() }
}

function Get-RegValues([string]$path) {
  $map = [ordered]@{}
  $k = Open-RegKey $path
  if (-not $k) { return $map }
  try { foreach ($n in $k.GetValueNames()) { $map[$n] = $k.GetValue($n) } } catch { } finally { $k.Close() }
  return $map
}

# 用户的关键词：只用来决定"哪些记录值得多花时间细看"（算文件夹大小、验非钩子类的签名）。
# 这里故意用宽松的"包含"判断，宁可多看几条；真正的认亲在 probe.js 里按整词判断。
function Test-Prefilter([string[]]$texts) {
  if (-not $script:Keywords.Count) { return $false }
  $joined = ($texts -join "`n").ToLowerInvariant()
  foreach ($k in $script:Keywords) { if ($joined.Contains($k)) { return $true } }
  return $false
}

# —— 命令行拆词：带引号的整体算一个 ——
function Split-CommandLine([string]$command) {
  $tokens = New-Object System.Collections.ArrayList
  foreach ($m in [regex]::Matches($command, '"[^"]*"|\S+')) { [void]$tokens.Add($m.Value.Trim('"')) }
  return , $tokens
}

function Expand-FilePath([string]$p) {
  if (-not $p) { return $null }
  $p = [Environment]::ExpandEnvironmentVariables($p.Trim().Trim('"'))
  $p = $p -replace '^\\\?\?\\', '' -replace '^\\\\\?\\', ''
  $p = $p -ireplace '^\\SystemRoot\\', ($env:SystemRoot + '\')
  if ($p -imatch '^system32\\') { $p = Join-Path $env:SystemRoot $p }
  if ($p -and -not [IO.Path]::IsPathRooted($p) -and $p -notmatch '[\\/]') {
    foreach ($dir in (Join-Path $env:SystemRoot 'System32'), $env:SystemRoot) {
      foreach ($candidate in $p, ($p + '.exe')) {
        $guess = Join-Path $dir $candidate
        if (Test-Path -LiteralPath $guess -PathType Leaf) { return $guess }
      }
    }
  }
  return $p
}

# 取一行命令里第一个"文件"：带引号取引号内；否则一直取到 .exe/.dll 等扩展名为止（路径里可能有空格）
function Get-LeadingPath([string]$command) {
  if (-not $command) { return $null }
  $c = [Environment]::ExpandEnvironmentVariables($command.Trim())
  if ($c -match '^"([^"]+)"') { return Expand-FilePath $Matches[1] }
  # 路径里可以有空格，但不会有 ; = | < > 这些符号：遇到它们说明这不是一个文件路径（比如 set PATH=...）
  if ($c -match '^([^;=|<>"]+?\.(exe|dll|sys|cmd|bat|ps1|vbs|js|com|scr|cpl|ocx|msc|lnk))(?=\s|,|$)') { return Expand-FilePath $Matches[1] }
  return Expand-FilePath (($c -split '\s+')[0])
}

# —— 宿主程序：命令真正要运行的东西藏在它的参数里 ——
# rundll32 "x.dll",入口  /  msiexec /x {产品码}  /  regsvr32 x.dll  /  wscript x.vbs  /  cmd /c ...  /  powershell -File x.ps1
# 不穿过宿主，就会拿 rundll32、msiexec 这些系统程序的微软签名去"认亲"，把软件真正的根判成别人的。
$script:HostPrograms = @('rundll32.exe', 'msiexec.exe', 'regsvr32.exe', 'wscript.exe', 'cscript.exe', 'cmd.exe',
  'powershell.exe', 'pwsh.exe', 'conhost.exe', 'explorer.exe', 'svchost.exe', 'dllhost.exe', 'mshta.exe')

function Resolve-CommandTarget([string]$command, [int]$depth = 0) {
  $result = @{ target = $null; host = $null; productCode = $null }
  if (-not $command) { return $result }
  $first = Get-LeadingPath $command
  $result.target = $first
  if (-not $first) { return $result }
  $leaf = [IO.Path]::GetFileName($first).ToLowerInvariant()
  if ($leaf -notin $script:HostPrograms -or $depth -gt 1) { return $result }
  $result.host = $leaf
  # 去掉命令开头的宿主程序本身，剩下的就是它的参数
  $c = [Environment]::ExpandEnvironmentVariables($command.Trim())
  if ($c -match '^"[^"]+"(.*)$') { $rest = $Matches[1] }
  else {
    $at = $c.IndexOf($leaf, [StringComparison]::OrdinalIgnoreCase)
    if ($at -lt 0) { $at = $c.IndexOf([IO.Path]::GetFileNameWithoutExtension($leaf), [StringComparison]::OrdinalIgnoreCase); $len = [IO.Path]::GetFileNameWithoutExtension($leaf).Length } else { $len = $leaf.Length }
    $rest = if ($at -ge 0) { $c.Substring($at + $len) } else { '' }
  }
  $rest = $rest.Trim()
  $inner = $null
  switch ($leaf) {
    'msiexec.exe' {
      if ($rest -match '\{[0-9A-Fa-f-]{36}\}') { $result.productCode = $Matches[0].ToUpperInvariant() }
    }
    'rundll32.exe' {
      if ($rest -match '^"([^"]+)"') { $inner = $Matches[1] } elseif ($rest -match '^([^,]+?\.(dll|cpl|ocx|exe))') { $inner = $Matches[1] } else { $inner = ($rest -split ',')[0] }
    }
    { $_ -in 'cmd.exe', 'conhost.exe' } {
      # cmd /c 后面可能是几条用 & 或 && 连起来的命令；跳过 set、cd、echo 这类 cmd 自带的命令，取第一个真正的程序
      $r = ($rest -replace '^(/[a-zA-Z]\s+)+', '' -replace '^--headless\s+', '').Trim().Trim('"')
      foreach ($seg in ($r -split '\s*&&?\s*')) {
        $seg = $seg.Trim() -replace '^(call|start)\s+("[^"]*"\s+)?', ''
        if (-not $seg -or $seg -match '^(set|cd|chdir|echo|title|pushd|popd|rem|exit)(\s|$)') { continue }
        $sub = Resolve-CommandTarget $seg ($depth + 1)
        if ($sub.target) { $inner = $sub.target }
        break
      }
    }
    { $_ -in 'powershell.exe', 'pwsh.exe' } {
      if ($rest -match '-f(ile)?\s+("([^"]+)"|(\S+))') { $inner = if ($Matches[3]) { $Matches[3] } else { $Matches[4] } }
    }
    default {
      # regsvr32 / wscript / cscript / mshta / explorer：最后一个像文件路径的参数
      $toks = Split-CommandLine $rest
      for ($i = $toks.Count - 1; $i -ge 0; $i--) {
        if ($toks[$i] -match '\.(dll|ocx|vbs|js|wsf|hta|exe|lnk)$' -or $toks[$i] -match '^[A-Za-z]:\\') { $inner = $toks[$i]; break }
      }
    }
  }
  if ($inner) { $result.target = Expand-FilePath $inner }
  elseif ($leaf -eq 'msiexec.exe') { $result.target = $null }
  else { $result.target = $first; $result.host = $null }
  return $result
}

# —— 验明正身：目标还在不在，签名是谁 ——
function Get-SubjectName([string]$subject) {
  if (-not $subject) { return $null }
  if ($subject -match '(?:^|,\s*)O="?([^",]+)') { return $Matches[1].Trim() }
  if ($subject -match '(?:^|,\s*)CN="?([^",]+)') { return $Matches[1].Trim() }
  return $null
}

function Get-SignerInfo([string]$path, [bool]$verify = $true) {
  $none = @{ signer = $null; sig = $null; exists = $null }
  if (-not $path) { return $none }
  try { if (-not [IO.Path]::IsPathRooted($path)) { return $none } } catch { return $none }
  $key = $path.ToLowerInvariant()
  if ($script:SigCache.ContainsKey($key)) { return $script:SigCache[$key] }
  $info = @{ signer = $null; sig = $null; exists = (Test-Path -LiteralPath $path) }
  if (-not $verify) { return $info }
  if ($info.exists -and (Test-Path -LiteralPath $path -PathType Leaf)) {
    $company = $null
    if ($key.StartsWith($script:WinDir)) {
      # Windows 目录里绝大多数是系统文件，逐个验签名很慢（要查签名目录）。
      # 版本信息写着微软的，先标成"系统文件"跳过验签；其余照常验签名。
      try { $company = [Diagnostics.FileVersionInfo]::GetVersionInfo($path).CompanyName } catch { }
    }
    if ($company -match '^Microsoft') {
      $info.signer = 'Microsoft Corporation'
      $info.sig = 'System'
    } else {
      try {
        $subj = $null
        if ((Get-Item -LiteralPath $path).Length -gt 50MB) {
          # 大文件完整校验要把整个文件算一遍哈希，太慢；只读出签名证书，标成"已签名（未逐字节校验）"
          try {
            $subj = [Security.Cryptography.X509Certificates.X509Certificate]::CreateFromSignedFile($path).Subject
            $info.sig = 'SignedLarge'
          } catch { $info.sig = 'NotSigned' }
        } else {
          $s = Get-AuthenticodeSignature -LiteralPath $path -ErrorAction Stop
          $info.sig = [string]$s.Status
          if ($s.SignerCertificate) { $subj = $s.SignerCertificate.Subject }
        }
        $info.signer = Get-SubjectName $subj
        if ($subj -match 'Hardware Compatibility Publisher|Hardware Driver Publisher' -and $info.sig -eq 'Valid') {
          # 内核驱动由微软"驱动认证"代签，签名者显示成微软；改用文件自报的厂商名来认亲
          $vendor = $null
          try { $vendor = [Diagnostics.FileVersionInfo]::GetVersionInfo($path).CompanyName } catch { }
          if ($vendor -and $vendor -notmatch '^Microsoft') { $info.signer = $vendor.Trim(); $info.sig = 'WHQL' }
        }
      } catch { $info.sig = 'Unknown' }
    }
  }
  $script:SigCache[$key] = $info
  return $info
}

# 把 details 里的空值去掉，字符串做隐私处理
function Format-Details($details) {
  $out = [ordered]@{}
  foreach ($k in $details.Keys) {
    $v = $details[$k]
    if ($null -eq $v -or ([string]$v) -eq '') { continue }
    $out[$k] = Hide-Private ([string]$v)
  }
  return $out
}

# 这些种类的签名一律要验：认亲时它们最需要硬证据。其余种类只在名字沾边时才验，省时间。
$script:VerifyKinds = @('run', 'startup', 'service', 'driver', 'task', 'contextmenu', 'uninstall', 'shortcut', 'association')

function New-Record {
  param($Kind, $Name, $Location, $Command, $Details, $Extra, $ValueName, $Target, [switch]$NoResolve)
  $resolved = @{ target = $Target; host = $null; productCode = $null }
  if (-not $NoResolve -and -not $Target) { $resolved = Resolve-CommandTarget $Command }
  $verify = ($Kind -in $script:VerifyKinds) -or (Test-Prefilter @($Name, $Location, $Command, $resolved.target))
  $si = Get-SignerInfo $resolved.target $verify
  $ex = [ordered]@{}
  if ($Extra) { foreach ($k in $Extra.Keys) { if ($null -ne $Extra[$k] -and [string]$Extra[$k] -ne '') { $ex[$k] = Hide-Private ([string]$Extra[$k]) } } }
  if ($resolved.productCode) { $ex['productCode'] = $resolved.productCode }
  [pscustomobject][ordered]@{
    kind = $Kind
    name = Hide-Private ([string]$Name)
    location = Hide-Private ([string]$Location)
    valueName = Hide-Private $ValueName
    command = Hide-Private $Command
    host = $resolved.host
    target = Hide-Private $resolved.target
    exists = $si.exists
    signer = $si.signer
    sig = $si.sig
    details = $(if ($Details) { Format-Details $Details } else { [ordered]@{} })
    extra = $ex
  }
}

function Format-Bytes($n) {
  if ($null -eq $n) { return $null }
  $n = [double]$n
  if ($n -ge 1GB) { return ('{0:N1} GB' -f ($n / 1GB)) }
  if ($n -ge 1MB) { return ('{0:N1} MB' -f ($n / 1MB)) }
  if ($n -ge 1KB) { return ('{0:N0} KB' -f ($n / 1KB)) }
  return ('{0:N0} 字节' -f $n)
}

$script:StartModeText = @{ 'Boot' = '开机最早期（内核加载时）'; 'System' = '系统初始化时'; 'Auto' = '自动（开机就启动）'; 'Manual' = '手动（需要时才启动）'; 'Disabled' = '已禁用' }
$script:StateText = @{ 'Running' = '正在运行'; 'Stopped' = '已停止'; 'Ready' = '就绪'; 'Disabled' = '已禁用'; 'Paused' = '已暂停'; 'Start Pending' = '正在启动'; 'Stop Pending' = '正在停止' }

function Get-StartupApproval([string]$key, [string]$name) {
  # 任务管理器"启动应用"页的开关存在 StartupApproved 下：第一个字节为奇数表示被禁用
  $bytes = Get-RegValue $key $name
  if (-not ($bytes -is [byte[]]) -or $bytes.Length -lt 1) { return $null }
  if ($bytes[0] % 2 -eq 1) { return '已禁用' } else { return '已启用' }
}

function Get-TriggerText($trigger) {
  $cls = [string]$trigger.CimClass.CimClassName
  $time = [string]$trigger.StartBoundary -replace '^.*T(\d\d:\d\d).*$', '$1'
  $when = switch -Wildcard ($cls) {
    '*LogonTrigger' { '用户登录时' }
    '*BootTrigger' { '开机时' }
    '*DailyTrigger' { "每天 $time" }
    '*WeeklyTrigger' { "每周 $time" }
    '*MonthlyTrigger' { '每月' }
    '*TimeTrigger' { "定时（从 $(([string]$trigger.StartBoundary) -replace 'T', ' ' -replace ':\d\d(\.\d+)?([+-].*|Z)?$', '') 起）" }
    '*IdleTrigger' { '电脑空闲时' }
    '*EventTrigger' { '系统日志出现特定事件时' }
    '*SessionStateChangeTrigger' { '锁屏、解锁或切换用户时' }
    '*RegistrationTrigger' { '任务刚创建或修改时' }
    default { $cls -replace '^MSFT_Task', '' }
  }
  if ($trigger.Repetition -and $trigger.Repetition.Interval) {
    $iv = [string]$trigger.Repetition.Interval -replace '^P', '' -replace 'T', '' -replace 'D', ' 天' -replace 'H', ' 小时' -replace 'M', ' 分钟' -replace 'S', ' 秒'
    $when += "，之后每隔 $iv 重复"
  }
  if ($trigger.Enabled -eq $false) { $when += '（这个触发器已关闭）' }
  return $when
}

function Get-RootProbeRecords {
  param([scriptblock]$Progress = { param($m) }, [string[]]$Keywords = @())
  $script:Keywords = @($Keywords | Where-Object { $_ } | ForEach-Object { $_.ToLowerInvariant() })
  $script:ProbeNotes.Clear()
  $records = New-Object System.Collections.ArrayList
  $add = { param($r) [void]$records.Add($r) }

  # —— 地层：户口（卸载登记）——
  & $Progress '查户口：卸载登记'
  foreach ($root in 'HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
                    'HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall',
                    'HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall') {
    foreach ($sub in Get-SubKeyNames $root) {
      $p = Get-RegValues "$root\$sub"
      if (-not $p['DisplayName']) { continue }
      $cmd = if ($p['UninstallString']) { [string]$p['UninstallString'] } else { $null }
      $icon = if ($p['DisplayIcon']) { ([string]$p['DisplayIcon'] -replace ',\s*-?\d+$', '').Trim('"') } else { $null }
      $r = Resolve-CommandTarget $cmd
      $target = $r.target
      $isMsi = ($p['WindowsInstaller'] -eq 1) -or ($r.host -eq 'msiexec.exe')
      # MSI 的卸载命令只是"msiexec /x {产品码}"，真正属于软件的文件要看它登记的图标
      if ((-not $target -or $isMsi) -and $icon -and $icon -notmatch 'msiexec\.exe$') { $target = Expand-FilePath $icon }
      $installDate = [string]$p['InstallDate']
      if ($installDate -match '^(\d{4})(\d{2})(\d{2})$') { $installDate = "$($Matches[1])-$($Matches[2])-$($Matches[3])" }
      $details = [ordered]@{
        '显示名称' = $p['DisplayName']; '发布者' = $p['Publisher']; '版本' = $p['DisplayVersion']; '安装日期' = $installDate
        '安装位置' = $p['InstallLocation']
        '登记的大小' = $(if ($p['EstimatedSize']) { Format-Bytes ([double]$p['EstimatedSize'] * 1KB) })
        '卸载命令' = $cmd; '静默卸载命令' = $p['QuietUninstallString']
        '安装方式' = $(if ($isMsi) { 'Windows Installer（MSI）安装包' } else { '软件自带的安装程序' })
        '在"设置 → 应用"里' = $(if ($p['SystemComponent'] -eq 1) { '不显示（SystemComponent=1）' } else { '能看到' })
      }
      $extra = [ordered]@{ publisher = $p['Publisher']; installLocation = $p['InstallLocation']; version = $p['DisplayVersion']; msi = $(if ($isMsi) { '1' }); uninstallCmd = $cmd }
      if ($sub -match '^\{[0-9A-Fa-f-]{36}\}$') { $extra['productCode'] = $sub.ToUpperInvariant() }
      $rec = New-Record -Kind 'uninstall' -Name $p['DisplayName'] -Location "$root\$sub" -Command $cmd -Details $details -Extra $extra -Target $target
      if ($r.host) { $rec.host = $r.host }
      & $add $rec
    }
  }

  # —— 地层：注册表里的厂商键 ——
  & $Progress '翻账本：注册表里的厂商键'
  foreach ($root in 'HKCU\Software', 'HKLM\SOFTWARE', 'HKLM\SOFTWARE\WOW6432Node') {
    foreach ($sub in Get-SubKeyNames $root) {
      if ($sub -in 'Classes', 'Microsoft', 'Policies', 'WOW6432Node', 'RegisteredApplications', 'Clients') { continue }
      $k = Open-RegKey "$root\$sub"
      $subs = @(); $values = 0
      if ($k) { try { $subs = $k.GetSubKeyNames(); $values = $k.ValueCount } catch { } finally { $k.Close() } }
      $details = [ordered]@{
        '下面的子项' = $(if ($subs.Count) { ('{0} 个：{1}{2}' -f $subs.Count, (($subs | Select-Object -First 6) -join '、'), $(if ($subs.Count -gt 6) { '…' } else { '' })) } else { '没有' })
        '直接存的值' = ('{0} 个' -f $values)
        '作用范围' = $(if ($root -like 'HKCU*') { '只对当前用户（HKCU）' } elseif ($root -like '*WOW6432Node') { '全机，32 位程序看到的那一份（WOW6432Node）' } else { '全机（HKLM）' })
      }
      & $add (New-Record -Kind 'regkey' -Name $sub -Location "$root\$sub" -Details $details -NoResolve)
    }
  }

  # —— 地层：开机自启（Run / RunOnce 键 + 启动文件夹）——
  & $Progress '查开机自启'
  $approved = 'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved'
  foreach ($pair in @(
      @('HKCU\Software\Microsoft\Windows\CurrentVersion\Run', "HKCU\$approved\Run", '你每次登录时'),
      @('HKCU\Software\Microsoft\Windows\CurrentVersion\RunOnce', $null, '你下次登录时运行一次，然后系统删掉这一项'),
      @('HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run', "HKLM\$approved\Run", '任何用户登录时'),
      @('HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce', $null, '下次有人登录时运行一次'),
      @('HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run', "HKLM\$approved\Run32", '任何用户登录时（32 位程序的登记处）'))) {
    $root = $pair[0]
    $vals = Get-RegValues $root
    foreach ($v in $vals.Keys) {
      if (-not $v) { continue }
      $cmd = [string]$vals[$v]
      $state = if ($pair[1]) { Get-StartupApproval $pair[1] $v } else { $null }
      $details = [ordered]@{ '什么时候运行' = $pair[2]; '完整命令' = $cmd; '任务管理器"启动应用"开关' = $(if ($state) { $state } else { '没有记录（默认启用）' }) }
      & $add (New-Record -Kind 'run' -Name $v -Location $root -ValueName $v -Command $cmd -Details $details -Extra ([ordered]@{ approved = $state }))
    }
  }
  $shell = New-Object -ComObject WScript.Shell
  foreach ($dir in [Environment]::GetFolderPath('Startup'), [Environment]::GetFolderPath('CommonStartup')) {
    if (-not $dir -or -not (Test-Path -LiteralPath $dir)) { continue }
    foreach ($f in Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue) {
      if ($f.Name -ieq 'desktop.ini') { continue }
      $t = $f.FullName; $lnkArgs = $null
      # CreateShortcut 只是读取快捷方式，不调用 Save 就不会写入任何东西
      if ($f.Extension -ieq '.lnk') { try { $lnk = $shell.CreateShortcut($f.FullName); $t = $lnk.TargetPath; $lnkArgs = $lnk.Arguments } catch { } }
      $state = Get-StartupApproval "HKCU\$approved\StartupFolder" $f.Name
      $details = [ordered]@{ '什么时候运行' = $(if ($dir -like "$env:ProgramData*") { '任何用户登录时' } else { '你每次登录时' }); '快捷方式目标' = $t; '附带参数' = $lnkArgs; '任务管理器"启动应用"开关' = $(if ($state) { $state } else { '没有记录（默认启用）' }) }
      & $add (New-Record -Kind 'startup' -Name $f.BaseName -Location $f.FullName -Command ("`"$t`" " + $lnkArgs).Trim() -Details $details -Extra ([ordered]@{ approved = $state }))
    }
  }

  # —— 地层：服务；核心：驱动 ——
  & $Progress '查服务和驱动'
  foreach ($s in Get-CimInstance Win32_Service -ErrorAction SilentlyContinue) {
    $cmd = $s.PathName
    $dll = $null
    if ($cmd -imatch 'svchost\.exe') { $dll = Get-RegValue "HKLM\SYSTEM\CurrentControlSet\Services\$($s.Name)\Parameters" 'ServiceDll' }
    $desc = [string]$s.Description
    $details = [ordered]@{
      '显示名称' = $s.DisplayName; '当前状态' = $script:StateText[[string]$s.State]; '启动方式' = $script:StartModeText[[string]$s.StartMode]
      '以谁的身份运行' = $s.StartName; '完整命令' = $s.PathName; '真正干活的 DLL' = $dll
      '进程编号' = $(if ($s.ProcessId) { $s.ProcessId }); '说明' = $(if ($desc) { $desc.Substring(0, [Math]::Min(120, $desc.Length)) })
    }
    $extra = [ordered]@{ display = $s.DisplayName; state = $s.State; startMode = $s.StartMode; serviceName = $s.Name }
    if ($dll) {
      $rec = New-Record -Kind 'service' -Name $s.Name -Location "HKLM\SYSTEM\CurrentControlSet\Services\$($s.Name)" -Command $cmd -Details $details -Extra $extra -Target (Expand-FilePath $dll)
      $rec.host = 'svchost.exe'
    } else {
      $rec = New-Record -Kind 'service' -Name $s.Name -Location "HKLM\SYSTEM\CurrentControlSet\Services\$($s.Name)" -Command $cmd -Details $details -Extra $extra
    }
    & $add $rec
  }
  foreach ($d in Get-CimInstance Win32_SystemDriver -ErrorAction SilentlyContinue) {
    $details = [ordered]@{
      '显示名称' = $d.DisplayName; '当前状态' = $script:StateText[[string]$d.State]; '启动方式' = $script:StartModeText[[string]$d.StartMode]
      '驱动文件' = $d.PathName; '类型' = $(if ([string]$d.ServiceType -match 'File System') { '文件系统驱动（夹在每一次读写文件的中间）' } else { '内核驱动' })
    }
    $extra = [ordered]@{ display = $d.DisplayName; state = $d.State; startMode = $d.StartMode; serviceName = $d.Name }
    & $add (New-Record -Kind 'driver' -Name $d.Name -Location "HKLM\SYSTEM\CurrentControlSet\Services\$($d.Name)" -Command $d.PathName -Details $details -Extra $extra)
  }

  # —— 地层：计划任务 ——
  & $Progress '查计划任务'
  try { $tasks = @(Get-ScheduledTask -ErrorAction Stop) } catch { $tasks = @(); Add-ProbeNote '计划任务' ('读取失败：' + $_.Exception.Message) }
  foreach ($t in $tasks) {
    $exec = $null; $taskArgs = $null; $comDll = $null
    foreach ($a in $t.Actions) {
      if ($a.Execute) { $exec = $a.Execute; $taskArgs = $a.Arguments; break }
      if ($a.ClassId) { $comDll = Get-RegValue "HKCR\CLSID\$($a.ClassId)\InprocServer32"; if ($comDll) { break } }
    }
    if (-not $exec -and -not $comDll) { continue }
    $cmd = if ($exec) { ('"{0}" {1}' -f $exec.Trim('"'), $taskArgs).Trim() } else { "`"$comDll`"" }
    $triggers = @($t.Triggers | Where-Object { $_ } | ForEach-Object { Get-TriggerText $_ })
    $fullPath = $t.TaskPath + $t.TaskName
    $details = [ordered]@{
      '什么时候运行' = $(if ($triggers.Count) { $triggers -join '；' } else { '没有触发器（只能被手动或其他程序叫起来）' })
      '运行的命令' = $(if ($exec) { $cmd } else { "COM 组件：$comDll" })
      '以谁的身份运行' = $t.Principal.UserId
      '权限' = $(if ([string]$t.Principal.RunLevel -eq 'Highest') { '以最高权限运行（管理员级）' } else { '普通权限' })
      '当前状态' = $script:StateText[[string]$t.State]; '创建者' = $t.Author
      '任务文件' = (Join-Path $env:SystemRoot ('System32\Tasks' + $fullPath))
    }
    $extra = [ordered]@{ state = [string]$t.State; author = $t.Author; taskPath = $t.TaskPath; taskName = $t.TaskName }
    & $add (New-Record -Kind 'task' -Name $t.TaskName -Location $fullPath -Command $cmd -Details $details -Extra $extra)
  }

  # —— 地表：右键菜单 ——
  & $Progress '查右键菜单'
  $menuWhere = @{ '*' = '右键任意文件'; 'Directory' = '右键文件夹'; 'Directory\Background' = '在文件夹空白处右键'; 'Folder' = '右键文件夹'; 'AllFilesystemObjects' = '右键文件或文件夹'; 'Drive' = '右键磁盘' }
  foreach ($cls in '*', 'Directory', 'Directory\Background', 'Folder', 'AllFilesystemObjects', 'Drive') {
    foreach ($hive in 'HKCU\Software\Classes', 'HKLM\SOFTWARE\Classes') {
      $base = "$hive\$cls"
      foreach ($verb in Get-SubKeyNames "$base\shell") {
        $cmd = Get-RegValue "$base\shell\$verb\command"
        $label = Get-RegValue "$base\shell\$verb"
        if (-not $label) { $label = Get-RegValue "$base\shell\$verb" 'MUIVerb' }
        $name = if ($label -and $label -notmatch '^@') { "$label（$verb）" } else { $verb }
        $details = [ordered]@{ '出现在' = $menuWhere[$cls]; '菜单文字' = $label; '点击后运行' = $cmd; '实现方式' = '简单菜单项：登记一行命令' }
        & $add (New-Record -Kind 'contextmenu' -Name $name -Location "$base\shell\$verb" -Command $cmd -Details $details)
      }
      foreach ($h in Get-SubKeyNames "$base\shellex\ContextMenuHandlers") {
        $clsid = Get-RegValue "$base\shellex\ContextMenuHandlers\$h"
        if (-not $clsid -and $h -match '^\{') { $clsid = $h }
        $dll = if ($clsid) { Get-RegValue "HKCR\CLSID\$clsid\InprocServer32" }
        $details = [ordered]@{ '出现在' = $menuWhere[$cls]; '组件编号（CLSID）' = $clsid; '加载的 DLL' = $dll; '实现方式' = '外壳扩展：你一右键，这个 DLL 就被加载进资源管理器' }
        & $add (New-Record -Kind 'contextmenu' -Name $h -Location "$base\shellex\ContextMenuHandlers\$h" -Command $(if ($dll) { "`"$dll`"" }) -Details $details -Extra ([ordered]@{ clsid = $clsid }))
      }
    }
  }

  # —— 地表：文件关联（你本人选过的默认打开方式）——
  & $Progress '查文件关联'
  $fileExts = 'HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts'
  foreach ($ext in Get-SubKeyNames $fileExts) {
    $prog = $null
    foreach ($uc in 'UserChoice', 'UserChoiceLatest') {
      $prog = Get-RegValue "$fileExts\$ext\$uc" 'ProgId'
      if ($prog) { break }
    }
    if (-not $prog) { continue }
    $cmd = Get-RegValue "HKCR\$prog\shell\open\command"
    $details = [ordered]@{ '扩展名' = $ext; '你选的类型名（ProgId）' = $prog; '双击时运行' = $cmd; '类型名登记在' = "HKCR\$prog" }
    & $add (New-Record -Kind 'association' -Name "$ext → $prog" -Location "$fileExts\$ext" -Command $cmd -Details $details -Extra ([ordered]@{ ext = $ext; progId = $prog }))
  }

  # —— 地表：网址协议（浏览器里点 xxx: 链接会叫醒谁）——
  & $Progress '查网址协议'
  foreach ($hive in 'HKCU\Software\Classes', 'HKLM\SOFTWARE\Classes') {
    $h = Open-RegKey $hive
    if (-not $h) { continue }
    try {
      foreach ($s in $h.GetSubKeyNames()) {
        if ($s.StartsWith('.') -or $s.StartsWith('{') -or $s.Contains('.')) { continue }
        $k = $null
        try { $k = $h.OpenSubKey($s) } catch { }
        if (-not $k) { continue }
        $isProto = $null -ne $k.GetValue('URL Protocol')
        $label = $k.GetValue('')
        $k.Close()
        if (-not $isProto) { continue }
        $cmd = Get-RegValue "$hive\$s\shell\open\command"
        $details = [ordered]@{ '网址前缀' = "${s}:"; '说明' = $label; '点这种链接时运行' = $cmd }
        & $add (New-Record -Kind 'protocol' -Name "${s}:" -Location "$hive\$s" -Command $cmd -Details $details -Extra ([ordered]@{ scheme = $s }))
      }
    } finally { $h.Close() }
  }

  # —— 地表：开始菜单和桌面的快捷方式 ——
  & $Progress '查快捷方式'
  foreach ($dir in [Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('CommonPrograms'),
                   [Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('CommonDesktopDirectory')) {
    if (-not $dir -or -not (Test-Path -LiteralPath $dir)) { continue }
    foreach ($f in Get-ChildItem -LiteralPath $dir -Filter *.lnk -Recurse -Depth 1 -File -ErrorAction SilentlyContinue) {
      $t = $null; $a = $null
      try { $lnk = $shell.CreateShortcut($f.FullName); $t = $lnk.TargetPath; $a = $lnk.Arguments } catch { }
      $details = [ordered]@{ '目标' = $t; '附带参数' = $a; '所在' = $(if ($f.DirectoryName -like '*Start Menu*') { '开始菜单' } else { '桌面' }) }
      & $add (New-Record -Kind 'shortcut' -Name $f.BaseName -Location $f.FullName -Command $(if ($t) { ("`"$t`" " + $a).Trim() }) -Details $details)
    }
  }

  # —— 深层：程序目录、数据目录、用户目录里的文件夹 ——
  & $Progress '查文件夹'
  $docs = [Environment]::GetFolderPath('MyDocuments')
  $folderRoots = @(
    @($env:ProgramFiles, 'program', 'Program Files：64 位程序的本体'),
    @(${env:ProgramFiles(x86)}, 'program', 'Program Files (x86)：32 位程序的本体'),
    @((Join-Path $env:ProgramFiles 'Common Files'), 'shared', 'Common Files：几个程序共用的组件'),
    @((Join-Path ${env:ProgramFiles(x86)} 'Common Files'), 'shared', 'Common Files (x86)：几个程序共用的组件'),
    @($env:ProgramData, 'machinedata', 'ProgramData：全机共享的数据'),
    @($env:APPDATA, 'userdata', 'AppData\Roaming：你的设置（会随账户漫游）'),
    @($env:LOCALAPPDATA, 'userdata', 'AppData\Local：只在这台电脑上的数据和缓存'),
    @((Join-Path $env:LOCALAPPDATA 'Programs'), 'program', 'AppData\Local\Programs：只为你一人安装的程序'),
    @((Join-Path (Split-Path $env:LOCALAPPDATA) 'LocalLow'), 'userdata', 'AppData\LocalLow：低权限程序的数据'),
    @($env:USERPROFILE, 'dotfolder', '用户目录里以点开头的文件夹：命令行工具的配置'),
    @($docs, 'documents', '文档：程序在这里放存档和导出的文件'))
  $seen = @{}
  foreach ($fr in $folderRoots) {
    $root = $fr[0]
    if (-not $root -or $seen.ContainsKey($root.ToLowerInvariant()) -or -not (Test-Path -LiteralPath $root)) { continue }
    $seen[$root.ToLowerInvariant()] = $true
    foreach ($d in Get-ChildItem -LiteralPath $root -Directory -Force -ErrorAction SilentlyContinue) {
      if ($d.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
      if ($fr[1] -eq 'dotfolder' -and -not $d.Name.StartsWith('.')) { continue }
      $details = [ordered]@{ '所在的目录' = $fr[2]; '文件夹本身最近修改' = $d.LastWriteTime.ToString('yyyy-MM-dd HH:mm'); '创建时间' = $d.CreationTime.ToString('yyyy-MM-dd HH:mm') }
      & $add (New-Record -Kind 'folder' -Name $d.Name -Location $d.FullName -Details $details -Extra ([ordered]@{ parent = $root; area = $fr[1] }) -NoResolve)
    }
  }

  # —— 地层：PATH 环境变量（终端去哪些文件夹找命令）——
  & $Progress '查 PATH'
  foreach ($pair in @(@('HKCU\Environment', '用户 PATH（只影响你）'), @('HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment', '系统 PATH（影响所有用户）'))) {
    $k = Open-RegKey $pair[0]
    if (-not $k) { continue }
    try { $raw = [string]$k.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames) } finally { $k.Close() }
    $i = 0
    foreach ($entry in ($raw -split ';')) {
      if (-not $entry.Trim()) { continue }
      $i++
      $expanded = [Environment]::ExpandEnvironmentVariables($entry.Trim()).TrimEnd('\')
      $details = [ordered]@{ '属于' = $pair[1]; '排在' = "第 $i 项（越靠前越先被找到）"; '原文' = $entry; '展开后' = $expanded }
      & $add (New-Record -Kind 'path' -Name $expanded -Location $pair[0] -ValueName 'Path' -Details $details -Target $expanded -Extra ([ordered]@{ scope = $(if ($pair[0] -like 'HKCU*') { 'User' } else { 'Machine' }); entry = $entry }))
    }
  }

  # —— 地层：微软商店 / MSIX 应用包 ——
  & $Progress '查应用包'
  try {
    foreach ($pk in Get-AppxPackage -ErrorAction Stop) {
      if ([string]$pk.SignatureKind -eq 'System' -or $pk.IsFramework) { continue }
      $source = switch ([string]$pk.SignatureKind) { 'Store' { '微软商店' } 'Developer' { '开发者侧载' } 'Enterprise' { '企业部署' } default { [string]$pk.SignatureKind } }
      $details = [ordered]@{ '包名' = $pk.Name; '版本' = [string]$pk.Version; '发布者' = $pk.Publisher; '来源' = $source; '安装位置' = $pk.InstallLocation; '完整包名' = $pk.PackageFullName }
      $rec = New-Record -Kind 'appx' -Name $pk.Name -Location $pk.InstallLocation -Details $details -Extra ([ordered]@{ packageFullName = $pk.PackageFullName; publisher = (Get-SubjectName $pk.Publisher) }) -NoResolve
      $rec.signer = Get-SubjectName $pk.Publisher
      $rec.sig = 'Package'
      $rec.exists = $true
      & $add $rec
    }
  } catch { Add-ProbeNote '应用包' ('读取失败：' + $_.Exception.Message) }

  # —— 深层：WSL（装在虚拟磁盘里的整台 Linux）——
  & $Progress '查 WSL'
  $lxss = 'HKCU\Software\Microsoft\Windows\CurrentVersion\Lxss'
  foreach ($id in Get-SubKeyNames $lxss) {
    $v = Get-RegValues "$lxss\$id"
    if (-not $v['DistributionName']) { continue }
    $base = Expand-FilePath ([string]$v['BasePath'])
    $vhd = if ($base) { Join-Path $base 'ext4.vhdx' } else { $null }
    $size = $null
    if ($vhd -and (Test-Path -LiteralPath $vhd)) { $size = Format-Bytes (Get-Item -LiteralPath $vhd -Force).Length }
    $details = [ordered]@{ '发行版' = $v['DistributionName']; '虚拟磁盘' = $vhd; '虚拟磁盘大小' = $size; '登记编号' = $id }
    & $add (New-Record -Kind 'wsl' -Name $v['DistributionName'] -Location "$lxss\$id" -Details $details -Target $vhd -Extra ([ordered]@{ distro = $v['DistributionName'] }))
  }

  # —— 横切：hosts 文件 ——
  & $Progress '查 hosts'
  $hosts = Join-Path $env:SystemRoot 'System32\drivers\etc\hosts'
  $lineNo = 0
  foreach ($line in Get-Content -LiteralPath $hosts -ErrorAction SilentlyContinue) {
    $lineNo++
    $l = ($line -replace '#.*$', '').Trim()
    if (-not $l) { continue }
    $parts = $l -split '\s+'
    for ($i = 1; $i -lt $parts.Count; $i++) {
      $details = [ordered]@{ '网址' = $parts[$i]; '被指向' = $parts[0]; '位置' = "hosts 文件第 $lineNo 行"; '效果' = $(if ($parts[0] -match '^(0\.0\.0\.0|127\.0\.0\.1|::1)$') { '访问这个网址会被挡在本机（等于屏蔽）' } else { '访问这个网址会被强行送到上面的地址' }) }
      & $add (New-Record -Kind 'hosts' -Name $parts[$i] -Location $hosts -Details $details -Extra ([ordered]@{ address = $parts[0]; line = $lineNo }) -NoResolve)
    }
  }

  # —— 横切：防火墙规则（针对某个程序的放行或阻止）——
  & $Progress '查防火墙规则'
  $fwKey = 'HKLM\SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy\FirewallRules'
  $fw = Open-RegKey $fwKey
  if (-not $fw) { Add-ProbeNote '防火墙规则' '当前账户没有权限读取，已跳过。' }
  else {
    try {
      foreach ($id in $fw.GetValueNames()) {
        $raw = [string]$fw.GetValue($id)
        if ($raw -notmatch '\|App=([^|]+)') { continue }
        $app = $Matches[1]
        $f = @{}
        foreach ($kv in $raw -split '\|') { if ($kv -match '^([^=]+)=(.*)$') { if ($f.ContainsKey($Matches[1])) { $f[$Matches[1]] += ',' + $Matches[2] } else { $f[$Matches[1]] = $Matches[2] } } }
        $name = if ($f['Name'] -and $f['Name'] -notmatch '^@') { $f['Name'] } else { [IO.Path]::GetFileName($app) }
        $proto = switch ([string]$f['Protocol']) { '6' { 'TCP' } '17' { 'UDP' } '' { '全部' } default { [string]$f['Protocol'] } }
        $details = [ordered]@{
          '规则名' = $f['Name']; '方向' = $(if ($f['Dir'] -eq 'In') { '入站：允许或阻止别人连进来' } else { '出站：程序往外连' })
          '动作' = $(if ($f['Action'] -eq 'Allow') { '允许' } else { '阻止' }); '是否生效' = $(if ($f['Active'] -eq 'TRUE') { '生效' } else { '未启用' })
          '协议' = $proto; '本机端口' = $f['LPort']
          '网络类型' = ([string]$f['Profile'] -replace 'Domain', '域' -replace 'Private', '专用' -replace 'Public', '公用'); '针对的程序' = $app
        }
        & $add (New-Record -Kind 'firewall' -Name $name -Location $fwKey -ValueName $id -Command "`"$app`"" -Details $details -Extra ([ordered]@{ ruleId = $id; dir = $f['Dir']; action = $f['Action'] }))
      }
    } finally { $fw.Close() }
  }

  return , $records
}

# —— 细看：和关键词沾边的文件夹，算出大小和文件数（有上限，免得卡在超大目录里）——
function Measure-Folder([string]$path, [int]$maxFiles = 40000, [int]$maxMs = 4000) {
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $size = [int64]0; $files = 0; $newest = [datetime]::MinValue; $partial = $false
  $stack = New-Object System.Collections.Stack
  $stack.Push((New-Object IO.DirectoryInfo $path))
  while ($stack.Count) {
    if ($files -ge $maxFiles -or $sw.ElapsedMilliseconds -gt $maxMs) { $partial = $true; break }
    $dir = $stack.Pop()
    try {
      foreach ($e in $dir.EnumerateFileSystemInfos()) {
        if ($e.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
        if ($e -is [IO.DirectoryInfo]) { $stack.Push($e) }
        else { $size += $e.Length; $files++; if ($e.LastWriteTime -gt $newest) { $newest = $e.LastWriteTime } }
      }
    } catch { $partial = $true }
  }
  return @{ size = $size; files = $files; newest = $newest; partial = $partial }
}

function Add-ProbeDetails($records) {
  # 正在运行的程序：它们的文件和所在文件夹此刻删不掉
  $running = @{}
  foreach ($p in Get-Process -ErrorAction SilentlyContinue) {
    $path = $null
    try { $path = $p.Path } catch { }
    if ($path -and -not $running.ContainsKey($path.ToLowerInvariant())) { $running[$path.ToLowerInvariant()] = "$($p.ProcessName)（进程编号 $($p.Id)）" }
  }
  $runningPaths = @($running.Keys)
  foreach ($r in $records) {
    $real = $null
    if ($r.target) { $real = $r.target.Replace('%USERPROFILE%', $script:UserProfile).ToLowerInvariant() }
    if ($real -and $running.ContainsKey($real)) { $r.extra['running'] = $running[$real] }
    if ($r.kind -eq 'folder' -and (Test-Prefilter @($r.name))) {
      $full = $r.location.Replace('%USERPROFILE%', $script:UserProfile)
      $m = Measure-Folder $full
      $r.details['大小'] = (Format-Bytes $m.size) + $(if ($m.partial) { ' 以上（太大或有读不到的子文件夹，只数了一部分）' } else { '' })
      $r.details['文件数'] = ('{0:N0}{1}' -f $m.files, $(if ($m.partial) { ' 以上' } else { '' }))
      if ($m.newest -gt [datetime]::MinValue) { $r.details['里面最新的文件'] = $m.newest.ToString('yyyy-MM-dd HH:mm') }
      $prefix = $full.ToLowerInvariant().TrimEnd('\') + '\'
      $inUse = @($runningPaths | Where-Object { $_.StartsWith($prefix) } | ForEach-Object { $running[$_] } | Select-Object -First 3)
      if ($inUse.Count) { $r.extra['running'] = ($inUse -join '、'); $r.details['正在使用它的程序'] = ($inUse -join '、') }
    }
  }
}

function Get-GlobalChecks {
  # 和具体软件无关、但每次都值得看一眼的全局状态
  $proxy = Get-RegValues 'HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings'
  $hosts = Join-Path $env:SystemRoot 'System32\drivers\etc\hosts'
  $hostLines = @(Get-Content -LiteralPath $hosts -ErrorAction SilentlyContinue | Where-Object { ($_ -replace '#.*$', '').Trim() })
  $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
  [ordered]@{
    schema = $script:SchemaVersion
    hostsEntries = $hostLines.Count
    proxyEnabled = [bool]($proxy['ProxyEnable'] -eq 1)
    proxyServer = if ($proxy['ProxyEnable'] -eq 1) { [string]$proxy['ProxyServer'] } else { $null }
    proxyScript = if ($proxy['AutoConfigURL']) { [string]$proxy['AutoConfigURL'] } else { $null }
    os = (Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue).Caption
    admin = $isAdmin
    notes = @($script:ProbeNotes)
  }
}
