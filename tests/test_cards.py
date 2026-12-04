import re
import unittest

from ibox import cards


class BuiltinCardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = cards.load_all(merge=False)

    def test_builtin_cards_are_valid(self):
        self.assertGreater(len(self.library), 150)
        self.assertEqual(cards.validate(self.library), [])

    def test_windows_first_mac_optional(self):
        for c in self.library:
            with self.subTest(card=c.id):
                self.assertIsNotNone(c.impl("win"))

    def test_every_pack_file_is_on_one_axis(self):
        for path in cards.BUILTIN_DIR.glob("*.md"):
            self.assertRegex(path.name, r"^\d+-(sys|tool)-[a-z]+\.md$")

    def test_tool_packs_cover_the_seven_slots_they_need(self):
        # 每个装在本机常用的工具包至少要有：定位、状态或日常、以及一张会改东西时的反悔办法
        by_pack = {}
        for c in self.library:
            by_pack.setdefault(c.pack, []).append(c)
        for pack, own in by_pack.items():
            if not pack.startswith("tool-"):
                continue
            slots = {c.slot for c in own}
            with self.subTest(pack=pack):
                self.assertTrue(slots & {"定位", "配置"}, pack + " 缺定位或配置")
                self.assertTrue(slots & {"状态", "日常"}, pack + " 缺状态或日常")

    def test_changing_cards_say_how_to_undo(self):
        for c in self.library:
            if c.risk in ("修改", "危险"):
                with self.subTest(card=c.id):
                    self.assertTrue((c.impl("win") or {}).get("撤销"), "修改类卡要写「撤销」")

    def test_categories_follow_file_order(self):
        cats = cards.categories(cards.load_all())
        self.assertEqual(cats[0], "硬件与系统信息")
        self.assertEqual(cats[-1], "Tailscale 内网")


class ParseTests(unittest.TestCase):
    SAMPLE = """# 测试分类

## 做一件事
- id: do-thing
- 别名: 做事,干活
- 作用: 演示
- 风险: 修改
- 格: 日常

### 通用
- 命令: foo
- 用法: `foo -x`
- 示例: `foo -x 1` → 解释
- 拆解: `foo` 程序; `-x 1` 选项
- 撤销: `foo --undo`

### win
- 命令: Get-Foo, Set-Foo
- 用法: `Get-Foo`
"""

    def test_parse_sections(self):
        (c,) = cards.parse(self.SAMPLE)
        self.assertEqual(c.category, "测试分类")
        self.assertEqual(c.id, "do-thing")
        self.assertEqual(c.aliases, ["做事", "干活"])
        self.assertEqual(c.risk, "修改")
        self.assertEqual(c.slot, "日常")
        self.assertEqual(c.impl("win")["用法"], "`Get-Foo`")
        self.assertEqual(c.impl("win")["示例"], "`foo -x 1` → 解释")  # 通用段补上平台段没写的
        self.assertEqual(c.impl("mac")["用法"], "`foo -x`")
        self.assertEqual(c.commands("win"), ["Get-Foo", "Set-Foo"])
        self.assertEqual(cards.breakdown(c.impl("mac")["拆解"]), [("foo", "程序"), ("-x 1", "选项")])
        self.assertEqual(cards.validate([c]), [])

    def test_user_card_without_risk_is_treated_as_changing(self):
        (c,) = cards.parse(self.SAMPLE.replace("- 风险: 修改\n", ""))
        self.assertEqual(c.risk, "修改")

    def test_validate_reports_problems(self):
        text = self.SAMPLE.replace("id: do-thing", "id: Bad_ID").replace("### win", "### linux").replace("格: 日常", "格: 随便")
        problems = cards.validate(cards.parse(text, source="x.md"))
        self.assertTrue(any("id" in p for p in problems))
        self.assertTrue(any("未知平台段" in p for p in problems))
        self.assertTrue(any("格" in p for p in problems))

    def test_builtin_rules_are_stricter(self):
        text = self.SAMPLE.replace("- 风险: 修改\n", "")
        problems = cards.validate(cards.parse(text, source="x.md", pack="tool-x", builtin=True))
        self.assertTrue(any("风险" in p for p in problems))
        self.assertTrue(any("工具" in p for p in problems))

    def test_first_snippet(self):
        self.assertEqual(cards.first_snippet("`df -h` → 看空间；`df -i`"), "df -h")
        self.assertEqual(cards.first_snippet("没有反引号"), "没有反引号")


if __name__ == "__main__":
    unittest.main()
