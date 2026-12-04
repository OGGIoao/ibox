"""检索：大白话 → 卡片，并诚实地说出有多确定。

不靠语义模型，全部离线、可解释：

1. 分词：英文、命令名整词匹配（git、Get-Process 不拆）；中文按相邻两字切片。
   去掉「怎么、一下、帮我、的、了」这类不带信息的词；数字、单个字母当参数，不参与判断。
2. 权重：越少卡片用到的词越有分量（IDF）。每个查询词只取它在这张卡里命中的最好字段，
   别名再多也不叠加——避免「别名写得多的卡」压过真正对口的卡。
3. 覆盖率：查询里有分量的字，有多少被这张卡接住了。覆盖率低 = 这张卡只沾了边。
4. 动作对不对：「新建文件夹」和「哪个文件夹最大」字面很像，动作不同。查询里的动作
   （新建／删除／撤销／安装……）和卡片标题、别名里的动作对不上就降分；「不要删除」里的删除不算。
5. 工具对不对：问句点名了 git，就别给 docker 的卡。
6. 分档：确定（直接打开）/ 候选（列出让人选）/ 没有（老实说没有，并记到待补清单）。
   阈值由 tests/test_search.py 的回归题集校准，改动这里必须让回归全部通过。
"""
import difflib
import json
import math
import re
import time
import unicodedata
from dataclasses import dataclass, field

from ibox.env import config_dir

# 查询里不带信息的说法（先去长的）
_STOP = sorted("""怎么样 怎么 如何 怎样 一下 帮我 帮忙 我想 我要 想要 请问 能不能 可不可以 可以 是什么 什么 哪些 有没有
多少 啥 吗 呢 吧 啊 呀 的 了 我 你 他 它 这个 那个 这台 这 那 个 把 给 用 让 一个 下 到底 现在 当前 自己 电脑上 电脑里
终端 一键 快速 方法 办法 教程 应该 需要 能 会 要 就 都 还 也 和 跟 及 或 与 在 里 上 中 之 对""".split(), key=len, reverse=True)
_PUNCT = re.compile(r"[\s，。？！、；：,.?!;:“”\"'（）()【】\[\]《》<>~…·`]+")
_LATIN = re.compile(r"[a-z0-9][a-z0-9.+#_\-]*")
_CJK = re.compile(r"[㐀-鿿]+")

# 动作词典：查询与卡片都按这里归类。只放「会改变什么」的动作，查看类不算动作。
VERBS = {
    "新建": "新建 创建 建立 新增 建一个 建个 生成 初始化 mkdir new create init touch",
    "删除": "删除 删掉 删了 移除 清除 清空 清理 去掉 rm del remove delete purge prune clean",
    "复制": "复制 拷贝 拷到 copy cp 克隆 clone",
    "移动": "移动 挪到 剪切 move mv",
    "重命名": "重命名 改名 改名字 rename",
    "撤销": "撤销 撤回 回退 回滚 还原 恢复 反悔 undo revert reset restore rollback",
    "结束": "结束 杀掉 杀死 强制退出 强制关闭 关掉 终止 kill 停止 stop",
    "启动": "启动 开启 运行 跑起来 start run serve launch 打开",
    "安装": "安装 装个 装上 装一个 install",
    "卸载": "卸载 uninstall",
    "更新": "更新 升级 update upgrade",
    "设置": "设置 修改 配置 设定 改成 改为 切换 set",
    "压缩": "压缩 打包 zip compress",
    "解压": "解压 解包 unzip extract",
    "下载": "下载 拉取 pull download fetch",
    "上传": "上传 推送 传到 push upload",
    "提交": "提交 commit",
    "连接": "连接 连上 连进 登录 远程 connect login",
    "导出": "导出 备份 export backup",
    "对比": "对比 比较 diff compare",
    "查找": "查找 搜索 找出 找到 按名字找 搜 search find grep",
}
# 含动作字的名词：先占位，不算动作（「开机自启动」不是要「启动」什么）
NOUNS = "自启动 自启 启动项 启动方式 启动管理器 运行时 运行时间 已运行 正在运行 运行中 安装位置 已安装 提交记录 提交历史 远程地址 远程仓库 远程分支 下载标记 连接状态"
_VERB_WORDS = sorted([(w, cls) for cls, ws in VERBS.items() for w in ws.split()] + [(w, None) for w in NOUNS.split()],
                     key=lambda x: -len(x[0]))
# 问句里的「查看」信号：问的是现状，不是要动手
_ASKING = re.compile(r"了哪些|了什么|有哪些|有什么|是什么|是多少|多少|在哪|列表|查看|看看|是不是|有没有|吗|呢|状态")
_NEGATION = re.compile(r"(不要|别|不用|不必|勿|无需|禁止|不)$")

FIELD_W = {"name": 1.0, "alias": 1.0, "cmd": 1.0, "id": 0.8, "purpose": 0.6, "body": 0.35}
LEARNED = "learned"


def normalize(text):
    text = unicodedata.normalize("NFKC", text or "").lower().strip()
    return _PUNCT.sub(" ", text).strip()


