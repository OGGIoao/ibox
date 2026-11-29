"""终端界面：卡面渲染、交互浏览、开场屏。"""
import os
import shutil
import sys
import unicodedata

from ibox import search, semantic, state
from ibox.cards import first_snippet
from ibox.env import PLATFORM_LABEL, copy_to_clipboard, read_key, QUERY_DETAILS, REFERENCE_REASONS

_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _c(code):
    return "\033[%sm" % code if _COLOR else ""


# One accent throughout the terminal. Keep the user's normal foreground/background.
R, BOLD = _c(0), _c("1")
DIM, BORD = _c("38;2;166;176;190"), _c("38;2;72;82;95")
ACCENT = _c("38;2;155;185;211")
W = 58


def category_label(category):
    return "网络与端口" if category == "网络与远程" else category


def show_tools(tools, query):
    title = f"可用工具 · {query}" if query else "可用工具"
    print(f"\n{ACCENT}{title}{R}")
    for number, command, name, purpose in tools:
        print(f"  [{number}] {pad(name, 12)} {purpose}  {command}")
    if not tools:
        print("  没找到匹配的工具。")
    print("  输编号打开，输关键词查找。/ 看全部，回车返回。")


def show_home(version):
    print(f"\n{ACCENT}   /\\{R}      iBox {version} · 灯下")
    print(f"{ACCENT}  < _>{R}     屏幕底下藏着一个叫「灯下」的世界。")
    print(f"{ACCENT}   \\/{R}      每点一下鼠标，就有一条路亮起。")
    print("\n  说出想做什么，查命令、看参数，核对这台电脑。")
    print("\n  可以问「磁盘还剩多少」，或按回车选工具。")
    print("  配置、内存、磁盘与端口：先看完整命令，再自动只读查询。")
    print("  /tools 查看工具   /map 四层说明   /exit 退出")


def show_layer_map(tool_labels):
    print(f"""
{ACCENT}灯下 · 四层地图{R}

{ACCENT}地表{R}
  桌面上，文件夹像浮岛，右键菜单是岛上的门。
  {tool_labels["/file"]}（看懂文件属性）

{ACCENT}地层{R}
  岛底扎着软件留下的根，后台程序也在这里运转。
  {tool_labels["/roots"]}
  {tool_labels["/how"]}（网络与端口、程序与资源等）

{ACCENT}深层{R}
  深海里一格格的记忆舱，装着文件和内存里的数据。
  {tool_labels["/file"]}（核对文件内容）

{ACCENT}核心{R}
  最深处的光一下一下跳动，像处理器（CPU）在执行指令。

  输入编号打开工具，直接回车返回输入区。""")


def show_port_help():
    print(f"\n{ACCENT}查端口{R}")
    print("从下面任一位置找到程序等待连接时用的编号。")
    print("  浏览器地址栏    http://localhost:3000/ 里的 3000")
    print("  程序启动窗口    127.0.0.1:8080 里的 8080")
    print("  报错或软件设置  「端口被占用」或「监听端口」旁的数字")
    print("填数字或粘贴本机地址。直接回车返回。")


def show_port_result(port, listeners):
    print(f"\n{ACCENT}正在使用端口 {port} 的程序{R}")
    for row in listeners:
        name = row["name"] or "程序名未读到"
        print(f"  {name}  ·  监听地址 {row['address']}  ·  进程编号 {row['pid']}")


def show_port_evidence(listeners):
    print(f"\n{ACCENT}查询详情{R}")
    print("  监听地址       程序在哪里等待连接。")
    print("  进程编号（PID）  Windows 给这次运行分配的编号。")
    print("  程序文件位置   Windows 正在运行的程序文件存在哪儿。")
    for row in listeners:
        path = row["path"] or "这次无法读取，进程可能已退出或受权限限制。"
        print(f"  {row['pid']}  {path}")
    print("  查询来源  Get-NetTCPConnection / Get-Process")


def pad(text, width):
    """按显示宽度补空格（中文占两格），让中英混排的列对齐。"""
    shown = sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)
    return text + " " * max(0, width - shown)


def _bold_code(text, base):
    """把 `命令` 里的命令加粗，一眼看到该敲什么。"""
    parts = text.split("`")
    return "".join(BOLD + p + R + base if i % 2 else p for i, p in enumerate(parts))


def _row(label="", value="", color=""):
    if not label:
        print(BORD + "│" + R)
    else:
        print(BORD + "│ " + R + color + label.ljust(4, "　") + R + "  " + value)


