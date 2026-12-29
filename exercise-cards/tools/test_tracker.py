"""Run python -B tools/test_tracker.py from exercise-cards. No report writes."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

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


if __name__ == "__main__":
    unittest.main()
