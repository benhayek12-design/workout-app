"""Does the check of a finished video notice each fault? It makes broken copies of David's Hammer curl. Needs ffmpeg.
It also tests the comparison of two pictures, and the mistakes that a movement text can have.

    python -B _tools/test_clip.py

It changes nothing in the project. It takes about half a minute.
"""
import contextlib
import io
import json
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
import compare  # noqa: E402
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

    def test_a_measurement_that_is_not_complete_is_no_pass(self):
        place = self.folder / "short"
        place.mkdir()
        for kind in ("mp4", "webp"):
            shutil.copy(GOOD / f"david.{kind}", place)
        whole, text = check_clip.curve(place / "david.mp4"), self.small
        for seen in (whole[:-5], []):
            with mock.patch.object(check_clip, "curve", lambda _, seen=seen: list(seen)):
                self.assertIn("nobody knows its speed", "; ".join(self.look(place)))
        with mock.patch.object(check_clip, "alike", lambda *_: (.99, 3, 100)):
            self.assertIn("only 100 of", "; ".join(self.look(place, text)))

    def test_the_still_picture_is_looked_at(self):
        place = self.folder / "still"
        place.mkdir()
        shutil.copy(GOOD / "david.mp4", place)
        self.assertIn("still picture is missing", "; ".join(self.look(place)))
        (place / "david.webp").write_bytes(b"")
        self.assertIn("still picture is missing", "; ".join(self.look(place)))
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(GOOD / "david.mp4"), "-frames:v", "1", "-f", "mp4", str(place / "david.webp"), "-y"], check=True)
        self.assertIn("no WebP picture", "; ".join(self.look(place)), "a video with the name of a picture")
        shutil.copy(GOOD / "muscle.webp", place / "david.webp")
        self.assertIn("not the first picture", "; ".join(self.look(place)))

    def test_it_has_to_look_like_the_moving_preview(self):
        place = self.folder / "good"
        place.mkdir()
        for kind in ("mp4", "webp"):
            shutil.copy(GOOD / f"david.{kind}", place)
        self.assertEqual([], self.look(place, self.small))
        short, slow = self.folder / "short.mp4", self.folder / "slow.mp4"  # the movement ends with a stop, so its last pictures are the same
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(self.small), "-frames:v", str(len(check_clip.facts(self.small)["times"]) - 3), str(short)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(self.small), "-vf", "setpts=N/20/TB", "-r", "20", str(slow)], check=True)
        self.assertIn("and the moving preview has", "; ".join(self.look(place, short)))
        self.assertIn("another moment", "; ".join(self.look(place, slow)))
        for other in (short, slow):
            self.assertTrue(compare.other_video(self.small, other))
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
            own = first[0].with_name("david-knee.png")
            own.write_bytes(b"somebody else made this")
            self.assertEqual([True, True], [p.is_file() for p in first])
            shutil.copy(self.folder / "cut off/david.mp4", clip)
            self.assertFalse(set(first) & set(sheets.names("film", "hammer-curl", "david")))
            sheets.make("film", "hammer-curl", "david")
            self.assertFalse(any(p.exists() for p in first))
            self.assertTrue(own.is_file())


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is not here")
class Pictures(unittest.TestCase):
    """compare.py: the noise of a picture that was made twice is no change, and a small fault is one."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.before = cls.make("before.webp")

    @classmethod
    def make(cls, name, *change):
        """Soft clouds of light and dark, like marble. change: what ffmpeg does to them."""
        place = Path(cls.tmp.name) / name
        draw = "nullsrc=s=900x600,geq=lum='150+50*sin(X/60)*cos(Y/45)+12*sin(X/7+Y/9)':cb=128:cr=128"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", ",".join([draw, *change]), "-frames:v", "1", "-quality", "90", str(place)], check=True)
        return place

    def test_the_same_picture_made_twice_is_the_same(self):
        grain = "geq=lum='lum(X,Y)+6*lt(random(1),.01)':cb=128:cr=128"  # as much as in the two films of Luna's Overhead extension
        found = compare.difference(self.before, self.make("again.webp", grain))
        self.assertTrue(found["same"], found)
        self.assertGreater(found["little"], compare.MANY, "this noise is more than a png may have")

    def test_a_soft_fault_that_is_hidden_in_the_noise_of_a_large_picture(self):
        for name, place in (("in one square", "x=320:y=320"), ("across four squares", "x=336:y=336")):
            with self.subTest(name):
                found = compare.difference(self.before, self.make("soft.webp", f"drawbox={place}:w=32:h=32:color=black@.06:t=fill"))
                self.assertFalse(found["same"], found)
                self.assertTrue(found["little"] < compare.PRESSED * 900 * 600 * 3 and not found["clear"], "only the small square shows it")

    def test_a_hard_fault_of_a_few_dots(self):
        self.assertFalse(compare.difference(self.before, self.make("hard.webp", "drawbox=x=400:y=300:w=6:h=6:color=black:t=fill"))["same"])

    def test_the_new_pictures_never_land_on_the_stored_ones(self):
        for folder in (records.POSES, records.ROOT / "animations", records.ROOT, records.ROOT / "animations/new"):
            with self.subTest(folder), self.assertRaisesRegex(SystemExit, "outside of animations"):
                compare.place_for(folder)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Path(tmp).resolve(), compare.place_for(tmp))

    def test_old_pictures_never_get_the_code_of_today(self):
        with mock.patch.object(sys, "argv", ["compare.py", "hammer-curl", "--made", "anywhere", "--save"]), \
                self.assertRaisesRegex(SystemExit, "this run has filmed"):
            compare.main()
        filmed = lambda exercise, body, out, how: shutil.copytree(records.POSES / exercise, out, dirs_exist_ok=True) and ""
        for code, saved in ((["a", "a"], 1), (["a", "b"], 0)):  # the code before the film, and after it
            code = iter(code)
            with self.subTest(saved), mock.patch.object(sys, "argv", ["compare.py", "hammer-curl", "--body", "david", "--save"]), \
                    mock.patch.object(compare, "film", filmed), mock.patch.object(compare.blender, "missing", lambda: ""), \
                    mock.patch.object(records, "recipe", lambda *_: next(code)), mock.patch.object(records, "save_made") as save, \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(1 - saved, compare.main())
                self.assertEqual(saved, save.call_count)

    def test_a_moving_preview_that_moves_in_another_way(self):
        clip = GOOD / "david.mp4"
        self.assertEqual("", compare.other_video(clip, clip))
        with tempfile.TemporaryDirectory() as tmp:
            for name, change in (("backwards", ["-vf", "reverse"]), ("short", ["-frames:v", "90"])):
                subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), *change, "-crf", "20", f"{tmp}/{name}.mp4"], check=True)
                self.assertTrue(compare.other_video(clip, Path(tmp) / f"{name}.mp4"), name)
            self.assertIn("only 0 pictures", compare.other_video(clip, Path(tmp) / "nothing.mp4"))

    def test_a_picture_of_another_size(self):
        self.assertFalse(compare.difference(self.before, self.make("size.webp", "scale=600:900"))["same"])

    def test_a_new_row_counts_when_it_is_over_its_limit(self):
        def page(name, *rows):
            place = Path(self.tmp.name) / name
            place.write_text("\n".join(["pass", "", *(f"| {row} |" for row in rows)]), encoding="utf-8")
            return place
        old = page("old.md", "Equipment | 4 mm | 0.0 | 0.0 | 0.0 | 1.0")
        new = page("new.md", "Equipment | 4 mm | 0.0 | 0.0 | 0.0 | 1.1", "Kick | 1 mm | 0.2 | **1.4**, left arm at 2.0 s | 0.1 | 0.1")
        athena, david = "gym_girl", "david"
        self.assertEqual([], compare.other_numbers(old, new, athena))
        self.assertEqual(["Kick, new and over its limit"], compare.other_numbers(old, new, david))
        self.assertEqual(["Equipment"], compare.other_numbers(old, page("other.md", "Equipment | 4 mm | 0.0 | 0.0 | 0.0 | 1.4"), athena))


class Length(unittest.TestCase):
    def test_only_an_exercise_that_ben_allowed_may_be_longer(self):
        motion = check_clip.motion
        text = {"timing": {"move": 48, "hold_end": 24, "back": 96}, "poses": {"start": {}, "end": {}}}
        self.assertIn("would take 7.3 seconds. The most is 7", motion.problems(text, slug="barbell-shrug")[0])
        with mock.patch.dict(motion.SETTINGS, {"longer": {"barbell-shrug": 7.5}}):
            self.assertEqual([], motion.problems(text, slug="barbell-shrug"))
            self.assertEqual(1, len(motion.problems(text, slug="dumbbell-shrug")))


class Text(unittest.TestCase):
    """The movement text: key moments, single numbers and goals. Without Blender."""
    motion = check_clip.motion

    def text(self, **poses):
        return {"timing": {"move": 48, "back": 96}, "equipment": [{"type": "barbell"}], "poses": {"start": {}, "end": {}} | poses}

    def wrong(self, words, **poses):
        found = self.motion.problems(self.text(**poses))
        self.assertTrue(any(words in x for x in found), found)

    def test_a_correct_text_has_no_mistakes(self):
        self.assertEqual([], self.motion.problems(self.text(
            always={"LeftArm": [-10, 0, 0], "LeftHand": [0, 0, 0, 5]}, half={"at": .5, "stop": 4, "LeftArm turn": 20},
            start={"goals": {"gap": [.007, "LeftArm x"], "wrist": [0, "LeftHand turn"]}}, end={"LeftForeArm x": -130})))

    def test_each_mistake_is_named(self):
        arm, gap = {"LeftArm": [0, 0, 0]}, {"gap": [.007, "LeftArm x"]}
        self.wrong('"LeftElbow x" is not a field', end={"LeftElbow x": 5})
        self.wrong('"half" is not a field', half={"LeftArm x": 5})
        self.wrong("must be a list such as", start={**arm, "goals": {"gap": .007}})
        self.wrong("must be a number from 0 to 0.3", start={**arm, "goals": {"gap": [7, "LeftArm x"]}})
        self.wrong('cannot change "LeftArm up"', start={**arm, "goals": {"gap": [.007, "LeftArm up"]}})
        self.wrong("LeftArm is not there. Write a first guess", start={"goals": gap})
        self.wrong("has two goals: gap and wrist", start={**arm, "goals": {**gap, "wrist": [0, "LeftArm x"]}})
        self.wrong("has two goals: gap and gap", always=arm, start={"goals": gap}, end={"goals": gap})
        self.wrong("at the same place", a={"at": .5}, b={"at": .5})
        self.wrong("must be in every pose", end={"hands": [.3, 1.3, .2]})
        self.wrong('seat needs a box with "rest": true', start={"move": [0, -.3, 0], "goals": {"seat": [.02, "move y"]}})
        empty = self.text(start={**arm, "goals": {**gap, "wrist": [0, "LeftHand turn"]}, "LeftHand": [0, 0, 0]}) | {"equipment": []}
        found = " ".join(self.motion.problems(empty))
        self.assertIn("gap needs a dumbbell or a barbell", found)
        self.assertIn("wrist needs something in the left hand", found)
        seat = {"equipment": [{"type": "box", "size": [.4, .1, .4], "center": [0, .4, 0], "rest": True}]}
        self.assertIn("needs the goal", " ".join(self.motion.problems(self.text(start={**arm, "goals": {"sole": [0, "LeftArm x"]}}) | seat)))
        self.assertIn('"file" and "poses" are both there', " ".join(self.motion.problems(self.text() | {"file": "curl.glb"})))

    def test_the_whole_example_on_the_page_is_the_example_that_works(self):
        root = self.motion.ROOT
        page = (root / "_shared/motion-format.md").read_text(encoding="utf-8")
        whole = json.loads(page.split("```json\n", 2)[1].split("\n```", 1)[0])
        self.assertEqual(whole, json.loads((root / "stages/03_animate/examples/barbell-curl/motion.json").read_text(encoding="utf-8")))
        self.assertEqual([], self.motion.problems(whole))

    def test_an_exception_for_one_character_needs_a_real_reason(self):
        gap = {"LeftArm": [0, 0, 0], "goals": {"gap": [.007, "LeftArm x"]}}
        for name, text, only in (("the goals are for everybody", self.text(start=gap), {"poses": {"end": {"LeftArm x": 5}}}),
                                 ("only she has goals", self.text(), {"poses": {"start": gap}})):
            for why in (None, "", "because", "she is smaller"):
                with self.subTest(name, why=why):
                    found = " ".join(self.motion.problems({**text, "only": {"female": only if why is None else {**only, "why": why}}}))
                    self.assertIn('only, female: "why" is missing' if why is None else "must be a sentence", found)
            self.assertEqual([], self.motion.problems({**text, "only": {"female": {**only, "why": "Her ponytail hangs behind her head"}}}), name)

    def test_a_pose_is_put_together_number_by_number(self):
        always = {"LeftArm": [-7, 0, 3], "LeftForeArm": [-10, 0, 0], "RightLeg": [5, 0, 0]}
        self.assertEqual(self.motion.whole(always, {"LeftArm turn": 50, "RightArm turn": 0, "LeftForeArm": [-90, 1, 2], "Hips x": 30}), {
            "LeftArm": [-7, 0, 3, 50], "RightArm": [-7, 0, -3, 0], "LeftForeArm": [-90, 1, 2], "RightForeArm": [-90, -1, -2],
            "RightLeg": [5, 0, 0], "Hips": [30, 0, 0]})
        self.assertEqual(always["LeftArm"], [-7, 0, 3], "the text itself stays as it is")

    def test_two_moments_move_like_before(self):
        t = self.motion.timing(self.text())
        self.assertEqual(len(self.motion.places(t)), 48 + 1 + 6 + 96 + 6)
        for k, done in zip(self.motion.places(t), self.motion.progress(t)):
            self.assertAlmostEqual(done, k * k * (3 - 2 * k), 12)

    def test_more_moments_stop_where_they_should_and_never_swing_past(self):
        text = self.text(low={"at": .6, "stop": 12}, half={"at": .3})
        t = self.motion.timing(text)
        self.assertEqual([name for name, *_ in t["moments"]], ["start", "half", "low", "end"])
        places = self.motion.places(t)
        self.assertEqual(len(places), 48 + 1 + 12 + 6 + 96 + 12 + 6)
        self.assertGreaterEqual(places.count(.6), 24, "it stops on both ways")
        way, values = self.motion.Way(t["moments"]), [0, -20, -110, -90]
        seen = [way(values, i / 1000) for i in range(1001)]
        self.assertEqual([round(way(values, at), 9) for at in (0, .3, .6, 1)], values)
        self.assertTrue(-110 <= min(seen) and max(seen) <= 0, "it swings past a moment")
        self.assertLess(max(abs(a - 2 * b + c) for a, b, c in zip(seen, seen[1:], seen[2:])), .01, "the speed jumps")
        for at in (0, .6, 1):  # it is almost still right beside a stop
            self.assertLess(abs(way(values, min(at + .001, 1)) - way(values, max(at - .001, 0))), .02)

    def test_no_direction_swings_past_a_moment(self):
        """A hand that goes up evenly, and to the side only in the last part, must not go to the other side first."""
        class Place(list):  # what the curve needs from a Vector of Blender
            def __add__(a, b): return Place(x + y for x, y in zip(a, b))
            def __sub__(a, b): return Place(x - y for x, y in zip(a, b))
            def __mul__(a, k): return Place(x * k for x in a)
            __rmul__ = __mul__
        for values in ([(20, 100, 0), (20, 110, 5), (30, 120, 5)], [(0, 0, 0), (40, -10, 1), (41, -90, 0)], [(0, 9, 0), (5, 1, 0), (4, 0, 9)]):
            way = self.motion.Way([("start", 0, 0), ("half", .5, 0), ("end", 1, 0)])
            seen = [way([Place(v) for v in values], i / 1000) for i in range(1001)]
            for axis in range(3):
                for part, (a, b) in ((seen[:501], values[:2]), (seen[500:], values[1:])):
                    low, high = sorted((a[axis], b[axis]))
                    self.assertTrue(low - 1e-9 <= min(p[axis] for p in part) and max(p[axis] for p in part) <= high + 1e-9, (values, axis))


if __name__ == "__main__":
    unittest.main()
