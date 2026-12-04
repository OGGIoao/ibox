"""Verify automatic local queries display exactly what is run, without arbitrary execution."""
import io
import subprocess
import tempfile
from pathlib import Path
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from ibox import cli, env
from ibox import cards, ui


class ReadonlyFlowTests(unittest.TestCase):
    def test_home_question_runs_after_preview_and_copy_uses_exact_command(self):
        command = env.readonly_command("hw-overview")
        with redirect_stdout(io.StringIO()) as output, \
                patch.object(output, "isatty", return_value=True), \
                patch("sys.stdin.isatty", return_value=True), \
                patch("ibox.cli.current_platform", return_value="win"), \
                patch("builtins.input", side_effect=["这台电脑的参数是什么", "/exit"]), \
                patch("ibox.ui.read_key", side_effect=["c", "q"]), \
                patch("ibox.ui.copy_to_clipboard", return_value="Ctrl+V") as clipboard, \
                patch("ibox.cli.run_readonly_query") as execute, \
                patch("ibox.search.search") as search, \
                patch("ibox.state.record_learn") as learn:
            def query(*args, **kwargs):
                for line in command.splitlines():
                    self.assertIn(line, output.getvalue())
                self.assertIn("01  这次的完整命令", output.getvalue())
                self.assertNotIn("02  本机真实结果", output.getvalue())
                return "电脑型号 : 测试设备\n处理器 : 测试处理器\n内存 GiB : 16"
            execute.side_effect = query
            cli.main([])
        execute.assert_called_once_with("hw-overview")
        clipboard.assert_called_once_with(command)
        search.assert_not_called()
        learn.assert_not_called()
        self.assertIn("02  本机真实结果", output.getvalue())
        self.assertIn("测试设备", output.getvalue())

    def test_supported_questions_preserve_task_and_parameters(self):
        cases = [
            ("这台电脑的参数是什么", ("hw-overview", {})),
            ("看看自己电脑是什么型号、处理器和内存多大", ("hw-overview", {})),
            ("内存还够用吗，查一下现在用了多少", ("memory", {})),
            ("哪个程序最占内存", ("top-procs", {})),
            ("帮我瞅瞅 e 盘还剩多少空间", ("disk-free", {"drive": "E"})),
            ("磁盘还剩多少", ("disk-free", {"drive": None})),
            ("http://localhost:5173", ("port-owner", {"port": 5173})),
            ("别结束任何程序，只看看8080端口被谁占了", ("port-owner", {"port": 8080})),
        ]
        for question, expected in cases:
            with self.subTest(question=question):
                self.assertEqual(cli._local_query_task(question), expected)

    def test_unclear_compound_and_mutating_requests_never_choose_auto_task(self):
        for question in ("参数怎么看", "电脑好卡", "释放一下内存", "结束占着3000端口的进程",
                         "C盘剩多少; Remove-Item C:\\test", "C盘和D盘剩多少空间",
                         "内存占用和磁盘空间", "修改电脑参数"):
            with self.subTest(question=question):
                self.assertIsNone(cli._local_query_task(question))

    def test_missing_port_is_clarified_before_any_command_runs(self):
        with redirect_stdout(io.StringIO()) as output, \
                patch.object(output, "isatty", return_value=True), \
                patch("sys.stdin.isatty", return_value=True), \
                patch("ibox.cli.current_platform", return_value="win"), \
                patch("builtins.input", side_effect=["70000", "http://localhost:8123/"]), \
                patch("ibox.ui.read_key", return_value="q"), \
                patch("ibox.cli.run_readonly_query", return_value="本次未发现监听。") as execute:
            self.assertTrue(cli._auto_local_query("报错说端口被占了", "win"))
        execute.assert_called_once_with("port-owner", port=8123)
        self.assertIn("$port = 8123", output.getvalue())
        self.assertNotIn("$port = 70000", output.getvalue())

    def test_cancel_missing_port_does_not_execute(self):
        with redirect_stdout(io.StringIO()) as output, \
                patch.object(output, "isatty", return_value=True), \
                patch("sys.stdin.isatty", return_value=True), \
                patch("ibox.cli.current_platform", return_value="win"), \
                patch("builtins.input", return_value=""), patch("ibox.cli.run_readonly_query") as execute:
            self.assertTrue(cli._auto_local_query("查端口", "win"))
        execute.assert_not_called()
        self.assertNotIn("本机真实结果", output.getvalue())

    def test_preview_only_never_executes_even_when_requery_key_is_pressed(self):
        with redirect_stdout(io.StringIO()) as output, \
                patch.object(output, "isatty", return_value=True), \
                patch("sys.stdin.isatty", return_value=True), \
                patch("ibox.cli.current_platform", return_value="win"), \
                patch("ibox.ui.read_key", side_effect=["r", "q"]), \
                patch("ibox.cli.run_readonly_query") as execute:
            self.assertTrue(cli._auto_local_query("这台电脑的参数是什么，只看命令不要执行", "win"))
        execute.assert_not_called()
        self.assertIn("没有运行", output.getvalue())
        self.assertNotIn("正在只读查询", output.getvalue())

    def test_failed_query_does_not_claim_a_real_result(self):
        with redirect_stdout(io.StringIO()) as output, \
                patch.object(output, "isatty", return_value=True), \
                patch("sys.stdin.isatty", return_value=True), \
                patch("ibox.cli.current_platform", return_value="win"), \
                patch("ibox.ui.read_key", return_value="q"), \
                patch("ibox.cli.run_readonly_query", side_effect=RuntimeError("查询超时")):
            cli._auto_local_query("查内存占用", "win")
        self.assertIn("这次查询没有成功", output.getvalue())
        self.assertIn("查询超时", output.getvalue())
        self.assertNotIn("02  本机真实结果", output.getvalue())

    def test_other_platform_and_noninteractive_calls_do_not_auto_execute(self):
        with patch("ibox.cli.current_platform", return_value="win"), \
                patch("sys.stdin.isatty", return_value=True), \
                patch("sys.stdout.isatty", return_value=True), \
                patch("ibox.cli.run_readonly_query") as execute:
            self.assertFalse(cli._auto_local_query("电脑配置", "mac"))
            with patch("sys.stdout.isatty", return_value=False):
                self.assertFalse(cli._auto_local_query("电脑配置", "win"))
        execute.assert_not_called()

    def test_search_result_is_recorded_only_on_explicit_choice(self):
        from types import SimpleNamespace
        from ibox.search import Result
        a, b = SimpleNamespace(id="a", title="A"), SimpleNamespace(id="b", title="B")
        for answer, learned in (("", False), ("2", True)):
            with patch("ibox.cli.search.match", return_value=Result("候选", [a, b])), \
                    patch("ibox.cli.ui.show_candidates"), \
                    patch("sys.stdin.isatty", return_value=True), \
                    patch("sys.stdout.isatty", return_value=True), \
                    patch("builtins.input", return_value=answer), \
                    patch("ibox.cli.search.known_words", return_value=set()), \
                    patch("ibox.cli.state.record_learn") as learn:
                found = cli._find_commands({"cards": [], "platform": "win", "learned": {}}, "任意说法")
            self.assertEqual(learn.called, learned, answer)
            self.assertEqual(found[0].id, "b" if learned else "a")

    def test_miss_is_logged_not_guessed(self):
        from ibox.search import Result
        with patch("ibox.cli.search.match", return_value=Result("没有")), \
                patch("ibox.cli.ui.show_miss"), \
                patch("ibox.cli.search.log_miss") as log, \
                patch("ibox.cli.state.record_learn") as learn:
            found = cli._find_commands({"cards": [], "platform": "win", "learned": {}}, "任意说法")
        self.assertEqual(found, [])
        log.assert_called_once_with("任意说法", "win")
        learn.assert_not_called()

    def test_cli_copy_copies_full_query_without_running_it(self):
        with patch("ibox.cli.current_platform", return_value="win"), \
                patch("ibox.cli.ui.copy_command") as copy, \
                patch("ibox.cli.run_readonly_query") as execute, \
                patch("ibox.cli._context", return_value={"cards": []}), \
                self.assertRaises(SystemExit) as stopped:
            cli.main(["how", "-c", "这台电脑的参数是什么"])
        self.assertEqual(stopped.exception.code, 0)
        copy.assert_called_once_with(env.readonly_command("hw-overview"))
        execute.assert_not_called()


