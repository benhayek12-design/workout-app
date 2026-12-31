"""Run python -B tools/test_tracker.py from exercise-cards. No report writes."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_cards
import make_tracker as tracker
from common import ANIMATIONS, APP_DATA, exercises


class TrackerTests(unittest.TestCase):
    def test_catalog_and_batches_match_once(self):
        ids = [row["slug"] for row in exercises()]
        batches = json.loads(tracker.read(ANIMATIONS / "_shared/batches.json"))["batches"]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertCountEqual(ids, [slug for batch in batches for slug in batch["exercises"]])

    def test_media_uses_app_filenames_including_stills(self):
        entries = json.loads(tracker.read(APP_DATA / "exercises.json"))
        snapshot = {row["slug"]: row for row in tracker.collect()}
        for e in entries:
            self.assertEqual(snapshot[e["id"]]["pictures"], ["app/public/" + p for p in e["pictures"]])

    def test_approvals_require_names_on_first_line(self):
        with patch.object(tracker.records, "read", return_value="approved: david, 2026-12-27\nmuscle female gym_girl"), \
                patch.object(tracker.records, "bodies", return_value=tracker.BODIES), patch.object(tracker.records, "earlier", return_value={}):
            self.assertEqual(set(tracker.records.approval("pose", "example")), {"david"})

    def test_video_steps(self):
        ask = "Ben has not approved the video of David"
        for stop, state in (([], "done"), ([ask], "you"), (["check-david.md does not say pass. Run check_clip.py", ask], "part"),
                            (["the independent check of David's video is missing", ask], "check")):
            with patch.object(Path, "exists", return_value=True), patch.object(tracker.records, "can_install", return_value=stop), \
                    patch.object(tracker.records, "approved", return_value=set()), patch.object(tracker, "review", return_value=("none", {})):
                self.assertEqual(tracker.film_step("example")["s"], state)

    def test_visual_approval_does_not_bypass_form_check(self):
        with patch.object(Path, "exists", return_value=True), patch.object(tracker, "read", return_value="status: approved"), \
                patch.object(tracker.records, "brief_problem", return_value=""), \
                patch.object(tracker.records, "form_check_problem", return_value="not done"), \
                patch.object(tracker.records, "approved", return_value=set(tracker.BODIES)):
            self.assertEqual(tracker.pose_step("example", True)["s"], "part")

    def test_brief_describes_the_plan_and_pose_describes_the_motion(self):
        self.assertEqual(tracker.brief_step("example", "", False), tracker.cell("todo", "Not started"))
        with patch.object(tracker.records, "brief_problem", return_value="not yet"):
            self.assertEqual(tracker.brief_step("example", "A draft", False),
                             tracker.cell("part", "Draft. It waits for the form sheet"))
        with patch.object(tracker.records, "brief_problem", return_value=""):
            brief = tracker.brief_step("example", "---\nstatus: approved\napproved_by: AI check\n---\n", True)
        self.assertEqual(brief, tracker.cell("done", "Approved automatically, because it passed the AI check"))
        self.assertEqual(tracker.pose_step("example", True, brief), tracker.cell("todo", "Ready to pose"))
        self.assertEqual(tracker.pose_step("example", True, tracker.cell("todo", "")),
                         tracker.cell("todo", "Waits for the brief"))

    def test_copied_wording_is_found_also_when_the_header_is_wrong(self):
        e, words = exercises()[0], "one two three four five six seven eight nine ten eleven twelve"
        with tempfile.TemporaryDirectory() as folder, patch.object(check_cards, "CARDS", Path(folder)), \
                patch.object(check_cards, "PAGES", Path(folder)):
            (Path(folder) / f"{e['slug']}.txt").write_text(f"The book says {words}.", encoding="utf-8")
            for header in ("---\nstatus: draft\n---\n", "---\nstatus: draft \n---\n", ""):
                with self.subTest(header=header):
                    (Path(folder) / f"{e['slug']}.md").write_text(f"{header}\n## Description\n{words}\n", encoding="utf-8")
                    problems = check_cards.check_card(e, [])[0]
                    self.assertTrue(any(p.startswith("this wording is copied from a book:") for p in problems), problems)

    def test_the_public_card_report_has_no_book_words(self):
        e, words = exercises()[0], "one two three four five six seven eight"
        with tempfile.TemporaryDirectory() as folder, patch.object(check_cards, "CHECK", Path(folder)):
            fail = f"## {e['id']}. {e['name']}\n\n- this wording is copied from a book: '{words}'\n- the card has an em dash\n"
            check_cards.save_report([fail])
            report = (Path(folder) / "check.md").read_text(encoding="utf-8")
        self.assertTrue(report.startswith("fail: 1 to fix\n"), report)
        self.assertIn(e["name"], report)
        self.assertIn("matches the book too closely\n- the card has an em dash", report)
        self.assertNotIn("three four", report)

    def test_two_equal_checks_are_two_events(self):
        check = {"date": "2026-12-31", "checked": "all", "fix": [], "ask": []}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "review-history").mkdir()
            (root / "review-history/x.notes.jsonl").write_text(
                "".join(json.dumps({**check, "check_id": code}) + "\n" for code in "ab"), encoding="utf-8")
            with patch.object(tracker.records, "CHECKS", root), patch.object(tracker.records, "REVIEWS", root / "reviews"):
                events = [event for event in tracker.activity([]) if event["slug"] == "x"]
        self.assertEqual([event["result"] for event in events], ["pass", "pass"])

    def test_old_list_keys_and_new_animation_data_coexist(self):
        row = next(e for e in tracker.collect() if e["slug"] == "hammer-curl")
        self.assertEqual(list(row["steps"]), ["pages", "notes", "card", "approve", "form", "brief", "pose", "film", "app"])
        self.assertTrue(row["brief"])
        self.assertEqual(row["clips"], tracker.BODIES)
        self.assertEqual({f["body"]: f["print"] for f in row["films"]},
                         {body: tracker.records.film_version(row["slug"], body) for body in tracker.BODIES})

    def test_a_report_can_be_collected_with_no_manager(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(tracker, "ROOT", Path(directory) / "exercise-cards"), \
                patch.object(tracker, "collect", return_value=[]), patch.object(tracker, "activity", return_value=[]):
            data = tracker.collect_data()
        self.assertIsNone(data["manager"])
        self.assertEqual(data["stages"], [])

    def test_a_saved_report_matches_all_three_sections(self):
        live = {"list": [], "stages": [], "activity": [], "manager": {"running": True}}
        self.assertTrue(tracker.matches({**live, "manager": None}, live))
        for key in ("list", "stages", "activity"):
            self.assertFalse(tracker.matches({**live, key: [{}]}, live))


if __name__ == "__main__":
    unittest.main()