def _strip_stop(cjk):
    for w in _STOP:
        cjk = cjk.replace(w, " ")
    return cjk


def latin_tokens(text):
    return _LATIN.findall(text)


def _bigrams(run):
    return [run[i:i + 2] for i in range(len(run) - 1)] if len(run) > 1 else [run]


def terms(text, strip=False):
    """(英文整词, 中文两字片, 中文单字)。strip=True 用于查询：去掉虚词。"""
    t = normalize(text)
    words = latin_tokens(t)
    for w in list(words):  # Get-NetTCPConnection 也能被 nettcpconnection 命中；git-commit 也能被 commit 命中
        if "-" in w:
            words += [p for p in w.split("-") if len(p) > 1]
    grams, chars = [], []
    for run in _CJK.findall(t):
        grams += _bigrams(run)
        for piece in (_strip_stop(run).split() if strip else [run]):
            chars += list(piece)
            if strip and len(piece) == 1:
                grams.append(piece)  # 孤立的单字（「C盘」的盘）也要能被单字命中
    return words, grams, chars


def verb_classes(text):
    """文本里出现的动作类别；被否定的（不要删除）不算。"""
    t = normalize(text)
    found, taken = set(), [False] * len(t)
    for word, cls in _VERB_WORDS:
        is_latin = word.isascii()
        pattern = (r"(?<![a-z0-9\-])" + re.escape(word) + r"(?![a-z0-9\-])") if is_latin else re.escape(word)
        for m in re.finditer(pattern, t):
            if any(taken[m.start():m.end()]):
                continue
            for i in range(m.start(), m.end()):
                taken[i] = True
            if cls is None or (not is_latin and _NEGATION.search(t[max(0, m.start() - 2):m.start()])):
                continue
            found.add(cls)
    return found


@dataclass
class _Doc:
    card: object
    fields: dict  # 字段 -> (英文词集合, 两字片集合, 单字集合)
    exact: set
    named: set  # 标题、id、别名（不含命令名）
    verbs: set
    tools: set


@dataclass
class Result:
    tier: str  # 确定 / 候选 / 没有
    cards: list = field(default_factory=list)
    coverage: float = 0.0
    scores: list = field(default_factory=list)


_INDEX = {}


def _index(cards, platform):
    key = (id(cards), len(cards), platform)
    if key in _INDEX:
        return _INDEX[key]
    docs = []
    for c in cards:
        impl = c.impl(platform) or {}
        other = [c.impl(p) or {} for p in ("mac", "win") if p != platform]
        texts = {
            "name": c.title,
            "alias": " ".join(c.aliases),
            "id": c.id.replace("-", " "),
            "cmd": " ".join(c.commands() + c.tools),
            "purpose": c.purpose,
            "body": " ".join([impl.get(f, "") for f in ("用法", "示例", "拆解")] +
                             [o.get("命令", "") for o in other]),
        }
        fields = {}
        for f, text in texts.items():
            w, g, ch = terms(text)
            fields[f] = (set(w), set(g), set(ch))
        named = {normalize(c.title), c.id} | {normalize(a) for a in c.aliases}
        exact = named | {x.lower() for x in c.commands()}
        exact.discard("")
        tools = {t.lower() for t in c.tools} | {x.lower() for x in c.commands() if re.fullmatch(r"[a-z0-9.+\-]+", x.lower())}
        docs.append(_Doc(c, fields, exact, named, verb_classes(c.title + " " + " ".join(c.aliases)), tools))
    n = len(docs) or 1
    df = {}
    for d in docs:
        seen = set()
        for w, g, ch in d.fields.values():
            seen |= {("w", x) for x in w} | {("g", x) for x in g} | {("c", x) for x in ch}
        for k in seen:
            df[k] = df.get(k, 0) + 1
    idf = {k: math.log(1 + n / v) for k, v in df.items()}
    known_tools = set()
    for d in docs:
        known_tools |= d.tools
    _INDEX.clear()
    _INDEX[key] = (docs, idf, math.log(1 + n), known_tools)
    return _INDEX[key]


def _score(doc, words, grams, idf):
    s = 0.0
    for kind, items in (("w", words), ("g", grams)):
        for t in set(items):
            best = 0.0
            single = kind == "g" and len(t) == 1
            for f, (w, g, c) in doc.fields.items():
                if t in (w if kind == "w" else c if single else g):
                    best = max(best, FIELD_W[f] * (0.5 if single else 1.0))
            s += best * idf.get(("c" if single else kind, t), 0.0)
    return s


def _char_hits(doc, grams):
    """单字覆盖要由两字片支撑：「新建」里的「新」不能靠卡里别处一个「新」字算命中。"""
    out = set()
    for g in grams:
        if len(g) == 1:
            if any(g in cc for _, _, cc in doc.fields.values()):
                out.add(g)
        elif any(g in gg for _, gg, _ in doc.fields.values()):
            out.update(g)
    return out


