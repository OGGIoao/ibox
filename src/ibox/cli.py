"""命令行入口。

  ibox                      开场屏（交互终端）/ 使用说明（非交互）
  ibox <想做的事>           等同 ibox how <想做的事>
  ibox how <想做的事>       查命令  [-c 复制最佳命令] [-l 列出全部]
  ibox learn [分类] [--due] 按分类学习 / 复习
  ibox card check|list|dir  卡库体检（含七格覆盖）/ 列表 / 自定义卡目录
  ibox tools [install <id>] 扫描本机开发工具：装了什么、缺什么、怎么装
  ibox port <端口号>        查 Windows 本机的 TCP 监听进程
  --platform mac|win       切换命令卡的展示平台
"""
import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from ibox import __version__, cards as cardlib, guard, search, state, tools as toolscan, ui
from ibox.env import (
    PLATFORMS, PLATFORM_LABEL, config_dir, current_platform, ensure_utf8_stdio, open_output_dir,
    query_tcp_listeners, root_records_dir, run_bundled_tool, set_root_records_dir,
    readonly_command, run_readonly_query, run_shell,
    QUERY_DETAILS, pick_query_path, bundled_tool_command,
)

SUBCOMMANDS = ("how", "learn", "card", "port", "tools")

_READONLY_TASKS = {
    "hw-overview": ("查看电脑的基本配置", "读取型号、处理器、内存容量和系统。",
                    "处理器负责执行程序；内存是程序使用的临时工作空间。GiB 是容量单位。这些配置不能单独判断电脑是否卡顿。"),
    "memory": ("查看当前内存占用", "读取内存总量、当前可用量和使用比例。",
               "内存是程序使用的临时工作空间，GiB 是容量单位。这是当前这一刻的记录，不能只凭一次查询判断卡顿原因。"),
    "top-procs": ("查看哪些程序最占内存", "按当前内存占用列出前 8 个程序。",
                  "MiB 是容量单位；进程编号是 Windows 给这次运行分配的编号。占用大不代表程序有故障，也不会自动结束它。"),
    "disk-free": ("查看磁盘剩余空间", "读取磁盘已用与可用容量。",
                  "磁盘保存文件；盘符是 C、D 等字母编号。GiB 是容量单位，1 GiB 为 1024×1024×1024 字节。"),
    "port-owner": ("查看端口占用", "读取指定编号上正在等候 TCP 连接的程序。",
                   "端口号是程序接收连接时用的编号；TCP 是一种网络连接方式。监听地址是等候连接的位置，进程编号是本次运行的编号。未发现监听不代表其他连接方式也空闲。"),
}

_READONLY_HELP = {
    "hw-overview": "前三次 Get-CimInstance 分别读取电脑型号、处理器和系统。后面的对象整理中文字段；除以 1GB 并四舍五入，将内存换算为 GiB；Format-List 逐项显示。",
    "memory": "Get-CimInstance 读取系统的内存数据。乘以 1KB 转成字节，再换算总量、可用量、已用量与比例；Format-List 逐项显示。",
    "top-procs": "Get-Process 读取正在运行的程序。WorkingSet64 是当前占用的物理内存字节数；Sort-Object 从大到小排序，Select-Object 取前 8 项并换算为 MiB；Format-Table 显示表格。",
    "disk-free": "Get-PSDrive 读取磁盘空间；如果指定盘符，只读取那一个磁盘。ForEach-Object 逐个整理磁盘，除以 1GB 换算为 GiB；未读到数据时直接说明，最后显示表格。",
    "port-owner": "第一行 port 是本次明确的端口号。Get-NetTCPConnection 只找正在等候连接的记录；Get-Process 查对应程序，整理地址和运行编号。没找到监听与查询失败分别处理，不会结束程序。",
}


