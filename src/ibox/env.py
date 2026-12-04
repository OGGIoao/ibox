"""运行环境：当前平台、配置目录、UTF-8 输出、系统查询、剪贴板、按键读取。

所有「mac 和 Windows 不一样」的系统交互都收在这里，其余模块不判断 sys.platform。
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

PLATFORMS = ("mac", "win")
PLATFORM_LABEL = {"mac": "macOS", "win": "Windows"}
_BUNDLED_SCRIPTS = {
    "file-spirit": "file-spirit/src/Inspect-File.ps1",
    "root-probe": "root-probe/src/Probe.ps1",
    "root-snapshots": "root-probe/src/Snapshot.ps1",
}

_RUN_TOOL_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$env:PSModulePath = Join-Path $PSHOME 'Modules'
$arguments = @{}
$values = ConvertFrom-Json -InputObject $env:IBOX_TOOL_ARGUMENTS
foreach ($property in $values.PSObject.Properties) {
    $arguments[$property.Name] = $property.Value
}
& $env:IBOX_TOOL_SCRIPT @arguments
"""

_TCP_LISTENERS_SCRIPT = r"""
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$ErrorActionPreference = 'Stop'
$port = [uint16]$env:IBOX_QUERY_TCP_PORT
try {
    $listeners = @(Get-NetTCPConnection -LocalPort $port -State Listen)
} catch {
    if ($_.FullyQualifiedErrorId -ne 'CmdletizationQuery_NotFound,Get-NetTCPConnection') {
        throw
    }
    $listeners = @()
}

$results = @(
    foreach ($listener in $listeners) {
        $name = $null
        $path = $null
        try {
            $process = Get-Process -Id $listener.OwningProcess
            $name = $process.ProcessName
            $path = $process.Path
        } catch {
            # Keep the listener and any process fields already read.
        }
        [pscustomobject]@{
            address = $listener.LocalAddress
            pid = $listener.OwningProcess
            name = $name
            path = $path
        }
    }
)
ConvertTo-Json -InputObject $results -Compress
"""

# (required inputs, plain explanation). Names are shared by every navigation path.
QUERY_DETAILS = {
    "arch": ((), "AMD64 表示常见的 Intel/AMD 64 位架构；ARM64 是另一类处理器架构。"),
    "cpu-model": ((), "处理器负责执行程序。这里读取型号，不据此判断温度或实际性能。"),
    "hw-overview": ((), "处理器执行程序，内存是临时工作空间；GiB 是容量单位。系统读到的容量可能略低于标称容量。"),
    "memory": ((), "内存是临时工作空间，GiB 是容量单位；这是当前快照，不能只凭一次记录诊断卡顿。"),
    "top-procs": ((), "MiB 是容量单位；进程编号是本次运行的编号。这里按当前内存占用排序，不会结束程序。"),
    "disk-io": ((), "KiB/s 表示每秒读写的数据量；这是当前活动，不是磁盘的最高速度。"),
    "os-version": ((), "系统名称、版本和构建号用来区分 Windows 的具体版本。"),
    "uptime": ((), "快速启动可能使关机再开机不重置这段时长；它不等于今天实际使用的时间。"),
    "list-procs": ((), "进程是正在运行的一次程序；同一软件可能有多个进程。MiB 是容量单位。"),
    "services": ((), "服务是后台运行的系统组件；本次仅查看状态和启动方式，不启动、停止或修改自启。"),
    "list-files": (("folder",), "包含隐藏项目，最多显示前 100 项，不修改文件。"),
    "volumes": ((), "分区是系统划出的存储空间；GiB 是容量单位。空盘符可能是系统保留分区。"),
    "file-info": (("file",), "文件大小用字节表示；创建、修改时间分别说明文件何时建立和更新。"),
    "disk-free": ((), "盘符是 C、D 等字母编号。GiB 是容量单位，1 GiB 为 1024×1024×1024 字节。"),
    "folder-size": (("folder",), "比较所选目录的直接子文件夹；扫描较慢时可超时，跳过的项目会说明，不能视为完整总量。"),
    "find-files": (("folder", "pattern"), "只在所选目录搜索，最多显示前 100 个结果；星号代表任意文字，例如 *.pdf。"),
    "download-mark": (("file",), "本次只查看下载来源标记，不解除它；没有标记也不代表文件一定安全。"),
    "show-path": ((), "PATH 是终端寻找命令时依次查看的文件夹列表，本次不修改它。"),
    "what-is-cmd": (("name",), "别名是命令的短名；函数和 cmdlet 是终端内的功能，Application 是外部程序。"),
    "cmd-path": (("name",), "列出当前 PowerShell 能找到的命令位置，不会执行该命令。"),
    "syntax-check": ((), "只解析 Windows PowerShell 配置文件的语法，不执行其中的内容。"),
    "view-profile": ((), "配置文件在打开 Windows PowerShell 时使用；本次只读取，最多显示前 120 行。"),
    "git-status": (("repo",), "Git 仓库保存项目改动历史；这里只查看已修改和未跟踪文件，不暂存或提交。"),
    "git-log": (("repo",), "提交是已保存的一次历史记录；这里只显示最近 10 条。"),
    "git-branch": (("repo",), "分支代表一条改动线；本次只列出，不新建或切换。"),
    "git-stash": (("repo",), "暂存记录保存临时收起的改动；本次只列出，不收起或恢复文件。"),
    "git-diff": (("repo",), "差异展示尚未暂存的具体变化，正文最多显示前 120 行，不运行外部差异工具。"),
    "git-remote": (("repo",), "这里只查看仓库登记的远程地址，不克隆、下载或修改地址。"),
    "port-owner": (("port",), "端口是接收连接的编号；TCP 是一种网络连接方式。未发现监听不能代表其他方式或之后也空闲。"),
    "tailscale": ((), "这里只查看已安装 Tailscale 的连接状态，不登录、连接或修改网络。"),
    "ollama-list": ((), "列出本机 Ollama 服务已有的模型，不下载或加载模型。"),
    "ollama-ps": ((), "查看本机 Ollama 已加载的模型，不新建推理请求。"),
    "ollama-show": (("model",), "读取本机已有模型的结构和参数说明，不运行或下载模型。"),
}

