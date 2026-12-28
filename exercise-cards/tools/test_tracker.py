"""Run python -B tools/test_tracker.py from exercise-cards. No report writes."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import make_tracker as tracker
from common import ANIMATIONS, APP_DATA, approved_bodies, exercises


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
        with (
            patch("common.character_ids", return_value=tracker.BODIES),
            patch.object(Path, "is_file", return_value=True),
            patch.object(Path, "read_text", return_value="approved: david, 2026-12-27\nmuscle female gym_girl"),
        ):
            self.assertEqual(approved_bodies(Path("example")), {"david"})

    def test_partial_video_approval_and_failed_check(self):
        folder = Path("example")
        with patch.object(Path, "exists", return_value=True), patch.object(tracker, "read") as report, \
                patch.object(tracker, "approved_bodies") as approved:
            report.return_value = "pass\n"
            approved.return_value = {"david"}
            self.assertEqual(tracker.film_step(folder)["s"], "you")
            approved.return_value = set(tracker.BODIES)
            self.assertEqual(tracker.film_step(folder)["s"], "done")
            report.return_value = "fail"
            self.assertEqual(tracker.film_step(folder)["s"], "part")

    def test_visual_approval_does_not_bypass_form_check(self):
        with patch.object(Path, "exists", return_value=True), patch.object(
                tracker, "read", return_value="status: approved"), patch.object(
                tracker, "approved_bodies", return_value=set(tracker.BODIES)):
            self.assertEqual(tracker.pose_step("example", True)["s"], "part")


if __name__ == "__main__":
    unittest.main()
