param([Parameter(Mandatory=$true)][string]$OutputDir)
$ErrorActionPreference = 'Stop'
$OutputDir = [IO.Path]::GetFullPath($OutputDir)
[void][IO.Directory]::CreateDirectory($OutputDir)
$sourceDir = Join-Path (Split-Path $PSScriptRoot -Parent) 'src/ibox/data/tools/file-spirit/src'
$copyDir = Join-Path $OutputDir 'inspector-src'
[void][IO.Directory]::CreateDirectory($copyDir)
Copy-Item -LiteralPath (Join-Path $sourceDir 'Summon-FileSpirit.ps1') -Destination $copyDir
$fixture = Join-Path $OutputDir "属性 测试 A'B.txt"
[IO.File]::WriteAllText($fixture, 'iBox property fixture', [Text.Encoding]::UTF8)
$source = [IO.File]::ReadAllText((Join-Path $sourceDir 'Inspect-File.ps1'), [Text.Encoding]::UTF8)
$index = $source.LastIndexOf('try { [void]$window.ShowDialog() }')
if ($index -lt 0) { throw 'Cannot find the modal entry to replace for offscreen verification.' }
$tail = @'
function Assert-Inspector($condition, [string]$message) { if (!$condition) { throw $message } }
Assert-Inspector ($null -eq $script:info) 'Opening must not hash file content.'
Assert-Inspector ($grid.Rows.Count -eq 15) 'All property fields must be present.'
Assert-Inspector ($rows['只读'] -eq '否') 'Fixture should not be read-only.'
Assert-Inspector ($rows['磁盘分配空间'] -ne '未读取') 'Allocation should be readable for this local fixture.'
$window.StartPosition = 'Manual'; $window.Location = New-Object Drawing.Point(-20000,-20000)
$window.ShowInTaskbar = $false
$window.Show(); [Windows.Forms.Application]::DoEvents()
$grid.CurrentCell = $grid.Rows[3].Cells[0]
[Windows.Forms.Application]::DoEvents()
Assert-Inspector ($explain.Text -like '文件大小*') 'Selecting a property did not update its explanation.'
$bitmap = New-Object Drawing.Bitmap($window.Width,$window.Height)
$window.DrawToBitmap($bitmap, (New-Object Drawing.Rectangle(0,0,$window.Width,$window.Height)))
$bitmap.Save((Join-Path (Split-Path $Path -Parent) 'file-properties-window.png'),[Drawing.Imaging.ImageFormat]::Png)
$bitmap.Dispose()
$first = Get-Inspection $Path
$same = Join-Path (Split-Path $Path -Parent) '相同副本.txt'
$different = Join-Path (Split-Path $Path -Parent) '不同副本.txt'
[IO.File]::WriteAllBytes($same,[IO.File]::ReadAllBytes($Path))
[IO.File]::WriteAllText($different,'different content',[Text.Encoding]::UTF8)
Assert-Inspector ((Compare-Inspection $first (Get-Inspection $same)) -like '内容一致*') 'Same content comparison failed.'
Assert-Inspector ((Compare-Inspection $first (Get-Inspection $different)) -like '内容不一致*') 'Different content comparison failed.'
Assert-Inspector ((Get-Inspection $Path).sha256 -eq $first.sha256) 'Inspection changed file content.'
$export = Join-Path (Split-Path $Path -Parent) 'chosen-result.txt'
Export-Inspection $export 'fixture result'
$refused = $false
try { Export-Inspection $Path 'must not overwrite' } catch { $refused = $true }
Assert-Inspector $refused 'Original file overwrite was not refused.'
Assert-Inspector ((Get-Inspection $Path).sha256 -eq $first.sha256) 'Export changed original content.'
$report = @{ propertyRows=$grid.Rows.Count; startupHashComputed=$false; sameAndDifferentCompared=$true; originalPreserved=$true; exportPath=$export; allocation=$rows['磁盘分配空间']; explanation=$explain.Text }
$report | ConvertTo-Json | Set-Content -LiteralPath (Join-Path (Split-Path $Path -Parent) 'file-inspector-check.json') -Encoding UTF8
$window.Close(); $window.Dispose()
'Native inspector property, rendering, comparison, export and preservation checks passed.'
'@
$testScript = Join-Path $copyDir 'Inspect-File.ps1'
[IO.File]::WriteAllText($testScript, $source.Substring(0,$index) + $tail, (New-Object Text.UTF8Encoding $true))
& $testScript -Path $fixture
