import unittest

from ibox import cards, tools


class ToolCatalogTests(unittest.TestCase):
    def test_ids_are_unique(self):
        ids = [t.id for t in tools.CATALOG]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_tool_named_by_a_card_is_in_the_catalog(self):
        known = {t.id for t in tools.CATALOG} | set(tools.ALIASES)
        for c in cards.load_all(merge=False):
            for t in c.tools:
                with self.subTest(card=c.id, tool=t):
                    self.assertIn(t, known)

    def test_every_tool_pack_has_a_catalog_entry(self):
        packs = {c.pack for c in cards.load_all(merge=False) if c.pack.startswith("tool-")}
        self.assertEqual(packs - {t.pack for t in tools.CATALOG}, set())

    def test_scan_without_versions_is_fast_and_complete(self):
        rows = tools.scan(with_versions=False)
        self.assertEqual(len(rows), len(tools.CATALOG))


if __name__ == "__main__":
    unittest.main()