def render(card, platform):
    other = "mac" if platform == "win" else "win"
    print(DIM + category_label(card.category) + R)
    print(BOLD + card.title + R)
    print(card.purpose)
    print("\n" + DIM + "在 %s 上" % PLATFORM_LABEL[platform] + R)
    impl = card.impl(platform)
    if impl:
        source = impl.get("示例") or impl.get("用法", "")
        command = first_snippet(source)
        label = "示例命令 · 按 c 复制" if "`" in source or impl.get("命令") else "做法"
        print(ACCENT + label + R)
        print("\n  " + BOLD + command + R + "\n")
        usage = impl.get("用法", "")
        if first_snippet(usage) != command:
            print(DIM + "参数与用法" + R)
            print("  " + _bold_code(usage, ""))
        # Show notes and additional examples separately, without repeating the first command.
        quoted = "`" + command + "`"
        if quoted in source:
            note = source.partition(quoted)[2].strip().lstrip("→ ")
            if note:
                print(DIM + "示例说明" + R)
                print("  " + _bold_code(note, ""))
        if impl.get("踩坑"):
            print("\n" + DIM + "注意" + R)
            print("  " + _bold_code(impl["踩坑"], ""))
    else:
        print(DIM + "这件事在 %s 上没有对应做法" % PLATFORM_LABEL[platform] + R)
    other_impl = card.impl(other)
    if other_impl:
        print("\n" + DIM + "在 %s 上：%s" % (
            PLATFORM_LABEL[other], _bold_code(other_impl.get("用法", ""), DIM)) + R)
    if card.aliases:
        print(DIM + "其他说法  " + "、".join(card.aliases) + R)
    if platform == "win":
        if card.id in QUERY_DETAILS:
            print(ACCENT + "可查看本机结果；混合功能只运行其中的只读部分。" + R)
        else:
            print(DIM + REFERENCE_REASONS.get(card.id, "这张自定义卡仅供查阅，不会自动运行其中的文字。") + R)
    width = min(W, max(20, shutil.get_terminal_size().columns - 2))
    print(BORD + "─" * width + R)


def copy_example(card, platform):
    impl = card.impl(platform) or {}
    cmd = first_snippet(impl.get("示例") or impl.get("用法", ""))
    if not cmd:
        print("（这张卡在 %s 上没有可复制的命令）" % PLATFORM_LABEL[platform])
        return
    copy_command(cmd)


def copy_command(cmd):
    """Copy exactly the command currently displayed, including all script lines."""
    hint = copy_to_clipboard(cmd)
    if hint:
        print(ACCENT + "已复制" + R + "，%s 粘贴运行：\n   %s" % (hint, cmd))
    else:
        print("（剪贴板不可用，请手动复制）\n   %s" % cmd)


def show_query_command(title, purpose, command, running=True):
    print("\n" + BOLD + title + R)
    print(purpose + "只读取本机信息。")
    print("\n" + ACCENT + "01  这次的完整命令 · Windows PowerShell" + R)
    for line in command.splitlines():
        print("  " + BOLD + line + R)
    if running:
        print("\n" + DIM + "正在只读查询…" + R, flush=True)


def show_query_result(output, explanation):
    print("\n" + ACCENT + "02  本机真实结果" + R)
    print(output)
    print("\n" + DIM + explanation + R)


def list_cards(cards):
    cur = None
    for i, c in enumerate(cards, 1):
        if c.category != cur:
            cur = c.category
            print("\n" + BOLD + category_label(cur) + R)
        print("  %2d. %s" % (i, c.title))


def _menu(action=None):
    if action:
        print(ACCENT + " r " + action[0] + "（查询后回到这张卡）" + R)
    print(DIM + " c 复制命令  n/p 换卡  t 切换平台" + R)
    print(DIM + " b/f 回退/前进  / 重新搜索  q 返回" + R)


def _pause():
    try:
        input(DIM + "（回车继续）" + R)
    except (EOFError, KeyboardInterrupt):
        pass


