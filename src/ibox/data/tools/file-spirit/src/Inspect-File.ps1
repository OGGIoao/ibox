param(
  [string]$Path,
  [string]$LegacyCards
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()

function Select-InspectionFile($owner, [string]$title) {
  $dialog = New-Object System.Windows.Forms.OpenFileDialog
  $dialog.Title = $title
  $dialog.CheckFileExists = $true
  try {
    $choice = if ($owner) { $dialog.ShowDialog($owner) } else { $dialog.ShowDialog() }
    if ($choice -eq 'OK') { return $dialog.FileName }
  } finally { $dialog.Dispose() }
}
function Get-Inspection([string]$file) {
  & (Join-Path $PSScriptRoot 'Summon-FileSpirit.ps1') -Path $file -InfoOnly
}
function Compare-Inspection($first, $second) {
  if ($first.sha256 -eq $second.sha256) { return '内容一致（SHA-256 指纹相同）。' }
  return '内容不一致（SHA-256 指纹不同）。'
}
function Export-Inspection([string]$destination, [string]$summary) {
  $stream = [IO.File]::Open($destination, [IO.FileMode]::CreateNew)
  try {
    $bytes = [Text.Encoding]::UTF8.GetBytes($summary)
    $stream.Write($bytes, 0, $bytes.Length)
  } finally { $stream.Dispose() }
}
function Format-FileBytes($value) {
  if ($null -eq $value) { return '未读取' }
  if ($value -ge 1MB) { return ('{0:N0} 字节（{1:N2} MiB）' -f $value, ($value / 1MB)) }
  return ('{0:N0} 字节（{1:N2} KiB）' -f $value, ($value / 1KB))
}
if (-not ('IBoxFileAllocation' -as [type])) {
  Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;
public static class IBoxFileAllocation {
  [StructLayout(LayoutKind.Sequential)] struct StandardInfo {
    public long AllocationSize; public long EndOfFile; public uint NumberOfLinks;
    [MarshalAs(UnmanagedType.U1)] public bool DeletePending;
    [MarshalAs(UnmanagedType.U1)] public bool Directory;
  }
  [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
  static extern SafeFileHandle CreateFileW(string path, uint access, uint share, IntPtr security, uint mode, uint flags, IntPtr template);
  [DllImport("kernel32.dll", SetLastError=true)]
  static extern bool GetFileInformationByHandleEx(SafeFileHandle handle, int kind, out StandardInfo info, uint size);
  public static long? Read(string path) {
    using (var handle = CreateFileW(path, 0x80, 7, IntPtr.Zero, 3, 0, IntPtr.Zero)) {
      if (handle.IsInvalid) return null;
      StandardInfo info;
      if (!GetFileInformationByHandleEx(handle, 1, out info, (uint)Marshal.SizeOf(typeof(StandardInfo)))) return null;
      return info.AllocationSize;
    }
  }
}
"@
}
if (-not $Path) { $Path = Select-InspectionFile $null '文件精灵 · 选择要检查的文件' }
if (-not $Path) { return }
$item = Get-Item -LiteralPath $Path -Force
if ($item.PSIsContainer) { throw '请选择一份文件；文件夹可在命令查询中查看。' }
$Path = $item.FullName
$allocated = if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { $null } else { [IBoxFileAllocation]::Read($Path) }
function Flag-Text($flag) {
  if ($item.Attributes -band $flag) { return '是' }
  return '否'
}
$rows = [ordered]@{
  '文件名' = $item.Name
  '类型（后缀）' = if ($item.Extension) { $item.Extension } else { '没有扩展名' }
  '所在位置' = $item.DirectoryName
  '文件大小' = Format-FileBytes $item.Length
  '磁盘分配空间' = Format-FileBytes $allocated
  '创建时间' = $item.CreationTime.ToString('yyyy-MM-dd HH:mm:ss')
  '修改时间' = $item.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')
  '访问时间' = $item.LastAccessTime.ToString('yyyy-MM-dd HH:mm:ss')
  '只读' = Flag-Text ([IO.FileAttributes]::ReadOnly)
  '隐藏' = Flag-Text ([IO.FileAttributes]::Hidden)
  '系统标记' = Flag-Text ([IO.FileAttributes]::System)
  '压缩标记' = Flag-Text ([IO.FileAttributes]::Compressed)
  '加密标记' = Flag-Text ([IO.FileAttributes]::Encrypted)
  '归档标记' = Flag-Text ([IO.FileAttributes]::Archive)
  '特殊文件线索' = Flag-Text ([IO.FileAttributes]::ReparsePoint)
}
$help = @{
  '文件名' = 'Windows 里显示的名字。重命名通常只改变名称，不会把内容转换成另一种格式。'
  '类型（后缀）' = '最后的 .pdf、.jpg 等是扩展名，用来提示文件类型和默认打开程序。后缀不保证真实内容；改后缀不会转换格式。'
  '所在位置' = '文件存放的文件夹。完整路径还要加上文件名；“复制路径”可以取得它，“打开所在位置”可以直接找到文件。'
  '文件大小' = '文件内容本身的字节数。KiB 为 1024 字节，MiB 为 1024 KiB；它和磁盘实际分配的空间可能不同。'
  '磁盘分配空间' = '文件系统为此文件分配的空间，按 Windows 返回值显示。分配单位、压缩、稀疏文件等会影响它，不能总用文件大小推算。链接、云占位或权限受限时可能未读取；未读取不等于 0。'
  '创建时间' = '这份文件在当前位置建立的时间。复制到另一处可能产生新的创建时间，所以它可能晚于修改时间，不一定是内容最初诞生的时间。'
  '修改时间' = '系统记录内容最后一次修改的时间。复制工具也可能保留或改变时间，不能单靠它判断两份内容是否相同。'
  '访问时间' = '系统记录的一次访问时间。Windows 或文件系统可能延迟更新、关闭更新，读取工具也可能访问文件；它不能证明你最近什么时候亲自打开过。'
  '只读' = '提示程序不要直接改写文件内容。它和“哪些账户有权限”是两回事；只读不代表只有你能看，也不是加密或防病毒保证。本窗只查看，不修改。'
  '隐藏' = '影响资源管理器默认是否显示此文件。隐藏不会加密，也不会阻止有权限的人读取。'
  '系统标记' = '系统用来标记需要特别处理的文件。不要仅凭这个标记判断文件是否正常或安全，本窗不会改动它。'
  '压缩标记' = '表示文件系统层面的压缩，和 .zip 压缩包不是同一回事。压缩可能影响磁盘分配空间。'
  '加密标记' = '表示文件系统报告的加密属性。它不等于所有软件的密码保护，也不说明所有共享和备份都安全。'
  '归档标记' = '给部分备份程序使用的文件状态线索。它不是“这个文件是压缩包”，也不能据此确认是否已备份。'
  '特殊文件线索' = 'Windows 的重新分析点标记可能与链接、云文件等有关；这个标记本身不足以区分是哪一种。此类文件不推算磁盘分配空间，避免显示假的数值。'
}
$window = New-Object System.Windows.Forms.Form
$window.Text = '文件精灵 · 属性与内容对比'
$window.StartPosition = 'CenterScreen'
$window.Font = New-Object System.Drawing.Font('Microsoft YaHei UI', 10)
$window.ClientSize = New-Object System.Drawing.Size(780, 600)
$window.MinimumSize = New-Object System.Drawing.Size(620, 500)
$window.AutoScaleMode = 'Font'
$layout = New-Object System.Windows.Forms.TableLayoutPanel
$layout.Dock = 'Fill'
$layout.Padding = New-Object System.Windows.Forms.Padding(16)
$layout.ColumnCount = 1
$layout.RowCount = 4
foreach ($height in 42, 0, 46, 76) {
  $style = if ($height) { New-Object System.Windows.Forms.RowStyle('Absolute', $height) } else { New-Object System.Windows.Forms.RowStyle('Percent', 100) }
  [void]$layout.RowStyles.Add($style)
}
$window.Controls.Add($layout)
$title = New-Object System.Windows.Forms.Label
$title.Text = $item.Name + '  ·  文件属性'
$title.Font = New-Object System.Drawing.Font('Microsoft YaHei UI', 13, [System.Drawing.FontStyle]::Bold)
$title.AutoEllipsis = $true
$title.Dock = 'Fill'
$layout.Controls.Add($title, 0, 0)
$tabs = New-Object System.Windows.Forms.TabControl
$tabs.Dock = 'Fill'
$layout.Controls.Add($tabs, 0, 1)
$basic = New-Object System.Windows.Forms.TabPage
$basic.Text = '基本属性与解释'
$tabs.TabPages.Add($basic)
$body = New-Object System.Windows.Forms.TableLayoutPanel
$body.Dock = 'Fill'; $body.RowCount = 2; $body.ColumnCount = 1
[void]$body.RowStyles.Add((New-Object System.Windows.Forms.RowStyle('Percent', 75)))
[void]$body.RowStyles.Add((New-Object System.Windows.Forms.RowStyle('Percent', 25)))
$basic.Controls.Add($body)
$grid = New-Object System.Windows.Forms.DataGridView
$grid.Dock = 'Fill'; $grid.ReadOnly = $true
$grid.AllowUserToAddRows = $false; $grid.AllowUserToDeleteRows = $false
$grid.RowHeadersVisible = $false; $grid.MultiSelect = $false
$grid.SelectionMode = 'FullRowSelect'; $grid.BackgroundColor = [System.Drawing.SystemColors]::Window
$grid.AutoSizeRowsMode = 'DisplayedCells'
[void]$grid.Columns.Add('property', '属性')
[void]$grid.Columns.Add('value', '打开时的值')
$grid.Columns[0].Width = 148
$grid.Columns[1].AutoSizeMode = 'Fill'
$grid.Columns[1].DefaultCellStyle.WrapMode = 'True'
foreach ($entry in $rows.GetEnumerator()) { [void]$grid.Rows.Add([string]$entry.Key, [string]$entry.Value) }
$body.Controls.Add($grid, 0, 0)
$explain = New-Object System.Windows.Forms.TextBox
$explain.Multiline = $true; $explain.ScrollBars = 'Vertical'
$explain.Dock = 'Fill'; $explain.ReadOnly = $true
$explain.BackColor = [System.Drawing.SystemColors]::Window
$explain.Text = '点选上面一项属性，这里会解释它。' + [Environment]::NewLine + [Environment]::NewLine + $help['文件名']
$body.Controls.Add($explain, 0, 1)
$grid.Add_CurrentCellChanged({
  if ($grid.CurrentRow -and $grid.CurrentRow.Index -ge 0) {
    $key = [string]$grid.CurrentRow.Cells[0].Value
    $explain.Text = $key + [Environment]::NewLine + [Environment]::NewLine + $help[$key]
  }
})
$check = New-Object System.Windows.Forms.TabPage
$check.Text = '内容核对'
$tabs.TabPages.Add($check)
$hashText = New-Object System.Windows.Forms.TextBox
$hashText.Dock = 'Fill'; $hashText.Multiline = $true; $hashText.ReadOnly = $true
$hashText.ScrollBars = 'Vertical'
$hashText.Font = New-Object System.Drawing.Font('Consolas', 10)
$hashText.Text = '尚未计算指纹。SHA-256 根据完整内容计算，适合核对下载文件或两份副本；大文件需要等待。默认打开只读取属性。'
$check.Controls.Add($hashText)
$status = New-Object System.Windows.Forms.Label
$status.Dock = 'Fill'
$status.Text = '属性是打开时的记录。权限、默认打开方式等其他项目，可在 Windows 右键“属性”中继续查看。'
$layout.Controls.Add($status, 0, 2)
$actions = New-Object System.Windows.Forms.FlowLayoutPanel
$actions.Dock = 'Fill'; $actions.WrapContents = $true
$layout.Controls.Add($actions, 0, 3)
function Add-InspectorButton([string]$text, [scriptblock]$onClick) {
  $button = New-Object System.Windows.Forms.Button
  $button.Text = $text; $button.AutoSize = $true
  $button.Add_Click($onClick)
  $actions.Controls.Add($button)
}
$script:info = $null
function Ensure-Inspection {
  $script:info = Get-Inspection $Path
  return $script:info
}
Add-InspectorButton '复制路径' {
  try { [System.Windows.Forms.Clipboard]::SetText($Path); $status.Text = '已复制完整文件路径。' }
  catch { $status.Text = '复制失败，可以从属性中选中位置后复制。' }
}
Add-InspectorButton '打开所在位置' {
  Start-Process -FilePath (Join-Path $env:WINDIR 'explorer.exe') -ArgumentList ('/select,"{0}"' -f $Path)
}
Add-InspectorButton '计算内容指纹' {
  $window.UseWaitCursor = $true; $status.Text = '正在读取文件内容，大文件可能需要等待…'; $status.Refresh()
  try { $current = Ensure-Inspection; $hashText.Text = 'SHA-256：' + [Environment]::NewLine + $current.sha256; $tabs.SelectedTab = $check; $status.Text = '已计算指纹。它用于内容核对，不是安全认证。' }
  catch { $status.Text = '无法计算指纹：' + $_.Exception.Message }
  finally { $window.UseWaitCursor = $false }
}
Add-InspectorButton '复制内容指纹' {
  $window.UseWaitCursor = $true
  try { $current = Ensure-Inspection; [System.Windows.Forms.Clipboard]::SetText($current.sha256); $status.Text = '已读取并复制当前内容指纹。' }
  catch { $status.Text = '无法读取或复制指纹：' + $_.Exception.Message }
  finally { $window.UseWaitCursor = $false }
}
Add-InspectorButton '对比另一文件' {
  $other = Select-InspectionFile $window '选择另一份文件做内容对比'
  if ($other) {
    $window.UseWaitCursor = $true; $status.Text = '正在读取两份文件的内容…'; $status.Refresh()
    try {
      $first = Ensure-Inspection; $second = Get-Inspection $other
      $status.Text = Compare-Inspection $first $second
      $hashText.Text = $first.name + [Environment]::NewLine + $first.sha256 + [Environment]::NewLine + [Environment]::NewLine + $second.name + [Environment]::NewLine + $second.sha256
      $tabs.SelectedTab = $check
    } catch { $status.Text = '无法完成对比：' + $_.Exception.Message }
    finally { $window.UseWaitCursor = $false }
  }
}
Add-InspectorButton '另存检查结果' {
  $dialog = New-Object System.Windows.Forms.SaveFileDialog
  $dialog.Title = '选择检查结果的保存位置'; $dialog.Filter = '文本文件 (*.txt)|*.txt'
  $dialog.FileName = $item.Name + '.检查.txt'; $dialog.OverwritePrompt = $false
  try {
    if ($dialog.ShowDialog($window) -eq 'OK') {
      $summary = ($rows.GetEnumerator() | ForEach-Object { "$($_.Key)  $($_.Value)" }) -join [Environment]::NewLine
      $summary += [Environment]::NewLine + '完整路径  ' + $Path
      if ($script:info) { $summary += [Environment]::NewLine + 'SHA-256  ' + $script:info.sha256 }
      Export-Inspection $dialog.FileName $summary
      $status.Text = '已保存到 ' + $dialog.FileName
    }
  } catch { $status.Text = '没有保存成功。请选择新的文件名，不会覆盖原文件或已有文件。' }
  finally { $dialog.Dispose() }
}
if ($LegacyCards -and (Test-Path -LiteralPath $LegacyCards -PathType Container)) {
  Add-InspectorButton '管理旧卡片' { Start-Process -FilePath $LegacyCards }
}
try { [void]$window.ShowDialog() }
finally { $window.Dispose() }
