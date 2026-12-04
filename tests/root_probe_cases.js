// 根系探测器判断层的回归用例：由 tests/test_root_probe.py 调用（需要本机有 node）。
// 用例来自 2026-12-03 在真实电脑上勘探 "logi" 时暴露的误判。
const assert = require('node:assert/strict');
const path = require('node:path');
const R = require(path.join(__dirname, '..', 'src', 'ibox', 'data', 'tools', 'root-probe', 'src', 'probe.js'));

const rec = (o) => ({ valueName: null, command: null, host: null, exists: true, signer: null, sig: null, details: {}, extra: {}, ...o });
const records = [
  // 罗技自己的东西
  rec({ kind: 'uninstall', name: 'Logi Options+', location: 'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{850c}', target: 'C:\\Program Files\\LogiOptionsPlus\\logioptionsplus_updater.exe', signer: 'Logitech Inc', sig: 'Valid', extra: { publisher: 'Logitech', installLocation: 'C:\\Program Files\\LogiOptionsPlus' } }),
  rec({ kind: 'service', name: 'OptionsPlusUpdaterService', location: 'HKLM\\SYSTEM\\CurrentControlSet\\Services\\OptionsPlusUpdaterService', target: 'C:\\Program Files\\LogiOptionsPlus\\logioptionsplus_updater.exe', signer: 'Logitech Inc', sig: 'Valid', extra: { serviceName: 'OptionsPlusUpdaterService', state: 'Running' } }),
  // 经由 rundll32 的开机自启：真正的文件是 LogiLDA.dll
  rec({ kind: 'run', name: 'Logitech Download Assistant', location: 'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Run', valueName: 'Logitech Download Assistant', host: 'rundll32.exe', target: 'C:\\Windows\\System32\\LogiLDA.dll', signer: 'Logitech', sig: 'Valid' }),
  // MSI 安装：卸载命令是 msiexec，没有可验签名的目标
  rec({ kind: 'uninstall', name: 'Logi Plugin Service', location: 'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{1760}', host: 'msiexec.exe', target: null, exists: null, extra: { publisher: 'Logitech', msi: '1', productCode: '{1760}' } }),
  rec({ kind: 'firewall', name: 'Logi Plugin Service', location: 'HKLM\\SYSTEM\\...\\FirewallRules', valueName: '{BBF8}', target: 'C:\\Program Files\\Logi\\LogiPluginService\\LogiPluginService.exe', signer: 'Logitech Inc', sig: 'Valid', extra: { ruleId: '{BBF8}' } }),
  rec({ kind: 'folder', name: 'LogiOptionsPlus', location: 'C:\\Program Files\\LogiOptionsPlus', extra: { area: 'program' } }),
  rec({ kind: 'folder', name: 'LogiOptionsPlus', location: '%USERPROFILE%\\AppData\\Local\\LogiOptionsPlus', extra: { area: 'userdata' } }),
  // 旧版误认的"一家"：Steam 替 Terraria（发行商 Re-Logic）签了卸载程序
  rec({ kind: 'uninstall', name: 'Terraria', location: 'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Steam App 105600', target: 'D:\\Steam\\steam.exe', signer: 'Valve Corp.', sig: 'Valid', extra: { publisher: 'Re-Logic', installLocation: 'D:\\Steam\\steamapps\\common\\Terraria' } }),
  rec({ kind: 'shortcut', name: 'Steam', location: 'C:\\ProgramData\\Microsoft\\Windows\\Start Menu\\Programs\\Steam\\Steam.lnk', target: 'D:\\Steam\\steam.exe', signer: 'Valve Corp.', sig: 'Valid' }),
  rec({ kind: 'regkey', name: 're-logic', location: 'HKLM\\SOFTWARE\\WOW6432Node\\re-logic', target: null, exists: null }),
  // Technologies、QLogic 里也有 "logi"
  rec({ kind: 'driver', name: 'SangforVnic', location: 'HKLM\\SYSTEM\\CurrentControlSet\\Services\\SangforVnic', target: 'C:\\Windows\\System32\\drivers\\SangforVnic.sys', signer: 'Sangfor Technologies Co.', sig: 'Valid', extra: { display: 'Sangfor SSL VPN', publisher: 'Sangfor Technologies' } }),
  rec({ kind: 'regkey', name: 'AGEIA Technologies', location: 'HKLM\\SOFTWARE\\AGEIA Technologies', target: null, exists: null }),
  rec({ kind: 'driver', name: 'ebdrv', location: 'HKLM\\SYSTEM\\CurrentControlSet\\Services\\ebdrv', target: 'C:\\Windows\\System32\\drivers\\evbda.sys', signer: 'Microsoft Corporation', sig: 'System', extra: { display: 'QLogic 10 Gigabit Ethernet Adapter VBD' } }),
  // 断根：快捷方式指向的程序已经不在
  rec({ kind: 'shortcut', name: 'Logi Capture', location: '%USERPROFILE%\\Desktop\\Logi Capture.lnk', target: 'C:\\Program Files\\Logitech\\LogiCapture\\capture.exe', exists: false })
];

