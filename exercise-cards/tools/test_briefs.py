"""Run python -B tools/test_briefs.py from exercise-cards. It works in a temporary folder and changes no real file."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import auto_approve
import check_briefs
import record_review

SHEET = """---
slug: x
status: ready
---

# X: form sheet

## Positions
| Moment | Body and arms | Hands and wrists | Source |
|---|---|---|---|
| Start | Standing | Palms in, wrists straight | book p. 1 |

## Must see
- The back is flat.

## Must not see
- The back rounds.
"""
BRIEF = """---
exercise: x
status: ready
---
# X - brief

## Form from the books
| Moment | Body and arms | Hands and wrists | Source |
|---|---|---|---|
| Start | Standing | Palms in, wrists straight | book p. 1 |

**Must see**
- The back is flat.

**Must not see**
- The back rounds.

## Start
He stands. His palms face in and his wrists are straight.

## End
He bends. His palms and wrists do not change.

## Angle
50 degrees. It shows his back.

## Equipment in the scene
Two dumbbells.

## Motion from
Pose file. The app's pictures show the same.
"""


class BriefTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.d = {name: root / name for name in ("briefs", "forms", "cards", "notes", "reviews", "no-cards")}
        for p in self.d.values():
            p.mkdir()
        self.brief, self.form = self.d["briefs"] / "x.md", self.d["forms"] / "x.md"
        self.write(self.brief, BRIEF)
        self.write(self.form, SHEET)
        for name in ("cards", "notes"):
            self.write(self.d[name] / "x.md", name)
        for target, value in (
            ("check_briefs.BRIEFS", self.d["briefs"]), ("check_briefs.MOTION", self.d["forms"]),
            ("auto_approve.BRIEFS", self.d["briefs"]), ("auto_approve.CARDS", self.d["no-cards"]),
            ("auto_approve.exercises", lambda: [{"slug": "x", "name": "X"}]),
            ("records.ROOT", root), ("records.BRIEFS", self.d["briefs"]), ("records.FORMS", self.d["forms"]),
            ("records.CARDS", self.d["cards"]), ("records.NOTES", self.d["notes"]),
            ("records.REVIEWS", self.d["reviews"]),
        ):
            p = patch(target, value)
            p.start()
            self.addCleanup(p.stop)

    def write(self, path, text):
        path.write_text(text, encoding="utf-8", newline="\n")

    def save(self, step, fix=(), ask=(), reviewer="codex"):
        record_review.save("x", step, {"writer": {"ai": "claude", "model": "a"}, "reviewer": {"ai": reviewer, "model": "b"},
                                       "checked": "all", "fix": list(fix), "ask": list(ask)})

    def run_it(self):
        with contextlib.redirect_stdout(io.StringIO()):
            auto_approve.main()
        return check_briefs.split_card(self.brief.read_text(encoding="utf-8"))[0]

    def test_no_check_means_no_approval(self):
        self.assertEqual(self.run_it(), {"exercise": "x", "status": "ready"})
        self.save("form")
        self.assertEqual(self.run_it()["status"], "ready")

    def test_both_checks_approve_it(self):
        self.save("form")
        self.save("brief")
        self.assertEqual(self.run_it(), {"exercise": "x", "status": "approved", "approved_by": "AI check"})
        self.assertEqual(self.run_it()["status"], "approved")

    def test_the_same_company_cannot_approve_it(self):
        self.save("form")
        self.save("brief", reviewer="claude")
        self.assertEqual(self.run_it()["status"], "ready")

    def test_a_mistake_or_a_question_stops_it(self):
        self.save("form")
        for problem in ({"fix": ["wrong"]}, {"ask": ["which one?"]}):
            self.save("brief", **problem)
            self.assertEqual(self.run_it()["status"], "ready")

    def test_the_form_sheet_must_pass_too(self):
        self.save("form", fix=["wrong"])
        self.save("brief")
        self.assertEqual(self.run_it()["status"], "ready")

    def test_a_later_change_takes_the_approval_away(self):
        for path, old, new in ((self.brief, "He bends.", "He bends low."), (self.form, "book p. 1", "book p. 2")):
            self.write(self.brief, BRIEF)
            self.write(self.form, SHEET)
            self.save("form")
            self.save("brief")
            self.assertEqual(self.run_it()["status"], "approved")
            self.write(path, path.read_text(encoding="utf-8").replace(old, new))
            self.assertEqual(self.run_it(), {"exercise": "x", "status": "ready"})

    def test_a_brief_that_ben_approved_is_never_changed(self):
        mine = BRIEF.replace("status: ready", "status: approved").replace("His palms and wrists do not change.", "")
        self.write(self.brief, mine)
        self.save("brief", fix=["wrong"])
        self.run_it()
        self.assertEqual(self.brief.read_text(encoding="utf-8"), mine)

    def test_a_header_in_an_unusual_form_is_a_problem_and_approves_nothing(self):
        for line in (" status: ready", "status : ready", "status: ready\nstatus: approved", "status: ready\nBen said yes"):
            with self.subTest(line=line):
                self.write(self.brief, BRIEF.replace("status: ready", line))
                self.save("form")
                self.save("brief")
                self.assertEqual(check_briefs.check_brief("x"), [check_briefs.NO_HEADER])
                self.assertEqual(self.run_it(), {})

    def test_the_script_finds_what_is_missing(self):
        self.assertEqual(check_briefs.check_brief("x"), [])
        for old, new, words in (
            ("status: ready", "status: draft", "still a draft"),
            ("Two dumbbells.", "{What is needed}", "'Equipment in the scene' is not filled in"),
            ("His palms and wrists do not change.", "", "'End' does not say how the wrists are"),
            ("50 degrees.", "From the front.", "must start with a number"),
            ("- The back is flat.\n", "", "not the newest one"),
            ("The app's pictures show the same.", "", "the app's pictures"),
        ):
            self.write(self.brief, BRIEF.replace(old, new))
            self.assertIn(words, "; ".join(check_briefs.check_brief("x")))

    def test_a_new_detail_from_ben_takes_the_approval_away(self):
        self.save("form")
        self.save("brief")
        self.assertEqual(self.run_it()["status"], "approved")
        with patch("check_briefs.details", lambda: {"x": ["Turn the pinky side up."]}):
            self.assertEqual(self.run_it()["status"], "ready")


if __name__ == "__main__":
    unittest.main()
