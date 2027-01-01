"""Does the number sheet find each fault? Every limit in measure.py has one movement here that is wrong on purpose.

    python -B _tools/test_film.py

It needs Blender, ffmpeg and the bodies, so it runs only on Ben's computer. Elsewhere it says that it was skipped.
It changes nothing in the project. It takes about a minute.
"""
import json
import sys
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FAST = {"move": 12, "back": 12, "hold_end": 2, "hold_start": 2}

# name: (movement to start from, character, what is changed, the limit that must catch it)
# more: put into motion.json. part: put into one pose. The rest is done to the character while it is filmed.
FAULTS = {
    "a weight in the leg": ("hammer-curl", "david", {"more": {"clear": False}, "start": {"LeftArm": [0, 0, -10]}}, "equipment"),
    "a foot that slides": ("hammer-curl", "female", {"more": {"plant": "none"}, "end": {"move": [0, 0, 0.03]}}, "feet"),
    "a foot in the air": ("hammer-curl", "gym_girl", {"more": {"plant": "none"}, "end": {"move": [0, 0.02, 0]}}, "lift"),
    "an elbow that bends backwards": ("hammer-curl", "muscle", {"end": {"LeftForeArm": [25, 0, 0]}}, "back"),
    "a movement that is far too fast": ("hammer-curl", "david", {"more": {"timing": {"move": 5, "back": 5}}}, "jump"),
    "a body that falls over": ("hammer-curl", "female", {"end": {"Hips": [55, 0, 0]}}, "balance"),
    "a hand in the belly": ("cross-body-hammer-curl", "david", {"end": {"LeftArm": [25, -85, -5]}}, "arm"),
    "a video that does not close": ("hammer-curl", "gym_girl", {"cut": 8}, "loop"),
    "a picture that cuts the body off": ("hammer-curl", "muscle", {"zoom": 1.2}, "edge"),
    "a bar that hangs down on one side": ("barbell-curl", "muscle", {"end": {"RightForeArm": [-105, 0, 0]}}, "tilt"),
    "hands that slide on the bar": ("barbell-curl", "david", {"end": {"LeftArm": [-8, 0, 9]}}, "slip"),
    "a ponytail that stays in its swing": ("overhead-extension", "female", {"start": {"Hair": [0, 0, 0]}, "end": {"Hair": [0, 0, 0]}}, "hair"),
    "a body deep in the bench": ("overhead-extension", "gym_girl", {"more": {"raised": False, "lower": 0.04}}, "bench"),
    "a body that floats over its pad": ("overhead-extension", "muscle", {"more": {"raised": False}, "rest": True, "float": 0.03}, "pad"),
    "an elbow that folds in, without its correction": ("hammer-curl", "female", {"late": 99, "end": {"LeftForeArm": [-150, 0, 0]}}, "fold"),
    "a correction that switches on at once": ("hammer-curl", "david", {"late": 6}, "kick"),
    "raised arms without the soft shoulders": ("overhead-extension", "gym_girl", {"more": {"raised": False}}, "stretch"),
    "a raised shoulder with its folds left open": ("overhead-extension", "gym_girl", {"open": True}, "crease"),
    "a knee that is bent too far": ("hammer-curl", "gym_girl", {"more": {"plant": "none"}, "end": {"LeftLeg": [150, 0, 0]}}, "knee"),
}


# ---------- inside Blender ----------

