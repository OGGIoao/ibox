"""安全护栏：风险下限、运行闸门、审计。

内置卡声明的风险不能低于命令文本算出来的下限；只读卡的每个命令名再用 PowerShell 自己的
语法树核对一遍（与 guard 的文本判断互为第二意见）。设 IBOX_RUN_EXAMPLES=1 会真的在本机
运行所有「可直接运行」的卡，检查没有语法错误、没有找不到的命令。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ibox import cards, env, guard, tools


def _examples():
    for c in cards.load_all(merge=False):
        impl = c.impl("win")
        yield c, cards.first_snippet(impl.get("示例") or impl.get("用法", ""))


class FloorTests(unittest.TestCase):
    CASES = {
        "Get-Process | Sort-Object WS -Descending | Select-Object -First 8": "只读",
        "git status --short": "只读",
        "git log --oneline -10": "只读",
        "git branch -d x": "修改",
        "git branch -D x": "危险",
        "git reset --hard HEAD": "危险",
        "git push --force": "危险",
        r"Remove-Item .\a -Recurse -Force": "危险",
        "Remove-Item a.txt": "修改",
        "rm -rf build": "危险",
        "docker ps -a --format \"table {{.Names}}\"": "只读",
        "docker system prune -a": "危险",
        "[Environment]::SetEnvironmentVariable('X','1','User')": "修改",
        "netsh wlan show profiles": "只读",
        "netsh winsock reset": "危险",
        "ipconfig /all": "只读",
        "ipconfig /flushdns": "修改",
        "winget install --id Git.Git -e": "修改",
        "winget uninstall --id Git.Git -e": "危险",
        "dir > a.txt": "修改",
        "Get-Process 2>$null": "只读",
        "$p = 3000; Get-NetTCPConnection -LocalPort $p": "只读",
        "Invoke-WebRequest https://x -OutFile a.zip": "修改",
        "Get-ChildItem | ForEach-Object { Remove-Item $_ }": "修改",
        "Get-Item <文件> | Select-Object Length": "只读",
        "wsl --shutdown": "修改",
        "wsl --unregister Ubuntu": "危险",
        "kubectl delete pod x": "危险",
        "some-unknown-tool --do-things": "修改",
        "shutdown /s /t 0": "危险",
        "format D: /q": "危险",
    }

    def test_floor_samples(self):
        for command, expected in self.CASES.items():
            with self.subTest(command=command):
                self.assertEqual(guard.risk_floor(command), expected)

    def test_builtin_declared_risk_is_not_below_floor(self):
        for c, command in _examples():
            with self.subTest(card=c.id):
                self.assertGreaterEqual(guard.RANK[c.risk], guard.RANK[guard.risk_floor(command)], command)


class VerdictTests(unittest.TestCase):
    def card(self, risk, builtin=True, tool=""):
        text = "# t\n\n## t\n- id: t\n- 别名: t\n- 作用: t\n- 风险: %s\n%s\n### win\n- 用法: `x`\n" % (risk, "- 工具: " + tool if tool else "")
        return cards.parse(text, builtin=builtin)[0]

    def test_gates(self):
        self.assertEqual(guard.verdict(self.card("只读"), "Get-Process")[0], "run")
        self.assertEqual(guard.verdict(self.card("修改"), "Get-Process")[0], "confirm")
        self.assertEqual(guard.verdict(self.card("只读"), "Remove-Item a")[0], "confirm")  # 声明说谎也按下限
        self.assertEqual(guard.verdict(self.card("危险"), "git reset --hard")[0], "copy")
        self.assertEqual(guard.verdict(self.card("只读", builtin=False), "Get-Process")[0], "copy")
        self.assertEqual(guard.verdict(self.card("只读"), "Get-Item <文件>")[0], "copy")
        self.assertEqual(guard.verdict(self.card("只读"), "Get-Content a.log -Wait")[0], "copy")
        self.assertEqual(guard.verdict(self.card("只读"), "ssh me@host")[0], "copy")
        self.assertEqual(guard.verdict(self.card("只读"), "git status", installed=False)[0], "copy")

    def test_execute_refuses_without_confirmation_and_audits_runs(self):
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, IBOX_HOME=home), \
                patch("ibox.guard.run_shell", return_value=(0, "ok")) as run:
            with self.assertRaises(PermissionError):
                guard.execute(self.card("修改"), "New-Item a")
            with self.assertRaises(PermissionError):
                guard.execute(self.card("危险"), "git reset --hard", confirmed=True)
            run.assert_not_called()
            self.assertEqual(guard.execute(self.card("只读"), "Get-Process"), (0, "ok"))
            self.assertEqual(guard.execute(self.card("修改"), "New-Item a", confirmed=True), (0, "ok"))
            log = [json.loads(line) for line in (Path(home) / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(r["risk"], r["command"]) for r in log], [("只读", "Get-Process"), ("修改", "New-Item a")])


@unittest.skipUnless(sys.platform == "win32", "PowerShell 语法树只在 Windows 上核对")
class PowerShellAstTests(unittest.TestCase):
    """让 PowerShell 自己解析每条 Windows 示例：不能有语法错误；只读示例里出现的每个命令名都要被 guard 认作只读。"""

    @classmethod
    def setUpClass(cls):
        items = [{"id": c.id, "risk": c.risk, "cmd": guard._PLACEHOLDER.sub("X", cmd)} for c, cmd in _examples()]
        script = r"""
