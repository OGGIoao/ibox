"""工具扫描：这台电脑装了哪些开发工具、版本多少、没装的怎么装。

用途有两个：
1. 卡片标注。工具包里的卡写了「工具: git」，没装 git 时卡片标「未安装」，不会被直接运行，
   也不占浏览列表的位置，但搜得到（并告诉你怎么装）。
2. ibox tools。给别人用时先扫一遍本机，列出已装 / 未装，安装命令按「修改」处理：完整展示、键入 y 才执行。

探测只用 PATH 查找（shutil.which）和各工具自己的 --version，不读注册表、不联网。
"""
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from ibox.env import current_platform, which


@dataclass(frozen=True)
class Tool:
    id: str
    name: str
    pack: str  # 对应 data/cards 里的工具包（tool-xxx）
    exes: tuple  # 任一个找得到就算装了
    version: tuple  # 取版本号的参数
    purpose: str
    win: str = ""  # winget 安装命令
    mac: str = ""  # brew 安装命令


CATALOG = (
    Tool("powershell", "Windows PowerShell", "tool-shell", ("powershell",), ("-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"), "系统自带终端"),
    Tool("pwsh", "PowerShell 7", "tool-shell", ("pwsh",), ("--version",), "新版跨平台 PowerShell", "winget install --id Microsoft.PowerShell -e", "brew install powershell"),
    Tool("wt", "Windows Terminal", "tool-shell", ("wt",), (), "多标签终端", "winget install --id Microsoft.WindowsTerminal -e"),
    Tool("winget", "winget", "tool-winget", ("winget",), ("--version",), "命令行装软件", "", ""),
    Tool("git", "Git", "tool-git", ("git",), ("--version",), "版本控制", "winget install --id Git.Git -e", "brew install git"),
    Tool("gh", "GitHub CLI", "tool-git", ("gh",), ("--version",), "在终端操作 GitHub", "winget install --id GitHub.cli -e", "brew install gh"),
    Tool("python", "Python", "tool-python", ("python", "python3"), ("--version",), "Python 解释器", "winget install --id Python.Python.3.13 -e", "brew install python"),
    Tool("uv", "uv", "tool-python", ("uv",), ("--version",), "快速的 Python 包与环境管理", "winget install --id astral-sh.uv -e", "brew install uv"),
    Tool("conda", "Conda", "tool-python", ("conda",), ("--version",), "科学计算环境管理", "winget install --id Anaconda.Miniconda3 -e", "brew install --cask miniconda"),
    Tool("jupyter", "Jupyter", "tool-python", ("jupyter",), ("--version",), "笔记本式编程", "", ""),
    Tool("node", "Node.js", "tool-node", ("node",), ("--version",), "JavaScript 运行时（含 npm、npx）", "winget install --id OpenJS.NodeJS.LTS -e", "brew install node"),
    Tool("bun", "Bun", "tool-node", ("bun",), ("--version",), "快速的 JS 运行时与包管理", "winget install --id Oven-sh.Bun -e", "brew install oven-sh/bun/bun"),
    Tool("docker", "Docker", "tool-container", ("docker",), ("--version",), "容器（含 compose）", "winget install --id Docker.DockerDesktop -e", "brew install --cask docker"),
    Tool("kubectl", "kubectl", "tool-container", ("kubectl",), ("version", "--client"), "Kubernetes 命令行", "winget install --id Kubernetes.kubectl -e", "brew install kubectl"),
    Tool("wsl", "WSL", "tool-container", ("wsl",), ("--version",), "Windows 里的 Linux", "wsl --install", ""),
    Tool("gcc", "GCC", "tool-build", ("gcc",), ("--version",), "C / C++ 编译器", "winget install --id BrechtSanders.WinLibs.POSIX.UCRT -e", "xcode-select --install"),
    Tool("cmake", "CMake", "tool-build", ("cmake",), ("--version",), "跨平台构建配置", "winget install --id Kitware.CMake -e", "brew install cmake"),
    Tool("ninja", "Ninja", "tool-build", ("ninja",), ("--version",), "快速构建执行器", "winget install --id Ninja-build.Ninja -e", "brew install ninja"),
    Tool("dotnet", ".NET SDK", "tool-build", ("dotnet",), ("--list-runtimes",), "C# / .NET 开发（版本为运行时）", "winget install --id Microsoft.DotNet.SDK.8 -e", "brew install --cask dotnet-sdk"),
    Tool("nvidia-smi", "NVIDIA 驱动工具", "tool-gpu", ("nvidia-smi",), ("--query-gpu=driver_version", "--format=csv,noheader"), "N 卡状态（随驱动安装）", "", ""),
    Tool("code", "VS Code", "tool-editor", ("code",), ("--version",), "代码编辑器", "winget install --id Microsoft.VisualStudioCode -e", "brew install --cask visual-studio-code"),
    Tool("cursor", "Cursor", "tool-editor", ("cursor",), ("--version",), "AI 代码编辑器", "winget install --id Anysphere.Cursor -e", "brew install --cask cursor"),
    Tool("claude", "Claude Code", "tool-agent", ("claude",), ("--version",), "终端里的 AI 编程助手", "npm install -g @anthropic-ai/claude-code", "npm install -g @anthropic-ai/claude-code"),
    Tool("codex", "Codex CLI", "tool-agent", ("codex",), ("--version",), "OpenAI 的终端编程助手", "npm install -g @openai/codex", "npm install -g @openai/codex"),
    Tool("sqlite3", "SQLite", "tool-sqlite", ("sqlite3",), ("--version",), "单文件数据库", "winget install --id SQLite.SQLite -e", "brew install sqlite"),
    Tool("ssh", "OpenSSH 客户端", "tool-ssh", ("ssh",), ("-V",), "远程登录与传文件", "Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0", ""),
    Tool("ollama", "Ollama", "tool-ollama", ("ollama",), ("--version",), "本地大模型", "winget install --id Ollama.Ollama -e", "brew install ollama"),
    Tool("tailscale", "Tailscale", "tool-tailscale", ("tailscale",), ("version",), "免公网 IP 组内网", "winget install --id Tailscale.Tailscale -e", "brew install --cask tailscale"),
)

