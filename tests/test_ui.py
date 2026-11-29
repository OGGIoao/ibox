"""Keep commands and query results together while navigating the real card view."""
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from ibox import cards, ui


class ContinuousCardTests(unittest.TestCase):
    def setUp(self):
        library = [card for path in sorted(cards.BUILTIN_DIR.glob("*.md"))
                   for card in cards.parse(path.read_text(encoding="utf-8"))]
        self.port = next(c for c in library if c.id == "port-owner")
        self.memory = next(c for c in library if c.id == "memory")
        self.context = {"platform": "win", "cards": library, "learned": {}, "semantic": False}

    def test_query_result_stays_below_command_without_repainting_card(self):
        self.context["actions"] = {("port-owner", "win"): (
            "查本机端口", lambda: print("本次查询结果：示例程序"))}
        with redirect_stdout(io.StringIO()) as output, \
                patch.object(output, "isatty", return_value=True), \
                patch("ibox.ui.read_key", side_effect=["r", "q"]), \
                patch("ibox.ui.state.record_view") as viewed:
            ui.browse([self.port], 0, self.context)
        text = output.getvalue()
        command = cards.first_snippet(self.port.impl("win")["示例"])
        self.assertLess(text.index(command), text.index("本次查询结果：示例程序"))
        self.assertEqual(text.count(self.port.title), 1)
        self.assertNotIn("\x1b[2J", text)
        viewed.assert_called_once_with("port-owner")

    def test_copy_uses_the_whole_displayed_example_and_keeps_card(self):
        with redirect_stdout(io.StringIO()) as output, \
                patch.object(output, "isatty", return_value=True), \
                patch("ibox.ui.read_key", side_effect=["c", "q"]), \
                patch("ibox.ui.copy_to_clipboard", return_value="Ctrl+V") as copy, \
                patch("builtins.input", return_value=""), \
                patch("ibox.ui.state.record_view") as viewed:
            ui.browse([self.memory], 0, self.context)
        command = cards.first_snippet(self.memory.impl("win")["示例"])
        copy.assert_called_once_with(command)
        self.assertIn(command, output.getvalue())
        self.assertEqual(output.getvalue().count(self.memory.title), 1)
        viewed.assert_called_once_with("memory")

    def test_navigation_and_platform_change_still_select_correct_card_and_action(self):
        with redirect_stdout(io.StringIO()) as output, \
                patch.object(output, "isatty", return_value=True), \
                patch("ibox.ui.read_key", side_effect=["n", "p", "b", "f", "t", "r", "q"]), \
                patch("ibox.ui.render", wraps=ui.render) as render, \
                patch("ibox.ui.state.record_view"), \
                patch("ibox.ui.copy_to_clipboard") as action:
            self.context["actions"] = {("port-owner", "win"): ("查本机端口", action)}
            ui.browse([self.port, self.memory], 0, self.context)
        self.assertEqual([(call.args[0].id, call.args[1]) for call in render.call_args_list], [
            ("port-owner", "win"), ("memory", "win"), ("port-owner", "win"),
            ("memory", "win"), ("port-owner", "win"), ("port-owner", "mac"),
        ])
        action.assert_not_called()


if __name__ == "__main__":
    unittest.main()
