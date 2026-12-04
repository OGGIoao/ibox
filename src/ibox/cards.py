"""意图卡：解析、加载、校验。

一个文件 = 一个包（分类）。文件名决定所属的轴与排序：

    10-sys-hardware.md   系统轴：Windows 自带的能力（硬件、进程、文件、网络……）
    50-tool-git.md       工具轴：一个外部工具一包（git、python、docker……）

一张卡 = 一件「想做的事」：

    # Git 与 GitHub                   ← 文件的一级标题就是分类（包名）

    ## 撤销上一次提交（保留改动）     ← 意图标题
    - id: git-undo-commit             ← 稳定标识（小写字母、数字、连字符）
    - 别名: 撤销提交,回退提交         ← 人话说法，检索命中的关键（全库不重复）
    - 作用: 一句话说明
    - 风险: 修改                      ← 只读 / 修改 / 危险（内置卡必填，决定能不能直接运行）
    - 工具: git                       ← 需要的外部程序；没装时卡片标「未安装」
    - 格: 撤销                        ← 七格之一：定位 配置 状态 日常 撤销 清理 坑
    - 常用: 是                        ← 可选，出现在开场屏

    ### win                           ← 平台段：win / mac / 通用（通用 = 两边一样）
    - 命令: git                       ← 涉及的程序名（检索用）
    - 用法: …  （必填）
    - 示例: `git reset --soft HEAD~1` → 解释   ← 第一个反引号片段就是展示、复制、运行的命令
    - 拆解: `reset` 移动分支指针; `--soft` 改动留在暂存区; `HEAD~1` 上一次提交
    - 撤销: `git reset --soft ORIG_HEAD` → 反悔时的回滚办法（修改／危险卡要写）
    - 踩坑: …

内置卡在包内 data/cards/；用户自定义卡放 <配置目录>/cards/*.md，同 id 覆盖内置卡。
用户卡永远不会被自动运行（见 guard.py）。
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

from ibox.env import PLATFORMS, config_dir

BUILTIN_DIR = Path(__file__).resolve().parent / "data" / "cards"
CARD_FIELDS = ("id", "别名", "作用", "常用", "风险", "工具", "格")
IMPL_FIELDS = ("命令", "用法", "示例", "踩坑", "拆解", "撤销")
SECTIONS = PLATFORMS + ("通用",)
RISKS = ("只读", "修改", "危险")
SLOTS = ("定位", "配置", "状态", "日常", "撤销", "清理", "坑")
_ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_FIELD_RE = re.compile(r"^-\s*([^:：]+)[:：]\s*(.*)$")
_PACK_RE = re.compile(r"^\d+-")


@dataclass
class Card:
    title: str
    category: str
    source: str
    fields: dict = field(default_factory=dict)
    impls: dict = field(default_factory=dict)  # 平台 / 通用 -> {命令/用法/示例/…}
    problems: list = field(default_factory=list)  # 解析时发现的格式问题
    pack: str = ""  # 文件名去掉序号，例如 tool-git
    builtin: bool = False

    @property
    def id(self):
        return self.fields.get("id", "")

    @property
    def purpose(self):
        return self.fields.get("作用", "")

    @property
    def aliases(self):
        return [a.strip().lower() for a in re.split(r"[,，]", self.fields.get("别名", "")) if a.strip()]

    @property
    def pinned(self):
        return self.fields.get("常用") == "是"

    @property
    def risk(self):
        """声明的风险；用户卡没写时按「修改」对待，宁严勿松。"""
        r = self.fields.get("风险", "")
        return r if r in RISKS else "修改"

    @property
    def slot(self):
        return self.fields.get("格", "")

    @property
    def tools(self):
        return [t.strip() for t in re.split(r"[,，]", self.fields.get("工具", "")) if t.strip()]

    @property
    def axis(self):
        return "tool" if self.pack.startswith("tool-") else "sys"

    def impl(self, platform):
        """平台段覆盖通用段；两者都没有时返回 None。"""
        base, own = self.impls.get("通用"), self.impls.get(platform)
        if base is None and own is None:
            return None
        return {**(base or {}), **(own or {})}

    def platforms(self):
        return [p for p in PLATFORMS if self.impl(p)]

    def commands(self, platform=None):
        """涉及的程序名；不指定平台则返回所有平台的并集。"""
        plats = [platform] if platform else list(PLATFORMS)
        out = []
        for p in plats:
            for c in (self.impl(p) or {}).get("命令", "").split(","):
                c = c.strip()
                if c and c not in out:
                    out.append(c)
        return out


def parse(text, source="<string>", pack="", builtin=False):
    """把一个卡片文件解析成 Card 列表。"""
    category = ""
    cards = []
    card = None
    section = None  # None = 卡片公共字段；否则是平台名
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        where = "%s:%d" % (source, lineno)
        if line.startswith("# "):
            category = line[2:].strip()
        elif line.startswith("## "):
            card = Card(title=line[3:].strip(), category=category, source=where, pack=pack, builtin=builtin)
            cards.append(card)
            section = None
        elif line.startswith("### "):
            if card is None:
                continue
            section = line[4:].strip()
            if section not in SECTIONS:
                card.problems.append("未知平台段「%s」（只认 %s）" % (section, " / ".join(SECTIONS)))
            card.impls.setdefault(section, {})
        elif card is not None:
            m = _FIELD_RE.match(line)
            if not m:
                continue
            key, val = m.group(1).strip(), m.group(2).strip()
            if section is None:
                if key not in CARD_FIELDS:
                    card.problems.append("未知字段「%s」" % key)
                card.fields[key] = val
            else:
                if key not in IMPL_FIELDS:
                    card.problems.append("%s 段未知字段「%s」" % (section, key))
                card.impls[section][key] = val
    return cards


def user_dir():
    return config_dir() / "cards"


def pack_name(path):
    return _PACK_RE.sub("", Path(path).stem)


def _card_files():
    files = [(p, True) for p in sorted(BUILTIN_DIR.glob("*.md"))]
    if user_dir().is_dir():
        files += [(p, False) for p in sorted(user_dir().glob("*.md"))]
    return files


def load_builtin():
    out = []
    for path in sorted(BUILTIN_DIR.glob("*.md")):
        out += parse(path.read_text(encoding="utf-8"), source=path.name, pack=pack_name(path), builtin=True)
    return out


def load_all(merge=True):
    """加载内置卡 + 用户卡。merge=True 时同 id 的用户卡覆盖内置卡（保持内置顺序）。"""
    cards = []
    for path, builtin in _card_files():
        cards += parse(path.read_text(encoding="utf-8"), source=path.name, pack=pack_name(path), builtin=builtin)
    if not merge:
        return cards
    by_id = {}
    for c in cards:
        by_id[c.id or c.title] = c
    seen, out = set(), []
    for c in cards:
        key = c.id or c.title
        if key not in seen:
            seen.add(key)
            out.append(by_id[key])
    return out


def categories(cards):
    out = []
    for c in cards:
        if c.category not in out:
            out.append(c.category)
    return out


def breakdown(text):
    """拆解字段 → [(片段, 解释)]。格式：`token` 解释; `token` 解释"""
    out = []
    for part in re.split(r"[;；]\s*(?=`)", text or ""):
        m = re.match(r"\s*`([^`]+)`\s*(.*)", part)
        if m:
            out.append((m.group(1), m.group(2).strip()))
    return out


def validate(cards):
    """返回问题列表（字符串）；空列表即全部合规。内置卡另有更严的要求。"""
    problems = []
    ids, titles, aliases = {}, {}, {}
    for c in cards:
        tag = "[%s] %s" % (c.source, c.title)
        problems += ["%s：%s" % (tag, p) for p in c.problems]
        if not c.category:
            problems.append("%s：文件缺少「# 分类」一级标题" % tag)
        if not _ID_RE.match(c.id):
            problems.append("%s：id「%s」应为小写字母、数字、连字符" % (tag, c.id))
        elif c.id in ids:
            problems.append("%s：id「%s」与 %s 重复" % (tag, c.id, ids[c.id]))
        ids.setdefault(c.id, c.source)
        if c.title in titles:
            problems.append("%s：标题与 %s 重复" % (tag, titles[c.title]))
        titles.setdefault(c.title, c.source)
        for f in ("别名", "作用"):
            if not c.fields.get(f):
                problems.append("%s：缺「%s」" % (tag, f))
        if not any(p in c.impls for p in SECTIONS):
            problems.append("%s：至少要有一个 ### win / mac / 通用 段" % tag)
        for p, impl in c.impls.items():
            if p != "通用" and "通用" in c.impls:
                continue  # 平台段只补充通用段
            if not impl.get("用法"):
                problems.append("%s：%s 段缺「用法」" % (tag, p))
        if c.fields.get("格") and c.fields["格"] not in SLOTS:
            problems.append("%s：格「%s」不在 %s 里" % (tag, c.fields["格"], " / ".join(SLOTS)))
        if c.fields.get("风险") and c.fields["风险"] not in RISKS:
            problems.append("%s：风险「%s」只能是 %s" % (tag, c.fields["风险"], " / ".join(RISKS)))
        for p, impl in c.impls.items():
            if impl.get("拆解") and not breakdown(impl["拆解"]):
                problems.append("%s：%s 段的拆解要写成 `片段` 解释; `片段` 解释" % (tag, p))
        if not c.builtin:
            continue
        # 内置卡：Windows 优先，风险必填，工具轴写明依赖，修改类写清怎么反悔
        if not c.impl("win"):
            problems.append("%s：内置卡要有 ### win 或 ### 通用 段" % tag)
        if c.fields.get("风险") not in RISKS:
            problems.append("%s：内置卡缺「风险」（只读 / 修改 / 危险）" % tag)
        if c.axis == "tool" and not c.tools:
            problems.append("%s：工具包里的卡要写「工具」" % tag)
        if c.fields.get("风险") == "危险" and not (c.impl("win") or {}).get("撤销"):
            problems.append("%s：危险卡要写「撤销」（先备份什么、怎么恢复）" % tag)
        for a in c.aliases:
            if a in aliases and aliases[a] != c.id:
                problems.append("%s：别名「%s」与 %s 重复" % (tag, a, aliases[a]))
            aliases.setdefault(a, c.id)
    return problems


def first_snippet(text):
    """示例里第一个 `反引号` 片段——就是用户真正要敲的那条命令。"""
    m = re.search(r"`([^`]+)`", text or "")
    return m.group(1) if m else (text or "").strip()
