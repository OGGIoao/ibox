// 根系探测器：画面层。把 probe.js 的判断结果画成根系图、逐条档案和清理路线。
// 只在浏览器里运行；全部内容由数据生成，不联网，不加载任何外部文件。
(function (root) {
  'use strict';
  const R = root.RootProbe;
  const P8 = R.P8;

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const clip = (s, n) => { s = String(s || ''); return s.length > n ? s.slice(0, n - 1) + '…' : s; };
  const textWidth = (s, size) => [...String(s)].reduce((w, ch) => w + (ch.charCodeAt(0) > 0x2e80 ? size : size * 0.55), 0);
  const fitText = (s, width, size) => {
    s = String(s || '');
    if (textWidth(s, size) <= width) return s;
    let out = '';
    for (const ch of s) { if (textWidth(out + ch + '…', size) > width) break; out += ch; }
    return out + '…';
  };
  const CONF = { certain: '已核实', likely: '待核对', mismatch: '名字像，签名是别人' };
  const CMD_TYPE = { view: '查看', backup: '备份', change: '停用 / 卸载', remove: '删除' };

  // ============ 根系图（SVG） ============
  // 每一层一条色带；同一种类的根收成一束，末端是一个写着名字的节点。
  // 线的颜色说"多确定"，线的粗细说"有多少条"，节点上的标记说"会不会自己醒来"。
  function groupsOf(list) {
    const map = new Map();
    list.forEach((it) => {
      const g = map.get(it.kind) || { kind: it.kind, items: [] };
      g.items.push(it);
      map.set(it.kind, g);
    });
    return [...map.values()].map((g) => {
      const certain = g.items.filter((it) => it.confidence === 'certain').length;
      const broken = g.items.filter((it) => it.broken || it.residue).length;
      const status = broken ? 'broken' : certain === g.items.length ? 'certain' : certain ? 'mixed' : 'likely';
      return { ...g, certain, broken, status, hook: R.KINDS[g.kind].hook };
    }).sort((a, b) => b.items.length - a.items.length);
  }

  const STATUS_COLOR = { certain: P8.yellow, mixed: P8.yellow, likely: P8.blue, broken: P8.red };

  function buildMap(model) {
    // 布局：左边是层的说明栏；中间是一束"根道"（每个节点一条，互不交叉）；右边三列节点。
    const W = 1200;
    const LEFT = 300;
    const COLS = 3;
    const NODE_H = 78;
    const ROW_GAP = 30;
    const LANE = 9;
    const LABEL_W = LEFT - 16 - 28 - 14;
    const out = [];
    const counts = R.LAYER_ORDER.map((k) => groupsOf(model.sum.byLayer[k]).length);
    const laneCount = Math.max(1, counts.reduce((a, b) => a + b, 0));
    const trunkLeft = LEFT + 24;
    const trunkRight = trunkLeft + (laneCount - 1) * LANE;
    const nodeLeft = trunkRight + 34;
    const colW = (W - 20 - nodeLeft) / COLS;
    const NODE_W = Math.min(262, colW - 18);
    const islandX = (trunkLeft + trunkRight) / 2 + 40;
    const islandY = 150;
    let y = 236;
    const nodes = [];
    const bands = [];
    R.LAYER_ORDER.forEach((key) => {
      const groups = groupsOf(model.sum.byLayer[key]);
      const rows = Math.max(1, Math.ceil(groups.length / COLS));
      // 带子的高度取两者中大的：放下节点所需，和左边说明栏所需（标题 + 说明 + 例子 + 底部计数）
      const L = R.LAYERS[key];
      const labelH = 66 + wrapLines(L.desc, LABEL_W, 15).length * 21 + wrapLines(L.examples, LABEL_W, 13).length * 19 + 34;
      const h = Math.max(40 + rows * (NODE_H + ROW_GAP), labelH);
      bands.push({ key, y, h, groups });
      groups.forEach((g, i) => {
        const row = Math.floor(i / COLS);
        nodes.push({ ...g, layer: key, col: i % COLS, x: nodeLeft + (i % COLS) * colW, y: y + 40 + row * (NODE_H + ROW_GAP) });
      });
      y += h;
    });
    const H = y + 120;

    out.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="Microsoft YaHei, PingFang SC, sans-serif" role="img" aria-label="根系图">`);
    out.push(`<rect width="${W}" height="${H}" fill="#0b0f20"/>`);
    // 夜空里的星点（固定伪随机，同一个关键词每次一样）
    let seed = 7;
    for (const ch of model.title) seed = (seed * 31 + ch.codePointAt(0)) % 100000;
    const rnd = () => { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };
    for (let i = 0; i < 46; i += 1) out.push(`<rect x="${Math.floor(rnd() * W)}" y="${Math.floor(rnd() * 200)}" width="3" height="3" fill="${i % 3 ? P8.darkGray : P8.lightGray}"/>`);
    // 标题放在小岛右边
    const tx0 = islandX + 200;
    out.push(`<text x="${tx0}" y="70" fill="${P8.blue}" font-size="20" font-weight="bold">根系探测器</text>`);
    out.push(`<text x="${tx0}" y="118" fill="${P8.white}" font-size="${model.title.length > 12 ? 32 : 44}" font-weight="bold">${esc(clip(model.title, 22))}</text>`);
    out.push(`<text x="${tx0}" y="154" fill="${P8.lightGray}" font-size="18">${esc(model.subtitle)}</text>`);
    out.push(`<text x="${tx0}" y="182" fill="${P8.peach}" font-size="15">${esc(model.date)}</text>`);
    out.push(`<text x="40" y="200" fill="${P8.lightGray}" font-size="14">↓ 越往下，扎得越深、越难拔</text>`);

    // 色带：左侧写清"这一层是什么"
    bands.forEach((b) => {
      const L = R.LAYERS[b.key];
      const list = model.sum.byLayer[b.key];
      const hooks = list.filter((it) => R.KINDS[it.kind].hook).length;
      out.push(`<rect x="0" y="${b.y}" width="${W}" height="${b.h}" fill="${L.band}" opacity="0.55"/>`);
      out.push(`<rect x="0" y="${b.y}" width="${W}" height="2" fill="#000" opacity="0.5"/>`);
      out.push(`<rect x="0" y="${b.y}" width="${LEFT - 16}" height="${b.h}" fill="#000" opacity="0.28"/>`);
      out.push(`<text x="28" y="${b.y + 40}" fill="${P8.white}" font-size="26" font-weight="bold">${esc(L.name)}</text>`);
      out.push(`<text x="96" y="${b.y + 40}" fill="${P8.peach}" font-size="15">${L.depth ? '第 ' + L.depth + ' 层' : '不分深浅'}</text>`);
      const ny = wrapSvg(out, L.desc, 28, b.y + 66, 15, P8.white, LABEL_W);
      wrapSvg(out, L.examples, 28, ny, 13, P8.lightGray, LABEL_W);
      out.push(`<text x="28" y="${b.y + b.h - 14}" fill="${list.length ? P8.yellow : P8.lightGray}" font-size="16" font-weight="bold">${list.length ? `${list.length} 条根${hooks ? ' · ' + hooks + ' 个会自启' : ''}` : '没有找到'}</text>`);
      if (!b.groups.length) out.push(`<text x="${nodeLeft}" y="${b.y + 70}" fill="${P8.lightGray}" font-size="16" opacity="0.8">这一层没有找到它的根</text>`);
    });

    // 根：先在自己的根道里笔直往下，到节点那一行的上方拐弯，再落到节点上沿。
    // 越浅的节点用越靠右的根道，于是横着走的那一段永远不会压过还在往下走的根。
    // 同一行里，右边的节点先拐弯（更高、根道更靠右），左边的后拐，这样横线和竖线不会交叉。
    const laneOrder = nodes.map((n, i) => i).sort((a, b) => (nodes[a].y - nodes[b].y) || (nodes[b].col - nodes[a].col));
    laneOrder.forEach((idx, k) => { nodes[idx].lane = k; });
    nodes.forEach((n) => {
      const lx = trunkRight - n.lane * LANE;
      const cx = n.x + NODE_W / 2;
      const turnY = n.y - 10 - n.col * 6;
      const r = 10;
      const color = STATUS_COLOR[n.status];
      const width = 2 + Math.min(n.items.length, 6) * 0.8;
      const dash = n.status === 'likely' ? ' stroke-dasharray="9 6"' : n.status === 'broken' ? ' stroke-dasharray="2 6"' : '';
      out.push(`<path d="M ${lx} ${islandY + 46} L ${lx} ${turnY - r} Q ${lx} ${turnY} ${lx + r} ${turnY} L ${cx - r} ${turnY} Q ${cx} ${turnY} ${cx} ${turnY + r} L ${cx} ${n.y}" fill="none" stroke="${color}" stroke-width="${width.toFixed(1)}" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"${dash}/>`);
    });
    // 小岛：一个漂浮的文件夹，根道从它底下长出来
    out.push(`<rect x="${islandX - 150}" y="${islandY - 78}" width="110" height="26" fill="${P8.yellow}"/>`);
    out.push(`<rect x="${islandX - 150}" y="${islandY - 56}" width="300" height="70" fill="${P8.yellow}"/>`);
    out.push(`<rect x="${islandX - 150}" y="${islandY + 6}" width="300" height="10" fill="${P8.orange}"/>`);
    out.push(`<path d="M ${islandX - 150} ${islandY + 16} L ${islandX + 150} ${islandY + 16} L ${islandX + 70} ${islandY + 50} L ${islandX - 110} ${islandY + 50} Z" fill="${P8.brown}"/>`);
    out.push(`<text x="${islandX}" y="${islandY - 14}" fill="#000" font-size="26" font-weight="bold" text-anchor="middle">${esc(clip(model.title, 14))}</text>`);

    // 节点：种类 × 数量、代表性的名字、标记
    nodes.forEach((n) => {
      const color = STATUS_COLOR[n.status];
      // 名字去重后按像素宽度截断：中文约 14px、英文约 7.5px，超出节点宽度就以 … 收尾
      const uniq = [...new Set(n.items.map((it) => it.name))];
      const names = fitText(uniq.join('、'), NODE_W - 28, 14);
      const tags = [];
      if (n.hook) tags.push(['◆ 会自己醒来', P8.orange]);
      if (n.broken) tags.push([`✕ ${n.broken} 条断根`, P8.red]);
      if (n.items.length - n.certain) tags.push([`? ${n.items.length - n.certain} 条待核对`, P8.blue]);
      out.push(`<a href="#g-${n.kind}" class="map-node" data-kind="${n.kind}"><g>`);
      out.push(`<rect x="${n.x}" y="${n.y}" width="${NODE_W}" height="${NODE_H}" rx="4" fill="#0e1430" stroke="${color}" stroke-width="3"${n.status === 'likely' ? ' stroke-dasharray="8 5"' : ''}/>`);
      out.push(`<text x="${n.x + 14}" y="${n.y + 27}" fill="${P8.white}" font-size="18" font-weight="bold">${esc(R.KINDS[n.kind].label)} ×${n.items.length}</text>`);
      out.push(`<text x="${n.x + 14}" y="${n.y + 50}" fill="${P8.lightGray}" font-size="14">${esc(names)}</text>`);
      let tx = n.x + 14;
      tags.forEach(([t, c]) => { out.push(`<text x="${tx}" y="${n.y + 70}" fill="${c}" font-size="12">${esc(t)}</text>`); tx += t.length * 12 + 14; });
      out.push('</g></a>');
    });

    // 图例
    const ly = H - 80;
    out.push(`<rect x="0" y="${ly - 20}" width="${W}" height="100" fill="#000" opacity="0.6"/>`);
    const legend = [
      [P8.yellow, '', '实线黄：已核实属于它'], [P8.blue, '9 6', '虚线蓝：名字对得上，待核对'],
      [P8.red, '2 6', '点线红：断根，指向的东西已不在'], [P8.lightGray, '', '越粗：这一束里的根越多']
    ];
    legend.forEach(([c, d, t], i) => {
      const x = 40 + i * 285;
      out.push(`<line x1="${x}" y1="${ly + 6}" x2="${x + 40}" y2="${ly + 6}" stroke="${c}" stroke-width="${i === 3 ? 7 : 4}"${d ? ` stroke-dasharray="${d}"` : ''}/>`);
      out.push(`<text x="${x + 50}" y="${ly + 12}" fill="${P8.lightGray}" font-size="14">${esc(t)}</text>`);
    });
    out.push(`<text x="40" y="${ly + 46}" fill="${P8.orange}" font-size="15">◆ 会自己醒来：开机、登录、到点或你右键时会自动运行</text>`);
    out.push(`<text x="${W - 40}" y="${ly + 46}" fill="${P8.darkGray}" font-size="14" text-anchor="end">数字文明 · iBox 根系探测器 · 只读勘探</text>`);
    out.push('</svg>');
    return out.join('');
  }

  // 按像素宽度折行：汉字一个一个排，英文单词和" · "分隔不拆开。
  function wrapLines(text, width, size) {
    // 带" · "的是并列的例子：整项不拆；其余文字按汉字/英文单词拆。
    const tokens = String(text).includes(' · ')
      ? String(text).split(' · ').map((t, i) => (i ? ' · ' : '') + t)
      : String(text).match(/[⺀-￿]|[^\s⺀-￿]+|\s+/g) || [];
    const lines = [''];
    tokens.forEach((t) => {
      const cur = lines[lines.length - 1];
      if (cur && textWidth(cur + t, size) > width) lines.push(t.replace(/^\s*·?\s*/, ''));
      else lines[lines.length - 1] = cur + t;
    });
    return lines.filter(Boolean);
  }

  // 画折好的行，返回下一段文字该从哪个 y 开始。
  function wrapSvg(out, text, x, y, size, color, width) {
    const lines = wrapLines(text, width, size);
    lines.forEach((l, i) => out.push(`<text x="${x}" y="${y + i * (size + 6)}" fill="${color}" font-size="${size}">${esc(l)}</text>`));
    return y + lines.length * (size + 6);
  }

  // ============ 档案卡 ============

  function chip(text, cls, title) { return `<span class="chip ${cls || ''}"${title ? ` title="${esc(title)}"` : ''}>${esc(text)}</span>`; }

  function copyBtn(text) { return `<button class="copy" data-copy="${esc(text)}" title="复制">复制</button>`; }

  function itemCard(it, kw) {
    const risk = it.risk;
    const flags = [it.confidence, `risk-${risk.level}`];
    if (it.hook) flags.push('hook');
    if (it.broken || it.residue) flags.push('broken');
    if (it.running) flags.push('running');
    const chips = [
      chip(CONF[it.confidence], it.confidence),
      `<span class="chip risk" style="--c:${R.RISK[risk.level].color}">${esc(risk.label)}</span>`,
      it.hook ? chip('◆ 会自己醒来', 'hook') : '',
      it.running ? chip('正在运行', 'running', it.running) : '',
      it.broken ? chip('✕ 断根：目标已不在', 'broken') : '',
      it.residue ? chip('卸载后残留', 'broken') : ''
    ].join('');
    const where = [];
    where.push(`<div class="kv"><span>登记在</span><code>${esc(it.location)}${it.valueName ? `<b class="val"> → 值「${esc(it.valueName)}」</b>` : ''}</code>${copyBtn(it.location)}</div>`);
    if (it.target) where.push(`<div class="kv"><span>真正指向</span><code>${esc(it.target)}</code>${copyBtn(it.target)}</div>`);
    if (it.host) where.push(`<div class="kv"><span>经由</span><code>${esc(it.host)}</code><em>它只是帮忙运行的系统程序（宿主），真正被运行的是上面那个文件</em></div>`);
    const details = Object.entries(it.details || {});
    const sigText = it.sig ? `${R.SIG_TEXT[it.sig] || it.sig}${it.signer ? '：' + it.signer : ''}` : (it.target ? '没有验签名（不是会自启的种类，且名字不沾边）' : '');
    const cmds = (it.commands || []).map((c) => `<div class="cmd t-${c.type}"><span class="ctype">${esc(CMD_TYPE[c.type])}</span><span class="clabel">${esc(c.label)}${c.note ? `<em>${esc(c.note)}</em>` : ''}</span><code>${esc(c.cmd)}</code>${copyBtn(c.cmd)}</div>`).join('');
    const search = [it.name, it.location, it.target, R.KINDS[it.kind].label, ...details.map(([, v]) => v)].join(' ').toLowerCase();
    return `<details class="item" data-key="${esc(R.recordKey(it))}" data-flags="${flags.join(' ')}" data-search="${esc(search)}">
      <summary><span class="iname">${esc(it.name)}</span><span class="chips">${chips}</span></summary>
      <div class="ibody">
        <h5>位置</h5>${where.join('')}
        ${details.length ? `<h5>登记了什么</h5><table class="details">${details.map(([k, v]) => `<tr><th>${esc(k)}</th><td>${esc(v)}</td></tr>`).join('')}</table>` : ''}
        <h5>为什么认为它属于「${esc(kw)}」</h5><p>${esc(it.reason)}${sigText ? `<br><span class="muted">签名：${esc(sigText)}</span>` : ''}</p>
        <h5>能不能删</h5><div class="riskbox" style="--c:${R.RISK[risk.level].color}"><b>${esc(risk.label)}</b><p>${esc(risk.why)}</p>${risk.warnings.length ? `<ul>${risk.warnings.map((w) => `<li>${esc(w)}</li>`).join('')}</ul>` : ''}</div>
        ${cmds ? `<h5>命令 <span class="muted">（在 PowerShell 里运行；查看类只读，其余会修改电脑，由你决定）</span></h5><div class="cmds">${cmds}</div>` : ''}
      </div></details>`;
  }

  // ============ 整页 ============

  function render(data) {
    const app = document.getElementById('app');
    const date = (data.generatedAt || '').replace('T', ' ').slice(0, 16);
    const gl = data.global || {};
    let items; let sum; let title; let subtitle; let echo; let att = null; let diff = null;
    if (data.mode === 'compare') {
      const snaps = data.snapshots;
      diff = R.diffSnapshots(snaps[0], snaps[1], snaps[2]);
      items = diff.leftover ? R.asItems(diff.leftover, true) : R.asItems(diff.added, false);
      sum = R.summarize(items);
      title = diff.leftover ? '卸载之后还剩什么' : '这段时间多了什么';
      subtitle = snaps.map((s) => `「${s.label}」`).join(' → ');
      echo = diff.leftover
        ? (diff.leftover.length ? `装上时多长出了 ${diff.added.length} 条根，卸载之后还有 ${diff.leftover.length} 条留在地里。` : `卸载得很干净：装上时多长出的 ${diff.added.length} 条根，全被拔掉了。`)
        : (diff.added.length ? `这段时间里，电脑多长出了 ${diff.added.length} 条根，少了 ${diff.removed.length} 条。` : '这段时间里，地下什么也没变。');
    } else {
      att = R.attribute(data.records, data.keyword);
      items = att.items;
      sum = R.summarize(items);
      title = data.keyword;
      subtitle = sum.total ? `根扎到了第 ${sum.depth} 层${sum.deepest ? '：' + R.LAYERS[sum.deepest].name : ''}` : '没有找到它的根';
      echo = R.echoLine(sum, title);
    }
    document.title = `根系探测器｜${title}`;
    const own = items.filter((it) => it.confidence !== 'mismatch');
    const plan = R.buildPlan(items);
    const kw = data.mode === 'compare' ? '这次变化' : data.keyword;
    let html = '';

    // —— 头部 ——
    html += `<header class="top"><div><p class="eyebrow">根系探测器 · ${data.mode === 'compare' ? '快照对比' : '勘探'}</p><h1>${esc(title)}</h1>
      <p class="echo">${esc(echo)}</p>
      <p class="muted">${esc(date)} · ${esc(gl.os || '')}${gl.seconds ? ` · 用时 ${gl.seconds} 秒` : ''}${data.records ? ` · 翻了 ${data.records.length} 处登记` : ''} · ${gl.admin ? '以管理员身份运行' : '普通权限运行'}</p></div>
      <nav class="toc"><a href="#map">根系图</a><a href="#family">认亲依据</a><a href="#dossier">逐条档案</a><a href="#plan">彻底清理路线</a><a href="#scope">查了哪里</a></nav></header>`;
    html += `<section class="stats">
      <div class="stat"><b>${sum.total}</b><span>条根</span><small>${sum.certain} 已核实 · ${sum.likely} 待核对</small></div>
      <div class="stat orange"><b>${sum.hooks}</b><span>个会自己醒来</span><small>开机、登录、到点或右键时运行</small></div>
      <div class="stat red"><b>${sum.broken}</b><span>条断根</span><small>登记还在，东西没了</small></div>
      <div class="stat redline"><b>${sum.byRisk.keep || 0}</b><span>条不要手动删</span><small>驱动、共用组件等</small></div>
      <div class="stat"><b>${sum.depth}</b><span>扎到第几层</span><small>${sum.deepest ? R.LAYERS[sum.deepest].name + '：' + R.LAYERS[sum.deepest].desc : '—'}</small></div>
    </section>`;

    // —— 根系图 ——
    html += `<section id="map"><div class="sechead"><h2>根系图</h2><div class="actions"><button class="primary" id="save">保存为图片</button></div></div>
      <p class="muted">小岛是软件本身，每一条色带是电脑里的一层，越往下越深、越难拔。同一种类的根收成一束，点节点跳到对应的档案。</p>
      <div class="mapwrap" id="mapwrap">${buildMap({ title, subtitle, sum, date: date.slice(0, 10) })}</div></section>`;

    // —— 认亲依据 ——
    html += '<section id="family"><h2>认亲依据</h2>';
    if (data.mode === 'compare') {
      html += `<p>快照对比不需要认亲：前后两次一比，新出现的就是铁证。</p><ul>${data.snapshots.map((s) => `<li>「${esc(s.label)}」 ${esc((s.takenAt || '').replace('T', ' ').slice(0, 16))}，${(s.records || []).length} 处登记</li>`).join('')}</ul>
        <p>新出现 <b>${diff.added.length}</b> 处，消失 <b>${diff.removed.length}</b> 处${diff.leftover ? `；新出现的里面，卸载后还剩 <b class="red">${diff.leftover.length}</b> 处，被清掉 ${diff.cleaned.length} 处` : ''}。</p>`;
      const schemas = new Set(data.snapshots.map((s) => s.schema || 1));
      if (schemas.size > 1) html += '<p class="warn">这几张快照是不同版本的 iBox 拍的，登记位置的写法不一样，对比结果会有大量假的"新出现"。请用同一版本重新拍。</p>';
    } else {
      html += `<p>关键词按<b>整词开头</b>匹配：名字里要有一个以「${esc(data.keyword)}」开头的词才算（例如 logi 能对上 Logitech、LogiOptionsPlus，对不上 Technologies、QLogic）。中文关键词按包含匹配。</p>`;
      if (att.family.length) {
        html += `<p>下面这些签名者拿得出硬证据，算作一家：签名者名字本身对得上，或者签名的文件就在它的安装目录里。签名者是他们的东西，即使名字里没有「${esc(data.keyword)}」，也算它的根。</p>
          <div class="family">${att.family.map((f) => `<div class="fam"><b>${esc(f.signer)}</b><span>${f.count} 个文件 · ${f.bySigner ? '签名者名字对得上' : '文件在它的安装目录里'}</span><code>${esc(f.examples[0] || '')}</code></div>`).join('')}</div>`;
      } else if (sum.total) {
        html += '<p class="warn">没有找到这个软件自己的有效签名，下面的结果主要按名字和安装目录判断，"待核对"的请逐条确认。</p>';
      }
      if (att.anchors.length) html += `<details class="plain"><summary>它的"家"（安装目录，${att.anchors.length} 个）</summary><ul>${att.anchors.map((a) => `<li><code>${esc(a.path)}</code> <span class="muted">${esc(a.why)}</span></li>`).join('')}</ul></details>`;
      html += '<p class="muted">名字可以撞，也可以冒充；签名才是身份证。只是名字像、签名却是别人的，放在页面最后的"名字像它，却不是它"里，不算它的根。</p>';
    }
    html += '</section>';

    // —— 逐条档案 ——
    const count = (f) => own.filter(f).length;
    const filters = [
      ['all', '全部', own.length], ['hook', '◆ 会自己醒来', count((it) => it.hook)], ['broken', '✕ 断根', count((it) => it.broken || it.residue)],
      ['likely', '? 待核对', count((it) => it.confidence === 'likely')], ['running', '正在运行', count((it) => it.running)],
      ...Object.keys(R.RISK).map((k) => [`risk-${k}`, R.RISK[k].label, count((it) => it.risk.level === k)])
    ].filter(([, , n], i) => i === 0 || n);
    html += `<section id="dossier"><div class="sechead"><h2>逐条档案</h2></div>
      <p class="muted">每条根展开后有四块：<b>位置</b>（能复制的完整路径）、<b>登记了什么</b>、<b>能不能删</b>，以及查看、备份、停用、删除的<b>命令</b>。这个工具只读，不会替你执行任何命令。</p>
      <div class="filters">${filters.map(([k, label, n], i) => `<button class="f${i === 0 ? ' on' : ''}" data-f="${k}">${esc(label)} <b>${n}</b></button>`).join('')}
      <input id="q" type="search" placeholder="在档案里搜索名字或路径"><button id="expand">全部展开</button></div>`;
    if (!own.length) html += '<p class="muted">没有找到。</p>';
    R.LAYER_ORDER.forEach((key) => {
      const list = sum.byLayer[key];
      if (!list.length) return;
      const L = R.LAYERS[key];
      html += `<div class="layer" style="--band:${L.band}"><h3><span class="lname">${esc(L.name)}</span>${esc(L.desc)} <span class="muted">· ${list.length} 条</span></h3>`;
      groupsOf(list).forEach((g) => {
        const K = R.KINDS[g.kind];
        html += `<div class="group" id="g-${g.kind}"><h4>${esc(K.label)} <span class="muted">${g.items.length} 条</span>${K.hook ? ' ' + chip('◆ 会自己醒来', 'hook') : ''}</h4>
          <details class="explain"><summary>它是什么、系统怎么用它、你自己怎么去看</summary><p>${esc(K.explain)}</p><p><b>自己去看：</b>${esc(K.manual)}</p></details>
          ${g.items.sort((a, b) => b.risk.level.localeCompare(a.risk.level)).map((it) => itemCard(it, kw)).join('')}</div>`;
      });
      html += '</div>';
    });
    html += '</section>';

    // —— 清理路线 ——
    html += `<section id="plan"><h2>彻底清理路线</h2>
      <p>想把它从这台电脑上彻底请走，按下面的顺序来。每一步都只列出这次查到的、和这一步有关的根；每一项的完整命令在上面的档案里。<b>这个工具不会替你删任何东西。</b></p>
      <ol class="plan">${plan.stages.map((s) => `<li><h3>${esc(s.title)}</h3><p>${esc(s.why)}</p>${s.items.length ? `<ul>${s.items.map((it) => {
        const main = (it.commands || []).find((c) => c.type === (s.id === 'disable' ? 'change' : s.id === 'uninstall' ? 'change' : 'backup')) || (it.commands || [])[0];
        return `<li><a href="#" data-goto="${esc(R.recordKey(it))}">${esc(it.name)}</a> <span class="muted">${esc(R.KINDS[it.kind].label)} · ${esc(it.risk.label)}</span>${it.confidence === 'likely' ? ' ' + chip('待核对', 'likely') : ''}${main ? `<div class="cmd mini t-${main.type}"><code>${esc(main.cmd)}</code>${copyBtn(main.cmd)}</div>` : ''}</li>`;
      }).join('')}</ul>` : ''}</li>`).join('')}</ol>`;
    if (plan.keep.length) {
      html += `<div class="keepbox"><h3>这些先别动</h3><p>它们被标成"不要手动删"。如果正规卸载后它们还在，再逐条看档案里的理由。</p><ul>${plan.keep.map((it) => `<li><b>${esc(it.name)}</b> <span class="muted">${esc(R.KINDS[it.kind].label)}</span> — ${esc(it.risk.why)}</li>`).join('')}</ul></div>`;
    }
    html += `<div class="note"><b>备份放在哪：</b>档案里的备份命令统一存到桌面的"根系备份"文件夹。.reg 文件双击就能把注册表导回去；任务的 .xml 可在任务计划程序里"导入任务"。</div></section>`;

    // —— 名字像它，却不是它 ——
    if (sum.lookalikes.length) {
      html += `<section id="lookalikes"><h2>名字像它，却不是它</h2><p class="muted">下面 ${sum.lookalikes.length} 处名字里也带着关键词，但签名属于别人，所以没有算作它的根。不要按它的清理路线去删它们。</p>
        ${sum.lookalikes.map((it) => `<div class="look"><b>${esc(it.name)}</b> ${chip(R.KINDS[it.kind].label, 'mismatch')}<div class="muted">${esc(it.reason)}</div>${it.target ? `<code>${esc(it.target)}</code>` : ''}</div>`).join('')}</section>`;
    }

    // —— 全局与范围 ——
    html += `<section id="scope"><h2>每次都值得看一眼</h2>
      <p>hosts 文件里有 <b>${gl.hostsEntries || 0}</b> 条生效的条目${gl.hostsEntries ? '（和这个软件有关的会出现在"横切"一层）' : '，是干净的'}。系统代理：${gl.proxyEnabled ? `<b class="red">已开启（${esc(gl.proxyServer)}）</b>，如果你没有主动设置过，值得查一查是谁改的` : '未开启'}${gl.proxyScript ? `；自动代理脚本：<code>${esc(gl.proxyScript)}</code>` : ''}。</p>
      <h2>这次查了哪里、没查哪里</h2>
      <div class="scope"><div><h3>查了</h3><ul>${R.LAYER_ORDER.map((k) => `<li><b>${esc(R.LAYERS[k].name)}</b>：${esc(R.LAYERS[k].examples)}</li>`).join('')}</ul></div>
      <div><h3>没查（同样可能藏着足迹）</h3><ul>
        <li>COM 组件登记（HKCR\\CLSID 里成千上万条，只顺着右键菜单和计划任务查了用到的那些）</li>
        <li>驱动仓库 DriverStore 里的安装包（用 pnputil /enum-drivers 自己看）</li>
        <li>根证书、浏览器扩展和主页设置、Office 加载项</li>
        <li>杀毒软件的信任列表（需要管理员权限）</li>
        <li>其他用户账户下的设置和文件夹、临时文件夹里的安装包残骸</li>
        <li>文件夹只查了各个目录的第一层，更深处的同名文件夹不会单独列出</li></ul></div></div>
      ${(gl.notes || []).length ? `<p class="warn">这次有读不到的地方：${gl.notes.map((n) => `${esc(n.section)}：${esc(n.message)}`).join('；')}</p>` : ''}
      <p class="muted">只读勘探，不联网，不上传。报告里的用户名和用户目录已经换成占位符。想知道每一部分是怎么查出来的：<a href="${R.ARTICLE}" target="_blank" rel="noopener">根系探测器源码讲解</a>。</p></section>`;

    app.innerHTML = html;
    wire();
  }

  // ============ 交互 ============

  function wire() {
    const app = document.getElementById('app');
    const copy = (text, btn) => {
      const done = () => { btn.textContent = '已复制'; setTimeout(() => { btn.textContent = '复制'; }, 1200); };
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done, () => fallback(text, done));
      else fallback(text, done);
    };
    const fallback = (text, done) => {
      const ta = document.createElement('textarea');
      ta.value = text; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); done(); } catch (e) { /* 复制不了就算了，文字还在页面上 */ }
      ta.remove();
    };
    app.addEventListener('click', (ev) => {
      const b = ev.target.closest('button.copy');
      if (b) { ev.preventDefault(); copy(b.dataset.copy, b); return; }
      const node = ev.target.closest('a.map-node');
      if (node) { ev.preventDefault(); openGroup(node.dataset.kind); return; }
      const go = ev.target.closest('a[data-goto]');
      if (go) { ev.preventDefault(); openItem(go.dataset.goto); }
    });
    // 筛选
    let active = 'all';
    const apply = () => {
      const q = (document.getElementById('q').value || '').trim().toLowerCase();
      document.querySelectorAll('#dossier details.item').forEach((d) => {
        const okF = active === 'all' || d.dataset.flags.split(' ').includes(active);
        const okQ = !q || d.dataset.search.includes(q);
        d.style.display = okF && okQ ? '' : 'none';
      });
      document.querySelectorAll('#dossier .group').forEach((g) => { g.style.display = g.querySelector('details.item:not([style*="none"])') ? '' : 'none'; });
      document.querySelectorAll('#dossier .layer').forEach((l) => { l.style.display = l.querySelector('.group:not([style*="none"])') ? '' : 'none'; });
    };
    document.querySelectorAll('.filters button.f').forEach((b) => b.addEventListener('click', () => {
      document.querySelectorAll('.filters button.f').forEach((x) => x.classList.remove('on'));
      b.classList.add('on'); active = b.dataset.f; apply();
    }));
    const q = document.getElementById('q');
    if (q) q.addEventListener('input', apply);
    const ex = document.getElementById('expand');
    if (ex) ex.addEventListener('click', () => {
      const open = ex.textContent === '全部展开';
      document.querySelectorAll('#dossier details.item').forEach((d) => { if (d.style.display !== 'none') d.open = open; });
      ex.textContent = open ? '全部收起' : '全部展开';
    });
    const save = document.getElementById('save');
    if (save) save.addEventListener('click', saveMap);
  }

  function openGroup(kind) {
    const g = document.getElementById(`g-${kind}`);
    if (!g) return;
    g.scrollIntoView({ behavior: 'smooth', block: 'start' });
    g.classList.add('flash'); setTimeout(() => g.classList.remove('flash'), 1400);
  }

  function openItem(key) {
    const d = [...document.querySelectorAll('#dossier details.item')].find((x) => x.dataset.key === key);
    if (!d) return;
    d.style.display = ''; d.open = true;
    d.scrollIntoView({ behavior: 'smooth', block: 'center' });
    d.classList.add('flash'); setTimeout(() => d.classList.remove('flash'), 1400);
  }

  // SVG → PNG：画到两倍大的 canvas 上再存，文字依然清楚
  function saveMap() {
    const svg = document.querySelector('#mapwrap svg');
    const xml = new XMLSerializer().serializeToString(svg);
    const url = URL.createObjectURL(new Blob([xml], { type: 'image/svg+xml;charset=utf-8' }));
    const img = new Image();
    img.onload = () => {
      const c = document.createElement('canvas');
      c.width = svg.viewBox.baseVal.width * 2; c.height = svg.viewBox.baseVal.height * 2;
      const g = c.getContext('2d'); g.scale(2, 2); g.drawImage(img, 0, 0);
      URL.revokeObjectURL(url);
      const a = document.createElement('a');
      a.download = `${document.title.replace(/[\\/:*?"<>|]/g, '_')}.png`;
      a.href = c.toDataURL('image/png'); a.click();
    };
    img.src = url;
  }

  root.RootReport = { render, buildMap, groupsOf };
})(typeof self !== 'undefined' ? self : this);