def _local_query_task(question):
    """Conservative routing for built-in read tasks, never for arbitrary shell text."""
    text = question.lower().strip()
    if re.search(r"[;&|`$<>\r\n]", text):
        return None
    for action in re.finditer(r"删除|清理|释放|结束|杀掉|卸载|安装|禁用|重启|关闭|停止|格式化|修改", text):
        if not re.search(r"(?:不要|别|不用|不必|禁止).{0,2}$", text[max(0, action.start()-6):action.start()]):
            return None
    candidates = []
    hardware = bool(re.search(r"(?:电脑|计算机|机器|笔记本|整机).*(?:配置|参数|型号)|硬件信息|硬件配置|系统报告", text))
    if hardware:
        candidates.append(("hw-overview", {}))
    if "内存" in text and re.search(r"占|用了|使用|用量|剩|可用|够|查|看|吃", text) and (
        not hardware or re.search(r"占|用了|使用|用量|剩|可用", text)
    ):
        task = "top-procs" if re.search(r"哪[个些].*(?:程序|进程)|(?:程序|进程).*最|谁.*(?:占|吃)", text) else "memory"
        candidates.append((task, {}))
    if re.search(r"磁盘|硬盘|[a-z]\s*[:：]?\s*盘", text) and re.search(r"剩|空间|容量|可用", text):
        drives = re.findall(r"([a-z])\s*[:：]?\s*盘|\b([a-z]):", text)
        drives = list(dict.fromkeys((a or b).upper() for a, b in drives))
        if len(drives) > 1:
            return None
        candidates.append(("disk-free", {"drive": drives[0] if drives else None}))
    port_value = _port_question_value(question)
    if "端口" in text or (port_value and not text.isdecimal()):
        candidates.append(("port-owner", {"port": int(port_value) if port_value else None}))
    if candidates:
        return candidates[0] if len(candidates) == 1 else None
    # Exact built-in titles/aliases can go straight to their fixed query. A fuzzy
    # search result still waits for the user to select its query action.
    for path in sorted(cardlib.BUILTIN_DIR.glob("*.md")):
        for card in cardlib.parse(path.read_text(encoding="utf-8")):
            if card.id in QUERY_DETAILS and text in {card.id, card.title.lower(), *card.aliases}:
                return card.id, {}
    return None


def _collect_query_parameters(task, params):
    params = dict(params)
    for field in QUERY_DETAILS[task][0]:
        if field == "port":
            while params.get("port") is None or not 1 <= params["port"] <= 65535:
                ui.show_port_help()
                value = input("这次要查哪个端口号？回车取消 > ").strip()
                if not value:
                    return None
                try:
                    params["port"] = _parse_guided_port(value)
                except argparse.ArgumentTypeError:
                    print("请填写 1 到 65535 的编号，或粘贴带端口的本机地址。")
        elif field in ("file", "folder", "repo"):
            while not params.get("path"):
                noun = "文件" if field == "file" else ("Git 仓库文件夹" if field == "repo" else "文件夹")
                value = input("选择" + noun + "：输入 s 打开选择窗口，或粘贴路径；回车取消 > ").strip()
                if not value:
                    return None
                if value.lower() == "s":
                    value = pick_query_path(folder=field != "file")
                    if not value:
                        return None
                chosen = Path(value.strip('"')).expanduser()
                if not (chosen.is_file() if field == "file" else chosen.is_dir()):
                    print("没有找到这个" + noun + "，请重新选择。")
                    continue
                params["path"] = str(chosen.resolve())
        else:
            key = "pattern" if field == "pattern" else "name"
            while not params.get(key):
                prompt = {"pattern": "文件名或类型，例如 *.pdf（全部 PDF）", "name": "命令名，例如 python 或 Get-ChildItem", "model": "本机已有的模型名，例如 bge-m3"}[field]
                value = input(prompt + "；回车取消 > ").strip()
                if not value:
                    return None
                if field != "pattern" and not re.fullmatch(r"[\w][\w.\-:/]*", value):
                    print("只填写一个名称，不带额外参数。")
                    continue
                if any(ch in value for ch in "\x00\r\n"):
                    print("输入不能包含换行或空字符。")
                    continue
                params[key] = value
    return params


def _query_info(task):
    if task in _READONLY_TASKS:
        return _READONLY_TASKS[task]
    card = next(c for p in sorted(cardlib.BUILTIN_DIR.glob("*.md"))
                for c in cardlib.parse(p.read_text(encoding="utf-8")) if c.id == task)
    title = {"services": "查看后台服务状态", "git-branch": "查看 Git 分支", "git-stash": "查看 Git 暂存记录", "git-remote": "查看 Git 远程地址", "download-mark": "查看下载来源标记"}.get(task, card.title)
    return title, "执行本次受支持的查看操作。", QUERY_DETAILS[task][1]


