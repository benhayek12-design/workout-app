"""Does the number sheet find each fault, and does the film script reach the goals of a movement text?

Every limit in measure.py has one movement here that is wrong on purpose.

    python -B _tools/test_film.py

It needs Blender, ffmpeg and the bodies, so it runs only on Ben's computer. Elsewhere it says that it was skipped.
It changes nothing in the project. It takes about four minutes.
"""
import json
import sys
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SIDE_BY_SIDE = 7   # so many Blenders only count, and make no picture
FAST = {"move": 12, "back": 12, "hold_end": 2, "hold_start": 2}

# name: (movement to start from, character, what is changed, the limit that must catch it)
# more: put into motion.json. part: put into one pose. The rest is done to the character while it is filmed.
FAULTS = {
    "a weight in the leg": ("hammer-curl", "david", {"more": {"clear": False}, "start": {"LeftArm": [0, 0, -10]}}, "equipment"),
    "a bar that is 7 mm deep in the thighs": ("examples/barbell-curl", "david", {"gap": -.007}, "equipment"),
    "hands that do not get to their place": ("hammer-curl", "female", {"start": {"hands": [.3, 2.2, .1]}, "end": {"hands": [.3, 2.2, .1]}}, "reach"),
    "a hand that should be closer than its arm can fold": ("hammer-curl", "david", {"start": {"hands": [.19, 1.3, -.04]}, "end": {"hands": [.19, 1.3, -.04]}}, "reach"),
    "a foot that slides": ("hammer-curl", "female", {"more": {"plant": "none"}, "end": {"move": [0, 0, 0.03]}}, "feet"),
    "a foot in the air": ("hammer-curl", "gym_girl", {"more": {"plant": "none"}, "end": {"move": [0, 0.02, 0]}}, "lift"),
    "feet that start above the floor": ("hammer-curl", "gym_girl", {"start": {"move": [0, .04, 0]}, "end": {"move": [0, .04, 0]}}, "lift"),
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
    "a correction that gets a little weaker at once": ("hammer-curl", "david", {"more": {"timing": {"move": 48, "back": 96}}, "weaker": 24}, "snap"),
    "raised arms without the soft shoulders": ("overhead-extension", "gym_girl", {"more": {"raised": False}}, "stretch"),
    "a raised shoulder with its folds left open": ("overhead-extension", "gym_girl", {"open": True}, "crease"),
    "a knee that is bent too far": ("hammer-curl", "gym_girl", {"more": {"plant": "none"}, "end": {"LeftLeg": [150, 0, 0]}}, "knee"),
}
# Movements that have to be right. A name with a slash is an example, with goals in place of angles
GOOD = ["hammer-curl, female", "hammer-curl, muscle", "examples/barbell-curl, muscle", "examples/barbell-curl, gym_girl",
        "examples/cross-body-hammer-curl, david", "examples/cross-body-hammer-curl, gym_girl", "examples/overhead-extension, david"]
WEIGHTS = [{"type": "dumbbell", "hand": "Left"}, {"type": "dumbbell", "hand": "Right"}]
# name: (character, a small movement that is made for this test)
MADE = {
    "a goal that no arm can reach": ("david", {"timing": FAST, "poses": {
        "start": {"LeftArm": [0, 0, 0], "goals": {"sole": [.5, "LeftArm x"]}}, "end": {}}}),
    "a bar that starts in the middle of the legs": ("female", {"timing": FAST, "palms": "back", "equipment": [{"type": "barbell"}], "poses": {
        "start": {"LeftArm": [-10, 0, 0], "LeftForeArm": [8, 0, 0], "goals": {"gap": [.004, "LeftArm x"]}}, "end": {}}}),
    "a weight that no arm can keep off the belly": ("david", {"timing": FAST, "palms": "in", "equipment": WEIGHTS, "poses": {
        "start": {"LeftArm": [-5, 0, 0, 85], "LeftForeArm": [-95, 0, 0]}, "end": {}}}),
    "three key moments and a stop": ("female", {"timing": {"move": 72, "back": 72}, "palms": "in", "equipment": WEIGHTS, "poses": {
        "start": {}, "half": {"at": .5, "stop": 8, "LeftForeArm": [-60, 0, 0]}, "end": {"LeftForeArm": [-120, 0, 0]}}}),
    "arms to the side with a small armpit": ("gym_girl", {"timing": FAST, "raised": "half", "palms": "in", "equipment": WEIGHTS, "poses": {
        "start": {"LeftForeArm": [-12, 0, 2]}, "end": {"LeftShoulder": [0, 0, 8], "LeftArm": [0, 0, 66], "LeftForeArm": [-12, 0, 2]}}}),
    "arms too high for a small armpit": ("david", {"timing": FAST, "raised": "half", "poses": {"start": {}, "end": {"LeftArm": [0, 0, 125]}}}),
    "a short moment that is too high for a small armpit": ("david", {"timing": {"move": 60, "back": 60}, "raised": "half", "poses": {
        "start": {}, "high": {"at": .03, "LeftArm": [0, 0, 122]}, "low": {"at": .06}, "end": {"LeftArm": [0, 0, 20]}}}),
    "a goal that a later step spoils": ("david", {"timing": FAST, "equipment": [{"type": "barbell"}], "palms": "front", "poses": {
        "start": {"LeftArm": [-10, 0, 0], "goals": {"gap": [.01, "LeftArm x"]}}, "end": {"LeftForeArm": [-120, 0, 0]}}}),
}


