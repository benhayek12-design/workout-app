"""Does the check of a finished video notice each fault? It makes broken copies of David's Hammer curl. Needs ffmpeg.

    python -B _tools/test_clip.py

It changes nothing in the project. It takes about half a minute.
"""
import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_clip  # noqa: E402
import sheets  # noqa: E402
records = check_clip.records
GOOD = records.FILMS / "hammer-curl"
TAIL = "setpts=N/24/TB"
# name: (what ffmpeg does to the good video, words that the check must say)
FAULTS = {
    "cut off": (["-frames:v", "140"], "A part is missing"),
    "a picture is missing": (["-vf", f"select='not(eq(n,80))',{TAIL}"], "A part is missing"),
    "a picture is missing and one is there twice": (["-vf", f"select='not(eq(n,80))',{TAIL},tpad=stop_mode=clone:stop=1"], "jumps at picture"),
    "twice as fast": (["-vf", "setpts=PTS/2", "-r", "24"], "A part is missing"),
    "30 pictures a second": (["-r", "30", "-vf", "setpts=N/30/TB"], "after the one before"),
    "played backwards": (["-vf", "reverse"], "where it has to stand still"),
    "it stops in the middle": (["-vf", f"select='not(between(n,20,29))',{TAIL},tpad=start=0,loop=10:1:30,{TAIL}"], "stands still at"),
    "with sound": (["-f", "lavfi", "-i", "anullsrc", "-shortest", "-c:a", "aac"], "sound track"),
}


@unittest.skipUnless(shutil.which("ffmpeg") and (GOOD / "david.mp4").is_file(), "ffmpeg or the video is not here")
class Clip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.folder = Path(cls.tmp.name)

        def broken(entry):
            name, (words, _) = entry
            place = cls.folder / name
            place.mkdir()
            inputs, words = (words[:4], words[4:]) if words[0] == "-f" else ([], words)
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(GOOD / "david.mp4"), *inputs, *words, "-c:v", "libx264", "-preset", "fast",
                            "-crf", "23", "-pix_fmt", "yuv420p", str(place / "david.mp4")], check=True)
            shutil.copy(GOOD / "david.webp", place)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(broken, FAULTS.items()))
        cls.small = cls.folder / "moving.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(GOOD / "david.mp4"), "-vf", "scale=360:360", "-crf", "24", str(cls.small)], check=True)

    def look(self, folder, preview=None):
        with mock.patch.object(records, "moving", lambda slug, body: preview or self.folder / "none"), \
                contextlib.redirect_stdout(io.StringIO()):
            return check_clip.check("hammer-curl", "david", folder)

    def test_the_live_videos_pass(self):
        for body in records.bodies():
            with self.subTest(body), tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
                for kind in ("mp4", "webp"):
                    shutil.copy(GOOD / f"{body}.{kind}", tmp)
                self.assertEqual([], check_clip.check("hammer-curl", body, Path(tmp)))
                page = (Path(tmp) / f"check-{body}.md").read_text(encoding="utf-8")
                self.assertTrue(page.startswith("pass\n"))
                self.assertIn(f"version: {records.film_version('hammer-curl', body)}\n", page)

    def test_each_fault_is_noticed(self):
        for name, (_, words) in FAULTS.items():
            with self.subTest(name):
                self.assertIn(words, "; ".join(self.look(self.folder / name)))

    def test_a_video_that_is_no_video(self):
        place = self.folder / "text"
        place.mkdir()
        (place / "david.mp4").write_text("no video", encoding="utf-8")
        self.assertIn("ffprobe cannot read it", "; ".join(self.look(place)))
        self.assertIn("there is no video", "; ".join(self.look(self.folder / "nothing")))

    def test_it_has_to_look_like_the_moving_preview(self):
        place = self.folder / "good"
        place.mkdir()
        for kind in ("mp4", "webp"):
            shutil.copy(GOOD / f"david.{kind}", place)
        self.assertEqual([], self.look(place, self.small))
        shutil.copy(GOOD / "muscle.mp4", place / "david.mp4")
        self.assertIn("does not look like the moving preview", "; ".join(self.look(place, self.small)))

    def test_a_sheet_of_an_older_video_does_not_fit(self):
        films = self.folder / "root/output"
        (films / "hammer-curl").mkdir(parents=True)
        clip = films / "hammer-curl/david.mp4"
        with mock.patch.object(records, "FILMS", films):
            self.assertEqual([], sheets.names("film", "hammer-curl", "david"))
            shutil.copy(GOOD / "david.mp4", clip)
            first = sheets.make("film", "hammer-curl", "david")
            self.assertEqual([True, True], [p.is_file() for p in first])
            shutil.copy(self.folder / "cut off/david.mp4", clip)
            self.assertFalse(set(first) & set(sheets.names("film", "hammer-curl", "david")))
            sheets.make("film", "hammer-curl", "david")
            self.assertFalse(any(p.exists() for p in first))


class Length(unittest.TestCase):
    def test_only_an_exercise_that_ben_allowed_may_be_longer(self):
        motion = check_clip.motion
        text = {"timing": {"move": 48, "hold_end": 24, "back": 96}, "poses": {"start": {}, "end": {}}}
        self.assertIn("would take 7.3 seconds. The most is 7", motion.problems(text, slug="barbell-shrug")[0])
        with mock.patch.dict(motion.SETTINGS, {"longer": {"barbell-shrug": 7.5}}):
            self.assertEqual([], motion.problems(text, slug="barbell-shrug"))
            self.assertEqual(1, len(motion.problems(text, slug="dumbbell-shrug")))


if __name__ == "__main__":
    unittest.main()
