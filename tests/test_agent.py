import json
import pathlib
import unittest

from agent import render, safety

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Safety(unittest.TestCase):
    def test_upgrade_paths(self):
        for bad in ("agent/safety.py", ".github/workflows/chat.yml", "agent/../x.py", "site/a.html"):
            self.assertTrue(safety.check_upgrade({bad: "x = 1"}), bad)
        self.assertFalse(safety.check_upgrade({"agent/skills.py": "x = 1"}))

    def test_syntax_and_secrets(self):
        self.assertTrue(safety.check_upgrade({"agent/a.py": "def ("}))
        key = "AIza" + "a" * 30
        self.assertNotIn(key, safety.scrub(f"k={key}"))


class Guides(unittest.TestCase):
    def test_shipped_guides_valid(self):
        for f in (ROOT / "content" / "guides").glob("*.json"):
            self.assertEqual(render.validate(json.loads(f.read_text())), [], f.name)

    def test_html_escaped(self):
        self.assertNotIn("<script>x", render.page("<script>x", "d", ""))

    def test_no_root_absolute_links(self):
        for f in (ROOT / "site").rglob("*.html"):
            self.assertNotRegex(f.read_text(), r"""(href|src)=["']/""", f.name)


if __name__ == "__main__":
    unittest.main()
