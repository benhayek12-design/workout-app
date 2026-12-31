"""Run python -B _tools/test_records.py from the main folder. It works in a temporary folder and changes no real file."""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "exercise-cards/tools"))
import approve  # noqa: E402
import record_review  # noqa: E402
import records  # noqa: E402

ALL = ["muscle", "david", "female", "gym_girl"]
CLAUDE, CODEX = {"ai": "claude", "model": "a"}, {"ai": "codex", "model": "b"}


class RecordTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = root = Path(folder.name)
        places = {"NOTES": "notes", "CARDS": "cards", "FORMS": "forms", "REVIEWS": "checks/reviews", "BRIEFS": "briefs",
                  "POSES": "stages/a/poses", "FILMS": "stages/a/films", "RIGS": "rigs"}
        for name, place in places.items():
            (root / place).mkdir(parents=True)
            self.patch(name, root / place)
        self.patch("ROOT", root)
        self.patch("EARLIER", root / "earlier.json")
        self.patch("SETTINGS", root / "settings.json")
        self.write("settings.json", json.dumps({"body": "muscle", "bodies": ALL}))
        for place in ("notes", "cards", "forms"):
            self.write(f"{place}/x.md", f"---\nstatus: ready\n---\n{place}\n")
        self.write("briefs/x.md", "---\nstatus: approved\napproved_by: AI check\n---\nHe bends.\n")
        self.write("stages/a/poses/x/motion.json", '{"a": 1}\n')
        for b in ALL:
            self.write(f"rigs/{b}/rigged.glb", b)
            self.write(f"stages/a/poses/x/{'preview' if b == 'muscle' else 'preview-' + b}.png", b)

    def patch(self, name, value):
        p = patch.object(records, name, value)
        p.start()
        self.addCleanup(p.stop)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())

    def check(self, step, writer=CLAUDE, reviewer=CODEX, fix=(), ask=()):
        record_review.save("x", step, {"writer": writer, "reviewer": reviewer, "checked": "all", "fix": list(fix), "ask": list(ask)})

    def result(self, step, body=None):
        return records.review("x", step, body)[0]

    def answers(self):
        self.write("stages/a/poses/x/form-check.md", "pass\n\nVersions: " + ", ".join(f"{b} {records.pose_version('x', b)}" for b in ALL) + "\n")

    def ready_to_film(self):
        for step in ("form", "brief", "pose"):
            self.check(step)
        self.answers()

    def yes(self, kind, *who):
        now = {"pose": records.pose_version, "film": records.film_version}[kind]
        return approve.decide(kind, "x", {b: now("x", b) for b in who}, {}, "yes", "2026-12-29")

    def film(self, *who):
        for b in who:
            self.write(f"stages/a/films/x/{b}.mp4", "video " + b)
            self.write(f"stages/a/films/x/{b}.webp", "still " + b)
            self.write(f"stages/a/films/x/check-{b}.md", f"pass\n\nversion: {records.film_version('x', b)}\n")

    # ---------- who may check ----------

    def test_only_a_different_company_counts(self):
        self.check("notes")
        self.assertEqual(self.result("notes"), "pass")
        for writer, reviewer in ((CLAUDE, CLAUDE), (CODEX, CODEX), (CLAUDE, {"ai": "claude", "model": "another one"}),
                                 ({}, CODEX), (CLAUDE, {}), (CODEX, {"ai": "local", "model": "c"})):
            self.check("notes", writer, reviewer)
            self.assertEqual(self.result("notes"), "same")

    def test_the_command_refuses_the_same_company(self):
        tool = HERE.parent / "exercise-cards/tools/record_review.py"
        for reviewer, words in (("claude", "cannot check it"), ("local", "invalid choice")):
            run = subprocess.run([sys.executable, "-B", str(tool), "hammer-curl", "notes", "--writer", "claude", "--reviewer", reviewer,
                                  "--reviewer-model", "m", "--checked", "test"], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(words, run.stderr)

    def test_an_old_check_without_names_counts_only_when_it_is_on_the_list(self):
        old = {"fingerprint": records.fingerprint("x", "card"), "fix": [], "ask": []}
        self.write("checks/reviews/x.card.json", json.dumps(old))
        self.assertEqual(self.result("card"), "same")
        self.write("earlier.json", json.dumps({"reviews": {"x.card": old["fingerprint"]}}))
        self.assertEqual(self.result("card"), "pass")
        self.write("notes/x.md", "new")
        self.assertEqual(self.result("card"), "old")

    def test_the_check_before_goes_to_the_history(self):
        self.check("notes", fix=["wrong"])
        self.check("notes")
        saved = (self.root / "checks/review-history/x.notes.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(s)["fix"] for s in saved], [["wrong"]])

    # ---------- a change after a check ----------

    def test_a_changed_file_makes_its_checks_old(self):
        for step, name in (("card", "notes/x.md"), ("form", "cards/x.md"), ("brief", "forms/x.md"), ("pose", "briefs/x.md"),
                           ("pose", "stages/a/poses/x/motion.json"), ("pose", "stages/a/poses/x/preview-david.png")):
            self.check(step)
            self.assertEqual(self.result(step), "pass")
            self.write(name, "changed for " + step + name)
            self.assertEqual(self.result(step), "old", name)

    def test_an_approval_line_and_line_endings_are_not_a_change(self):
        self.check("brief")
        self.write("briefs/x.md", "---\r\nstatus: ready\r\n---\r\nHe bends.\r\n")
        self.assertEqual(self.result("brief"), "pass")

    def test_files_with_the_same_name_stay_apart(self):
        self.assertEqual(len(records.inputs("x", "form")), 3)

    def test_a_missing_file_does_not_pass(self):
        (self.root / "forms/x.md").unlink()
        self.check("brief")
        self.assertEqual(self.result("brief"), "old")

    # ---------- briefs ----------

    def test_a_brief_needs_both_checks_that_still_fit(self):
        self.assertTrue(records.brief_problem("x"))
        self.check("form")
        self.check("brief", fix=["contradicts the form sheet"])
        self.assertTrue(records.brief_problem("x"))
        self.check("brief")
        self.assertEqual(records.brief_problem("x"), "")
        self.write("briefs/x.md", "---\nstatus: approved\napproved_by: AI check\n---\nHe bends low.\n")
        self.assertTrue(records.brief_problem("x"))

    def test_a_brief_from_ben_counts_until_it_changes(self):
        self.write("briefs/x.md", "---\nstatus: approved\n---\nHe bends.\n")
        self.assertTrue(records.brief_problem("x"))
        self.write("earlier.json", json.dumps({"briefs": {"x": records.version(self.root / "briefs/x.md")}}))
        self.assertEqual(records.brief_problem("x"), "")
        self.write("briefs/x.md", "---\nstatus: approved\n---\nHe bends low.\n")
        self.assertTrue(records.brief_problem("x"))

    # ---------- filming ----------

    def test_nothing_is_filmed_without_ben(self):
        self.ready_to_film()
        self.assertEqual(len(records.can_render("x", ALL)), 4)
        self.yes("pose", *ALL)
        self.assertEqual(records.can_render("x", ALL), [])

    def test_readiness_uses_checks_and_accepts_a_version_before_ben_answers(self):
        self.assertTrue(records.approval_problems("pose", "x", "david"))
        self.ready_to_film()
        self.assertEqual(records.approval_problems("pose", "x", "david"), [])
        (self.root / "rigs/david/rigged.glb").unlink()
        self.assertTrue(records.approval_problems("pose", "x", "david"))
        self.film("david", "female")
        self.check("film")
        self.assertEqual(records.approval_problems("film", "x", "david"), [])
        self.write("stages/a/films/x/female.mp4", "changed")
        self.assertTrue(records.approval_problems("film", "x", "female"))
        self.assertEqual(records.approval_problems("film", "x", "david"), [])

    def test_only_the_approved_character_is_filmed(self):
        self.ready_to_film()
        self.yes("pose", "female")
        self.assertEqual(records.can_render("x", ["female"]), [])
        self.assertEqual(records.can_render("x", ["david"]), ["Ben has not approved the pose of David"])
        self.assertEqual(self.yes("pose", "david").keys(), {"female", "david"})

    def test_a_changed_picture_needs_new_answers_a_new_check_and_ben(self):
        self.ready_to_film()
        self.yes("pose", *ALL)
        self.write("stages/a/poses/x/preview-david.png", "new")
        stop = " ".join(records.can_render("x", ["david"]))
        for words in ("changed after the form check: David", "independent pose check is old", "changed after Ben approved it"):
            self.assertIn(words, stop)
        self.check("pose")
        self.answers()
        self.assertEqual(records.can_render("x", ["david"]), ["the pose of David changed after Ben approved it"])
        self.assertEqual(records.can_render("x", ["female"]), [])

    def test_a_changed_body_needs_ben_again(self):
        self.ready_to_film()
        self.yes("pose", *ALL)
        self.write("rigs/david/rigged.glb", "new")
        self.assertIn("body of David", " ".join(records.can_render("x", ["david"])))

    def test_a_hand_written_approval_does_not_count(self):
        self.ready_to_film()
        self.write("stages/a/poses/x/approved.md", "approved: muscle david female gym_girl, 2026-12-29\n")
        self.assertEqual(len(records.can_render("x", ALL)), 4)

    # ---------- the app ----------

    def test_a_video_needs_the_script_the_other_ai_and_ben(self):
        self.film("david")
        self.assertEqual(len(records.can_install("x", ["david"])), 2)
        self.check("film")
        self.assertEqual(records.can_install("x", ["david"]), ["Ben has not approved the video of David"])
        self.yes("film", "david")
        self.assertEqual(records.can_install("x", ["david"]), [])
        self.write("stages/a/films/x/david.mp4", "a new background")
        stop = " ".join(records.can_install("x", ["david"]))
        for words in ("changed after check_clip.py", "independent check of David's video is old", "changed after Ben approved it"):
            self.assertIn(words, stop)

    def test_a_new_video_of_one_character_leaves_the_others_alone(self):
        self.film("david", "female")
        self.check("film")
        self.yes("film", "david", "female")
        self.write("stages/a/films/x/david.mp4", "new")
        self.assertEqual(records.can_install("x", ["female"]), [])
        self.assertEqual(self.result("film", "david"), "old")

    # ---------- what Ben said ----------

    def test_a_code_of_an_older_picture_is_refused(self):
        code = records.pose_version("x", "david")
        self.write("stages/a/poses/x/preview-david.png", "new")
        with self.assertRaises(SystemExit) as stop:
            approve.decide("pose", "x", {"david": code}, {}, "yes")
        self.assertIn("changed after Ben looked", str(stop.exception))
        self.assertFalse((self.root / "stages/a/poses/x/approved.md").exists())

    def test_ben_can_take_an_approval_back_and_the_history_stays(self):
        self.yes("pose", *ALL)
        approve.decide("pose", "x", {}, {"david": (records.pose_version("x", "david"), "the wrist")}, "no")
        self.assertEqual(records.approved("pose", "x"), {"muscle", "female", "gym_girl"})
        history = [json.loads(s) for s in (self.root / "stages" / approve.HISTORY).read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(history), 2)
        self.assertEqual(history[1]["not_approved"]["david"]["why"], "the wrist")
        self.assertIn("david", history[1]["before"])

    def test_names_from_the_dashboard_work(self):
        self.assertEqual([approve.who(n) for n in ("Hercules", "luna", "gym_girl")], ["muscle", "female", "gym_girl"])
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            approve.who("Zeus")

    def test_latest_decision_for_each_current_version_wins(self):
        picture = records.preview("x", "female")
        original = picture.read_bytes()
        code = records.pose_version("x", "female")
        approve.decide("pose", "x", {}, {"female": (code, "First reason")}, "no", "2026-12-28")
        approve.decide("pose", "x", {}, {"female": (code, "Second reason")}, "no", "2026-12-29")
        expected = {"female": {"date": "2026-12-29", "why": "Second reason"}}
        self.assertEqual(records.declined("pose", "x"), expected)
        picture.write_bytes(b"a newer preview")
        self.assertEqual(records.declined("pose", "x"), {})
        self.yes("pose", "female")
        picture.write_bytes(original)
        self.assertEqual(records.declined("pose", "x"), expected)
        self.yes("pose", "female")
        self.assertEqual(records.declined("pose", "x"), {})

    def test_a_newer_no_wins_even_if_the_old_approval_file_remains(self):
        approved = self.root / "stages/a/poses/x/approved.md"
        self.yes("pose", "female")
        before = approved.read_bytes()
        code = records.pose_version("x", "female")
        approve.decide("pose", "x", {}, {"female": (code, "Bend more")}, "no")
        approved.write_bytes(before)
        self.assertNotIn("female", records.approved("pose", "x"))

    def test_public_text_hides_private_diagnostics(self):
        for text in ("Path:/private/secret", r"File:C:\private\secret", "Bearer secret",
                     "token=secret", "this wording is copied from a book: 'secret'"):
            self.assertNotIn("secret", records.public_text(text, self.root))
        url = "https://example.invalid/one/two"
        self.assertEqual(records.public_text(url, self.root), url)


class RealFolderTests(unittest.TestCase):
    """These read the real project. They change nothing."""

    def test_the_earlier_checks_and_approvals_are_still_there(self):
        for name, code in records.earlier("reviews").items():
            slug, step = name.rsplit(".", 1)
            history = records.CHECKS / "review-history" / f"{name}.jsonl"
            kept = [json.loads(records.read(records.REVIEWS / f"{name}.json"))] + [json.loads(x) for x in records.read(history).splitlines()]
            self.assertIn(code, [r.get("fingerprint") for r in kept], name)
        self.assertEqual(len(records.earlier("reviews")), 165)

    def test_hammer_curl_keeps_its_first_approvals(self):
        """A new background makes new videos, and those need a new yes. The record of the first yes stays."""
        for kind in ("pose", "film"):
            self.assertEqual(set(records.earlier("approvals")[f"{kind}/hammer-curl"]), set(records.bodies()))
        first = records.earlier("approvals")["film/hammer-curl"]
        same = {b for b in records.bodies() if records.film_version("hammer-curl", b) == first[b]}
        self.assertLessEqual(same, records.approved("film", "hammer-curl"))


if __name__ == "__main__":
    unittest.main()