def browse(order, start, ctx):
    """交互浏览：翻页、回退、复制、切平台、重新搜索（在全部卡片里搜）。"""
    if not order:
        return
    idx, hist, future = start, [], []
    platform = ctx["platform"]
    redraw = True
    while True:
        card = order[idx]
        action = ctx.get("actions", {}).get((card.id, platform))
        handled = False
        if redraw:
            print("\n" + DIM + "〔 %d / %d 〕" % (idx + 1, len(order)) + R)
            state.record_view(card.id)
            query_card = ctx.get("query_card")
            k = query_card(card, platform) if query_card and sys.stdout.isatty() else None
            handled = k is not None
            if not handled:
                render(card, platform)
        if not handled:
            if sys.stdout.isatty():
                _menu(action)
            k = read_key() if sys.stdout.isatty() else None
        if k is None:
            return  # 非交互（管道、脚本）：只展示最佳一张
        if k in ("q", "Q", "esc"):
            return
        redraw = False
        if k in ("n", "j", "right", "down") and idx < len(order) - 1:
            hist.append(idx)
            future.clear()
            idx += 1
            redraw = True
        elif k in ("p", "k", "left", "up") and idx > 0:
            hist.append(idx)
            future.clear()
            idx -= 1
            redraw = True
        elif k == "b" and hist:
            future.append(idx)
            idx = hist.pop()
            redraw = True
        elif k == "f" and future:
            hist.append(idx)
            idx = future.pop()
            redraw = True
        elif k == "c":
            copy_example(card, platform)
            _pause()
        elif k == "t":
            platform = "mac" if platform == "win" else "win"
            redraw = True
        elif k == "r" and action:
            action[1]()
        elif k == "/":
            try:
                q = input("\n重新搜索（说想做的事）：").strip()
            except (EOFError, KeyboardInterrupt):
                return
            if q:
                ctx["query"] = q
                if "find_commands" in ctx:
                    ctx["platform"] = platform
                    found = ctx["find_commands"](q)
                else:
                    found = search.search(ctx["cards"], q, platform, ctx["learned"], ctx["semantic"])
                if found:
                    order, idx, hist, future = found, 0, [], []
                    redraw = True
                else:
                    print("没找到「%s」，保持当前" % q)
                    _pause()


def opening(ctx):
    """无参数进入：开场屏 + 小型 REPL。"""
    cards = ctx["cards"]
    by_id = {c.id: c for c in cards}
    pinned = [c for c in cards if c.pinned][:6]
    while True:
        st = state.load()
        recent = [by_id[i].title for i in st["recent"][:5] if i in by_id]
        due = [by_id[i].title for i in state.due_for_review(st) if i in by_id]
        print(BORD + "╭─ " + R + BOLD + "ibox · 说人话找终端命令" + R + DIM +
              "  （%s 版）" % PLATFORM_LABEL[ctx["platform"]] + R)
        _row()
        print(BORD + "│ " + R + ACCENT + "直接说想做的事：" + R +
              "磁盘还剩多少 · 哪个程序最占内存" + R)
        _row()
        if pinned:
            print(BORD + "│ " + R + ACCENT + "常用" + R)
            for i, c in enumerate(pinned, 1):
                print(BORD + "│   " + R + DIM + str(i) + R + "  " + c.title)
        if recent:
            _row()
            print(BORD + "│ " + R + ACCENT + "最近：" + R + DIM + " · ".join(recent) + R)
        if due:
            print(BORD + "│ " + R + ACCENT + "该复习：" + R + DIM + " · ".join(due) + R)
        if ctx["semantic"] and semantic.available():
            print(BORD + "│ " + R + DIM + "🧠 语义检索已启用（ollama · %s）" % semantic.model() + R)
        print(BORD + "└" + "─" * W + R)
        print(DIM + "输入想做的事回车搜 · 数字选常用 · 直接回车看全部 · q 退出" + R)
        try:
            line = input(BOLD + "ibox> " + R).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if line in ("q", "quit", "exit"):
            return
        if not line:
            list_cards(cards)
            try:
                s = input("\n选序号（回车返回）：").strip()
            except (EOFError, KeyboardInterrupt):
                continue
            if s.isdigit() and 0 < int(s) <= len(cards):
                browse(cards, int(s) - 1, ctx)
            continue
        if line.isdigit():
            n = int(line)
            if 0 < n <= len(pinned):
                browse(pinned, n - 1, ctx)
            continue
        found = search.search(cards, line, ctx["platform"], ctx["learned"], ctx["semantic"])
        if found:
            browse(found, 0, ctx)
        else:
            sug = search.suggest(cards, line)
            print("没找到「%s」。" % line + ("你是不是想找：" + " / ".join(c.title for c in sug) if sug else ""))
            _pause()