def _run_local_task(task, params, preview_only=False, navigate=False):
    params = _collect_query_parameters(task, params)
    if params is None:
        print("已取消，本次没有运行查询。")
        return "q"
    title, purpose, explanation = _query_info(task)
    while True:
        command = readonly_command(task, **params)
        ui.show_query_command(title, purpose, command, running=not preview_only)
        if preview_only:
            print("按你的要求，本次只展示命令，没有运行。")
        else:
            try:
                output = run_readonly_query(task, **params)
            except RuntimeError as exc:
                print("\n这次查询没有成功。" + str(exc))
            else:
                ui.show_query_result(output, explanation)
        while True:
            print(ui.DIM + " c 复制完整命令  r 重查  d 命令说明  q 返回" + ui.R)
            if QUERY_DETAILS[task][0]:
                print(ui.DIM + " e 更换参数" + ui.R)
            if navigate:
                print(ui.DIM + " n/p 换卡  b/f 回退/前进  t 换平台  / 重搜" + ui.R)
            key = ui.read_key()
            if key in (None, "q", "Q", "esc", "\r", "\n"):
                return "q"
            if navigate and key in ("n", "p", "b", "f", "t", "/", "right", "left", "up", "down", "j", "k"):
                return key
            if key == "c":
                ui.copy_command(command)
            elif key == "d":
                print("前两行让中文正确显示，并在查询报错时停下。")
                print(_READONLY_HELP.get(task, QUERY_DETAILS[task][1]))
                if task not in _READONLY_HELP:
                    print("queryPath 是本次选择的位置，queryName 是名称；读取后整理成清单，不会执行你输入的代码。")
            elif key == "e" and QUERY_DETAILS[task][0]:
                changed = _collect_query_parameters(task, {})
                if changed is not None:
                    params = changed
                    break
            elif key == "r":
                if preview_only:
                    print("本次是只看命令模式；重新输入查询问题后才会自动运行。")
                else:
                    break


def _auto_local_query(question, platform):
    if platform != "win" or current_platform() != "win" or not sys.stdin.isatty() or not sys.stdout.isatty():
        return False
    selected = _local_query_task(question)
    if selected is None:
        return False
    task, params = selected
    preview_only = bool(re.search(r"只看命令|只要命令|不要执行|别执行|不运行|不要运行|怎么写|命令用法", question))
    _run_local_task(task, params, preview_only=preview_only)
    return True


def _run_card_query(task, ctx, navigate=False):
    params = {}
    selected = _local_query_task(ctx.get("query", ""))
    if selected and selected[0] == task:
        params = selected[1]
    return _run_local_task(task, params, navigate=navigate)


def _query_card(card, platform, ctx):
    if (platform == "win" and current_platform() == "win" and card.id in QUERY_DETAILS
            and sys.stdin.isatty() and sys.stdout.isatty() and ctx.get("automatic_cards", True)):
        return _run_card_query(card.id, ctx, navigate=True)
    return None

GUIDE = """ibox %s · 本机排障与命令卡（当前命令卡平台为 %s）

  ibox 磁盘还剩多少           查命令（等同 ibox how …）
  ibox how 磁盘还剩多少 -c     把最佳命令复制到剪贴板
  ibox how -l                 列出全部卡片
  ibox learn                  按分类学习（目录 + 进度）
  ibox learn 网络              过某一类（可只写关键词）
  ibox learn --due            只看该复习的
  ibox card check             卡库体检
  ibox card dir               自定义卡放哪
  ibox tools                  扫描本机开发工具（缺的给出安装命令）

  ibox port 3000              端口查询的兼容快捷入口

  --platform mac|win          看另一个平台的做法
  浏览卡片时：n 下一张 · p 上一张 · c 复制 · r 运行 · t 切换平台 · / 重新搜索 · q 退出
  运行规则：只读命令直接运行；会修改电脑的要键入 y；危险命令只给复制
"""


def _context(platform, use_semantic=False):
    """use_semantic 已不起作用（语义检索移除），保留参数只为兼容旧调用。"""
    cards = cardlib.load_all()
    ctx = {"cards": cards, "platform": platform, "semantic": False,
           "learned": state.load()["learned"], "query": ""}
    if current_platform() == "win":
        ctx["actions"] = {(task, "win"): (
            "查本机端口" if task == "port-owner" else "查看本机结果",
            lambda task=task: _run_card_query(task, ctx)) for task in QUERY_DETAILS}
    ctx["query_card"] = lambda card, platform: _query_card(card, platform, ctx)
    ctx["find_commands"] = lambda question: _find_commands(ctx, question)
    return ctx