const att = R.attribute(records, 'logi');
const by = (name, kind) => att.items.find((it) => it.name === name && (!kind || it.kind === kind));

// 认亲：只有罗技
assert.deepEqual(att.family.map((f) => f.signer).sort(), ['Logitech', 'Logitech Inc']);
// 整词匹配：Technologies、QLogic 不算
assert.equal(by('SangforVnic'), undefined, 'Sangfor 的驱动不该出现');
assert.equal(by('AGEIA Technologies'), undefined);
assert.equal(by('ebdrv'), undefined);
// 宿主程序：rundll32 背后的 LogiLDA.dll 由罗技签名 → 已核实，而且是会自启的钩子
assert.equal(by('Logitech Download Assistant').confidence, 'certain');
assert.equal(by('Logitech Download Assistant').hook, true);
// MSI 登记没有可验签名的文件，但和已核实的防火墙规则同名 → 已核实
assert.equal(by('Logi Plugin Service', 'uninstall').confidence, 'certain');
// Steam：名字像（发行商 Re-Logic）但签名是 Valve → 不算；Steam 快捷方式根本不出现
assert.equal(by('Terraria').confidence, 'mismatch');
assert.equal(by('Steam'), undefined);
// 借词排除：re-logic 对上的 "logic" 来自 Terraria
assert.equal(by('re-logic').confidence, 'mismatch');
// 文件夹：程序目录里住着已核实的根；同名的数据目录跟着核实
assert.equal(att.items.find((it) => it.location === 'C:\\Program Files\\LogiOptionsPlus').confidence, 'certain');
assert.equal(att.items.find((it) => it.location.includes('AppData')).confidence, 'certain');
// 断根
assert.equal(by('Logi Capture').broken, true);

// 风险：服务先停用；数据目录先备份；程序目录交给卸载；断掉的快捷方式可以清
assert.equal(by('OptionsPlusUpdaterService').risk.level, 'disable');
assert.equal(att.items.find((it) => it.location.includes('AppData')).risk.level, 'backup');
assert.equal(att.items.find((it) => it.location === 'C:\\Program Files\\LogiOptionsPlus').risk.level, 'uninstall');
assert.equal(by('Logi Capture').risk.level, 'safe');
assert.ok(by('OptionsPlusUpdaterService').risk.warnings.some((w) => w.includes('管理员')));

// 命令：只针对这一条；值类登记只删一个值；用户目录改写成 $env:USERPROFILE
const runCmds = by('Logitech Download Assistant').commands;
assert.ok(runCmds.some((c) => c.type === 'remove' && c.cmd.includes("/v 'Logitech Download Assistant'")));
const dataFolder = att.items.find((it) => it.location.includes('AppData'));
assert.ok(dataFolder.commands.every((c) => !c.cmd.includes('%USERPROFILE%')));
assert.ok(dataFolder.commands.some((c) => c.cmd.includes('"$env:USERPROFILE\\AppData\\Local\\LogiOptionsPlus"')));
assert.equal(R.psStr("it's"), "'it''s'");

// 清理路线：卸载在前，停用钩子在删除残留之前，驱动最后
const plan = R.buildPlan(att.items);
const ids = plan.stages.map((s) => s.id);
assert.ok(ids.indexOf('uninstall') < ids.indexOf('disable'));
assert.ok(ids.indexOf('disable') < ids.indexOf('files'));
assert.ok(ids.indexOf('files') < ids.indexOf('verify'));
assert.ok(plan.stages.find((s) => s.id === 'disable').items.some((it) => it.name === 'OptionsPlusUpdaterService'));

// 中文关键词按包含匹配
assert.ok(R.wordHit('腾讯QQ', '腾讯'));
assert.ok(R.wordHit('LogiOptionsPlus', 'logi'));
assert.ok(!R.wordHit('QLogic', 'logi'));
assert.ok(!R.wordHit('Sangfor Technologies', 'logi'));

// 快照对比：同一个 Run 键下的两个值是两条不同的记录
const snapA = { records: [] };
const snapB = { records: [rec({ kind: 'run', name: 'A', location: 'HKCU\\Run', valueName: 'A' }), rec({ kind: 'run', name: 'B', location: 'HKCU\\Run', valueName: 'B' })] };
assert.equal(R.diffSnapshots(snapA, snapB).added.length, 2);
assert.equal(R.asItems(snapB.records, true)[0].risk.level, 'disable');

console.log('root probe cases: ok');