# 卡片「工具」字段里的名字 → 这里的工具（npm、npx 跟着 node 走）
ALIASES = {"npm": "node", "npx": "node", "python3": "python", "py": "python", "pip": "python", "g++": "gcc",
           "ssh-keygen": "ssh", "ssh-add": "ssh", "scp": "ssh", "sftp": "ssh", "uvx": "uv"}


def installed(name):
    """卡片里写的工具名是否找得到。"""
    return bool(which(name))


def card_installed(card):
    return all(installed(t) for t in card.tools)


def install_hint(name):
    tool = next((t for t in CATALOG if t.id == ALIASES.get(name, name)), None)
    if not tool:
        return ""
    return tool.win if current_platform() == "win" else tool.mac


def _version(path, args):
    if not args:
        return ""
    try:
        r = subprocess.run([path, *args], capture_output=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=8, env=dict(os.environ, WSL_UTF8="1"))
    except (OSError, subprocess.TimeoutExpired):
        return ""
    text = (r.stdout or r.stderr or "").strip()
    m = re.search(r"\d+(\.\d+)+[\w.\-+]*", text)
    return m.group(0) if m else text.splitlines()[0][:40] if text else ""


def scan(with_versions=True):
    """返回 [(Tool, 路径或 None, 版本)]，按目录顺序。版本并行读取，单个最多等 8 秒。"""
    rows = []
    for tool in CATALOG:
        path = next((which(e) for e in tool.exes if which(e)), None)
        rows.append([tool, path, ""])
    if with_versions:
        with ThreadPoolExecutor(8) as ex:
            futures = {i: ex.submit(_version, row[1], row[0].version) for i, row in enumerate(rows) if row[1]}
            for i, f in futures.items():
                rows[i][2] = f.result()
    return [tuple(r) for r in rows]
