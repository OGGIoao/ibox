"""根系探测器：判断层（probe.js）与收集器里命令行解析（Collect-Footprints.ps1）的回归测试。"""
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "src" / "ibox" / "data" / "tools" / "root-probe" / "src"


@unittest.skipUnless(shutil.which("node"), "需要 node 运行 probe.js 的用例")
class ProbeJsTests(unittest.TestCase):
    def test_attribution_risk_commands_and_plan(self):
        result = subprocess.run(["node", str(ROOT / "tests" / "root_probe_cases.js")],
                                capture_output=True, encoding="utf-8", errors="replace")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_report_script_parses(self):
        result = subprocess.run(["node", "--check", str(TOOL / "report.js")], capture_output=True, encoding="utf-8", errors="replace")
        self.assertEqual(result.returncode, 0, result.stderr)


class TemplateTests(unittest.TestCase):
    def test_template_has_every_placeholder_once(self):
        html = (TOOL / "report-template.html").read_text(encoding="utf-8")
        for mark in ("/*PROBE_JS*/", "/*REPORT_JS*/", "/*PROBE_DATA*/"):
            self.assertEqual(html.count(mark), 1, mark)
        for name in ("probe.js", "report.js"):
            self.assertNotIn("/*PROBE_DATA*/", (TOOL / name).read_text(encoding="utf-8"), name)

    def test_powershell_scripts_keep_bom_for_windows_powershell(self):
        # Windows PowerShell 5.1 读没有 BOM 的 UTF-8 脚本时按系统代码页解码，中文会乱
        for script in TOOL.glob("*.ps1"):
            self.assertTrue(script.read_bytes().startswith(b"\xef\xbb\xbf"), script.name)


@unittest.skipUnless(sys.platform == "win32", "收集器只在 Windows 上运行")
class CollectorTests(unittest.TestCase):
    def run_ps(self, body):
        script = ". '%s'\n%s" % (str(TOOL / "Collect-Footprints.ps1").replace("'", "''"), body)
        powershell = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        result = subprocess.run([str(powershell), "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                                 "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)\n" + script],
                                capture_output=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_scripts_parse(self):
        names = ",".join("'%s'" % p for p in TOOL.glob("*.ps1"))
        out = self.run_ps("@(foreach ($p in @(%s)) { $e=$null; $t=$null; [void][System.Management.Automation.Language.Parser]::ParseFile($p,[ref]$t,[ref]$e); $e.Count }) | ConvertTo-Json -Compress" % names)
        self.assertEqual(sum(out if isinstance(out, list) else [out]), 0)

    def test_host_programs_are_seen_through(self):
        cases = {
            "rundll32": r'C:\Windows\system32\rundll32.exe C:\Windows\System32\LogiLDA.dll,LogiFetch',
            "msiexec": r'MsiExec.exe /X{17605EFD-DE38-45AE-9BCC-86EA79DFB4AF}',
            "cmdbat": r'cmd.exe /c "E:\hot\ops\start_hotradar.bat"',
            "cmdset": r'"C:\Windows\System32\cmd.exe" /k set PATH=E:\VMware\;%PATH% && vctl.exe -h',
            "plain": r'"C:\Program Files\App\app.exe" --flag',
            "spaces": r'C:\Program Files\Array Networks\SSL VPN Client\WebVPN.exe /Resume',
            "wscript": r'wscript.exe "C:\Tools\job.vbs" /quiet',
        }
        body = "$o=[ordered]@{}\n"
        for key, command in cases.items():
            body += "$o['%s'] = Resolve-CommandTarget '%s'\n" % (key, command.replace("'", "''"))
        out = self.run_ps(body + "$o | ConvertTo-Json -Depth 3 -Compress")
        self.assertEqual(out["rundll32"]["host"], "rundll32.exe")
        self.assertTrue(out["rundll32"]["target"].lower().endswith(r"system32\logilda.dll"))
        self.assertEqual(out["msiexec"]["host"], "msiexec.exe")
        self.assertIsNone(out["msiexec"]["target"])
        self.assertEqual(out["msiexec"]["productCode"], "{17605EFD-DE38-45AE-9BCC-86EA79DFB4AF}")
        self.assertEqual(out["cmdbat"]["target"], r"E:\hot\ops\start_hotradar.bat")
        self.assertNotIn(";", out["cmdset"]["target"] or "")
        self.assertEqual(out["plain"]["target"], r"C:\Program Files\App\app.exe")
        self.assertIsNone(out["plain"]["host"])
        self.assertEqual(out["spaces"]["target"], r"C:\Program Files\Array Networks\SSL VPN Client\WebVPN.exe")
        self.assertEqual(out["wscript"]["target"], r"C:\Tools\job.vbs")


if __name__ == "__main__":
    unittest.main()
