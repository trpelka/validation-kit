import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from validation_kit.__main__ import main

from tests.test_check import good_idea


def run_cli(argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def write_idea(self, idea):
        path = self.root / "idea.json"
        path.write_text(json.dumps(idea), encoding="utf-8")
        return path

    def test_valid_idea_writes_brief(self):
        idea_path = self.write_idea(good_idea())
        out = self.root / "out"
        code, stdout, stderr = run_cli(["check", str(idea_path), "--out", str(out)])
        self.assertEqual(code, 0)
        self.assertEqual(stderr, "")
        self.assertIn("Verdict: BOUNDED TEST", stdout)
        brief = out / "demo.md"
        self.assertTrue(brief.exists())
        self.assertIn("BOUNDED TEST", brief.read_text(encoding="utf-8"))

    def test_invalid_idea_exits_one_and_writes_nothing(self):
        idea = good_idea()
        idea["evidence"][0]["quote"] = ""
        idea_path = self.write_idea(idea)
        out = self.root / "out"
        code, stdout, _ = run_cli(["check", str(idea_path), "--out", str(out)])
        self.assertEqual(code, 1)
        self.assertIn("FAIL:", stdout)
        self.assertFalse(out.exists())

    def test_bad_slug_cannot_write_outside_folder(self):
        idea = good_idea()
        idea["slug"] = "../escape"
        idea_path = self.write_idea(idea)
        out = self.root / "out"
        code, _, _ = run_cli(["check", str(idea_path), "--out", str(out)])
        self.assertEqual(code, 1)
        self.assertFalse((self.root / "escape.md").exists())

    def test_missing_file_gives_clear_error(self):
        code, _, stderr = run_cli(["check", str(self.root / "nope.json")])
        self.assertEqual(code, 1)
        self.assertIn("cannot read", stderr)

    def test_bad_json_gives_clear_error(self):
        path = self.root / "bad.json"
        path.write_text("{not json", encoding="utf-8")
        code, _, stderr = run_cli(["check", str(path)])
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", stderr)

    def test_list_json_gives_clear_error(self):
        path = self.root / "list.json"
        path.write_text("[]", encoding="utf-8")
        code, _, stderr = run_cli(["check", str(path)])
        self.assertEqual(code, 1)
        self.assertIn("JSON object", stderr)

    def test_template_is_json_and_fails_until_filled(self):
        code, stdout, _ = run_cli(["template", "my-idea"])
        self.assertEqual(code, 0)
        idea = json.loads(stdout)
        self.assertEqual(idea["slug"], "my-idea")
        self.assertEqual(idea["time_budget_days"], 30)
        path = self.write_idea(idea)
        code, _, _ = run_cli(["check", str(path), "--out", str(self.root / "out")])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
