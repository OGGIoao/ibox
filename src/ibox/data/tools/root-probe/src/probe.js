// 根系探测器：判断层。
//   认亲（哪些记录属于这个软件、有多确定）→ 风险（能不能删、为什么）→ 命令（怎么看、怎么备份、怎么删）→ 清理路线。
// 纯 JS，零依赖，不碰 DOM。浏览器里挂在 window.RootProbe 上；Node 里用 require 引入（测试用）。
// 画面在 report.js，采集在 Collect-Footprints.ps1。
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.RootProbe = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const P8 = {
    black: '#000000', darkBlue: '#1D2B53', darkPurple: '#7E2553', darkGreen: '#008751',
    brown: '#AB5236', darkGray: '#5F574F', lightGray: '#C2C3C7', white: '#FFF1E8',
    red: '#FF004D', orange: '#FFA300', yellow: '#FFEC27', green: '#00E436',
    blue: '#29ADFF', indigo: '#83769C', pink: '#FF77A8', peach: '#FFCCAA'
  };

  const ARTICLE = 'https://github.com/OGGIoao/ibox/blob/main/docs/03-learning/root-probe/index.html';

  // —— 四层深度 + 横切。depth 越大，根扎得越深、越难拔 ——
  const LAYERS = {
    surface: { name: '地表', depth: 1, band: P8.brown, desc: '你看得见、点得到的入口', examples: '右键菜单 · 文件关联 · 网址协议 · 快捷方式' },
    strata: { name: '地层', depth: 2, band: P8.darkGray, desc: '系统的登记簿：谁装过、谁会自己醒来', examples: '卸载登记 · 注册表 · 开机自启 · 服务 · 计划任务 · PATH · 应用包' },
    deep: { name: '深层', depth: 3, band: P8.darkBlue, desc: '硬盘上真正的家当', examples: '程序目录 · 数据目录 · 用户目录 · WSL 虚拟磁盘' },
    core: { name: '核心', depth: 4, band: P8.darkPurple, desc: '内核里的驱动，权限比管理员还高', examples: '内核驱动 · 文件系统驱动' },
    edge: { name: '横切', depth: 0, band: '#3B1530', desc: '改变网络走向和"信任谁"的痕迹', examples: 'hosts 条目 · 防火墙规则' }
  };
  const LAYER_ORDER = ['surface', 'strata', 'deep', 'core', 'edge'];

  // —— 每种足迹：哪一层、会不会自己醒来（hook）、30 秒原理、你自己怎么去看 ——
  const KINDS = {
    contextmenu: {
      label: '右键菜单', layer: 'surface', hook: true,
      explain: '右键菜单里的每一项都是注册表 Classes 下的一条登记。简单的菜单项登记一行命令；复杂的是"外壳扩展"：一个 DLL，你一右键，资源管理器就把它加载进自己的进程。',
      manual: '注册表编辑器（regedit）打开"登记在"那一行的路径即可看到。'
    },
    association: {
      label: '文件关联', layer: 'surface', hook: false,
      explain: '双击文件时，系统按"扩展名 → 你选的类型名（ProgId）→ 打开命令"这条路找程序。终点被删了、路标还在，双击就会报错。',
      manual: '设置 → 应用 → 默认应用，搜索扩展名。'
    },
    protocol: {
      label: '网址协议', layer: 'surface', hook: true,
      explain: '浏览器里点 steam:、zoommtg: 这类链接能打开软件，是因为软件在 Classes 下登记了"URL Protocol"。网页可以借这条路把软件叫醒。',
      manual: '在浏览器地址栏输入"前缀:"试试会叫醒谁；登记在 regedit 的对应路径。'
    },
    shortcut: {
      label: '快捷方式', layer: 'surface', hook: false,
      explain: '快捷方式是一个 .lnk 小文件，里面记着目标程序的路径。程序删了，快捷方式不会自己消失。',
      manual: '右键快捷方式 → 属性 → "目标"。'
    },
    uninstall: {
      label: '卸载登记（户口）', layer: 'strata', hook: false,
      explain: '"设置 → 应用"里的已安装列表不是扫描硬盘得来的，而是读注册表 Uninstall 下的登记。软件删了、登记没擦，列表里就还有它；反过来，删了登记，东西也一样都还在。',
      manual: '设置 → 应用 → 安装的应用；或 regedit 打开 Uninstall 下的那一项。'
    },
    regkey: {
      label: '注册表设置', layer: 'strata', hook: false,
      explain: '软件把自己的设置写在 Software\\厂商名 下面。HKCU 只属于你，HKLM 属于整台电脑；32 位程序在 64 位系统上会被自动转到 WOW6432Node。留下来只占一点空间，不会自己运行。',
      manual: 'regedit 打开"登记在"的路径。'
    },
    run: {
      label: '开机自启（Run 键）', layer: 'strata', hook: true,
      explain: '注册表 Run 键下的每一个值是一行命令，你登录后由资源管理器挨个运行。任务管理器"启动应用"页的开关并不删除它，只是在 StartupApproved 里记一笔"别运行"。',
      manual: '任务管理器 → 启动应用；或 regedit 打开 Run 键看值。'
    },
    startup: {
      label: '启动文件夹', layer: 'strata', hook: true,
      explain: '"启动"文件夹里的快捷方式会在你登录时被运行。在地址栏输入 shell:startup 就能打开它（全机的是 shell:common startup）。',
      manual: '资源管理器地址栏输入 shell:startup。'
    },
    service: {
      label: '服务', layer: 'strata', hook: true,
      explain: '服务在你登录之前就开始运行，由 services.exe 统一管理，登记在 HKLM\\SYSTEM\\CurrentControlSet\\Services 下。很多服务借 svchost.exe 这个"宿主"运行，真正干活的是登记里的 ServiceDll。',
      manual: 'Win+R 输入 services.msc；或命令 sc.exe qc 服务名。'
    },
    task: {
      label: '计划任务', layer: 'strata', hook: true,
      explain: '计划任务是"到点或遇到某个事件，就运行某个程序"的登记，文件存在 C:\\Windows\\System32\\Tasks。软件的自动更新器常藏在这里，"卸载后又复活"多半出在它身上。',
      manual: 'Win+R 输入 taskschd.msc，按"任务路径"逐级展开。'
    },
    path: {
      label: 'PATH 条目', layer: 'strata', hook: false,
      explain: 'PATH 是一串文件夹。你在终端敲一个命令，系统就按顺序去这些文件夹里找同名程序。安装器把自己的文件夹加进 PATH，命令才能在任何地方用。',
      manual: '设置里搜索"编辑账户的环境变量"；终端里 $env:Path -split \';\'。'
    },
    appx: {
      label: '应用包（商店 / MSIX）', layer: 'strata', hook: false,
      explain: '商店应用和 MSIX 包不走 Uninstall 登记，而是作为"包"装在 C:\\Program Files\\WindowsApps，由系统统一安装、更新、卸载，数据也随包一起清掉。',
      manual: '设置 → 应用；终端里 Get-AppxPackage -Name 包名。'
    },
    folder: {
      label: '文件夹', layer: 'deep', hook: false,
      explain: '程序本体在 Program Files，你的设置在 AppData\\Roaming，缓存在 AppData\\Local，全机共享数据在 ProgramData，命令行工具的配置常在用户目录的点文件夹里。卸载程序常常故意把数据目录留下，"方便你以后重装"。',
      manual: '把"登记在"的路径粘到资源管理器地址栏。'
    },
    wsl: {
      label: 'WSL 发行版', layer: 'deep', hook: false,
      explain: 'WSL 把一整台 Linux 装进一个 ext4.vhdx 虚拟磁盘文件。Docker Desktop 这类软件也会建自己的发行版。它通常是最占空间的一条根。',
      manual: '终端里 wsl --list --verbose。'
    },
    driver: {
      label: '驱动', layer: 'core', hook: true,
      explain: '驱动运行在内核态，权限比管理员还高。安全软件、VPN、虚拟网卡、外设都靠它。驱动的安装包另外在 C:\\Windows\\System32\\DriverStore 里留有一份备份。',
      manual: '设备管理器；或命令 sc.exe qc 驱动名、pnputil /enum-drivers。'
    },
    hosts: {
      label: 'hosts 条目', layer: 'edge', hook: false,
      explain: 'hosts 文件可以强行把一个网址指向某个地址，优先于正常的域名解析。屏蔽广告的工具、开发环境（如 Docker）、破解工具都会改它。',
      manual: '记事本打开 C:\\Windows\\System32\\drivers\\etc\\hosts。'
    },
    firewall: {
      label: '防火墙规则', layer: 'edge', hook: false,
      explain: '软件安装时可以给自己的程序加一条防火墙规则，允许别人连进来（比如游戏联机、远程控制）。程序删了，规则还会留着。',
      manual: 'Win+R 输入 wf.msc → 入站规则 / 出站规则。'
    }
  };

  const SIG_OK = new Set(['Valid', 'SignedLarge', 'System', 'WHQL', 'Package']);
  const SIG_TEXT = {
    Valid: '签名有效', SignedLarge: '已签名（大文件，未逐字节校验）', System: 'Windows 系统文件',
    WHQL: '驱动认证签名（微软代签，厂商名取自文件信息）', Package: '应用包签名（安装时由系统验证）',
    NotSigned: '没有签名', HashMismatch: '签名被破坏：文件被改过', UnknownError: '签名无法验证', Unknown: '签名无法读取'
  };

  // —— 风险等级：每条根"能不能删" ——
  const RISK = {
    safe: { label: '可以清理', color: P8.green, rank: 1 },
    uninstall: { label: '交给卸载程序', color: P8.blue, rank: 2 },
    disable: { label: '先停用，观察后再删', color: P8.orange, rank: 3 },
    backup: { label: '先备份再处理', color: P8.yellow, rank: 4 },
    keep: { label: '不要手动删', color: P8.red, rank: 5 }
  };

  // ============ 认亲 ============

  function parseKeywords(input) {
    return String(input || '').split(/[\s,，|]+/).map((k) => k.trim().toLowerCase()).filter((k) => k.length >= 2);
  }

  function lc(v) { return v == null ? '' : String(v).toLowerCase(); }
  const isAscii = (s) => /^[\x00-\x7f]+$/.test(s);

  // 把文字切成"词"：按非字母数字切开，再按小写→大写的交界切一次（LogiOptionsPlus → logi options plus）。
  // 不按连续大写切（QLogic 不会被切成 q logic）。
  function words(text) {
    if (!text) return [];
    const s = String(text);
    const split = (t) => t.toLowerCase().split(/[^a-z0-9\u0080-\uffff]+/).filter(Boolean);
    return [...new Set(split(s).concat(split(s.replace(/([a-z0-9])([A-Z])/g, '$1 $2'))))];
  }

  // 英文关键词：只认"词的开头"——logi 能对上 Logitech、LogiOptionsPlus，对不上 Technologies、QLogic。
  // 中文没有空格分词，退回"包含"。
  function wordHit(text, kw) {
    if (!text) return false;
    if (!isAscii(kw)) return lc(text).includes(kw);
    return words(text).some((w) => w.startsWith(kw));
  }

  // 路径里"公共的那一截"不参与匹配：否则关键词 program 会命中所有 Program Files
  const GENERIC_PREFIX = /^(?:[a-z]:\\(?:program files(?: \(x86\))?\\(?:common files\\)?|programdata\\|windows\\(?:(?:system32|syswow64)\\(?:drivers\\)?)?|users\\[^\\]+\\(?:appdata\\(?:roaming|local|locallow)\\(?:programs\\)?)?)|%userprofile%\\(?:appdata\\(?:roaming|local|locallow)\\(?:programs\\)?)?)/i;
  function pathCore(p) { return p ? String(p).replace(/^"|"$/g, '').replace(GENERIC_PREFIX, '') : ''; }

  // 一条记录里，哪些词对上了关键词（中文关键词本身算一个"词"）
  function matchedTokens(texts, kws) {
    const out = new Set();
    texts.forEach((t) => {
      if (!t) return;
      kws.forEach((k) => {
        if (!isAscii(k)) { if (lc(t).includes(k)) out.add(k); return; }
        words(t).forEach((w) => { if (w.startsWith(k)) out.add(w); });
      });
    });
    return out;
  }

  // 一条记录在"名字"和"发布者"两个层面各自对不对得上，以及对上的是哪些词
  function hitOf(r, kws) {
    const e = r.extra || {};
    const nameTexts = [r.name, e.display, e.progId, e.scheme, e.distro, e.taskName, e.serviceName,
      r.kind === 'task' ? r.location : '', pathCore(r.target), pathCore(e.installLocation)];
    const pubTexts = [e.publisher, e.author];
    const nameTokens = matchedTokens(nameTexts, kws);
    const pubTokens = matchedTokens(pubTexts, kws);
    return { name: nameTokens.size > 0, publisher: pubTokens.size > 0, tokens: new Set([...nameTokens, ...pubTokens]) };
  }
  function keywordHit(r, kws) { const h = hitOf(r, kws); return h.name || h.publisher; }

  function normPath(p) { return lc(p).replace(/^"|"$/g, '').replace(/\\+$/, ''); }
  function isWindowsPath(p) { return /^(?:[a-z]:\\windows\\|%systemroot%)/i.test(String(p || '')); }
  function isSystemFile(r) { return r.sig === 'System' || (!!r.target && isWindowsPath(r.target) && /^microsoft/i.test(r.signer || '')); }

  // 公共目录不能当成某个软件的"家"，否则它下面所有东西都会被错认
  const GENERIC_DIR = /(^[a-z]:$)|\\(program files( \(x86\))?|common files|programdata|windows|system32|users|users\\[^\\]+|appdata|appdata\\(roaming|local|locallow)|local\\programs|%userprofile%|%userprofile%\\appdata(\\(roaming|local|locallow))?|documents)$/;
  function isAnchor(p) { return !!p && p.split('\\').length >= 3 && !GENERIC_DIR.test(p); }

  // 认亲：签名者要拿得出硬证据，才算"一家"。硬证据只有两种：
  //   1. 签名者的名字本身对得上关键词（Logitech Inc ← logi）；
  //   2. 它签的文件就在"名字对得上的安装目录"里（锚点）。
  // 微软只认第 1 种：几乎每个软件目录里都躺着几个微软签名的运行库，不能因此把微软认成一家。
  // 旧版还认"签了名字对得上的卸载程序"——Steam 替每个游戏签卸载程序，于是 Valve 被认成了罗技的一家人。
  function findFamily(records, kws, underAnchor) {
    const found = new Map();
    for (const r of records) {
      if (!r.signer || !SIG_OK.has(r.sig) || isSystemFile(r)) continue;
      const bySigner = kws.some((k) => wordHit(r.signer, k));
      const byAnchor = !bySigner && !/^microsoft/i.test(r.signer) && !!r.target && underAnchor(r.target);
      if (!bySigner && !byAnchor) continue;
      const f = found.get(r.signer) || { signer: r.signer, count: 0, bySigner, examples: [] };
      f.count += 1;
      if (f.examples.length < 2) f.examples.push(r.target || r.name);
      found.set(r.signer, f);
    }
    return [...found.values()].sort((a, b) => (b.bySigner - a.bySigner) || (b.count - a.count));
  }

  // 给每条记录定性：certain 已核实 / likely 待核对 / mismatch 名字像但签名是别人
  function attribute(records, keywordInput) {
    const kws = parseKeywords(keywordInput);
    if (!kws.length) return { kws, family: [], items: [], anchors: [] };
    // 先找"家"：名字对得上的卸载登记写的安装目录，以及名字对得上的文件夹。只看名字，不看发布者。
    const anchors = new Map();
    for (const r of records) {
      const h = hitOf(r, kws);
      if (!h.name) continue;
      if (r.kind === 'uninstall' && r.extra && r.extra.installLocation) {
        const a = normPath(r.extra.installLocation);
        if (isAnchor(a)) anchors.set(a, `卸载登记「${r.name}」写的安装位置`);
      }
      if (r.kind === 'folder' && (r.extra || {}).area !== 'shared') {
        const a = normPath(r.location);
        if (isAnchor(a)) anchors.set(a, '名字对得上的文件夹');
      }
    }
    const anchorOf = (p) => {
      const n = normPath(p);
      if (!n) return null;
      for (const a of anchors.keys()) if (n === a || n.startsWith(`${a}\\`)) return a;
      return null;
    };
    const underAnchor = (p) => !!anchorOf(p);
    const family = findFamily(records, kws, underAnchor);
    const familySet = new Set(family.map((f) => f.signer));

    const items = [];
    const folders = [];
    for (const r of records) {
      const meta = KINDS[r.kind];
      if (!meta) continue;
      const h = hitOf(r, kws);
      const hit = h.name || h.publisher;
      const sigOk = SIG_OK.has(r.sig);
      const inFamily = !!r.signer && sigOk && familySet.has(r.signer) && !isSystemFile(r);
      let confidence = null;
      let reason = '';
      if (r.kind === 'folder') { if (h.name) folders.push(r); continue; }
      if (inFamily) {
        confidence = 'certain';
        reason = `指向的文件由 ${r.signer} 签名`;
      } else if (r.target && anchorOf(r.target) && !isSystemFile(r)) {
        confidence = 'certain';
        reason = `指向它的安装目录（${anchors.get(anchorOf(r.target))}）`;
      } else if (hit) {
        if (r.sig === 'HashMismatch') {
          confidence = 'mismatch';
          reason = '名字对得上，但签名被破坏：文件被改过';
        } else if (sigOk && r.signer && !isSystemFile(r) && family.length) {
          confidence = 'mismatch';
          reason = `名字对得上，但签名者是 ${r.signer}，不是 ${family[0].signer}`;
        } else if (isSystemFile(r)) {
          confidence = 'likely';
          reason = '名字对得上，但它运行的是 Windows 自带的程序，归属要你核对';
        } else if (sigOk && r.signer) {
          confidence = 'likely';
          reason = `名字对得上，签名者是 ${r.signer}；没有找到这个软件自己的签名可以对照`;
        } else if (r.exists === false) {
          confidence = 'likely';
          reason = '名字对得上，但指向的文件已经不在了';
        } else if (!h.name) {
          confidence = 'likely';
          reason = '只有发布者的名字对得上';
        } else {
          confidence = 'likely';
          reason = r.target && r.exists ? '名字对得上，但文件没有可核对的签名' : '名字对得上';
        }
      }
      if (!confidence) continue;
      items.push({ ...r, layer: meta.layer, confidence, reason, broken: r.exists === false, tokens: h.tokens });
    }
    // 文件夹放后面：它自己没有签名，要看已核实的根有没有住在里面
    const certainTargets = items.filter((it) => it.confidence === 'certain' && it.target).map((it) => normPath(it.target));
    for (const r of folders) {
      const n = normPath(r.location);
      const home = certainTargets.find((t) => t.startsWith(`${n}\\`));
      const fromUninstall = anchors.get(n) && anchors.get(n).startsWith('卸载登记');
      let confidence = 'likely';
      let reason = '文件夹名字对得上；数据目录里通常没有可验签名的程序，请核对';
      if (fromUninstall) { confidence = 'certain'; reason = anchors.get(n); }
      else if (home) { confidence = 'certain'; reason = '已核实的根住在这个文件夹里'; }
      items.push({ ...r, layer: KINDS.folder.layer, confidence, reason, broken: false, tokens: hitOf(r, kws).tokens });
    }
    crossCheck(items, family);
    items.forEach(enrich);
    return { kws, family, items, anchors: [...anchors.entries()].map(([path, why]) => ({ path, why })) };
  }

  // 第二轮：用已经定下来的结论，去帮还没定的条目找旁证
  //   同名旁证：和一条已核实的根同名（不同种类），它们就是同一个东西的不同登记 → 已核实；
  //            和一个已核实的文件夹同名的数据文件夹（Program Files\X 与 AppData\X）→ 已核实；
  //            文件夹名的第一个词就是签名者名字的第一个词（Docker ← Docker Inc）→ 已核实。
  //   借词排除：待核对条目对上的词，全部来自"名字像、签名是别人"的条目（Re-Logic 的 logic），
  //            就说明它和那个外人是一家，不是这个软件 → 移到"名字像它，却不是它"。
  function crossCheck(items, family) {
    const firstWord = (s) => (words(s)[0] || '');
    const certain = items.filter((it) => it.confidence === 'certain');
    const certainNames = new Map(certain.map((it) => [lc(it.name), it]));
    const signerWords = new Set(family.filter((f) => f.bySigner).map((f) => firstWord(f.signer)).filter((w) => w.length >= 3));
    const familyWords = new Set();
    family.forEach((f) => words(f.signer).forEach((w) => familyWords.add(w)));
    certain.forEach((it) => (it.tokens || []).forEach((t) => familyWords.add(t)));
    const foreign = new Map();
    items.filter((it) => it.confidence === 'mismatch').forEach((it) => (it.tokens || []).forEach((t) => {
      if (!familyWords.has(t) && !foreign.has(t)) foreign.set(t, it);
    }));
    for (const it of items) {
      if (it.confidence !== 'likely') continue;
      const twin = certainNames.get(lc(it.name));
      if (twin && twin !== it) {
        it.confidence = 'certain';
        it.reason = `和已核实的${KINDS[twin.kind].label}「${twin.name}」同名`;
        continue;
      }
      const lead = it.kind === 'folder' && words(it.name).find((w) => signerWords.has(w) && lc(it.name).replace(/^\./, '').startsWith(w));
      if (lead) {
        it.confidence = 'certain';
        it.reason = `文件夹名以签名者 ${family.find((f) => firstWord(f.signer) === lead).signer} 的名字开头`;
        continue;
      }
      const toks = [...(it.tokens || [])];
      if (toks.length && toks.every((t) => foreign.has(t))) {
        const src = foreign.get(toks[0]);
        it.confidence = 'mismatch';
        it.reason = `对上的词「${toks[0]}」来自「${src.name}」，那个的签名者是 ${src.signer}，不是它`;
      }
    }
  }

  // ============ 风险与命令 ============

  function enrich(it) {
    it.hook = !!KINDS[it.kind].hook;
    it.running = (it.extra || {}).running || null;
    it.risk = assessRisk(it);
    it.commands = commandsFor(it);
    return it;
  }

  function assessRisk(it) {
    const broken = it.exists === false;
    const sys = isSystemFile(it);
    const e = it.extra || {};
    const handler = it.kind === 'contextmenu' && /\\shellex\\/i.test(it.location || '');
    const r = (level, why) => ({ level, why });
    let out;
    switch (it.kind) {
      case 'driver':
        out = broken
          ? r('disable', '驱动文件已经不在了，登记还在：开机时系统会尝试加载它然后失败。先把启动方式改成"禁用"，重启确认没有异常，再删除这条登记。')
          : r('keep', '驱动运行在内核里，手动删错可能开不了机或让设备失灵。交给软件的官方卸载程序；它卸不掉时，按"禁用 → 重启 → 观察几天 → 再删"的顺序来。');
        break;
      case 'service':
        if (sys) out = r('keep', '这个服务运行的是 Windows 自带的程序。名字沾边不代表它属于这个软件。');
        else if (broken) out = r('disable', '服务程序已经不在了，每次开机它都会启动失败。先改成"禁用"，确认没影响后再删除登记。');
        else out = r('disable', '服务开机就运行，删除前先改成"禁用"，重启后观察几天。正规卸载通常会自己删掉它，所以先卸载、后检查。');
        break;
      case 'task':
        if (sys) out = r('keep', '这个任务运行的是 Windows 自带的程序，先确认它确实属于这个软件。');
        else if (broken) out = r('safe', '任务要运行的程序已经不在了，到点也只会失败。删除它不影响任何东西。');
        else out = r('disable', '先在任务计划程序里"禁用"，确认没影响再删除。"卸载后又自己装回来"多半就是这类任务在作怪。');
        break;
      case 'run':
      case 'startup':
        out = broken
          ? r('safe', '要启动的程序已经不在了，登录时只会白跑一次。删除这一项即可。')
          : r('disable', '在任务管理器"启动应用"里关掉，就能停止它开机自启，不用动注册表。确定不要这个软件了，再删除这条登记。');
        break;
      case 'contextmenu':
        if (broken) out = r('safe', '菜单项指向的程序已不在，点它只会报错。导出备份后删除这一项。');
        else if (handler) out = r('uninstall', '这是一个会被加载进资源管理器的 DLL。删错会让右键菜单异常，最好交给卸载程序；要手动删，先导出备份。');
        else out = r('backup', '导出备份后删除这一项，右键菜单就不再显示它。');
        break;
      case 'association':
        out = r('safe', '在"设置 → 默认应用"里把这种文件换给别的程序打开就行，不需要删注册表。');
        break;
      case 'protocol':
        out = broken
          ? r('safe', '这类链接要叫醒的程序已经不在了，删除登记即可。')
          : r('uninstall', '删除后，网页里点这类链接就叫不醒这个软件了。正规卸载一般会自己清掉。');
        break;
      case 'shortcut':
        out = r('safe', broken ? '快捷方式指向的程序已经不在了，点它只会报错。直接删掉。' : '快捷方式只是一个指路的小文件，删掉不影响程序本身。');
        break;
      case 'uninstall':
        out = broken
          ? r('safe', '卸载程序已经不在了，这条登记只剩一个名字挂在"已安装的应用"列表里。导出备份后删除这一项。')
          : r('uninstall', '这是它的正规卸载入口。用它卸载，软件会自己拆掉服务、驱动、自启这些组件；直接删登记只是让列表里看不到它，东西都还在。');
        break;
      case 'regkey':
        out = /shared|shrd|common/i.test(it.name)
          ? r('keep', '名字像是几个产品共用的设置区。删掉可能影响同一厂商的其他软件，确认那些都不用了再处理。')
          : r('backup', '这里存的是它的设置。卸载完再删；删除前导出 .reg 备份，后悔了双击就能导回去。');
        break;
      case 'folder':
        if (e.area === 'shared') out = r('keep', 'Common Files 里的东西常被同一厂商的多个程序共用，单独删掉可能让其他程序出错。');
        else if (e.area === 'program') out = r('uninstall', '这是程序本体所在的文件夹。先走正规卸载；卸载后还剩下的，再整个删除。');
        else out = r('backup', '这里可能存着设置、登录状态、存档或聊天记录。确认里面没有你要的，或先复制一份，再删除。');
        break;
      case 'path':
        out = broken
          ? r('safe', '这一项指向的文件夹已经不在了，终端每次找命令都会白找一遍。删掉没有任何影响。')
          : r('uninstall', '删掉这一项，终端就找不到这个软件的命令了。卸载软件后再清。');
        break;
      case 'appx':
        out = r('uninstall', '在"设置 → 应用"里卸载，系统会把整个包和它的数据一起清掉，不要手动删 WindowsApps 里的文件。');
        break;
      case 'wsl':
        out = r('backup', '这是一整台 Linux，里面所有文件都在这个虚拟磁盘里。注销（unregister）会连同数据一起删掉，先导出备份。');
        break;
      case 'hosts':
        out = r('backup', '删除前先复制一份 hosts 文件。屏蔽类条目删掉后，被屏蔽的网址会重新能访问。');
        break;
      case 'firewall':
        out = broken
          ? r('safe', '规则针对的程序已经不在了，这条规则已经没有用处，可以删除。')
          : r('uninstall', '删除这条规则不会动程序文件，只是它下次联网时系统会重新问你。卸载软件后再清。');
        break;
      default:
        out = r('backup', '先备份再处理。');
    }
    const warnings = [];
    if (it.running) {
      warnings.push(`正在被 ${it.running} 使用：先退出它，否则删不掉，或删到一半出错。`);
      if (it.kind === 'folder' && out.level !== 'keep') out.level = out.level === 'safe' ? 'backup' : out.level;
    }
    if (it.confidence === 'likely') warnings.push('归属还没有核实：先确认它确实属于这个软件，再动手。');
    if (needsAdmin(it)) warnings.push('修改它需要"以管理员身份运行"的终端。');
    out.warnings = warnings;
    out.label = RISK[out.level].label;
    return out;
  }

  function needsAdmin(it) {
    const loc = String(it.location || '');
    if (['service', 'driver', 'firewall', 'hosts'].includes(it.kind)) return true;
    if (it.kind === 'task') return !/^\\[^\\]+$/.test(loc) || /system|管理员|highest/i.test(JSON.stringify(it.details || {}));
    if (it.kind === 'folder' || it.kind === 'shortcut' || it.kind === 'startup') return /^[a-z]:\\(program files|programdata)/i.test(loc);
    return /^HKLM|^HKCR/i.test(loc) || (it.kind === 'path' && (it.extra || {}).scope === 'Machine');
  }

  // PowerShell 里的字符串：含 %USERPROFILE% 时改写成 $env:USERPROFILE（双引号），否则用单引号原样
  function psStr(s) {
    s = String(s == null ? '' : s);
    if (s.includes('%USERPROFILE%')) return `"${s.replace(/[`$"]/g, (m) => '`' + m).replace(/%USERPROFILE%/g, '$env:USERPROFILE')}"`;
    return `'${s.replace(/'/g, "''")}'`;
  }
  function safeName(s) { return String(s || 'item').replace(/[\\/:*?"<>|\s%]+/g, '_').slice(0, 40); }
  const backupDir = '$env:USERPROFILE\\Desktop\\根系备份';

  // 每条根的命令：view 只读查看 / backup 备份 / change 停用（可恢复）/ remove 删除（由你决定）
  function commandsFor(it) {
    const cmds = [];
    const add = (type, label, cmd, note) => cmds.push({ type, label, cmd, note: note || '' });
    const key = it.location;
    const regFile = `"${backupDir}\\${safeName(it.kind + '-' + it.name)}.reg"`;
    const mkdir = `New-Item -ItemType Directory -Force "${backupDir}" | Out-Null; `;
    const regKeyCmds = (withSubtree) => {
      add('view', '查看这条登记', `reg.exe query ${psStr(key)}${withSubtree ? ' /s' : ''}`);
      add('backup', '导出备份（.reg，双击可导回）', `${mkdir}reg.exe export ${psStr(key)} ${regFile} /y`);
      add('remove', '删除这条登记', `reg.exe delete ${psStr(key)} /f`, '会修改注册表，先备份');
    };
    const regValueCmds = () => {
      add('view', '查看这一项', `reg.exe query ${psStr(key)} /v ${psStr(it.valueName)}`);
      add('backup', '导出所在的整个键（.reg）', `${mkdir}reg.exe export ${psStr(key)} ${regFile} /y`);
      add('remove', '只删除这一项', `reg.exe delete ${psStr(key)} /v ${psStr(it.valueName)} /f`, '会修改注册表，先备份');
    };
    const e = it.extra || {};
    switch (it.kind) {
      case 'uninstall': {
        add('view', '打开"设置 → 应用"', 'Start-Process ms-settings:appsfeatures');
        if (e.productCode && e.msi) add('change', '用 Windows Installer 卸载', `msiexec.exe /x ${e.productCode}`, '会弹出卸载向导');
        else if (e.uninstallCmd && it.exists !== false) add('change', '运行它登记的卸载程序', `cmd.exe /c ${psStr(e.uninstallCmd)}`, '会弹出卸载向导');
        regKeyCmds(false);
        break;
      }
      case 'regkey': regKeyCmds(true); break;
      case 'contextmenu': case 'protocol': regKeyCmds(true); break;
      case 'association':
        add('view', '打开"设置 → 默认应用"', 'Start-Process ms-settings:defaultapps');
        add('view', '查看这条关联', `reg.exe query ${psStr(key)} /s`);
        break;
      case 'run':
        add('view', '打开任务管理器的"启动应用"', 'Start-Process taskmgr.exe -ArgumentList \'/7 /startup\'');
        regValueCmds();
        break;
      case 'startup': case 'shortcut':
        add('view', '在资源管理器里选中它', `explorer.exe /select,${psStr(key)}`);
        add('remove', '删除这个快捷方式', `Remove-Item -LiteralPath ${psStr(key)}`, '永久删除，不进回收站');
        break;
      case 'service': {
        const n = psStr(e.serviceName || it.name);
        add('view', '查看服务登记', `sc.exe qc ${n}`);
        add('view', '查看运行状态', `Get-Service -Name ${n} | Format-List *`);
        add('backup', '导出服务登记（.reg）', `${mkdir}reg.exe export ${psStr(key)} ${regFile} /y`);
        add('change', '停止并改成禁用（可改回）', `Stop-Service -Name ${n}; sc.exe config ${n} start= disabled`, '需要管理员');
        add('remove', '删除服务登记', `sc.exe delete ${n}`, '需要管理员；先禁用观察几天');
        break;
      }
      case 'driver': {
        const n = psStr(e.serviceName || it.name);
        add('view', '查看驱动登记', `sc.exe qc ${n}`);
        add('view', '列出驱动仓库里的安装包', 'pnputil.exe /enum-drivers');
        add('backup', '导出驱动登记（.reg）', `${mkdir}reg.exe export ${psStr(key)} ${regFile} /y`);
        add('change', '改成禁用（重启后生效，可改回）', `sc.exe config ${n} start= disabled`, '需要管理员；改前确认它不是硬盘、键盘这类必需设备的驱动');
        add('remove', '删除驱动登记', `sc.exe delete ${n}`, '需要管理员；风险最高，只在禁用观察无异常后做');
        break;
      }
      case 'task': {
        const tp = psStr(e.taskPath || '\\');
        const tn = psStr(e.taskName || it.name);
        add('view', '查看任务详情', `Get-ScheduledTask -TaskPath ${tp} -TaskName ${tn} | Format-List *; (Get-ScheduledTask -TaskPath ${tp} -TaskName ${tn}).Triggers`);
        add('backup', '导出任务（.xml，可再导入）', `${mkdir}Export-ScheduledTask -TaskPath ${tp} -TaskName ${tn} | Out-File "${backupDir}\\${safeName(it.name)}.xml"`);
        add('change', '禁用任务（可改回）', `Disable-ScheduledTask -TaskPath ${tp} -TaskName ${tn}`);
        add('remove', '删除任务', `Unregister-ScheduledTask -TaskPath ${tp} -TaskName ${tn}`, '会让你确认一次');
        break;
      }
      case 'folder': {
        const p = psStr(key);
        add('view', '在资源管理器里打开', `explorer.exe ${p}`);
        add('view', '数一数大小', `Get-ChildItem -LiteralPath ${p} -Recurse -Force -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum | Select-Object Count, @{n='MB';e={[math]::Round($_.Sum/1MB,1)}}`);
        add('backup', '打包备份到桌面', `${mkdir}Compress-Archive -LiteralPath ${p} -DestinationPath "${backupDir}\\${safeName(it.name)}.zip"`, '很大的文件夹会很慢');
        add('remove', '整个删除', `Remove-Item -LiteralPath ${p} -Recurse -Force`, '永久删除，不进回收站；更稳妥的是在资源管理器里删到回收站');
        break;
      }
      case 'path':
        add('view', `查看${e.scope === 'Machine' ? '系统' : '用户'} PATH`, `[Environment]::GetEnvironmentVariable('Path', '${e.scope === 'Machine' ? 'Machine' : 'User'}') -split ';'`);
        add('change', '打开环境变量编辑窗口，删掉这一行', e.scope === 'Machine' ? 'Start-Process SystemPropertiesAdvanced.exe' : 'rundll32.exe sysdm.cpl,EditEnvironmentVariables', '用窗口改最不容易出错');
        break;
      case 'appx':
        add('view', '查看应用包', `Get-AppxPackage -Name ${psStr(it.name)} | Format-List Name, Version, InstallLocation, PackageFullName`);
        add('remove', '卸载这个应用包', `Get-AppxPackage -Name ${psStr(it.name)} | Remove-AppxPackage`, '应用和它的数据会一起删除');
        break;
      case 'wsl': {
        const d = psStr(e.distro || it.name);
        add('view', '列出所有 WSL 发行版', 'wsl.exe --list --verbose');
        add('backup', '导出整台 Linux（.tar）', `${mkdir}wsl.exe --export ${d} "${backupDir}\\${safeName(it.name)}.tar"`, '可能有几个 GB');
        add('remove', '注销并删除这台 Linux', `wsl.exe --unregister ${d}`, '里面的所有文件会一起消失');
        break;
      }
      case 'hosts':
        add('view', '查看 hosts 文件', 'Get-Content "$env:SystemRoot\\System32\\drivers\\etc\\hosts"');
        add('backup', '复制一份 hosts 到桌面', `${mkdir}Copy-Item "$env:SystemRoot\\System32\\drivers\\etc\\hosts" "${backupDir}\\hosts.bak"`);
        add('change', `用管理员记事本打开，删掉第 ${e.line || '?'} 行`, 'Start-Process notepad.exe -Verb RunAs -ArgumentList "$env:SystemRoot\\System32\\drivers\\etc\\hosts"', '需要管理员');
        break;
      case 'firewall': {
        const id = psStr(e.ruleId || it.valueName);
        add('view', '查看这条规则', `Get-NetFirewallRule -Name ${id} | Format-List DisplayName, Direction, Action, Enabled, Profile`);
        add('change', '停用这条规则（可改回）', `Disable-NetFirewallRule -Name ${id}`, '需要管理员');
        add('remove', '删除这条规则', `Remove-NetFirewallRule -Name ${id}`, '需要管理员');
        break;
      }
      default: break;
    }
    return cmds;
  }

  // ============ 汇总与清理路线 ============

  // "名字像、签名却是别人"的条目单独放：不算它的根，也不算进深度
  function summarize(items) {
    const own = items.filter((it) => it.confidence !== 'mismatch');
    const byLayer = { surface: [], strata: [], deep: [], core: [], edge: [] };
    own.forEach((it) => byLayer[it.layer].push(it));
    const depths = own.filter((it) => LAYERS[it.layer].depth > 0).map((it) => LAYERS[it.layer].depth);
    const depth = depths.length ? Math.max(...depths) : 0;
    const deepest = LAYER_ORDER.find((k) => LAYERS[k].depth === depth && depth > 0) || null;
    const byRisk = {};
    Object.keys(RISK).forEach((k) => { byRisk[k] = own.filter((it) => it.risk && it.risk.level === k).length; });
    return {
      total: own.length,
      certain: own.filter((it) => it.confidence === 'certain').length,
      likely: own.filter((it) => it.confidence === 'likely').length,
      broken: own.filter((it) => it.broken || it.residue).length,
      hooks: own.filter((it) => KINDS[it.kind].hook).length,
      running: own.filter((it) => it.running).length,
      mismatch: items.length - own.length,
      lookalikes: items.filter((it) => it.confidence === 'mismatch'),
      byLayer, byRisk, depth, deepest
    };
  }

  // 彻底清理的顺序：先让软件自己走，再关掉会自己醒来的东西，然后才删残留；驱动最后。
  function buildPlan(items) {
    const own = items.filter((it) => it.confidence !== 'mismatch');
    const notKeep = (it) => it.risk.level !== 'keep';
    const pick = (fn) => own.filter(fn);
    const stages = [
      {
        id: 'snapshot', title: '先拍一张"清理前"快照',
        why: '在 iBox 根系探测器里选"保存或对比快照"，起名"清理前"。清完再拍一张对比，就能确认到底拔掉了哪些根，也能在出问题时知道动过什么。',
        items: []
      },
      {
        id: 'uninstall', title: '走正规卸载',
        why: '卸载程序知道自己装了什么：服务、驱动、自启、右键菜单通常会一起拆掉。先让它自己走，跑完后重新勘探一次，下面的步骤只处理还剩下的。',
        items: pick((it) => (it.kind === 'uninstall' && !it.broken) || it.kind === 'appx')
      },
      {
        id: 'stop', title: '退出还在运行的程序',
        why: '文件被程序占着就删不掉，删到一半还可能留下坏掉的半截。先从托盘图标或任务管理器退出它们。',
        items: pick((it) => it.running && notKeep(it))
      },
      {
        id: 'disable', title: '关掉会自己醒来的钩子',
        why: '开机自启、计划任务、服务是"卸载后又复活"的源头。先停用而不是删除：停用随时能改回来，观察几天没问题再删。',
        items: pick((it) => ['run', 'startup', 'task', 'service'].includes(it.kind) && notKeep(it) && !it.broken)
      },
      {
        id: 'reboot', title: '重启电脑，正常用一两天',
        why: '确认电脑和你的其他软件都正常。出了问题，把上一步停用的东西改回来就行。',
        items: []
      },
      {
        id: 'files', title: '删除残留的文件夹和快捷方式',
        why: '先删程序目录，再删数据目录。数据目录里可能有存档、聊天记录、登录状态，先确认或备份。',
        items: pick((it) => ['folder', 'shortcut', 'wsl'].includes(it.kind) && notKeep(it))
          .sort((a, b) => ((a.extra || {}).area === 'program' ? 0 : 1) - ((b.extra || {}).area === 'program' ? 0 : 1))
      },
      {
        id: 'registry', title: '清理注册表和系统登记',
        why: '每删一项前先导出 .reg 备份（命令里已经写好），存到桌面的"根系备份"文件夹。断根（指向的文件已经不在的登记）可以放心清。',
        items: pick((it) => ['regkey', 'contextmenu', 'protocol', 'association', 'path'].includes(it.kind) && notKeep(it)
          || (['run', 'startup', 'task', 'service', 'uninstall'].includes(it.kind) && it.broken))
      },
      {
        id: 'core', title: '最后处理驱动',
        why: '风险最高的一步。只处理卸载后还在、而且确认属于它的驱动：先禁用、重启、观察几天，再删除登记；驱动仓库里的安装包用 pnputil 清。',
        items: pick((it) => it.kind === 'driver' && (it.broken || it.confidence === 'certain'))
      },
      {
        id: 'edge', title: '检查网络痕迹',
        why: 'hosts 条目和防火墙规则不会让软件复活，但会继续影响网络。确认不需要后再删。',
        items: pick((it) => ['hosts', 'firewall'].includes(it.kind) && notKeep(it))
      },
      {
        id: 'verify', title: '再探一次，拍"清理后"快照',
        why: '重新勘探这个关键词，或者用"清理前"和"清理后"两张快照对比。还剩下的根会清清楚楚地列出来。',
        items: []
      }
    ];
    const keep = own.filter((it) => it.risk.level === 'keep');
    return { stages: stages.filter((s) => s.items.length || ['snapshot', 'reboot', 'verify'].includes(s.id)), keep };
  }

  // Echo 对结果的一句话
  function echoLine(sum, subject) {
    if (!sum.total) return `灯下找不到「${subject}」的根。要么它从没来过，要么走得很干净。`;
    if (sum.broken && sum.broken === sum.total) return `「${subject}」的人已经走了，可 ${sum.broken} 条根还留在地里，全是断的。`;
    if (sum.broken) return `${sum.total} 条根里，有 ${sum.broken} 条已经断了：登记还在，要找的文件却不见了。`;
    if (sum.deepest === 'core') return `「${subject}」的根一直扎到了核心层：它在内核里装了驱动。`;
    if (sum.depth <= 1) return `「${subject}」只在地表留下了一点痕迹，是个讲究的住客。`;
    return `「${subject}」在 ${sum.depth} 层地里扎了 ${sum.total} 条根，其中 ${sum.hooks} 条是会自己醒来的钩子。`;
  }

  // ============ 快照对比 ============

  function recordKey(r) { return `${r.kind}|${lc(r.location)}|${lc(r.valueName)}|${lc(r.name)}`; }

  function diffSnapshots(before, after, final) {
    const keysOf = (snap) => new Map((snap.records || []).map((r) => [recordKey(r), r]));
    const a = keysOf(before);
    const b = keysOf(after);
    const added = [...b.entries()].filter(([k]) => !a.has(k)).map(([, r]) => r);
    const removed = [...a.entries()].filter(([k]) => !b.has(k)).map(([, r]) => r);
    let leftover = null;
    let cleaned = null;
    if (final) {
      const c = keysOf(final);
      leftover = added.filter((r) => c.has(recordKey(r))).map((r) => c.get(recordKey(r)));
      cleaned = added.filter((r) => !c.has(recordKey(r)));
    }
    return { added, removed, leftover, cleaned };
  }

  // 快照对比里的记录：不需要认亲，前后一比就是铁证
  function asItems(records, isLeftover) {
    return records.filter((r) => KINDS[r.kind]).map((r) => enrich({
      ...r,
      extra: r.extra || {},
      layer: KINDS[r.kind].layer,
      confidence: 'certain',
      reason: isLeftover ? '装上时出现，卸载后还在' : '这段时间里新出现的',
      broken: r.exists === false,
      residue: !!isLeftover
    }));
  }

  return {
    P8, LAYERS, LAYER_ORDER, KINDS, SIG_TEXT, RISK, ARTICLE,
    parseKeywords, words, wordHit, pathCore, hitOf, keywordHit, findFamily, attribute,
    assessRisk, commandsFor, psStr, summarize, buildPlan, echoLine,
    recordKey, diffSnapshots, asItems
  };
});