def _find_commands(ctx, question):
    """大白话 → 卡片。确定：直接给（只读的会自动跑一遍）；候选：列出来让人选；没有：老实说没有。"""
    ctx["query"] = question
    ctx["automatic_cards"] = False
    lookup = "端口被谁占用" if _port_question_value(question) else question
    result = search.match(ctx["cards"], lookup, ctx["platform"], ctx["learned"])
    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if result.tier == "没有":
        ui.show_miss(question, result.cards)
        search.log_miss(question, ctx["platform"])
        return []
    found = list(result.cards)
    if result.tier == "确定":
        ctx["autorun"] = found[0].id
        return found
    ui.show_candidates(found, question)
    if not interactive:
        print("（非交互终端：下面展示第一项）")
        return found
    choice = input("选编号，回车看第一个，q 取消 > ").strip()
    if choice.lower() == "q":
        return []
    if choice.isdecimal() and 1 <= int(choice) <= len(found):
        picked = found.pop(int(choice) - 1)
        found.insert(0, picked)
        # 只有用户明确选了，才把这句说法记成「学到的」
        state.record_learn(search.normalize(question), picked.id, search.known_words(ctx["cards"]))
    return found


def _visible_categories(cards):
    """工具都没装的包不占分类列表，但卡片照样搜得到。"""
    hidden = [cat for cat in cardlib.categories(cards)
              if all(not toolscan.card_installed(c) for c in cards if c.category == cat)]
    return [cat for cat in cardlib.categories(cards) if cat not in hidden], hidden


def _guided_commands(question="", ctx=None):
    if question and _auto_local_query(question, ctx["platform"] if ctx else "win"):
        return
    ctx = ctx if ctx is not None else _context("win")
    if question:
        found = _find_commands(ctx, question)
        if found:
            print("这条输入进入命令查阅；下面是用法示例，没有自动运行。")
            ui.browse(found, 0, ctx)
        return
    categories, hidden = _visible_categories(ctx["cards"])
    while True:
        print(f"\n{ui.ACCENT}白话查命令{ui.R}")
        print("例如「磁盘还剩多少」「git 撤销上一次提交」「docker 占了多少空间」。")
        for number, category in enumerate(categories, 1):
            print(f"  [{number}] {ui.category_label(category)}")
        if hidden:
            print(f"  {ui.DIM}未安装（仍可搜索）：{'、'.join(hidden)}{ui.R}")
        choice = input("输入问题或分类编号，回车返回 > ").strip()
        if choice in ("", "0"):
            return
        ctx["query"] = ""
        if choice.isdecimal():
            if not 1 <= int(choice) <= len(categories):
                print("请输入上方显示的分类编号。")
                continue
            category = categories[int(choice) - 1]
            ctx["automatic_cards"] = True
            found = [card for card in ctx["cards"] if card.category == category]
        elif category := _match_category(choice, categories):
            ctx["automatic_cards"] = True
            found = [card for card in ctx["cards"] if card.category == category]
        else:
            if _auto_local_query(choice, ctx["platform"]):
                continue
            found = _find_commands(ctx, choice)
        if found:
            ui.browse(found, 0, ctx)


def cmd_how(args, platform):
    ctx = _context(platform)
    cards = ctx["cards"]
    if args.list:
        ui.list_cards(cards)
        return 0
    q = " ".join(args.query).strip()
    if not q:
        if sys.stdin.isatty() and sys.stdout.isatty():
            if platform == "win" and current_platform() == "win":
                _guided_commands(ctx=ctx)
            else:
                ui.opening(ctx)
        else:
            print(GUIDE % (__version__, PLATFORM_LABEL[platform]))
        return 0
    if args.copy and platform == "win" and current_platform() == "win":
        selected = _local_query_task(q)
        if selected is not None:
            task, params = selected
            if sys.stdin.isatty() and sys.stdout.isatty():
                params = _collect_query_parameters(task, params)
                if params is None:
                    return 0
            try:
                command = readonly_command(task, **params)
            except ValueError as exc:
                print("还不能生成完整命令：" + str(exc))
                return 2
            ui.copy_command(command)
            return 0
    if not args.copy and _auto_local_query(q, platform):
        return 0
    found = _find_commands(ctx, q)
    if not found:
        return 1
    if args.copy:
        ui.copy_example(found[0], platform)
        return 0
    ui.browse(found, 0, ctx)
    return 0


