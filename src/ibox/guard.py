"""安全护栏：一条命令能不能由 ibox 代为运行，怎么运行。

三道闸，从严到宽：

1. 风险下限。不信卡片自己写的「风险」，而是从命令文本再算一遍：
   认识的只读命令才算只读；不认识的程序一律按「修改」；删除、强推、格式化、清空日志
   这类按「危险」。卡片声明与下限取更严的那个（测试要求内置卡声明 ≥ 下限）。
2. 运行闸。
   - 只读：内置卡、没有 <占位符>、不会进入交互或持续输出 → 可以直接运行。
   - 修改：完整展示将要执行的命令，用户键入 y 才运行；非交互终端永不运行。
   - 危险：只给复制，并先展示「撤销／备份」一步。ibox 不代为执行。
   - 用户自定义卡：不论写了什么风险，都只给复制。
3. 审计。每次真正运行都记一行到 <配置目录>/runs.jsonl：时间、卡、风险、命令、退出码。

这里只做判断；真正的进程启动在 env.run_shell（系统差异只写在 env.py）。
"""
import json
import re
import time

from ibox.env import config_dir, run_shell

RANK = {"只读": 0, "修改": 1, "危险": 2}

# ---- 危险：一旦执行就难以挽回，或影响整台机器 --------------------------------------
_DANGER = [
    r"\bremove-item\b[^|;]*\s-(recurse|r)\b", r"\b(rm|del|erase|ri|rd|rmdir)\b[^|;]*\s-(recurse|r)\b",
    r"\brm\s+-\w*r\w*f|\brm\s+-\w*f\w*r", r"\b(rd|rmdir)\b[^|;]*\s/s\b", r"\b(del|erase)\b[^|;]*\s/[sq]\b",
    r"(?<![-\w])format(-volume|\.com)?\s+[a-z]:", r"\bdiskpart\b", r"\b(clear|initialize)-disk\b",
    r"\breg(\.exe)?\s+delete\b", r"\bremove-item(property)?\b[^|;]*\b(hklm|hkcu|registry::)",
    r"\bgit\b[^|;]*\breset\b[^|;]*--hard", r"\bgit\b[^|;]*\bclean\b[^|;]*\s-\w*f",
    r"\bgit\b[^|;]*\bpush\b[^|;]*(--force|\s-f\b|\s\+\w)", r"\bgit\b[^|;]*\bbranch\b[^|;]*\s-D\b",
    r"\bgit\b[^|;]*\bstash\s+(drop|clear)\b", r"\bgit\b[^|;]*\bfilter-(branch|repo)\b",
    r"\bgit\b[^|;]*\bcheckout\s+(--\s|\.\s*$)", r"\bgit\b[^|;]*\brestore\b(?![^|;]*--staged)",
    r"\bdocker\b[^|;]*\bprune\b", r"\bdocker\b[^|;]*\b(rm|rmi)\b[^|;]*\s-f\b", r"\bdocker\b[^|;]*\bvolume\s+rm\b",
    r"\bdocker\b[^|;]*\bdown\b[^|;]*(\s-v\b|--volumes)", r"\bkubectl\b[^|;]*\bdelete\b",
    r"\bwsl\b[^|;]*--unregister", r"\bconda\b[^|;]*\bremove\b[^|;]*--all", r"\bconda\s+env\s+remove\b",
    r"\bbcdedit\b[^|;]*/(set|delete|deletevalue)\b", r"\b(stop|restart)-computer\b", r"(?<![-\w])shutdown(\.exe)?\s",
    r"\bvssadmin\b[^|;]*\bdelete\b", r"\bcipher\b[^|;]*\s/w", r"\btakeown\b", r"\bicacls\b[^|;]*\s/(reset|setowner)\b",
    r"\bnetsh\b[^|;]*\breset\b", r"\bwevtutil\s+(cl|clear-log)\b", r"\bclear-eventlog\b",
    r"\bpnputil\b[^|;]*(/delete-driver|\s-d\s)", r"\bfsutil\b[^|;]*\b(setzerodata|setvaliddata|deletejournal)\b",
    r"\bsc(\.exe)?\s+delete\b", r"\bschtasks\b[^|;]*\s/delete\b", r"\bremove-appxpackage\b",
    r"\bset-executionpolicy\b[^|;]*\b(unrestricted|bypass)\b", r"\bset-mppreference\b[^|;]*\bdisable",
    r"\bnvidia-smi\b[^|;]*\s(-pl|--power-limit|-r|--gpu-reset|-ac|-lgc|-pm)\b",
    r"\bgh\b[^|;]*\b(repo|release)\s+delete\b", r"\bsqlite3\b[^|;]*\b(drop|delete|update)\b",
    r"\bdism\b[^|;]*/(remove-|disable-)", r"\buninstall-windowsfeature\b", r"\bdisable-computerrestore\b",
    r"\bnpm\b[^|;]*\bcache\s+clean\b", r"\bpip\b[^|;]*\bcache\s+purge\b", r"\buv\s+cache\s+clean\b",
    r"\bollama\s+rm\b", r"\bwinget\s+uninstall\b", r"\bnpm\b[^|;]*\b(uninstall|rm|remove)\s+-g\b",
]
_DANGER_CASE = [r"\bgit\b[^|;]*\bbranch\b[^|;]*\s-D\b"]  # -D 与 -d 只差大小写

