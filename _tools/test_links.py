"""Tests for the link checker. Run: python -B _tools/test_links.py"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).with_name("links.py")


class Links(unittest.TestCase):
    def check(self, **pages):
        with tempfile.TemporaryDirectory() as place:
            for name, text in pages.items():
                (Path(place) / f"{name}.md").write_text(text, encoding="utf-8", newline="\n")
            done = subprocess.run([sys.executable, "-B", str(TOOL), place], capture_output=True, text=True, encoding="utf-8")
        return done.returncode, done.stdout

    def test_a_section_that_exists(self):
        page = "# Page\n\n## 18. Who does what: Claude or Codex\n\n### Real AIs (Phase 4)\n\n## Ben's “own” words\n"
        code, said = self.check(page=page, start="[a](page.md#18-who-does-what-claude-or-codex) [b](page.md#real-ais-phase-4) [c](page.md#bens-own-words)\n")
        self.assertEqual((code, "3 links" in said), (0, True), said)

    def test_a_section_that_is_gone(self):
        code, said = self.check(page="# Page\n\n## New name\n", start="[a](page.md#old-name)\n")
        self.assertEqual(code, 1)
        self.assertIn("start.md: page.md#old-name (no such section)", said)

    def test_a_section_in_the_same_page(self):
        self.assertEqual(self.check(page="# Page\n\n## Here\n\n[a](#here)\n")[0], 0)
        self.assertEqual(self.check(page="# Page\n\n## Here\n\n[a](#there)\n")[0], 1)

    def test_the_same_words_twice(self):
        page = "# Page\n\n## Check\n\n## Check\n\n[a](#check) [b](#check-1)\n"
        self.assertEqual(self.check(page=page)[0], 0)
        self.assertEqual(self.check(page=page + "[c](#check-2)\n")[0], 1)

    def test_a_heading_with_a_link_and_a_heading_in_a_code_block(self):
        page = "# Page\n\n## See [the plan](page.md) now\n\n```text\n## Not a heading\n```\n"
        self.assertEqual(self.check(page=page, start="[a](page.md#see-the-plan-now)\n")[0], 0)
        self.assertEqual(self.check(page=page, start="[a](page.md#not-a-heading)\n")[0], 1)

    def test_a_missing_page_and_a_web_link(self):
        self.assertEqual(self.check(start="[a](gone.md)\n")[0], 1)
        self.assertEqual(self.check(start="[a](https://example.org/x.md#y)\n")[0], 0)


if __name__ == "__main__":
    unittest.main()