def query_capability(task):
    return "query" if task in QUERY_DETAILS else "reference"


def _ps_literal(value):
    if not isinstance(value, str) or any(ch in value for ch in "\x00\r\n"):
        raise ValueError("参数不能包含换行或空字符。")
    return "'" + value.replace("'", "''") + "'"


def current_platform():
    """卡片按 mac / win 两种实现组织；Linux 与 mac 同属 POSIX shell，暂用 mac 实现。"""
    return "win" if sys.platform == "win32" else "mac"


def _windows_powershell():
    system_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    return str(system_root / "System32/WindowsPowerShell/v1.0/powershell.exe")


def run_bundled_tool(tool, **arguments):
    """运行随 iBox 分发的脚本，输入作为参数传入固定脚本。"""
    if current_platform() != "win":
        raise RuntimeError("这件工具目前在 Windows 上使用。")
    command = bundled_tool_command(tool, **arguments)
    try:
        subprocess.run(
            [_windows_powershell(), "-NoProfile", "-STA", "-ExecutionPolicy", "RemoteSigned", "-Command", command],
            check=True,
        )
    except OSError as exc:
        raise RuntimeError("无法启动 Windows PowerShell。") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("工具未完成。可以查看上面的提示后再试。") from exc


def bundled_tool_command(tool, **arguments):
    script = Path(__file__).resolve().parent / "data" / "tools" / _BUNDLED_SCRIPTS[tool]
    if not script.is_file():
        raise RuntimeError("安装包里缺少这件工具的文件，请重新安装 iBox。")
    if set(arguments) - {"Keyword", "RecordsDir", "LegacyCards"}:
        raise ValueError("不支持的工具参数。")
    params = " ".join("-" + key + " " + _ps_literal(str(value)) for key, value in arguments.items())
    return "$ErrorActionPreference = 'Stop'\n$env:PSModulePath = Join-Path $PSHOME 'Modules'\n& " + _ps_literal(str(script)) + " " + params