# ---- 认识的只读写法 ----------------------------------------------------------------
# PowerShell 动词：这些动词的 cmdlet 只读；其余动词（Set/New/Remove/Stop/Start…）都算修改
_READ_VERBS = {"get", "select", "sort", "where", "format", "measure", "test", "resolve", "compare",
               "convertto", "convertfrom", "group", "join", "split", "foreach", "write", "find", "show"}
_READ_OUT = {"out-string", "out-host", "out-null", "out-gridview"}
_CMDLET_RE = re.compile(r"(?<![\w$.\\/-])([A-Za-z]+)-([A-Za-z][A-Za-z0-9]*)\b")
_PS_VERBS = _READ_VERBS | {
    "add", "clear", "close", "copy", "enter", "exit", "hide", "lock", "move", "new", "open", "optimize",
    "pop", "push", "redo", "remove", "rename", "reset", "resize", "search", "set", "skip", "step",
    "switch", "undo", "unlock", "watch", "connect", "disconnect", "read", "receive", "send", "edit",
    "expand", "compress", "import", "export", "initialize", "limit", "merge", "mount", "dismount",
    "publish", "unpublish", "restore", "backup", "save", "sync", "unblock", "block", "grant", "revoke",
    "install", "uninstall", "register", "unregister", "enable", "disable", "start", "stop", "restart",
    "suspend", "resume", "invoke", "wait", "debug", "update", "repair", "use", "out", "protect",
    "unprotect", "checkpoint", "complete", "confirm", "deny", "approve", "assert", "request", "submit",
    "trace", "ping", "deploy", "build",
}
# 只读别名／内建（Windows PowerShell 5.1 下的含义）
_READ_WORDS = {
    "ls", "dir", "gci", "gc", "cat", "type", "gi", "gp", "gcm", "gps", "ps", "gsv", "sls", "select",
    "sort", "where", "ft", "fl", "fw", "measure", "foreach", "%", "?", "echo", "write", "pwd", "gl",
    "cd", "sl", "chdir", "history", "h", "ghy", "cls", "clear", "gdr", "gm", "gwmi", "diff", "compare",
    "whoami", "hostname", "systeminfo", "tasklist", "where.exe", "driverquery", "getmac", "ver",
    "nslookup", "tracert", "pathping", "netstat", "arp", "route", "ping", "help", "man", "tree",
    "findstr", "fc", "chcp", "vol",
}
# 外部程序：只有这些子命令／参数组合算只读，别的写法都按修改
_EXE_READ = {
    "git": r"^(status|log|diff|show|blame|reflog|shortlog|describe|rev-parse|ls-files|ls-remote|grep|"
           r"check-ignore|count-objects|show-ref|cat-file|version|--version|help|"
           r"branch(\s+(-a|-r|-v|-vv|--list|--show-current|--merged|--no-merged|--contains\s+\S+))*\s*$|"
           r"remote(\s+-v|\s+show\s+\S+|\s+get-url\s+\S+)?\s*$|tag(\s+(-l|--list|-n)\b.*)?$|"
           r"config\s+(--list|-l|--get|--show-origin|--global\s+(--list|-l|--get)|--system\s+(--list|-l))|"
           r"stash\s+(list|show)|worktree\s+list|-c\s+core\.fsmonitor=false\s+.*\b(status|log|diff)\b)",
    "gh": r"^(--version|version|status|auth\s+status|(pr|issue|run|release|repo|workflow|gist)\s+(list|view|status|diff|checks)\b|config\s+(list|get)\b|extension\s+list)",
    "docker": r"^(version|info|--version|ps|images|inspect|history|top|port|diff|"
              r"logs(?!.*(\s-f\b|--follow))|stats\s+--no-stream|system\s+df|"
              r"(container|image|volume|network|context|builder)\s+(ls|list|inspect)|"
              r"compose\s+(ps|ls|config|images|version)|search)\b",
    "kubectl": r"^(get|describe|version|explain|api-resources|api-versions|cluster-info|top|"
               r"config\s+(view|get-contexts|current-context|get-clusters)|logs(?!.*(\s-f\b|--follow))|auth\s+can-i)\b(?!.*(\s-w\b|--watch))",
    "wsl": r"^(-l|--list|--status|--version|-v)\b(?!.*--(install|unregister|shutdown|terminate|set))",
    "conda": r"^(info|list|--version|-V|env\s+list|config\s+--show|search|doctor)\b",
    "pip": r"^(list|show|freeze|check|--version|-V|config\s+list|cache\s+(dir|list|info)|debug|inspect|index\s+versions)\b",
    "pip3": r"^(list|show|freeze|--version)\b",
    "python": r"^(--version|-V|-VV)\s*$|^-m\s+(pip\s+(list|show|freeze|check|--version|config\s+list(\s+-v)?|cache\s+(dir|info|list))|site\s*$|sysconfig\s*$)",
    "py": r"^(--version|-V|-0p|-0|--list|--list-paths)\s*$|^-m\s+pip\s+(list|show|--version)",
    "uv": r"^(--version|version|self\s+version|python\s+(list|find|dir)|tool\s+(list|dir)|cache\s+dir|pip\s+(list|show|freeze|tree|check))\b",
    "npm": r"^(-v|--version|ls|list|ll|la|outdated|view|info|show|explain|why|root|prefix|config\s+(get|list|ls)|get|bin|search|ping|doctor|audit(?!\s+fix)|help)\b",
    "node": r"^(-v|--version|-p\s+process\.(version|versions|arch|platform|execPath)|-e\s+\"?console\.log\(process\.(version|versions|arch|execPath)\)\"?)\s*$",
    "npx": r"^(--version|-v)\s*$",
    "bun": r"^(--version|-v|--revision|pm\s+(ls|bin|cache)|outdated)\b",
    "code": r"^(--version|-v|--list-extensions|--status|--locate-shell-integration-path)\b",
    "cursor": r"^(--version|-v|--list-extensions|--status)\b",
    "dotnet": r"^(--info|--version|--list-sdks|--list-runtimes|nuget\s+locals\s+all\s+--list|workload\s+list|sdk\s+check|tool\s+list)\b",
    "gcc": r"^(--version|-v|-dumpmachine|-dumpversion|-print-search-dirs|-print-prog-name\S*|-xc?\s.*-E\s.*-v)",
    "g++": r"^(--version|-v|-dumpmachine|-dumpversion|-print-search-dirs)",
    "cmake": r"^(--version|--help|--system-information|-E\s+capabilities|--build\s+\S+\s+--target\s+help)\b",
    "ninja": r"^(--version|-t\s+(targets|query|commands|deps|graph|inputs))",
    "nvidia-smi": r"^($|-L\b|-q\b|--query-gpu=|--query-compute-apps=|--help-query|topo\s+-m|-i\s+\d+\s+-q|--list-gpus)",
    "jupyter": r"^(--version|--paths|--runtime-dir|--data-dir|--config-dir|kernelspec\s+list|notebook\s+list|server\s+list|lab\s+paths|labextension\s+list|troubleshoot)\b",
    "claude": r"^(--version|-v|mcp\s+list|config\s+(list|get))\b",
    "codex": r"^(--version|-V)\b",
    "sqlite3": r"(^|\s)-readonly\b|^(--version|-version)\b",
    "winget": r"^(list|search|show|--version|-v|--info|source\s+list|settings\s+export|features)\b",
    "netsh": r"^(?!.*\b(set|add|delete|reset|import|dump\s.*>)\b).*\bshow\b",
    "reg": r"^query\b",
    "icacls": r"^\S+(\s+/(t|c|q|l))*\s*$|^\"[^\"]+\"(\s+/(t|c|q|l))*\s*$",
    "schtasks": r"^/query\b",
    "wevtutil": r"^(qe|query-events|el|enum-logs|gl|get-log|gli|get-log-info|ep|enum-publishers|gp|get-publisher)\b",
    "certutil": r"^(-hashfile|-dump\b|-store\s+(-user\s+)?\S+\s*$|-verify\b|-?\?)",
    "pnputil": r"^(/enum-\w+|-e\b)",
    "sfc": r"^/verifyonly\b|^/verifyfile=",
    "dism": r"^/online\s+(/get-\w+|/cleanup-image\s+/(checkhealth|scanhealth|analyzecomponentstore))|^/get-\w+",
    "fsutil": r"^(fsinfo|volume\s+diskfree|file\s+(queryfileid|queryfilenamebyid|queryextents|queryallocranges|queryvaliddata|layout|queryoptimizemetadata)|hardlink\s+list|behavior\s+query|reparsepoint\s+query|sparse\s+queryflag|usn\s+queryjournal|8dot3name\s+query|dirty\s+query)\b",
    "ipconfig": r"^($|/all\b|/displaydns\b)",
    "powercfg": r"^(/l|/list|/q|/query|/getactivescheme|/a|/availablesleepstates|/requests|/lastwake|/devicequery\s+\S+)\b",
    "ssh": r"^(-V|-G\s+\S+)\s*$",
    "ssh-keygen": r"^(-l|-lf|-F|-B)\b",
    "ssh-add": r"^(-l|-L)\s*$",
    "tailscale": r"^(status|ip|version|netcheck|whois|dns\s+status|exit-node\s+list)\b",
    "ollama": r"^(list|ls|ps|show|--version|-v)\b",
    "curl": r"^(-I|--head|-s\s+-I|-sI|-sS?\s+-o\s+(NUL|/dev/null)\s+-w|--version|-V)\b",
    "curl.exe": r"^(-I|--head|-sI|-sS?\s+-o\s+(NUL|/dev/null)\s+-w|--version|-V)\b",
    "wt": r"^$(?!)",  # 打开新窗口：算修改
    "sc.exe": r"^(query|queryex|qc|qdescription|qfailure|qtriggerinfo|sdshow|getdisplayname|getkeyname)\b",
    "openfiles": r"^/query\b", "w32tm": r"^/query\b", "manage-bde": r"^-status\b",
    "bcdedit": r"^(/enum|/v)\b", "net": r"^(user\s*$|user\s+\S+\s*$|localgroup(\s+\S+)?\s*$|share\s*$|session\s*$|use\s*$|start\s*$|accounts\s*$|config\s+(workstation|server)\s*$|statistics\b)",
    "quser": r".*", "query": r"^(user|session|process)\b", "cmdkey": r"^/list\b",
    "vssadmin": r"^list\b", "wmic": r"^\S+\s+(get|list)\b", "auditpol": r"^/get\b",
    "gpresult": r"^/(r|scope)\b", "secedit": r"^$(?!)", "sigcheck": r".*",
    "where": r".*", "chkdsk": r"^[a-z]:\s*$", "tar": r"^(-t|-tf|-tvf|--list|-tzf)\b", "7z": r"^l\b",
    "rg": r".*", "fd": r".*", "jq": r".*", "less": r".*",
}
_ALIASES = {"curl": "curl", "iwr": "invoke-webrequest", "irm": "invoke-restmethod", "wget": "invoke-webrequest"}

