import concurrent.futures
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("ibox_codex_trace_pilot", HERE / "trace.py")
trace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace)


def event(session="alpha", hook="PreToolUse", code=None, command="echo before", turn="turn-1", call="call-1"):
    value = {"session_id": session, "hook_event_name": hook, "cwd": "E:/Example/project",
             "turn_id": turn, "tool_use_id": call, "tool_name": "Bash", "tool_input": {"command": command}}
    if hook == "PostToolUse":
        value["tool_response"] = {"output": "returned"} if code is None else {"exit_code": code, "output": "returned"}
    return value


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ibox-codex-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "records"

    def test_same_call_id_in_two_sessions_does_not_mix(self):
        for value in (event("alpha"), event("beta"), event("beta", "PostToolUse", 1), event("alpha", "PostToolUse", 0)):
            trace.capture(self.root, value)
        sessions = {s["session_id"]: s for s in trace.read_sessions(self.root)}
        self.assertEqual(sessions["alpha"]["calls"][0]["status"], "命令成功")
        self.assertEqual(sessions["beta"]["calls"][0]["status"], "命令失败")

    def test_out_of_order_preserves_returned_command_and_failure(self):
        trace.capture(self.root, event(hook="PostToolUse", code=7, command="echo after"))
        trace.capture(self.root, event(command="echo before"))
        call = trace.read_sessions(self.root)[0]["calls"][0]
        self.assertEqual(call["status"], "命令失败")
        self.assertEqual(call["command"], "echo after")

    def test_missing_end_or_exit_code_stays_unknown(self):
        paths = [trace.capture(self.root, event(call="pending")),
                 trace.capture(self.root, event(hook="PostToolUse", call="no-code"))]
        # Windows clocks can give consecutive events the same timestamp.
        for path in paths:
            data = json.loads(path.read_text(encoding="utf-8"))
            data["received_at"] = "2026-11-25T00:00:00+00:00"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        calls = trace.read_sessions(self.root)[0]["calls"]
        statuses = {(c["pre"] or c["post"])["tool_use_id"]: c["status"] for c in calls}
        self.assertEqual(statuses, {"pending": "结果未返回", "no-code": "退出状态未知"})
        self.assertIsNone(trace.exit_code({"output": "Process exited with code 0"}))
        self.assertIsNone(trace.exit_code({"exit_code": False}))

    def test_parallel_duplicate_writes_are_atomic_and_idempotent(self):
        events = [event(call="call-%d" % i) for i in range(12)] * 4
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda value: trace.capture(self.root, value), events))
        self.assertEqual(len(list(self.root.glob("events/*/*.json"))), 12)
        self.assertEqual(len(trace.read_sessions(self.root)[0]["calls"]), 12)
        self.assertFalse(list(self.root.rglob("*.tmp")))

    def test_resume_preserves_session_and_separates_turns(self):
        trace.capture(self.root, {"session_id": "alpha", "hook_event_name": "SessionStart", "source": "resume"})
        trace.capture(self.root, event(turn="first"))
        trace.capture(self.root, event(turn="second"))
        sessions = trace.read_sessions(self.root)
        self.assertEqual(len(sessions), 1)
        self.assertEqual(len(sessions[0]["calls"]), 2)

    def test_paths_are_hashed_and_known_secrets_and_controls_are_removed(self):
        value = event(session="../../outside", command="API_KEY=secret-one echo x --password secret-two")
        value["tool_response"] = "Bearer secret-three \x1b[2J sk-abcdefghijklmnop"
        value["transcript_path"] = "private-transcript-path"
        path = trace.capture(self.root, value)
        self.assertTrue(path.resolve().is_relative_to(self.root.resolve()))
        stored = path.read_text(encoding="utf-8")
        for secret in ("secret-one", "secret-two", "secret-three", "sk-abcdefghijklmnop", "private-transcript-path"):
            self.assertNotIn(secret, stored)
        self.assertNotIn("\x1b", trace.normalize(value)["output"])

    def test_non_shell_is_ignored_and_unidentifiable_events_rejected(self):
        value = event()
        value["tool_name"] = "apply_patch"
        self.assertIsNone(trace.capture(self.root, value))
        value = event()
        value.pop("tool_use_id")
        with self.assertRaises(ValueError):
            trace.capture(self.root, value)
        value = event(call="x" * 257)
        with self.assertRaises(ValueError):
            trace.capture(self.root, value)

    def test_damaged_event_is_reported_without_breaking_other_sessions(self):
        trace.capture(self.root, event())
        broken = self.root / "events" / "damaged"
        broken.mkdir()
        (broken / "bad.json").write_text('{"format":"ibox-codex-prototype-1"}', encoding="utf-8")
        (broken / "null.json").write_text("null", encoding="utf-8")
        stream = io.StringIO()
        with contextlib.redirect_stderr(stream):
            sessions = trace.read_sessions(self.root)
        self.assertEqual(len(sessions), 1)
        self.assertIn("记录不完整", stream.getvalue())

    def test_output_is_bounded_and_demo_is_explicit(self):
        value = event(hook="PostToolUse", code=0)
        value["tool_response"]["output"] = "x" * 20000
        trace.capture(self.root, value, demo=True)
        selected = trace.read_sessions(self.root)[0]
        self.assertLess(len(selected["calls"][0]["post"]["output"]), 4200)
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            trace.show_session(selected, 0)
        self.assertIn("模拟事件", stream.getvalue())
        self.assertIn("片段已截断", stream.getvalue())

    def test_stop_returns_neutral_json_and_write_failure_is_visible(self):
        run = subprocess.run([sys.executable, str(HERE / "trace.py"), "capture", "--records", str(self.root)],
                             input=json.dumps({"hook_event_name": "Stop", "session_id": "alpha"}).encode(), capture_output=True)
        self.assertEqual(run.returncode, 0)
        self.assertEqual(json.loads(run.stdout), {})
        blocked = Path(self.temp.name) / "not-a-directory"
        blocked.write_text("existing file", encoding="utf-8")
        run = subprocess.run([sys.executable, str(HERE / "trace.py"), "capture", "--records", str(blocked)],
                             input=json.dumps(event()).encode(), capture_output=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("未完成", run.stderr.decode("utf-8"))

    def test_oversize_input_is_reported_and_not_written(self):
        run = subprocess.run([sys.executable, str(HERE / "trace.py"), "capture", "--records", str(self.root)],
                             input=b" " * (trace.LIMIT + 1), capture_output=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("超过 1 MiB", run.stderr.decode("utf-8"))
        self.assertFalse(list(self.root.glob("events/*/*.json")))

    @unittest.skipUnless(os.name == "nt", "Windows hook command quoting")
    def test_generated_command_runs_with_windows_cmd_and_spaced_paths(self):
        records = Path(self.temp.name) / "中文 records & notes"
        config = Path(self.temp.name) / "hooks.json"
        with contextlib.redirect_stdout(io.StringIO()):
            trace.make_config(records, config)
        data = json.loads(config.read_text(encoding="utf-8"))
        command = data["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        raw = '"%s" /C "%s"' % (os.environ.get("COMSPEC", r"C:\Windows\System32\cmd.exe"), command)
        run = subprocess.run(raw, input=json.dumps(event(), ensure_ascii=False).encode("utf-8"), capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr.decode("utf-8", errors="replace"))
        self.assertEqual(len(trace.read_sessions(records)), 1)
        self.assertEqual(data["hooks"]["PreToolUse"][0]["matcher"], "^Bash$")
        with self.assertRaises(FileExistsError):
            trace.make_config(records, config)


if __name__ == "__main__":
    unittest.main()