def measure_all(names, out):
    sys.path.insert(0, str(HERE))
    from common import ROOT, STAGES, read_json
    import film
    settings, results = read_json(ROOT / "_shared/settings.json"), {}
    for name in names:
        exercise, body, change, _ = FAULTS.get(name) or (name.split(", ")[0], name.split(", ")[1], {}, None)
        motion = read_json(STAGES / "03_animate/output" / exercise / "motion.json")
        motion = film.merge({k: v for k, v in motion.items() if k != "only"}, motion.get("only", {}).get(body, {}))
        if name in FAULTS:
            motion["timing"] = FAST
        more = dict(change.get("more", {}))
        lower = more.pop("lower", 0)
        motion |= more
        for pose in ("start", "end"):
            motion["poses"][pose] = motion["poses"][pose] | change.get(pose, {})
            if lower:
                x, y, z = motion["poses"][pose]["move"]
                motion["poses"][pose]["move"] = [x, y - lower, z]
        if change.get("rest"):
            motion["equipment"][0]["rest"] = True
        folds = patch("raised.Shoulder.close_folds", lambda _, skins: skins) if change.get("open") else nullcontext()
        with tempfile.TemporaryDirectory() as folder, folds:
            (Path(folder) / "motion.json").write_text(json.dumps(motion), encoding="utf-8")
            take = film.Take(exercise, body, settings, "numbers", folder)
        if change.get("float"):
            from mathutils import Vector
            take.moves = [m + Vector((0, 0, change["float"])) for m in take.moves]
        if change.get("cut"):
            take.order = take.order[:-change["cut"]]
        if change.get("late"):
            follow, seen = take.skin.follow, []

            def later():
                for m, *_ in take.skin.parts:
                    m.data.attributes["ElbowBlend"].data.foreach_set("value", [0.0] * len(m.data.vertices))
                if seen:
                    follow()
            show = take.show

            def show_later(i):
                seen[:] = [1] * (i >= change["late"])
                show(i)
            take.skin.follow, take.show = later, show_later
        sheet = film.numbers(take)
        if change.get("zoom"):
            sheet.wide *= change["zoom"]
            sheet.frame(0, sheet.path[0])
        limits = {key: (limit, worse) for key, _, _, limit, worse in film.LIMITS}
        results[name] = {key: [value, value > limits[key][0] if limits[key][1] else value < limits[key][0], where]
                         for key, (value, _, where) in sheet.found.items()}
    Path(out).write_text(json.dumps(results), encoding="utf-8")


# ---------- the tests ----------

class NumberSheet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import subprocess
        sys.path.insert(0, str(HERE))
        import blender
        bodies = HERE.parent / "stages/01_character/output"
        if blender.missing() or not (bodies / "david/rigged.glb").is_file():
            raise unittest.SkipTest(blender.missing() or "the bodies are not on this computer")
        names = [*FAULTS, "hammer-curl, female", "hammer-curl, muscle"]
        with tempfile.TemporaryDirectory() as folder:
            running = []
            for i in range(4):
                out = Path(folder) / f"{i}.json"
                running.append((out, subprocess.Popen(blender.command("test_film.py", out, *names[i::4]), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                                      encoding="utf-8", errors="replace")))
            cls.found = {}
            for out, process in running:
                text = process.communicate(timeout=600)[0]
                if process.returncode:
                    raise RuntimeError("\n".join(text.splitlines()[-15:]))
                cls.found |= json.loads(out.read_text(encoding="utf-8"))

    def test_each_fault_is_found(self):
        for name, (*_, key) in FAULTS.items():
            with self.subTest(name):
                value, over, where = self.found[name][key]
                self.assertTrue(over, f"{key} is only {value:.2f} {where}")

    def test_the_soft_shoulders_hold(self):
        for key in ("stretch", "fold", "crease"):  # this test moves too fast on purpose, so its jumps say nothing
            with self.subTest(key):
                value, over, where = self.found["a ponytail that stays in its swing"][key]
                self.assertFalse(over, f"{key} is {value:.2f} {where}")

    def test_no_false_alarm_on_the_approved_curl(self):
        for name in ("hammer-curl, female", "hammer-curl, muscle"):
            with self.subTest(name):
                self.assertEqual([], [f"{k}: {v[0]:.2f} {v[2]}" for k, v in self.found[name].items() if v[1]])

    def test_each_limit_has_a_fault(self):
        text = (HERE / "measure.py").read_text(encoding="utf-8")
        listed = text[text.index("LIMITS = ["):text.index("\n]\n", text.index("LIMITS = ["))]
        keys = {line.split('"')[1] for line in listed.splitlines() if line.strip().startswith('("')}
        self.assertEqual(keys, {fault[-1] for fault in FAULTS.values()})


if __name__ == "__main__":
    if "bpy" in sys.modules or "--" in sys.argv:
        given = sys.argv[sys.argv.index("--") + 1:]
        measure_all(given[1:], given[0])
    else:
        unittest.main()