def pick_query_path(folder=False):
    if current_platform() != "win":
        return ""
    dialog = "FolderBrowserDialog" if folder else "OpenFileDialog"
    property_name = "SelectedPath" if folder else "FileName"
    command = "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); Add-Type -AssemblyName System.Windows.Forms; "
    command += "$dialog=New-Object System.Windows.Forms." + dialog
    command += "; if ($dialog.ShowDialog() -eq 'OK') { $dialog." + property_name + " }; $dialog.Dispose()"
    result = subprocess.run([_windows_powershell(), "-NoProfile", "-STA", "-Command", command],
                            capture_output=True, encoding="utf-8", check=True)
    return result.stdout.strip()


def query_tcp_listeners(port):
    """读取 Windows 本机指定端口的 TCP 监听记录和可用的进程详情。"""
    if current_platform() != "win":
        raise RuntimeError("本机端口查询目前仅支持 Windows。")
    try:
        result = subprocess.run(
            [_windows_powershell(), "-NoProfile", "-NonInteractive", "-Command", _TCP_LISTENERS_SCRIPT],
            env=dict(os.environ, IBOX_QUERY_TCP_PORT=str(port)),
            stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace",
            timeout=15, check=True,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Windows 查询超时，请稍后重试。") from exc
    except OSError as exc:
        raise RuntimeError("无法启动 Windows PowerShell。") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("Windows 无法读取 TCP 监听信息。") from exc
    try:
        listeners = json.loads(result.stdout)
    except ValueError as exc:
        raise RuntimeError("无法读取 Windows 返回的查询结果。") from exc
    if not isinstance(listeners, list):
        raise RuntimeError("Windows 返回的查询结果格式有误。")
    return listeners


def readonly_command(task, port=None, drive=None, path=None, name=None, pattern=None):
    """Only fixed local read operations; this exact text is displayed and executed."""
    prefix = "[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)\n$ErrorActionPreference = 'Stop'\n"
    scripts = {
        "hw-overview": """$computer = Get-CimInstance Win32_ComputerSystem
$cpu = Get-CimInstance Win32_Processor
$system = Get-CimInstance Win32_OperatingSystem
[pscustomobject]@{
    '电脑型号' = $computer.Model
    '处理器' = ($cpu.Name -join '、')
    '内存 GiB' = if ($null -eq $computer.TotalPhysicalMemory) {
        '未读到'
    } else {
        [math]::Round($computer.TotalPhysicalMemory / 1GB, 1)
    }
    '系统' = $system.Caption
} | Format-List""",
        "memory": """$memory = Get-CimInstance Win32_OperatingSystem
$total = $memory.TotalVisibleMemorySize * 1KB
$available = $memory.FreePhysicalMemory * 1KB
if ($total -le 0) { throw '未能读取内存总量' }
[pscustomobject]@{
    '内存总量 GiB' = [math]::Round($total / 1GB, 1)
    '当前可用 GiB' = [math]::Round($available / 1GB, 1)
    '当前已用 GiB' = [math]::Round(($total - $available) / 1GB, 1)
    '当前已用比例' = ([math]::Round(($total - $available) / $total * 100, 1)).ToString() + '%'
} | Format-List""",
        "top-procs": """Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 8 `
    @{Name='程序'; Expression={$_.ProcessName}}, `
    @{Name='进程编号'; Expression={$_.Id}}, `
    @{Name='当前占用 MiB'; Expression={[math]::Round($_.WorkingSet64 / 1MB, 1)}} | Format-Table -AutoSize""",
    }
    extra = {
        "arch": "[pscustomobject]@{'处理器架构'=$env:PROCESSOR_ARCHITECTURE; '64位系统'=[Environment]::Is64BitOperatingSystem} | Format-List",
        "cpu-model": "Get-CimInstance Win32_Processor | Select-Object @{n='处理器型号';e={$_.Name}}, @{n='核心数';e={$_.NumberOfCores}}, @{n='逻辑处理器数';e={$_.NumberOfLogicalProcessors}} | Format-List",
        "disk-io": "Get-CimInstance Win32_PerfFormattedData_PerfDisk_PhysicalDisk -Filter \"Name='_Total'\" | Select-Object @{n='读取 KiB/s';e={[math]::Round($_.DiskReadBytesPerSec/1KB,1)}}, @{n='写入 KiB/s';e={[math]::Round($_.DiskWriteBytesPerSec/1KB,1)}} | Format-List",
        "os-version": "Get-CimInstance Win32_OperatingSystem | Select-Object @{n='系统';e={$_.Caption}}, @{n='版本';e={$_.Version}}, @{n='构建号';e={$_.BuildNumber}} | Format-List",
        "uptime": "$boot=(Get-CimInstance Win32_OperatingSystem).LastBootUpTime\n$span=(Get-Date)-$boot\n[pscustomobject]@{'上次启动'=$boot; '距今时长'=('{0}天 {1}小时 {2}分钟' -f $span.Days,$span.Hours,$span.Minutes)} | Format-List",
        "list-procs": "Get-Process | Sort-Object ProcessName | Select-Object @{n='程序';e={$_.ProcessName}}, @{n='进程编号';e={$_.Id}}, @{n='占用 MiB';e={[math]::Round($_.WorkingSet64/1MB,1)}} | Format-Table -AutoSize",
        "services": "Get-CimInstance Win32_Service | Sort-Object Name | Select-Object @{n='服务名';e={$_.Name}}, @{n='显示名称';e={$_.DisplayName}}, @{n='当前状态';e={$_.State}}, @{n='启动方式';e={$_.StartMode}} | Format-Table -AutoSize",
        "volumes": "Get-Volume | Select-Object @{n='盘符';e={$_.DriveLetter}}, @{n='名称';e={$_.FileSystemLabel}}, @{n='文件系统';e={$_.FileSystem}}, @{n='容量 GiB';e={[math]::Round($_.Size/1GB,1)}}, @{n='可用 GiB';e={[math]::Round($_.SizeRemaining/1GB,1)}} | Format-Table -AutoSize",
        "show-path": "$env:PATH -split ';' | Where-Object { $_ }",
        "what-is-cmd": "$found=@(Get-Command -Name $queryName -ErrorAction SilentlyContinue)\nif (!$found) { '当前 PowerShell 没有找到这个命令。' } else { $found | Select-Object Name,CommandType,Source,Definition | Format-List }",
        "cmd-path": "$found=@(Get-Command -Name $queryName -All -ErrorAction SilentlyContinue)\nif (!$found) { '当前 PowerShell 没有找到这个命令。' } else { $found | Select-Object Name,CommandType,Source,Path | Format-List }",
        "file-info": "Get-Item -LiteralPath $queryPath | Select-Object @{n='文件';e={$_.FullName}}, @{n='字节数';e={$_.Length}}, @{n='创建时间';e={$_.CreationTime}}, @{n='修改时间';e={$_.LastWriteTime}}, @{n='属性';e={$_.Attributes}} | Format-List",
        "list-files": "$items=@(Get-ChildItem -LiteralPath $queryPath -Force)\n$items | Select-Object -First 100 Name,Length,LastWriteTime,Mode | Format-Table -AutoSize\nif (!$items.Count) { '此文件夹没有项目。' }\nif ($items.Count -gt 100) { '这里只显示前 100 项，另有 ' + ($items.Count-100) + ' 项。' }",
        "find-files": "$scanErrors=@()\n$items=@(Get-ChildItem -LiteralPath $queryPath -Recurse -File -Filter $queryPattern -ErrorAction SilentlyContinue -ErrorVariable +scanErrors | Select-Object -First 101)\n$items | Select-Object -First 100 FullName,Length | Format-Table -AutoSize\nif (!$items.Count) { '在本次可读取的范围内没有找到匹配文件。' }\nif ($items.Count -gt 100) { '这里只显示前 100 个结果，搜索已提前结束。' }\nif ($scanErrors.Count) { '有 '+$scanErrors.Count+' 项读取失败，搜索范围不完整。' }",
        "folder-size": """$scanErrors=@()
$rows=@(Get-ChildItem -LiteralPath $queryPath -Directory | Where-Object { !($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } | ForEach-Object {
    $files=@(Get-ChildItem -LiteralPath $_.FullName -Recurse -File -ErrorAction SilentlyContinue -ErrorVariable +scanErrors)
    [pscustomobject]@{'文件夹'=$_.FullName; '占用 MiB'=[math]::Round(($files | Measure-Object Length -Sum).Sum/1MB,1); '文件数'=$files.Count}
})
$rows | Sort-Object '占用 MiB' -Descending | Select-Object -First 10 | Format-Table -AutoSize
if (!$rows.Count) { '所选位置没有可统计的直接子文件夹。' }
'仅比较直接子文件夹，所选位置自身的散落文件不计入；最多显示前 10 项。'
if ($scanErrors.Count) { '有 '+$scanErrors.Count+' 项读取失败，上述不是完整总量。' }""",
        "download-mark": """$streams=@(Get-Item -LiteralPath $queryPath -Stream *)
if ($streams | Where-Object Stream -eq 'Zone.Identifier') {
    Get-Content -LiteralPath $queryPath -Stream Zone.Identifier
} else { '这个文件没有找到下载来源标记；这不等于文件一定安全。' }""",
        "syntax-check": """if (!$queryPath) { $queryPath=$PROFILE }
if (!(Test-Path -LiteralPath $queryPath)) { '配置文件尚不存在：'+$queryPath } else {
    $parseErrors=$null; $parseTokens=$null
    [System.Management.Automation.Language.Parser]::ParseFile($queryPath,[ref]$parseTokens,[ref]$parseErrors) | Out-Null
    if ($parseErrors.Count) { $parseErrors | Select-Object Message,@{n='行号';e={$_.Extent.StartLineNumber}} | Format-Table -AutoSize }
    else { '本次语法检查未发现错误；文件没有执行。' }
}""",
        "view-profile": "if (!$queryPath) { $queryPath=$PROFILE }\nif (Test-Path -LiteralPath $queryPath) { '文件：'+$queryPath; Get-Content -LiteralPath $queryPath -TotalCount 120 } else { '配置文件尚不存在：'+$queryPath }",
    }
    if task in QUERY_DETAILS:
        inputs = QUERY_DETAILS[task][0]
        if any(field in inputs for field in ("folder", "file", "repo")) and not path:
            raise ValueError("请先选择要查询的文件或文件夹。")
        if any(field in inputs for field in ("name", "model")):
            if not isinstance(name, str) or not re.fullmatch(r"[\w][\w.\-:/]*", name):
                raise ValueError("请填写单个命令名或模型名，不带额外参数。")
            prefix += "$queryName = " + _ps_literal(name) + "\n"
        if "pattern" in inputs and not pattern:
            raise ValueError("请先填写要查找的文件名或类型。")
    if path is not None:
        prefix += "$queryPath = " + _ps_literal(path) + "\n"
    if pattern is not None:
        prefix += "$queryPattern = " + _ps_literal(pattern) + "\n"
    if task.startswith("git-") and task in QUERY_DETAILS:
        flags = {
            "git-status": "status --short", "git-log": "log --oneline -10", "git-branch": "branch --list",
            "git-stash": "stash list", "git-diff": "diff --no-ext-diff --no-textconv --no-color", "git-remote": "remote -v",
        }
        prefix += "$env:GIT_OPTIONAL_LOCKS = '0'\n"
        body = "$lines=@(& git.exe -c core.fsmonitor=false -c core.quotePath=false --no-pager -C $queryPath " + flags[task] + ")\nif ($LASTEXITCODE -ne 0) { throw 'Git 未能读取这个仓库，请确认选择的位置。' }\nif ($lines.Count) { $lines | Select-Object -First 120; if ($lines.Count -gt 120) { '这里只显示前 120 行。' } } else { '本次查询没有对应记录。' }"
    elif task.startswith("ollama-") and task in QUERY_DETAILS:
        prefix += "$env:OLLAMA_HOST = '127.0.0.1:11434'\n"
        verb = {"ollama-list": "list", "ollama-ps": "ps", "ollama-show": "show $queryName"}[task]
        body = "& ollama.exe " + verb + "\nif ($LASTEXITCODE -ne 0) { throw '未能读取本机 Ollama 服务，请确认服务和模型是否已存在。' }"
    elif task == "tailscale":
        body = "& tailscale.exe status\nif ($LASTEXITCODE -ne 0) { throw '未能读取本机 Tailscale 状态。' }"
    elif task in extra:
        body = extra[task]
    elif task == "disk-free":
        if drive is not None and (not isinstance(drive, str) or not re.fullmatch(r"[A-Z]", drive)):
            raise ValueError("盘符需要是单个英文字母，例如 C。")
        selector = " -Name '" + drive + "'" if drive else ""
        body = """Get-PSDrive -PSProvider FileSystem%s | ForEach-Object {
    [pscustomobject]@{
        '磁盘' = $_.Root
        '已用 GiB' = if ($null -eq $_.Used) { '未读到' } else { [math]::Round($_.Used / 1GB, 1) }
        '可用 GiB' = if ($null -eq $_.Free) { '未读到' } else { [math]::Round($_.Free / 1GB, 1) }
    }
} | Format-Table -AutoSize""" % selector
    elif task == "port-owner":
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("端口号须为 1 到 65535 的整数。")
        body = """$port = %d
try {
    $listeners = @(Get-NetTCPConnection -LocalPort $port -State Listen)
} catch {
    if ($_.FullyQualifiedErrorId -ne 'CmdletizationQuery_NotFound,Get-NetTCPConnection') { throw }
    $listeners = @()
}
if ($listeners.Count -eq 0) {
    "本次未发现端口 $port 等待 TCP 连接的程序。"
} else {
    $listeners | ForEach-Object {
        $program = Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue
        [pscustomobject]@{
            '端口' = $port
            '程序' = if ($program) { $program.ProcessName } else { '未读到' }
            '监听地址' = $_.LocalAddress
            '进程编号' = $_.OwningProcess
            '程序位置' = if ($program.Path) { $program.Path } else { '未读到' }
        }
    } | Format-List
}""" % port
    elif task in scripts:
        body = scripts[task]
    else:
        raise ValueError("这项任务还没有自动查询命令。")
    return prefix + body


def run_readonly_query(task, port=None, drive=None, path=None, name=None, pattern=None):
    if current_platform() != "win":
        raise RuntimeError("自动查询目前仅支持 Windows 本机。")
    command = readonly_command(task, port=port, drive=drive, path=path, name=name, pattern=pattern)
    dependency = "git" if task.startswith("git-") else ("ollama" if task.startswith("ollama-") else ("tailscale" if task == "tailscale" else None))
    if dependency and not shutil.which(dependency):
        raise RuntimeError("这项查询需要本机已有的 " + dependency + "，当前没有找到；本次没有运行，也没有安装软件。")
    try:
        result = subprocess.run(
            [_windows_powershell(), "-NoProfile", "-NonInteractive", "-Command", command],
            stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace",
            timeout=20, check=True,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("查询超过 20 秒还没有完成，可稍后重查。") from exc
    except OSError as exc:
        raise RuntimeError("无法启动 Windows PowerShell。") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("Windows 未能完成查询，没有取得本次结果。") from exc
    output = result.stdout.strip()
    if not output:
        raise RuntimeError("Windows 没有返回可显示的信息，不能据此判断本机状态。")
    return output


_RUN_ENV = {"GIT_PAGER": "cat", "PAGER": "cat", "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0",
            "NO_COLOR": "1", "TERM": "dumb", "PYTHONIOENCODING": "utf-8", "CLICOLOR": "0",
            "WSL_UTF8": "1"}  # wsl.exe 默认输出 UTF-16，会显示成 N A M E


def run_shell(command, timeout=20):
    """运行一条已经过 guard 闸门的命令，返回 (退出码, 输出)。

    Windows 用系统自带的 Windows PowerShell 5.1（-NoProfile，不受个人配置影响）；
    其他系统用 /bin/sh。标准输入接空设备、关掉分页器和颜色，避免命令停下来等人。
    """
    env = dict(os.environ, **_RUN_ENV)
    if current_platform() == "win":
        script = ("[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)\n"
                  "$OutputEncoding = [Console]::OutputEncoding\n" + command +
                  "\n$ibox_ok = $?; if ($LASTEXITCODE) { exit $LASTEXITCODE }; if (-not $ibox_ok) { exit 1 }")
        args = [_windows_powershell(), "-NoProfile", "-NonInteractive", "-Command", script]
    else:
        args = ["/bin/sh", "-c", command]
    try:
        result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
                                errors="replace", timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return 124, "超过 %d 秒还没有结束，已经停止。" % timeout
    except OSError as exc:
        return 127, "无法启动终端：%s" % exc
    output = result.stdout.rstrip()
    if result.stderr.strip():
        output = (output + "\n" if output else "") + result.stderr.rstrip()
    return result.returncode, output


def which(name):
    """工具探测：找得到返回完整路径，否则 None。结果按进程缓存。"""
    if name not in _WHICH:
        _WHICH[name] = shutil.which(name)
    return _WHICH[name]


_WHICH = {}


def config_dir():
    """用户数据目录：状态、向量缓存、自定义卡。IBOX_HOME 可覆盖（测试用）。"""
    return Path(os.environ.get("IBOX_HOME") or Path.home() / ".config" / "ibox")


def root_records_dir():
    home = (config_dir() / "tools" / "root-probe").resolve()
    try:
        selected = (home / "records-location.txt").read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        selected = ""
    return Path(selected) if Path(selected).is_absolute() else home / "records"


def set_root_records_dir(folder):
    home = (config_dir() / "tools" / "root-probe").resolve()
    home.mkdir(parents=True, exist_ok=True)
    selected = folder / "iBox-根系记录" if folder else home / "records"
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=home, delete=False) as file:
        temporary = Path(file.name)
        file.write(str(selected))
    try:
        temporary.replace(home / "records-location.txt")
    finally:
        temporary.unlink(missing_ok=True)
    return selected


def open_output_dir(folder):
    """在资源管理器中打开产物目录，由用户选择要保留或删除的文件。"""
    os.startfile(str(folder))


def ensure_utf8_stdio():
    """Windows 旧代码页（cp936 / cp1252）或输出被重定向时，中文会乱码甚至崩溃。"""
    for stream in (sys.stdout, sys.stderr):
        encoding = (getattr(stream, "encoding", "") or "").lower().replace("-", "")
        if encoding != "utf8" and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def copy_to_clipboard(text):
    """写剪贴板，成功返回粘贴快捷键提示，失败返回 None。"""
    if sys.platform == "darwin":
        args, hint = ["pbcopy"], "⌘V"
    elif sys.platform == "win32":
        args, hint = ["powershell", "-NoProfile", "-Command", "$input | Set-Clipboard"], "Ctrl+V"
    elif shutil.which("wl-copy"):
        args, hint = ["wl-copy"], "Ctrl+Shift+V"
    elif shutil.which("xclip"):
        args, hint = ["xclip", "-selection", "clipboard"], "Ctrl+Shift+V"
    else:
        return None
    try:
        subprocess.run(args, input=text, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return hint


def _read_key_windows():
    import msvcrt

    ch = msvcrt.getch()
    if ch in (b"\x00", b"\xe0"):  # 方向键是双字节：前缀 + 键码
        return {b"H": "up", b"P": "down", b"K": "left", b"M": "right"}.get(msvcrt.getch(), "esc")
    if ch == b"\x03":
        raise KeyboardInterrupt
    if ch == b"\x1b":
        return "esc"
    return ch.decode("utf-8", "ignore") or None


def _read_key_posix():
    import termios
    import tty

    fd = sys.stdin.fileno()
    try:
        old = termios.tcgetattr(fd)
    except termios.error:
        return None
    try:
        tty.setraw(fd)
        c = sys.stdin.read(1)
        if c == "\x1b":
            if sys.stdin.read(1) == "[":
                return {"C": "right", "D": "left", "A": "up", "B": "down"}.get(sys.stdin.read(1), "esc")
            return "esc"
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    if c == "\x03":
        raise KeyboardInterrupt
    return c


def read_key():
    """读一个按键（含方向键）；非交互终端返回 None，调用方据此退出交互循环。"""
    if not sys.stdin.isatty():
        return None
    return _read_key_windows() if sys.platform == "win32" else _read_key_posix()