def _match_category(want, cats):
    if want in cats:
        return want
    hits = [c for c in cats if want.lower() in (c + " " + ui.category_label(c)).lower()]
    return hits[0] if len(hits) == 1 else None


def cmd_learn(args, platform):
    ctx = _context(platform)
    cards = ctx["cards"]
    cats = cardlib.categories(cards)
    st = state.load()
    if args.due:
        due = set(state.due_for_review(st))
        order = [c for c in cards if c.id in due]
        if not order:
            print("✅ 暂时没有该复习的卡片。")
            return 0
        ui.browse(order, 0, ctx)
        return 0
    if not args.category:
        seen_total = 0
        print("按分类学习（共 %d 张）\n" % len(cards))
        cats, hidden = _visible_categories(cards)
        for i, cat in enumerate(cats, 1):
            ids = [c.id for c in cards if c.category == cat]
            seen = sum(1 for x in ids if st["views"].get(x, {}).get("count"))
            seen_total += seen
            print("  %d. %s %s  %d/%d" % (i, ui.pad(cat, 16), "█" * seen + "·" * (len(ids) - seen), seen, len(ids)))
        if hidden:
            print("  未安装（仍可搜索）：" + "、".join(hidden))
        print("\n  总进度 %d/%d · 看某一类：ibox learn <分类关键词>" % (seen_total, len(cards)))
        return 0
    cat = _match_category(args.category, cats)
    if not cat:
        print("未知分类「%s」；可选：%s" % (args.category, " / ".join(cats)))
        return 1
    ui.browse([c for c in cards if c.category == cat], 0, ctx)
    return 0