# 会进入交互界面、长时间占住终端或持续刷新输出：只能复制到自己的终端里运行
_INTERACTIVE = [
    r"^\s*(ssh|sftp|telnet|ftp|python|py|python3|node|bun|ipython|sqlite3|claude|codex|wsl|powershell|pwsh|cmd)(\.exe)?\s*$",
    r"^\s*(ssh|sftp|telnet)\s+(?!-V|-G)", r"^\s*sqlite3\s+(?!-)\S+\s*$", r"^\s*wsl(\.exe)?\s+(-d\s+\S+|~)\s*$",
    r"\bjupyter\s+(notebook|lab|console|qtconsole)\s*$", r"\bollama\s+(run|serve)\b", r"^\s*(claude|codex)(\.exe)?\b(?!\s+(--version|-v|-V|mcp\s+list|update))",
    r"\bdocker\b.*\b(run|exec)\b.*\s-\w*i\w*t|\bdocker\b.*\b(stats)\b(?!.*--no-stream)", r"\b(logs|tail)\b.*(\s-f\b|--follow)",
    r"\bkubectl\b.*(\s-w\b|--watch|port-forward|\bexec\b.*-it|\battach\b)", r"\bnvidia-smi\b.*(\s-l\s|\s-lms\s|dmon|pmon)",
    r"\bping\b.*\s-t\b", r"\bget-counter\b.*-continuous", r"\bget-content\b.*\s-wait\b", r"\b(gc|cat|type)\b.*\s-wait\b",
    r"\bread-host\b", r"\bwait-\w+", r"\bget-credential\b", r"\bout-gridview\b", r"\bstart-process\b",
    r"\b(code|cursor)\s+(\.|[^-]\S*)\s*$", r"^\s*wt(\.exe)?\b", r"\bnotepad\b", r"\bexplorer(\.exe)?\b", r"\bstart\s+\S",
    r"\bmsinfo32\b", r"\btaskmgr\b", r"\bresmon\b", r"\bperfmon\b", r"\beventvwr\b", r"\bservices\.msc\b",
    r"\bgit\b.*\b(rebase\s+-i|add\s+-[ip]|commit(?!.*\s-m\s))\b", r"\bgh\b.*\b(auth\s+login|pr\s+create(?!.*--fill|.*--title))",
    r"^\s*(top|htop|btop|watch|less|more|vim?|nano)\b", r"\|\s*(more|less)\s*$",
]

