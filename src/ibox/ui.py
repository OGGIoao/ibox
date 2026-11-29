"""终端界面：卡面渲染、交互浏览、开场屏。"""
import os
import sys
import unicodedata

from ibox import search, semantic, state
from ibox.cards import first_snippet
from ibox.env import PLATFORM_LABEL, copy_to_clipboard, read_key

_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def _c(code):
    return "\033[%sm" % code if _COLOR else ""


R, BOLD, DIM, BORD = _c(0), _c("1"), _c("2"), _c("90")
CYAN, GREEN, YELLOW, MAG, RED, BLUE = (_c(x) for x in ("1;36", "1;32", "1;33", "1;35", "1;31", "1;34"))
ACCENT = _c("33")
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
    print("  /tools 查看工具   /map 四层说明   /exit 退出")


def show_layer_map(tool_labels):
    print(f"""
{ACCENT}灯下 · 四层地图{R}

{ACCENT}地表{R}
  桌面上，文件夹像浮岛，右键菜单是岛上的门。
  {tool_labels["/file"]}（查看文件信息）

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
    print(BORD + "╭─ " + R + BOLD + card.title + R + BORD + " " + "─" * max(6, W - 2 * len(card.title)) + R)
    _row()
    _row("用途", card.purpose, CYAN)
    _row()
    impl = card.impl(platform)
    print(BORD + "│ " + R + BLUE + "▌在 %s 上" % PLATFORM_LABEL[platform] + R)
    if impl:
        if impl.get("命令"):
            _row("命令", impl["命令"], GREEN)
        _row("用法", _bold_code(impl.get("用法", ""), ""), GREEN)
        if impl.get("示例"):
            _row("示例", _bold_code(impl["示例"], YELLOW), YELLOW)
        if impl.get("踩坑"):
            _row("踩坑", RED + _bold_code(impl["踩坑"], RED) + R, RED)
    else:
        _row("", "")
        print(BORD + "│   " + R + DIM + "这件事在 %s 上没有对应做法" % PLATFORM_LABEL[platform] + R)
    other_impl = card.impl(other)
    if other_impl:
        _row()
        print(BORD + "│ " + R + DIM + "在 %s 上：%s" % (
            PLATFORM_LABEL[other], _bold_code(other_impl.get("用法", ""), DIM)) + R)
    if card.aliases:
        _row()
        _row("说法", MAG + "、".join(card.aliases) + R, MAG)
    print(BORD + "└" + "─" * W + R)


def copy_example(card, platform):
    impl = card.impl(platform) or {}
    cmd = first_snippet(impl.get("示例") or impl.get("用法", ""))
    if not cmd:
        print("（这张卡在 %s 上没有可复制的命令）" % PLATFORM_LABEL[platform])
        return
    hint = copy_to_clipboard(cmd)
    if hint:
        print("✅ 已复制，%s 粘贴运行：\n   %s" % (hint, cmd))
    else:
        print("（剪贴板不可用，请手动复制）\n   %s" % cmd)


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
    print(DIM + " n/→ 下一张  p/← 上一张  b 回退  f 前进  c 复制命令  t 切换平台  / 重新搜索  q 返回" + R)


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
    while True:
        if sys.stdout.isatty():
            sys.stdout.write("\033[2J\033[H")
        card = order[idx]
        print(DIM + "〔 %d / %d 〕" % (idx + 1, len(order)) + R)
        state.record_view(card.id)
        render(card, platform)
        action = ctx.get("actions", {}).get((card.id, platform))
        if sys.stdout.isatty():
            _menu(action)
        k = read_key() if sys.stdout.isatty() else None
        if k is None:
            return  # 非交互（管道、脚本）：只展示最佳一张
        if k in ("q", "Q", "esc"):
            return
        if k in ("n", "j", "right", "down") and idx < len(order) - 1:
            hist.append(idx)
            future.clear()
            idx += 1
        elif k in ("p", "k", "left", "up") and idx > 0:
            hist.append(idx)
            future.clear()
            idx -= 1
        elif k == "b" and hist:
            future.append(idx)
            idx = hist.pop()
        elif k == "f" and future:
            hist.append(idx)
            idx = future.pop()
        elif k == "c":
            copy_example(card, platform)
            _pause()
        elif k == "t":
            platform = "mac" if platform == "win" else "win"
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
        print(BORD + "│ " + R + CYAN + "直接说想做的事：" + R + GREEN +
              "磁盘还剩多少 · 哪个程序最占内存" + R)
        _row()
        if pinned:
            print(BORD + "│ " + R + MAG + "★ 常用" + R)
            for i, c in enumerate(pinned, 1):
                print(BORD + "│   " + R + DIM + str(i) + R + "  " + c.title)
        if recent:
            _row()
            print(BORD + "│ " + R + YELLOW + "↺ 最近：" + R + DIM + " · ".join(recent) + R)
        if due:
            print(BORD + "│ " + R + YELLOW + "↻ 该复习：" + R + DIM + " · ".join(due) + R)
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
            state.record_learn(line, found[0].id, search.known_words(cards))
            browse(found, 0, ctx)
        else:
            sug = search.suggest(cards, line)
            print("没找到「%s」。" % line + ("你是不是想找：" + " / ".join(c.title for c in sug) if sug else ""))
            _pause()