def cmd_card(args, platform):
    if args.action == "dir":
        print(cardlib.user_dir())
        print("在这里放 .md 卡片文件即可生效（格式同内置卡；同 id 会覆盖内置卡）。")
        return 0
    cards = cardlib.load_all(merge=args.action == "list")
    if args.action == "list":
        for cat in cardlib.categories(cards):
            print("\n# " + cat)
            for c in cards:
                if c.category == cat:
                    plats = "/".join(p for p in PLATFORMS if c.impl(p))
                    print("  %s %s %s" % (ui.pad(c.id, 16), ui.pad(plats, 8), c.title))
        return 0
    problems = cardlib.validate(cards)
    if problems:
        print("⚠️ 发现 %d 个问题：" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    missing = {p: sum(1 for c in cards if not c.impl(p)) for p in PLATFORMS}
    risks = {r: sum(1 for c in cards if c.risk == r) for r in cardlib.RISKS}
    print("✅ %d 张卡全部合规" % len(cards))
    print("   缺 mac 做法 %d 张 · 缺 win 做法 %d 张" % (missing["mac"], missing["win"]))
    print("   只读 %d · 修改 %d · 危险 %d" % (risks["只读"], risks["修改"], risks["危险"]))
    print("\n七格覆盖（%s）：" % " ".join(cardlib.SLOTS))
    for cat in cardlib.categories(cards):
        own = [c for c in cards if c.category == cat]
        have = {c.slot for c in own}
        row = " ".join(("●" if slot in have else "·") for slot in cardlib.SLOTS)
        print("   %s %s  %d 张" % (ui.pad(cat, 34), row, len(own)))
    return 0


def cmd_tools(args, platform):
    """扫描本机开发工具。安装命令属于「修改」：完整展示，键入 y 才运行，并记进审计日志。"""
    rows = toolscan.scan()
    if args.action == "install":
        row = next((r for r in rows if r[0].id == args.tool), None)
        if row is None:
            print("不认识「%s」。可选：%s" % (args.tool, " ".join(r[0].id for r in rows)))
            return 2
        tool, path, version = row
        hint = tool.win if platform == "win" else tool.mac
        if path:
            print("%s 已经装了（%s %s）。" % (tool.name, path, version))
            return 0
        if not hint:
            print("%s 没有可自动执行的安装命令，请按官方说明安装。" % tool.name)
            return 1
        print("将要运行（修改）：\n  " + hint)
        if current_platform() != platform or not (sys.stdin.isatty() and sys.stdout.isatty()):
            print("非交互终端不会代为安装。请复制上面的命令自己运行。")
            return 1
        if input("键入 y 安装，其他任意键取消 > ").strip().lower() != "y":
            print("已取消，没有安装。")
            return 0
        code, output = run_shell(hint, timeout=900)
        guard.audit("tools:" + tool.id, "修改", hint, code)
        print(output)
        return 0 if code == 0 else 1
    have = [r for r in rows if r[1]]
    print("本机开发工具：已装 %d / 目录 %d\n" % (len(have), len(rows)))
    for tool, path, version in rows:
        mark = ui.ACCENT + "已装" + ui.R if path else ui.DIM + "未装" + ui.R
        print("  %s %s %s %s" % (mark, ui.pad(tool.name, 18), ui.pad(version or ("" if path else "-"), 16), tool.purpose))
    absent = [r[0] for r in rows if not r[1] and (r[0].win if platform == "win" else r[0].mac)]
    if absent:
        print("\n没装的，需要时这样装（属于「修改」，会先确认）：")
        for tool in absent:
            print("  ibox tools install %s   →  %s" % (ui.pad(tool.id, 10), tool.win if platform == "win" else tool.mac))
    print("\n对应工具的卡片标着 [未安装]，仍然搜得到。")
    return 0


def _guided_scan():
    cmd_tools(argparse.Namespace(action=None, tool=None), "win")


def _parse_port(value):
    try:
        port = int(value)
    except ValueError:
        port = 0
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("端口号须为 1 到 65535 的整数")
    return port


def cmd_port(args, _platform):
    if _auto_local_query("查端口 " + str(args.port), "win"):
        return 0
    try:
        listeners = query_tcp_listeners(args.port)
    except RuntimeError as exc:
        print(f"查询失败。{exc}", file=sys.stderr)
        return 1

    if not listeners:
        print(f"本机 TCP 端口 {args.port} 当前没有监听记录。")
    else:
        print(f"本机 TCP 端口 {args.port} · {len(listeners)} 条监听记录")
        for row in listeners:
            name = row["name"] or "进程详情不可用"
            print(f"  {row['address']}  ·  PID {row['pid']}  ·  {name}")
            if row["path"]:
                print(f"    程序路径  {row['path']}")
            elif row["name"]:
                print("    程序路径不可读")
    print("来源  Windows Get-NetTCPConnection（监听） / Get-Process（进程）")
    return 0


def _port_from_question(question):
    """只从明确的端口问题里取一个编号，避免把其他数字当成端口。"""
    match = re.fullmatch(
        r"(?:谁(?:正在|在)?用\s*)?(\d+)(?:\s*(?:被谁占用|被占用了吗|谁在用|有程序在用吗|还在用吗|空了吗))?",
        question.rstrip("？?。！!").strip(),
    )
    if match:
        return match[1]
    if "端口" in question:
        numbers = re.findall(r"(?<![\d.+-])\d+(?![\d.])", question)
        if len(numbers) == 1:
            return numbers[0]
    return ""


def _parse_guided_port(value):
    if value.isdecimal():
        return _parse_port(value)
    try:
        address = urlsplit(value if "://" in value else "//" + value)
        if address.hostname in {"localhost", "127.0.0.1", "::1", "0.0.0.0"} and address.port:
            return address.port
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("请输入 1 到 65535 之间的端口号，或粘贴带端口的本机地址。")


def _port_question_value(question):
    value = _port_from_question(question)
    if value:
        return value
    try:
        return str(_parse_guided_port(question))
    except argparse.ArgumentTypeError:
        return ""


def _guided_port(value=""):
    if not value:
        ui.show_port_help()
    while True:
        if not value:
            value = input("\n端口 > ").strip()
            if not value:
                return
        try:
            port = _parse_guided_port(value)
        except argparse.ArgumentTypeError:
            print("请输入 1 到 65535 之间的端口号，例如 3000，或粘贴 http://localhost:3000。")
            value = ""
            continue

        value = ""
        print(f"正在查本机端口 {port}…", flush=True)
        try:
            listeners = query_tcp_listeners(port)
        except RuntimeError as exc:
            listeners = None
            print("这次查询没有成功。请再试一次。")
            print(f"系统提示  {exc}")
        else:
            if listeners:
                ui.show_port_result(port, listeners)
            else:
                print(f"当前没查到在端口 {port} 等待 TCP 连接的程序。")
                print("可核对端口号，或在程序启动后重查。")

        options = "[1] 换端口"
        if listeners:
            options += "  [2] 详情"
        options += "  [3] 重查  [0] 返回"
        while True:
            choice = input(f"\n{options} > ").strip()
            if choice in ("", "0"):
                return
            if choice == "1":
                break
            if choice == "3":
                value = str(port)
                break
            if choice == "2" and listeners:
                ui.show_port_evidence(listeners)
            else:
                print("请输入上方显示的选项编号。")


def _guided_root_probe():
    print(f"\n{ui.ACCENT}根系探测器{ui.R}")
    print("查看安装记录、自启项目等本机信息。")
    records = root_records_dir()
    while True:
        print(f"\n当前保存位置  {records}")
        print("  [1] 查软件    [2] 保存或对比快照")
        print("  [3] 换目录    [4] 管理保存的结果   [0] 返回")
        choice = input("根系探测器 > ").strip()
        if choice in ("", "0"):
            return
        if choice == "1":
            keyword = input("输入软件名或厂商名，例如 Python（直接回车返回）> ").strip()
            if not keyword:
                return
            if len(keyword) < 2:
                print("请至少输入两个字，再选 1 重试。")
                continue
            _launch_tool("root-probe", Keyword=keyword, RecordsDir=str(records))
            return
        if choice == "2":
            print("快照会记下当时有哪些软件记录，方便与另一次对比。")
            _launch_tool("root-snapshots", RecordsDir=str(records))
            return
        if choice == "3":
            print("例如 D:\\iBox。新报告和快照会放到你选的位置下的 iBox-根系记录 文件夹。")
            value = input("粘贴现有文件夹的位置，或输入「默认」恢复（回车取消）> ").strip().strip('"')
            if not value:
                continue
            if value == "默认":
                records = set_root_records_dir(None)
                continue
            folder = Path(value).expanduser()
            if not folder.is_absolute() or not folder.is_dir():
                print("请使用一个已经存在的完整文件夹位置。")
                continue
            records = set_root_records_dir(folder.resolve())
            print("下次打开会沿用这个位置。原有报告仍在原来的目录。")
            continue
        if choice == "4":
            if records.is_dir():
                print("在打开的文件夹里选中不用的报告或快照，按 Delete 即可删除。")
                open_output_dir(records)
            else:
                print("这个位置还没有报告或快照。")
            continue
        print("请输入上面显示的选项编号。")


def _guided_file_spirit():
    print(f"\n{ui.ACCENT}文件精灵{ui.R}  在打开的窗口选择一个文件。")
    cards = (config_dir() / "tools" / "file-spirit" / "cards").resolve()
    _launch_tool("file-spirit", LegacyCards=str(cards))


def _launch_tool(tool, **arguments):
    title = {"file-spirit": "文件精灵", "root-probe": "根系探测器", "root-snapshots": "软件记录快照"}[tool]
    command = bundled_tool_command(tool, **arguments)
    purpose = "打开文件检查窗口，按需选择文件、对比或另存。" if tool == "file-spirit" else "读取软件记录，产物保存到你选择的记录目录。"
    ui.show_query_command(title, purpose, command, running=False)
    print("\n" + ui.ACCENT + "02  在打开的工具窗口或报告中查看真实结果" + ui.R)
    run_bundled_tool(tool, **arguments)


def _matching_tools(tools, query):
    words = query.casefold().split()
    for command, (number, name, purpose, keywords, _) in tools.items():
        searchable = f"{command} {name} {purpose} {keywords}".casefold()
        if all(word in searchable for word in words):
            yield number, command, name, purpose


def _diagnostics_home():
    tools = {
        "/how": ("1", "白话查命令", "按用途找做法，端口归网络分类", "端口 网络 连接 监听 TCP 内存 磁盘 Git 系统 程序", _guided_commands),
        "/roots": ("2", "根系探测器", "看软件留下的记录", "卸载 自启 安装 快照 残留", _guided_root_probe),
        "/file": ("3", "文件精灵", "看懂文件属性、核对内容", "属性 大小 时间 隐藏 只读 指纹 备份 副本 内容 校验 SHA256", _guided_file_spirit),
        "/scan": ("4", "本机开发工具", "看装了哪些开发工具、缺什么、怎么装", "扫描 工具 安装 版本 git python node docker", _guided_scan),
    }
    shortcuts = {number: command for command, (number, _, _, _, _) in tools.items()}
    map_labels = {command: f"[{number}] {name}" for command, (number, name, _, _, _) in tools.items()}
    view = "input"
    tool_query = ""
    ui.show_home(__version__)
    while True:
        prompt = ">"
        if view == "map":
            ui.show_layer_map(map_labels)
            prompt = "地图 >"
        elif view == "tools":
            ui.show_tools(list(_matching_tools(tools, tool_query)), tool_query)
            prompt = "工具 >"
        choice = input(f"\n{ui.ACCENT}{prompt}{ui.R} ").strip()
        if choice in ("0", "/exit"):
            return
        if not choice:
            view = "tools" if view == "input" else "input"
            tool_query = ""
            continue
        command, _, argument = choice.partition(" ")
        if command in ("/", "/tools"):
            view = "tools"
            tool_query = argument.strip()
            continue
        if choice == "/map":
            view = "map"
            tool_query = ""
            continue
        command = shortcuts.get(choice, command)
        return_view = "tools" if view == "input" else view
        if command in tools:
            _, _, _, _, use_tool = tools[command]
            if command != "/how" and argument:
                print(f"输入 {command} 后按回车，就能看到该工具的指引。")
                continue
            try:
                if command == "/how":
                    use_tool(argument.strip())
                else:
                    use_tool()
            except (OSError, RuntimeError) as exc:
                print(f"无法完成这次操作。{exc}")
            view = return_view
            continue
        if view == "map" and choice.isdecimal():
            print("请输入地图上显示的工具编号。")
            continue
        if command == "/port":
            if not _auto_local_query("查端口 " + argument.strip(), "win"):
                _guided_port(argument.strip())
            view = return_view
        elif view == "tools" and next(_matching_tools(tools, choice), None):
            tool_query = choice
        elif view == "map":
            print("请输入地图上的编号，或直接回车返回。")
        elif next(_matching_tools(tools, choice), None):
            view = "tools"
            tool_query = choice
        else:
            _guided_commands(choice)
            view = return_view


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--platform", choices=PLATFORMS, help="命令卡展示平台（默认当前系统）")

    p = argparse.ArgumentParser(prog="ibox", parents=[common], description="Windows 本机排障与命令卡")
    p.add_argument("--version", action="version", version="ibox " + __version__)
    sub = p.add_subparsers(dest="cmd")

    how = sub.add_parser("how", parents=[common], help="查命令")
    how.add_argument("query", nargs="*")
    how.add_argument("-c", "--copy", action="store_true", help="复制最佳命令")
    how.add_argument("-l", "--list", action="store_true", help="列出全部卡片")
    how.add_argument("--no-ai", action="store_true", help=argparse.SUPPRESS)  # 兼容旧用法，已无作用

    learn = sub.add_parser("learn", parents=[common], help="按分类学习")
    learn.add_argument("category", nargs="?")
    learn.add_argument("--due", action="store_true", help="只看该复习的")

    card = sub.add_parser("card", parents=[common], help="卡库维护")
    card.add_argument("action", choices=("check", "list", "dir"))

    tl = sub.add_parser("tools", parents=[common], help="扫描本机开发工具")
    tl.add_argument("action", nargs="?", choices=("install",))
    tl.add_argument("tool", nargs="?")

    port = sub.add_parser("port", help="查 Windows 本机的 TCP 监听进程")
    port.add_argument("port", metavar="端口号", type=_parse_port)
    return p


def main(argv=None):
    ensure_utf8_stdio()
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv and current_platform() == "win" and sys.stdin.isatty() and sys.stdout.isatty():
        try:
            _diagnostics_home()
        except EOFError:
            print()
        except KeyboardInterrupt:
            print()
            sys.exit(130)
        return
    # 先摘出 --platform（它的值不是查询词），再判断：没写子命令 → 整句当作 how 的查询，
    # 于是 `ibox 端口被谁占用`、`ibox -c 磁盘空间` 都能直接用
    rest, plat = [], []
    it = iter(argv)
    for a in it:
        if a == "--platform":
            plat = ["--platform", next(it, "")]
        elif a.startswith("--platform="):
            plat = [a]
        else:
            rest.append(a)
    if not rest or rest[0] not in SUBCOMMANDS + ("-h", "--help", "--version"):
        rest.insert(0, "how")
    args = build_parser().parse_args(rest + plat)
    platform = args.platform or current_platform()
    handler = {"how": cmd_how, "learn": cmd_learn, "card": cmd_card, "port": cmd_port, "tools": cmd_tools}[args.cmd]
    try:
        sys.exit(handler(args, platform))
    except KeyboardInterrupt:
        print()
        sys.exit(130)