_PLACEHOLDER = re.compile(r"<[^<>\s][^<>]*>")
_SEGMENT_SPLIT = re.compile(r"\|\||&&|[|;]|\n")
_METHOD_WRITE = re.compile(r"::(set|delete|create|write|append|move|copy|kill|start|replace|encrypt|decrypt)\w*\s*\(|"
                           r"\.(delete|kill|moveto|copyto|create|writealltext|appendalltext|setvalue|setaccesscontrol|close)\s*\(", re.I)
_REDIRECT = re.compile(r"(?<![\d&\-=])>>?\s*(?!\s*\$null|&)")


def _first_word(segment):
    s = segment.strip().lstrip("&(").strip()
    s = re.sub(r"^\.\s+", "", s)
    if not s:
        return "", ""
    if s[0] in "'\"":
        q = s[0]
        end = s.find(q, 1)
        word, rest = s[1:end if end > 0 else None], s[end + 1:] if end > 0 else ""
    else:
        word, _, rest = s.partition(" ")
    word = word.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return word, rest.strip()


_MUTATING_WORDS = {"rm", "del", "erase", "rd", "rmdir", "ri", "mv", "move", "mi", "cp", "copy", "cpi", "ren", "rni",
                   "ni", "mkdir", "md", "sc", "ac", "clc", "kill", "spps", "saps", "start", "r", "iex", "sal", "si",
                   "sp", "set", "setx", "taskkill", "robocopy", "xcopy", "msiexec", "regsvr32", "rundll32"}