$items = Get-Content -Raw -Encoding UTF8 $env:IBOX_AST_INPUT | ConvertFrom-Json
$out = foreach ($it in $items) {
  $t = $null; $e = $null
  $ast = [System.Management.Automation.Language.Parser]::ParseInput($it.cmd, [ref]$t, [ref]$e)
  $names = @($ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.CommandAst] }, $true) | ForEach-Object { $_.GetCommandName() } | Where-Object { $_ })
  [pscustomobject]@{ id = $it.id; risk = $it.risk; errors = @($e).Count; names = $names }
}
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
ConvertTo-Json -InputObject @($out) -Depth 4 -Compress
"""
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False)
        try:
            ps = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
            r = subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                               encoding="utf-8", errors="replace", timeout=120, env=dict(os.environ, IBOX_AST_INPUT=f.name))
        finally:
            os.unlink(f.name)
        cls.parsed = json.loads(r.stdout)

    def test_examples_parse(self):
        for row in self.parsed:
            with self.subTest(card=row["id"]):
                self.assertEqual(row["errors"], 0)

    def test_readonly_command_names_are_known_readers(self):
        known = guard._READ_WORDS | set(guard._EXE_READ)
        for row in self.parsed:
            if row["risk"] != "只读":
                continue
            for name in row["names"] or []:
                n = name.lower().replace("\\", "/").rsplit("/", 1)[-1]
                n = n[:-4] if n.endswith(".exe") else n
                verb = n.split("-", 1)[0]
                with self.subTest(card=row["id"], name=name):
                    self.assertTrue(n in known or ("-" in n and verb in guard._READ_VERBS) or n in guard._READ_OUT, name)


@unittest.skipUnless(sys.platform == "win32" and os.environ.get("IBOX_RUN_EXAMPLES"), "设 IBOX_RUN_EXAMPLES=1 时在本机真跑")
class LiveExampleTests(unittest.TestCase):
    def test_runnable_examples_have_no_syntax_or_missing_command_errors(self):
        for c, command in _examples():
            if guard.verdict(c, command, tools.card_installed(c))[0] != "run":
                continue
            with self.subTest(card=c.id):
                code, output = env.run_shell(command, timeout=40)
                self.assertNotIn("ParserError", output)
                self.assertNotIn("CommandNotFoundException", output)


if __name__ == "__main__":
    unittest.main()