def match(cards, query, platform, learned=None):
    q = normalize(query)
    if not q or not cards:
        return Result("没有")
    docs, idf, max_idf, known_tools = _index(cards, platform)
    learned = learned or {}
    by_id = {d.card.id: d for d in docs}
    for cid in sorted(learned.get(q, {}), key=lambda k: -learned[q][k]):
        if cid in by_id:
            return Result("确定", [by_id[cid].card], 1.0, [LEARNED])
    exact = [d for d in docs if q in d.exact or q.replace(" ", "") in d.exact]
    named = [d for d in exact if q in d.named or q.replace(" ", "") in d.named]
    words, grams, chars = terms(query, strip=True)
    qverbs = verb_classes(query)
    qtools = {w for w in words if w in known_tools}
    asking = bool(_ASKING.search(q))
    scored = []
    for d in docs:
        s = _score(d, words, grams, idf)
        if s <= 0 and d not in exact:
            continue
        cov = _coverage(d, words, chars, _char_hits(d, grams), idf, max_idf)
        if qverbs:
            if d.verbs & qverbs:
                s *= 1.25
            elif d.verbs or d.card.risk != "只读":
                s *= 0.45
                cov *= 0.6
            else:
                s *= 0.35  # 问的是动作，卡是只看不改
                cov *= 0.5
        if asking and not qverbs and d.card.risk != "只读":
            s *= 0.6
        if qtools:
            if d.tools & qtools:
                s *= 1.3
            else:
                s *= 0.4
                cov *= 0.5
        scored.append((s, cov, d))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    if named or len(exact) == 1:
        pick = named or exact
        best = max(pick, key=lambda d: next((s for s, _, x in scored if x is d), 0))
        rest = [x.card for _, _, x in scored if x is not best][:4]
        return Result("确定", [best.card] + rest, 1.0, ["exact"])
    if exact:  # 只说了一个命令名（git、winget）：列出这个命令能做的事，常用的排前
        exact.sort(key=lambda d: (not d.card.pinned, -next((s for s, _, x in scored if x is d), 0)))
        return Result("候选", [d.card for d in exact][:8], 1.0, ["command"])
    if not scored:
        return Result("没有")
    top_s, top_cov, _ = scored[0]
    second = scored[1][0] if len(scored) > 1 else 0.0
    if top_cov >= 0.8 and top_s >= 4.0 and top_s >= 1.35 * second:
        return Result("确定", [d.card for _, _, d in scored[:5]], top_cov, [round(s, 2) for s, _, _ in scored[:5]])
    pool = [(s, c, d) for s, c, d in scored if c >= 0.4 and s >= 0.35 * top_s][:5]
    if pool and max(c for _, c, _ in pool) >= 0.5 and top_s >= 2.0:
        pool.sort(key=lambda x: (-x[0], -x[1]))
        return Result("候选", [d.card for _, _, d in pool], max(c for _, c, _ in pool), [round(s, 2) for s, _, _ in pool])
    return Result("没有", [d.card for _, _, d in scored[:3]], top_cov, [round(s, 2) for s, _, _ in scored[:3]])


def _coverage(d, words, chars, hit, idf, max_idf):
    """查询里有分量的词和字，有多少被这张卡接住（按 IDF 加权）。"""
    total = got = 0.0
    for t in set(words):
        if t.isdigit() or len(t) < 2:
            continue
        wt = idf.get(("w", t), max_idf)
        total += wt
        if any(t in w for w, _, _ in d.fields.values()) or t in d.exact:
            got += wt
    for ch in chars:
        wt = idf.get(("c", ch), max_idf)
        total += wt
        if ch in hit:
            got += wt
    return got / total if total else 0.0


def rank(cards, query, platform, learned=None):
    """兼容旧接口：确定与候选时返回排好序的卡；没有时返回空列表。"""
    r = match(cards, query, platform, learned)
    return r.cards if r.tier != "没有" else []


def search(cards, query, platform, learned=None, use_semantic=False):
    """兼容旧接口。语义检索已移除，use_semantic 参数保留但不再起作用。"""
    return rank(cards, query, platform, learned)


def log_miss(query, platform):
    """没找到的说法记进待补清单：补卡的依据来自真实提问，而不是想象。"""
    try:
        path = config_dir() / "misses.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "query": query, "platform": platform},
                               ensure_ascii=False) + "\n")
    except OSError:
        pass


def known_words(cards):
    """标题、id、命令名、别名——这些不需要「学」。"""
    words = set()
    for c in cards:
        words |= {normalize(c.title), c.id} | {normalize(a) for a in c.aliases} | {x.lower() for x in c.commands()}
    return words


def suggest(cards, query, n=3):
    """没命中时给「你是不是想找」。"""
    pool = {}
    for c in cards:
        for w in [c.title.lower(), c.id] + [x.lower() for x in c.commands()] + c.aliases:
            pool.setdefault(w, c)
    out = []
    for w in difflib.get_close_matches(normalize(query), list(pool), n=n * 2, cutoff=0.35):
        if pool[w] not in out:
            out.append(pool[w])
    return out[:n]
