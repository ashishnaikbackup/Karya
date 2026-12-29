import json
import pathlib
import unittest
from unittest import mock

from agent import evals, evolve, llm, render, safety, skills, store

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

    def test_app_checks(self):
        ok = "<!doctype html><html><head><title>a</title></head><body>hi</body></html>"
        page, problem = safety.check_app("```html\n" + ok + "\n```")
        self.assertIsNone(problem)
        self.assertIn("Content-Security-Policy", page)
        for bad in ('<img src="https://x.test/a">', "<script>fetch('/x')</script>",
                    "<input type=password>", "<script>location.href='//x'</script>"):
            self.assertIsNotNone(safety.check_app(ok.replace("hi", bad))[1], bad)

    def test_cannot_edit_its_own_exam(self):
        for f in ("agent/evals.py", "agent/evolve.py", "agent/models.py"):
            self.assertTrue(safety.check_upgrade({f: "x = 1"}), f)

    def test_keeps_only_real_improvements(self):
        names = [n for n, _, _ in evals.TRAIN + evals.HOLDOUT]
        base = {n: True for n in names}
        base["build"] = False
        good = dict(base, build=True)
        self.assertTrue(evolve.better(base, good))
        self.assertFalse(evolve.better(base, base))
        self.assertFalse(evolve.better(base, dict(good, **{"honest-food": False})))
        self.assertFalse(evolve.better(base, dict(good, maths2=False)))

    def test_recall(self):
        self.assertIsInstance(store.recall("nothing"), str)

    def test_standing_rules_are_remembered(self):
        with mock.patch.object(llm, "ask_json", side_effect=lambda *a: {"reply": "ok"}):
            self.assertTrue(skills.decide("From now on keep replies short.")["remember"])
            self.assertFalse(skills.decide("hello").get("remember"))
            self.assertFalse(skills.decide("I never understood op-amps").get("remember"))

    def test_published_apps_are_sandboxed(self):
        source = ROOT / "content" / "apps" / "zz-test.html"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text('<!doctype html><html><head><title>T</title></head><body>"q"</body></html>')
        try:
            render.build_apps()
            out = (ROOT / "site" / "apps" / "zz-test.html").read_text()
            self.assertIn('sandbox="allow-scripts allow-forms" srcdoc="&lt;!doctype', out)
            self.assertNotIn("allow-same-origin", out)
        finally:
            source.unlink()
            (ROOT / "site" / "apps" / "zz-test.html").unlink()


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