AXES = "turns about several axes"
SHORT = "arms that go up for a short moment"


# ---------- inside Blender ----------

def spoil(take):
    """In place of a step that comes after the goals: it turns the arms, and tells nobody."""
    take.text["start"]["LeftArm"][0] += 4
    take.read_text()
    return False


def past_a_moment(most):
    """600 movements with four moments, and turns about random axes. most: how far a bone turns from one moment to the next.
    How many degrees does one direction go past a key moment?"""
    import math
    import random
    from mathutils import Quaternion, Vector
    from film import TURNS, turn_from
    from motion import Way
    random.seed(5)
    worst = 0
    for _ in range(600):
        turns = [Quaternion(Vector([random.uniform(-1, 1) for _ in "xyz"]).normalized(), math.radians(random.uniform(0, most))) for _ in range(3)]
        at = [0, random.uniform(.2, .4), random.uniform(.5, .8), 1]
        way = Way([("moment", place, 0) for place in at])
        turns = [Quaternion(), *turns]
        for (a, here), (b, there) in zip(zip(at, turns), zip(at[1:], turns[1:])):
            whole = turn_from(here, there)
            if math.degrees(whole.length) > most:
                continue
            for part in range(1, 20):
                now = turn_from(here, way(turns, a + (b - a) * part / 20, **TURNS))
                worst = max(worst, *(max(now[n] - max(0, whole[n]), min(0, whole[n]) - now[n]) for n in range(3)))
    return math.degrees(worst)


def learned(film, settings):
    """Arms that go up for a short moment. How many degrees is the learned arm away from the real one, at each key moment and between?
    The skin itself takes minutes, so here the angle of the arm takes its place."""
    import math
    import numpy as np
    from raised import between
    arm = lambda angle, **more: {"LeftArm": [0, 0, angle], **more}
    motion = {"timing": {"move": 72, "back": 72}, "raised": True, "poses": {
        "start": arm(80), "high": arm(130, at=.53), "low": arm(110, at=.57), "end": arm(80)}}
    slow = motion | {"poses": {"start": arm(80), "half": arm(80.1, at=.53), "end": arm(80.2)}}  # less than any eye can see
    with (tempfile.TemporaryDirectory() as folder,
          patch("raised.Shoulder.shapes", lambda _, way: np.array([[math.degrees(swing.angle)] for swing, *_ in way]))):
        takes = []
        for text in (slow, motion):
            (Path(folder) / "motion.json").write_text(json.dumps(text), encoding="utf-8")
            takes.append(film.Take("a-test", "david", settings, "numbers", folder))
            at = takes[0].raised.at
        take, off = takes[1], {}
        body = take.raised
        for k in (0, .2, .5, .53, .55, .57, .8, 1):
            take.bones(k)
            off[k] = max(float(abs(between(shapes, k, body.at)[0] - math.degrees(side.now(*body.chest())[0].angle))) for side, shapes in zip(body.sides, body.learned))
        return {"slow": at, "at": body.at, "off": [[k, far] for k, far in off.items()]}


def weaker(take, part=.95):
    """Only this part of the correction of the elbows is left."""
    for m, *_ in take.skin.parts:
        blend = m.data.attributes["ElbowBlend"].data
        for point in blend:
            point.value *= part