def _segment_floor(segment, strict=True):
    """一段命令的最低风险。strict=False 用于 { } 脚本块和哈希表里：不认识的写法放过，
    但认识的修改类命令照样拦住（整段文本另有一次 cmdlet 动词扫描兜底）。"""
    s = segment.strip()
    if not s or s.startswith("#"):
        return 0
    if re.match(r"^\$[\w:]+(\.\w+)*\s*=(?!=)", s):  # 变量赋值：只在这次子进程里生效
        return _segment_floor(s.split("=", 1)[1], strict)
    if re.match(r"^[\w.]+\s*=", s) and not strict:
        return 0  # 哈希表里的 键=值
    if s.startswith(("$", "[", "@", "(", "'", '"', "-", "!")) or s[0].isdigit():
        return 0  # 纯表达式
    word, rest = _first_word(s)
    base = word[:-4] if word.endswith(".exe") else word
    if word in _ALIASES:
        if re.search(r"-o(utfile)?\b|\s-O\b", rest, re.I):
            return 1
        return 0 if word != "curl" or not rest.startswith("-") or re.match(_EXE_READ["curl"], rest) else 1
    if base in _EXE_READ:
        return 0 if re.search(_EXE_READ[base], rest, re.I) else 1
    if word in _MUTATING_WORDS or base in _MUTATING_WORDS:
        return 1
    if word in _READ_WORDS or base in _READ_WORDS:
        return 0
    m = re.match(r"^([a-z]+)-([a-z0-9]+)$", word)
    if m and m.group(1) in _PS_VERBS:
        if word in _READ_OUT or m.group(1) in _READ_VERBS:
            return 0
        if word in ("invoke-webrequest", "invoke-restmethod") and not re.search(r"-outfile|-method\s+(post|put|delete|patch)", rest, re.I):
            return 0
        return 1
    return 1 if strict else 0  # 不认识的程序：按修改