class ReadonlyExecutorTests(unittest.TestCase):
    def test_executor_runs_exactly_the_previewed_fixed_command(self):
        command = env.readonly_command("disk-free", drive="E")
        with patch("ibox.env.current_platform", return_value="win"), \
                patch("ibox.env.subprocess.run", return_value=subprocess.CompletedProcess([], 0, "磁盘 E: 还剩空间", "")) as run:
            self.assertEqual(env.run_readonly_query("disk-free", drive="E"), "磁盘 E: 还剩空间")
        self.assertEqual(run.call_args.args[0][-1], command)
        self.assertIn("-Name 'E'", command)
        self.assertFalse(run.call_args.kwargs.get("shell", False))
        self.assertEqual(run.call_args.kwargs["timeout"], 20)

    def test_invalid_task_and_injected_parameters_are_rejected_before_launch(self):
        with patch("ibox.env.current_platform", return_value="win"), patch("ibox.env.subprocess.run") as run:
            for task, params in [("kill-proc", {}), ("port-owner", {"port": "8080; Stop-Process"}),
                                 ("port-owner", {"port": 70000}), ("disk-free", {"drive": "C'; Remove-Item"})]:
                with self.subTest(task=task, params=params), self.assertRaises(ValueError):
                    env.run_readonly_query(task, **params)
        run.assert_not_called()

    def test_timeout_failure_and_blank_output_are_visible_errors(self):
        errors = [subprocess.TimeoutExpired("powershell", 20), subprocess.CalledProcessError(1, "powershell")]
        for error in errors:
            with self.subTest(error=type(error).__name__), patch("ibox.env.current_platform", return_value="win"), \
                    patch("ibox.env.subprocess.run", side_effect=error), self.assertRaises(RuntimeError):
                env.run_readonly_query("memory")
        with patch("ibox.env.current_platform", return_value="win"), \
                patch("ibox.env.subprocess.run", return_value=subprocess.CompletedProcess([], 0, "  ", "")), \
                self.assertRaises(RuntimeError):
            env.run_readonly_query("memory")


class CompleteCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = [c for path in cards.BUILTIN_DIR.glob("*.md")
                       for c in cards.parse(path.read_text(encoding="utf-8"))]

    def test_fixed_queries_belong_to_readonly_builtin_cards(self):
        by_id = {c.id: c for c in self.library}
        for task in env.QUERY_DETAILS:
            with self.subTest(task=task):
                self.assertIn(task, by_id)
                self.assertEqual(by_id[task].risk, "只读")

    def test_every_readonly_card_runs_through_shared_preview_and_result(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary).resolve()
            file = folder / "文件 A'B.txt"
            file.write_text("fixture", encoding="utf-8")
            for card in self.library:
                if card.id not in env.QUERY_DETAILS:
                    continue
                inputs = []
                for field in env.QUERY_DETAILS[card.id][0]:
                    inputs.append({"file": str(file), "folder": str(folder), "repo": str(folder),
                                   "port": "8123", "pattern": "*.txt", "name": "python", "model": "bge-m3"}[field])
                with self.subTest(task=card.id), redirect_stdout(io.StringIO()) as output, \
                        patch.object(output, "isatty", return_value=True), \
                        patch("sys.stdin.isatty", return_value=True), \
                        patch("ibox.cli.current_platform", return_value="win"), \
                        patch("builtins.input", side_effect=inputs), \
                        patch("ibox.ui.read_key", return_value="q"), \
                        patch("ibox.cli.pick_query_path", side_effect=AssertionError("unexpected dialog")), \
                        patch("ibox.cli.run_readonly_query", return_value="测试结果："+card.id) as execute:
                    self.assertEqual(cli._query_card(card, "win", {"query": ""}), "q")
                execute.assert_called_once()
                task = execute.call_args.args[0]
                params = execute.call_args.kwargs
                command = env.readonly_command(task, **params)
                for line in command.splitlines():
                    self.assertIn(line, output.getvalue())
                self.assertIn("02  本机真实结果", output.getvalue())
                self.assertIn("测试结果："+card.id, output.getvalue())

    def test_card_navigation_uses_shared_query_without_extra_run_key(self):
        order = [next(c for c in self.library if c.id == task) for task in ("arch", "cpu-model")]
        ctx = {"platform": "win", "query": ""}
        ctx["query_card"] = lambda card, platform: cli._query_card(card, platform, ctx)
        with redirect_stdout(io.StringIO()) as output, patch.object(output,"isatty",return_value=True), \
                patch("sys.stdin.isatty",return_value=True), patch("ibox.cli.current_platform",return_value="win"), \
                patch("ibox.ui.state.record_view"), patch("ibox.ui.read_key",side_effect=["n","q"]), \
                patch("ibox.cli.run_readonly_query",return_value="本机结果") as execute:
            ui.browse(order, 0, ctx)
        self.assertEqual([call.args[0] for call in execute.call_args_list], ["arch", "cpu-model"])
        self.assertEqual(output.getvalue().count("02  本机真实结果"), 2)

    def test_uncertain_search_and_reference_cards_do_not_auto_run(self):
        with redirect_stdout(io.StringIO()) as output, patch.object(output,"isatty",return_value=True), \
                patch("sys.stdin.isatty",return_value=True), patch("ibox.cli.current_platform",return_value="win"), \
                patch("ibox.cli.run_readonly_query") as execute:
            for card in self.library:
                if card.id not in env.QUERY_DETAILS:
                    self.assertIsNone(cli._query_card(card,"win",{}))
                    ui.render(card,"win")
                    self.assertRegex(output.getvalue().rsplit(card.title, 1)[1], "r 运行|只给复制")
            self.assertIsNone(cli._query_card(self.library[0],"win",{"automatic_cards":False}))
        execute.assert_not_called()

    def test_mixed_cards_include_only_their_read_parts(self):
        params = {"path": str(Path.cwd())}
        for task in ("services","git-branch","git-stash","git-remote","download-mark"):
            with self.subTest(task=task):
                command = env.readonly_command(task, **(params if task != "services" else {}))
                for forbidden in ("Start-Service", "Stop-Service", "Unblock-File", "git.exe clone", "stash pop", "switch"):
                    self.assertNotIn(forbidden, command)

    def test_paths_are_literals_and_missing_dependencies_are_clear(self):
        command = env.readonly_command("file-info", path="C:/文件 A'B; Stop-Process.txt")
        self.assertIn("'C:/文件 A''B; Stop-Process.txt'", command)
        self.assertIn("-LiteralPath $queryPath", command)
        with patch("ibox.env.current_platform",return_value="win"), patch("ibox.env.shutil.which",return_value=None), \
                patch("ibox.env.subprocess.run") as execute, self.assertRaisesRegex(RuntimeError,"没有找到"):
            env.run_readonly_query("ollama-list")
        execute.assert_not_called()

    def test_tool_launch_preview_matches_actual_script(self):
        kwargs = {"Keyword": "测试'名称", "RecordsDir": str(Path.cwd())}
        command = env.bundled_tool_command("root-probe", **kwargs)
        with patch("ibox.env.current_platform",return_value="win"), patch("ibox.env.subprocess.run") as execute:
            env.run_bundled_tool("root-probe", **kwargs)
        self.assertEqual(execute.call_args.args[0][-1],command)
        self.assertIn("'测试''名称'",command)
        with redirect_stdout(io.StringIO()) as output, patch("ibox.cli.run_bundled_tool") as launch:
            cli._launch_tool("root-probe",**kwargs)
        launch.assert_called_once_with("root-probe",**kwargs)
        for line in command.splitlines():
            self.assertIn(line,output.getvalue())


if __name__ == "__main__":
    unittest.main()