def measure_all(names, out):
    sys.path.insert(0, str(HERE))
    from common import ROOT, STAGES, read_json
    import film
    settings, results = read_json(ROOT / "_shared/settings.json"), {}
    for name in names:
        if name == AXES:
            results[name] = {"past": [past_a_moment(30), past_a_moment(60)]}
            continue
        if name == SHORT:
            results[name] = learned(film, settings)
            continue
        if name in MADE:
            (body, motion), exercise, change = MADE[name], "a-test", {}
        else:
            exercise, body, change, _ = FAULTS.get(name) or (*name.split(", "), {}, None)
            motion = read_json(STAGES / "03_animate" / ("" if "/" in exercise else "output") / exercise / "motion.json")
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
        if "gap" in change:
            motion["poses"]["start"]["goals"]["gap"][0] = change["gap"]
        folds = (patch("raised.Shoulder.close_folds", lambda _, skins: skins) if change.get("open") else
                 patch("film.Take.clear_the_body", spoil) if name == "a goal that a later step spoils" else nullcontext())
        with tempfile.TemporaryDirectory() as folder, folds:
            (Path(folder) / "motion.json").write_text(json.dumps(motion), encoding="utf-8")
            try:
                take = film.Take(Path(exercise).name, body, settings, "numbers", folder)
            except SystemExit as stopped:
                results[name] = {"stopped": str(stopped)}
                continue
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
        if change.get("weaker"):
            take.skin.follow = lambda follow=take.skin.follow: (follow(), weaker(take) if weak else None)
            weak, show = [], take.show

            def show_weaker(i):
                weak[:] = [1] * (i >= change["weaker"])
                show(i)
            take.show = show_weaker
        sheet = film.numbers(take)
        if change.get("zoom"):
            sheet.wide *= change["zoom"]
            sheet.frame(0, sheet.path[0])
        limits = {key: (limit, worse) for key, _, _, limit, worse in film.LIMITS}
        results[name] = {key: [value, value > limits[key][0] if limits[key][1] else value < limits[key][0], where]
                         for key, (value, _, where) in sheet.found.items()} | {
            "goals": take.reached, "still": [take.order.count(i) for i in take.order], "moved out": take.away}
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
        names = [*FAULTS, *GOOD, *MADE, AXES, SHORT]
        with tempfile.TemporaryDirectory() as folder:
            running = []
            for i in range(SIDE_BY_SIDE):
                out = Path(folder) / f"{i}.json"
                running.append((out, subprocess.Popen(blender.command("test_film.py", out, *names[i::SIDE_BY_SIDE]), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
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
        for name in ("a ponytail that stays in its swing", "arms to the side with a small armpit"):
            for key in ("stretch", "fold", "crease"):  # these tests move too fast on purpose, so their jumps say nothing
                with self.subTest(name, key=key):
                    value, over, where = self.found[name][key]
                    self.assertFalse(over, f"{key} is {value:.2f} {where}")

    def test_a_small_armpit_is_only_for_arms_up_to_the_shoulders(self):
        for name in ("arms too high for a small armpit", "a short moment that is too high for a small armpit"):
            self.assertIn('Write "raised": true', self.found[name].get("stopped", "It did not stop"))

    def test_the_soft_shoulders_learn_every_key_moment(self):
        self.assertLessEqual({0, .53, .57, 1}, set(self.found[SHORT]["at"]))
        self.assertLessEqual({0, .53, 1}, set(self.found[SHORT]["slow"]))
        for k, off in self.found[SHORT]["off"]:
            self.assertLess(off, .1 if k in (0, .53, .57, 1) else 1, f"degrees at {k}")

    def over(self, name):
        return [f"{k}: {v[0]:.2f} {v[2]}" for k, v in self.found[name].items() if k not in ("goals", "still", "moved out") and v[1]]

    def test_no_false_alarm_on_a_good_movement(self):
        for name in GOOD:
            with self.subTest(name):
                self.assertEqual([], self.over(name))

    def test_one_text_with_goals_fits_every_body(self):
        big, small = (self.found[f"examples/barbell-curl, {body}"]["goals"] for body in ("muscle", "gym_girl"))
        self.assertEqual(["Goal: gap 2.0 mm at the start", "Goal: wrist 0.0 degrees at the start"], list(big))
        for goal in big:
            wanted, needed = float(goal.split()[2]), []
            for found in (big[goal], small[goal]):
                self.assertAlmostEqual(wanted, float(found.split()[0]), delta=.35)
                needed.append(found.split(" with ")[1])
            self.assertNotEqual(*needed, "each body needs its own number")

    def test_more_space_than_wanted_is_fine(self):
        david, athena = (self.found[f"examples/cross-body-hammer-curl, {body}"]["goals"]["Goal: space 6.0 mm at the end"] for body in ("david", "gym_girl"))
        self.assertEqual("6.0 or more with LeftArm turn 50.0", david, "he has room, so the number of the text stays")
        self.assertLess(float(athena.split()[-1]), 40, "her chest is in the way")

    def test_the_arms_move_out_only_as_far_as_it_helps(self):
        for name in GOOD:  # a goal that keeps the distance, and the step that moves the arms out, must not fight each other
            self.assertLess(max(self.found[name]["moved out"]), 5, name)
        self.assertEqual(0, self.found["a weight that no arm can keep off the belly"]["moved out"][0])

    def test_a_goal_that_is_too_far_stops_and_says_why(self):
        self.assertIn("david cannot reach sole 500.0 mm at the start", self.found["a goal that no arm can reach"]["stopped"])

    def test_a_weight_does_not_come_out_on_the_wrong_side(self):
        self.assertIn("Goal unclear", self.found["a bar that starts in the middle of the legs"]["stopped"])

    def test_a_goal_has_to_be_true_at_the_very_end_too(self):
        self.assertIn("david had gap 0.01 at the start, but a later step of the script moved it to -0.0", self.found["a goal that a later step spoils"]["stopped"])

    def test_a_small_sudden_kick_does_not_hide_behind_the_limit_for_soft_ones(self):
        found = self.found["a correction that gets a little weaker at once"]
        self.assertFalse(found["kick"][1], found["kick"])

    def test_three_key_moments_with_a_stop(self):
        found = self.found["three key moments and a stop"]
        self.assertEqual([], self.over("three key moments and a stop"))
        self.assertEqual(18, max(found["still"]), "it stands still on the way there and on the way back")

    def test_a_turn_about_several_axes_goes_only_a_little_past_a_moment(self):
        small, big = self.found[AXES]["past"]
        self.assertLess(small, .5)
        self.assertLess(big, 3)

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
