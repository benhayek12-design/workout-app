"""Run python -B _tools/test_backup.py from the main folder. It works in a temporary folder with made-up bodies."""
import contextlib
import io
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import backup
import records

BODIES = ["david", "muscle"]


class BackupTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        self.project, self.place = root / "project", root / "usb"
        self.rigs = self.project / "rigs"
        self.place.mkdir()
        for body in BODIES:
            (self.rigs / body).mkdir(parents=True)
            (self.rigs / body / "rigged.glb").write_bytes(body.encode())
            (self.rigs / body / "check.md").write_text("pass\n")
        for name, value in (("ROOT", self.project), ("RIGS", self.rigs), ("bodies", lambda: BODIES)):
            p = patch.object(records, name, value)
            p.start()
            self.addCleanup(p.stop)

    def run_it(self, *words):
        """(what it printed, why it stopped)"""
        out, why = io.StringIO(), ""
        with contextlib.redirect_stdout(out):
            try:
                backup.main(list(words))
            except SystemExit as stop:
                why = str(stop)
        return out.getvalue(), why

    def copies(self):
        return sorted(self.place.glob("bodies *"))

    def test_a_copy_has_the_same_bytes_and_a_list(self):
        printed, why = self.run_it(str(self.place))
        self.assertIn("Every fingerprint fits", printed)
        self.assertEqual(why, "")
        copy, = self.copies()
        self.assertEqual((copy / "david/rigged.glb").read_bytes(), b"david")
        self.assertEqual(sorted(p.name for p in copy.rglob("*") if p.is_file()), ["fingerprints.txt", "rigged.glb", "rigged.glb"])

    def test_it_remembers_the_place_and_keeps_older_copies(self):
        self.run_it(str(self.place))
        (self.rigs / "david/rigged.glb").write_bytes(b"better")
        time.sleep(1.1)  # the name of a copy has seconds
        self.assertIn("is good", self.run_it()[0])
        self.assertEqual([(c / "david/rigged.glb").read_bytes() for c in self.copies()], [b"david", b"better"])

    def test_a_damaged_or_missing_copy_is_noticed(self):
        self.run_it(str(self.place))
        copy, = self.copies()
        (copy / "david/rigged.glb").write_bytes(b"dav1d")
        (copy / "muscle/rigged.glb").unlink()
        self.assertIn(f"Do not trust the copy '{copy.name}'. These files are not right: david/rigged.glb, muscle/rigged.glb",
                      self.run_it("--check")[1])

    def test_an_empty_folder_or_a_copy_without_its_list_is_no_backup(self):
        shutil.rmtree(self.rigs)  # the moment when the backup is needed most
        copy = self.place / "bodies 2026-12-31 10-00-00"
        copy.mkdir()
        self.assertIn("david/rigged.glb, muscle/rigged.glb", self.run_it(str(self.place), "--check")[1])
        (copy / "david").mkdir()
        (copy / "david/rigged.glb").write_bytes(b"david")
        self.assertIn("Do not trust the copy", self.run_it(str(self.place), "--check")[1])

    def test_every_copy_is_checked_so_no_name_can_hide_a_damaged_one(self):
        self.run_it(str(self.place))
        copy, = self.copies()
        (self.place / "bodies notes.txt").write_text("my notes")
        for name in ("bodies 2026-01-02 9-00-00", "bodies 2099-13-01 10-00-00", "bodies YYYY-MM-DD HH-MM-SS"):
            shutil.copytree(copy, self.place / name)
        printed, why = self.run_it("--check")
        self.assertEqual((printed.count("Every fingerprint fits"), why), (4, ""))
        (copy / "david/rigged.glb").write_bytes(b"dav1d")
        printed, why = self.run_it("--check")
        self.assertEqual(printed.count("Every fingerprint fits"), 3)
        self.assertEqual(why, f"Do not trust the copy '{copy.name}'. These files are not right: david/rigged.glb")

    def test_a_body_that_changed_later_is_noticed(self):
        self.run_it(str(self.place))
        self.assertEqual(self.run_it("--check")[1], "")
        (self.rigs / "muscle/rigged.glb").write_bytes(b"new")
        printed, why = self.run_it("--check")
        self.assertIn("is good", printed)
        self.assertIn("different now: muscle/rigged.glb", printed)
        self.assertIn("No good copy has the bodies as they are now", why)
        time.sleep(1.1)
        self.run_it()
        printed, why = self.run_it("--check")
        self.assertEqual((printed.count("Every fingerprint fits"), why), (2, ""))

    def test_it_refuses_a_wrong_place_and_a_missing_body(self):
        for place, words in ((self.project / "rigs", "outside this project"), (self.place / "gone", "does not exist")):
            self.assertIn(words, self.run_it(str(place))[1])
        self.assertIn("Ask Ben", self.run_it()[1])
        self.assertIn("no copy", self.run_it(str(self.place), "--check")[1])
        (self.rigs / "david/rigged.glb").unlink()
        self.assertIn("missing for David", self.run_it(str(self.place))[1])
        self.assertEqual(self.copies(), [])

    def test_no_other_name_of_this_project_and_no_git_folder_works(self):
        names = [self.rigs, self.project / "rigs/../rigs"] + [Path(f"\\\\?\\{self.rigs}")] * (os.name == "nt")
        other = self.place / "my site"
        (other / ".git").mkdir(parents=True)
        (other / "public").mkdir()
        for place in (*names, other, other / "public"):
            with self.subTest(place=str(place)):
                self.assertIn("outside", self.run_it(str(place))[1])
        self.assertEqual([p for p in self.place.parent.rglob("bodies *")], [])


if __name__ == "__main__":
    unittest.main()