def _split_blocks(text):
    """去掉引号里的字面量后，把顶层命令和 { } 里的内容分开。"""
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", "''", text)
    blocks = []
    while True:
        m = re.search(r"\{([^{}]*)\}", bare)
        if not m:
            return bare, blocks
        blocks.append(m.group(1))
        bare = bare[:m.start()] + " ''" + bare[m.end():]


def risk_floor(command):
    """命令文本本身意味着的最低风险：只读 / 修改 / 危险。"""
    text = _PLACEHOLDER.sub("X", command or "")  # <文件> 这类占位符不是重定向
    low = text.lower()
    if any(re.search(p, low) for p in _DANGER) or any(re.search(p, text) for p in _DANGER_CASE):
        return "危险"
    top, blocks = _split_blocks(text)
    level = 0
    if _METHOD_WRITE.search(text) or _REDIRECT.search(top):
        level = 1
    for m in _CMDLET_RE.finditer(text):
        verb, noun = m.group(1).lower(), m.group(2).lower()
        name = verb + "-" + noun
        if verb in _PS_VERBS and verb not in _READ_VERBS and name not in _READ_OUT:
            if name in ("invoke-webrequest", "invoke-restmethod") and not re.search(r"-outfile|-method\s+(post|put|delete|patch)", text, re.I):
                continue
            level = 1
    for seg in _SEGMENT_SPLIT.split(top):
        level = max(level, _segment_floor(seg))
    for block in blocks:
        for seg in _SEGMENT_SPLIT.split(block):
            level = max(level, _segment_floor(seg, strict=False))
    return ("只读", "修改", "危险")[level]


def effective_risk(card, command):
    declared = card.risk if card.builtin else "修改"
    floor = risk_floor(command)
    return declared if RANK[declared] >= RANK[floor] else floor


def interactive(command):
    """逐段判断（引号里的文字不算），避免 `where.exe claude` 被当成启动 claude。"""
    top, blocks = _split_blocks(_PLACEHOLDER.sub("X", command or ""))
    segments = [seg for seg in _SEGMENT_SPLIT.split(top) if seg.strip()]
    return any(re.search(p, seg, re.I) for p in _INTERACTIVE for seg in segments)


def placeholders(command):
    return _PLACEHOLDER.findall(command or "")


def verdict(card, command, installed=True):
    """返回 (方式, 原因)。方式：run 直接运行 / confirm 键入 y 后运行 / copy 只给复制。"""
    if not command:
        return "copy", "这张卡没有可执行的命令。"
    if not card.builtin:
        return "copy", "自定义卡的命令不由 ibox 代为运行，请复制到终端。"
    if not installed:
        return "copy", "需要的工具没有安装，装好后再运行。"
    holes = placeholders(command)
    if holes:
        return "copy", "命令里有 %s 要换成你的值，复制后改好再运行。" % "、".join(holes)
    if interactive(command):
        return "copy", "这条命令会进入交互界面或持续输出，请复制到自己的终端运行。"
    risk = effective_risk(card, command)
    if risk == "只读":
        return "run", "只读：只看不改。"
    if risk == "修改":
        return "confirm", "会修改电脑上的东西，键入 y 才运行。"
    return "copy", "危险：可能删除数据或影响整台电脑，ibox 只给复制。先做上面的撤销／备份准备。"


def audit(card_id, risk, command, code):
    try:
        path = config_dir() / "runs.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "card": card_id, "risk": risk,
                                "command": command, "exit": code}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def execute(card, command, confirmed=False):
    """按闸门运行；返回 (退出码, 输出)。不满足闸门时抛 PermissionError，不会静默放行。"""
    mode, reason = verdict(card, command)
    if mode == "copy" or (mode == "confirm" and not confirmed):
        raise PermissionError(reason)
    risk = effective_risk(card, command)
    code, output = run_shell(command, timeout=20 if risk == "只读" else 120)
    audit(card.id, risk, command, code)
    return code, output
