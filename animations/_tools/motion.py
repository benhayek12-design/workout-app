#!/usr/bin/env python3
"""Is this movement text written correctly? Standard library only, so the manager and the film room can ask it too.

    python -I _tools/motion.py barbell-shrug          prints each mistake with its place, or "fine"

A wrong name used to be ignored without a word: "LeftElbow" bent nothing. Now it is a mistake with a hint.
What a worker wrote may only be plain data: no file and no 3D model, so it can never open or start anything.
Only movements that a person put there may name a file. How to write a movement: ../_shared/motion-format.md

It also knows the time: the key moments, the way between them, and where the movement is in each picture.
"""
import bisect
import difflib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = json.loads((ROOT / "_shared/settings.json").read_text(encoding="utf-8"))
BODIES = SETTINGS["bodies"]
MIDDLE = ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "Hair")
SIDE = ("Shoulder", "Arm", "ForeArm", "Hand", "UpLeg", "Leg", "Foot", "ToeBase")
BONES = (*MIDDLE, *(s + n for s in ("Left", "Right") for n in SIDE))


# What a value may be. Each one gives back what is wrong, or an empty text.

def number(low, high):
    def check(v):
        ok = type(v) in (int, float) and math.isfinite(v) and low <= v <= high
        return "" if ok else f"must be a number from {low} to {high}"
    return check


def three(low, high, most=3):
    def check(v):
        ok = isinstance(v, list) and 3 <= len(v) <= most and all(not number(low, high)(x) for x in v)
        return "" if ok else f"must be three numbers from {low} to {high}, such as [0, 0, 0]" + (". A fourth one turns an arm or a leg around its length, and a hand around its handle" if most > 3 else "")
    return check


def frames(low):
    return lambda v: "" if type(v) is int and low <= v <= 240 else f"must be a whole number of pictures from {low} to 240. 24 are one second"


def yes_or_no(v):
    return "" if isinstance(v, bool) else "must be true or false"


def yes_no_or(word):
    return lambda v: "" if isinstance(v, bool) or v == word else f'must be true, false or "{word}"'


def one_of(*words):
    return lambda v: "" if isinstance(v, str) and v in words else "must be " + " or ".join(f'"{w}"' for w in words)


def words(v):
    return "" if isinstance(v, str) else "must be a text in quotes"


def reason(v):
    return "" if isinstance(v, str) and len(v.split()) > 3 else "must be a sentence of four words or more. What is different on this body?"


def file_name(v):
    ok = isinstance(v, str) and re.fullmatch(r"[\w-]+\.(?:glb|fbx)", v)
    return "" if ok else "must be the name of a GLB or FBX in the same folder"


def goal(low, high):
    """[what it must be, the number that the script may change for it]"""
    def check(v):
        if not isinstance(v, list) or len(v) != 2 or not isinstance(v[1], str):
            return 'must be a list such as [0.007, "LeftArm x"]: what it must be, and the number that the script may change for it'
        if wrong := number(low, high)(v[0]):
            return wrong
        bone, _, axis = v[1].partition(" ")
        known = bone in BONES and axis in AXES[:4 if bone in FOUR else 3] or bone == "move" and axis in AXES[:3]
        return "" if known else f'cannot change "{v[1]}". Name a bone or "move", and x, y or z. An arm, a leg and a hand also have "turn"'
    return check


PLACE, TURN, PALMS = three(-5, 5), three(-360, 360), one_of("in", "front", "back")
AXES = ("x", "y", "z", "turn")
LONG = {s + n: s + after for s in ("Left", "Right") for n, after in (("Arm", "ForeArm"), ("ForeArm", "Hand"), ("UpLeg", "Leg"), ("Leg", "Foot"))}
FOUR = {*LONG, "LeftHand", "RightHand"}  # these may have a fourth number
# What a goal can be about, and what its number may be. goals.py measures it
GOALS = {"gap": goal(0, .3), "space": goal(0, .3), "wrist": goal(-90, 90), "hinge": goal(-45, 45), "seat": goal(0, .03), "sole": goal(-.05, 1), "flat": goal(-60, 60),
         "balance": goal(-.2, .2), "shoulder": goal(-.05, .12), **{f"{bone} {word}": goal(-60, 60) for bone in LONG for word in ("level", "upright")}}
WEIGHT = ("a dumbbell or a barbell", lambda item: item["type"] in ("dumbbell", "barbell"))
HAS = {"gap": WEIGHT, "space": WEIGHT, "seat": ('a box with "rest": true', lambda item: item.get("rest")),
       "wrist": ("something in the left hand", lambda item: item["type"] in ("barbell", "bar", "cable") or item.get("hand") == "Left")}
CAMERA = {"azimuth": number(-360, 360), "height": number(-1, 2)}
TIMING = {"move": frames(4), "hold_end": frames(0), "back": frames(4), "hold_start": frames(0)}
POSE = {"move": PLACE, "hands": PLACE, "palms": PALMS, "turn_out": number(-90, 90), "goals": None,
        **{bone: three(-360, 360, 4) if bone in FOUR else TURN for bone in BONES},
        **{f"{bone} {axis}": number(-360, 360) for bone in BONES for axis in AXES[:4 if bone in FOUR else 3]}}
MOMENT = {"at": number(.02, .98), "stop": frames(1)}  # where a moment between the start and the end is, and how long it stops there
# type: (fields it needs, fields it may have)
EQUIPMENT = {
    "dumbbell": ({"hand": one_of("Left", "Right", "Both")}, {"plate": number(.02, .3), "along": three(-1, 1), "offset": PLACE}),
    "barbell": ({}, {"on": one_of("Neck", "Hips"), "offset": PLACE, "grip": number(.1, .9), "plate": number(.02, .4)}),
    "cable": ({"from": PLACE}, {"hand": one_of("Left", "Right", "Both"), "handle": one_of("rope")}),
    "bar": ({"center": PLACE}, {"length": number(.1, 3)}),
    "box": ({"size": three(.005, 3), "center": PLACE}, {"turn": TURN, "rest": yes_or_no}),
    "model": ({"file": file_name}, {}),
}
TOP = {"about": words, "plant": one_of("feet", "hands", "none"), "hands_at": PLACE, "palms": PALMS, "turn_out": number(-90, 90),
       "raised": yes_no_or("half"), "clear": yes_or_no, "check_angle": number(-360, 360), "file": file_name, "loops": yes_or_no}


def fields(data, allowed, where, needed=()):
    """Problems of one object: unknown names, missing names and wrong values."""
    if not isinstance(data, dict):
        yield f"{where} must be an object with names and values"
        return
    for name, value in data.items():
        if name not in allowed:
            near = difflib.get_close_matches(name, allowed, 1, .5)
            yield f'{where}: "{name}" is not a field' + (f'. Did you mean "{near[0]}"?' if near else "")
        elif callable(allowed[name]) and (wrong := allowed[name](value)):
            yield f"{where}, {name} {wrong}"
    yield from (f'{where}: "{name}" is missing' for name in needed if name not in data)


def parts(data, where, one=None):
    """Problems in the camera, the timing, the equipment and the poses. one: the whole movement, when data is the change for one body."""
    part = lambda name: f"{where}, {name}" if where else name
    more = {"why": reason} if one else {"only": None}
    yield from fields(data, {**TOP, "camera": None, "timing": None, "equipment": None, "poses": None, "frames": None, **more},
                      where or "the movement")
    if not isinstance(data, dict):
        return
    for name, allowed in (("camera", CAMERA), ("timing", TIMING)):
        if name in data:
            yield from fields(data[name], allowed, part(name))
    items = data.get("equipment", [])
    if not isinstance(items, list):
        yield f"{part('equipment')} must be a list"
        items = []
    for i, item in enumerate(items, 1):
        kind = item.get("type") if isinstance(item, dict) else None
        if not isinstance(kind, str) or kind not in EQUIPMENT:
            yield f"{part('equipment')} {i}: the type must be one of {', '.join(EQUIPMENT)}"
            continue
        needs, may = EQUIPMENT[kind]
        yield from fields({k: v for k, v in item.items() if k != "type"}, needs | may, f"{part('equipment')} {i} ({kind})", needs)
    poses = data.get("poses", {})
    known, more = (one.get("poses") or {}, {}) if one else ({n for n, p in poses.items() if isinstance(p, dict) and "at" in p}
                                                            if isinstance(poses, dict) else (), MOMENT)
    yield from fields(poses, dict.fromkeys(("always", "start", "end", *known)), part("poses"),
                      () if one or "file" in data else ("start", "end"))
    for name, pose in poses.items() if isinstance(poses, dict) else ():
        if name in ("always", "start", "end"):
            yield from fields(pose, POSE, f"{part('poses')}, {name}")
        elif name in known:
            yield from fields(pose, POSE | more, f"{part('poses')}, {name}")
        if isinstance(pose, dict) and "goals" in pose:
            yield from fields(pose["goals"], GOALS, f"{part('poses')}, {name}, goals")
    if "frames" in data and not (isinstance(data["frames"], list) and len(data["frames"]) == 2 and all(type(x) is int for x in data["frames"])):
        yield f"{part('frames')} must be two whole numbers"


# ---------- time ----------

def merge(base, change):
    """change wins. Used for the small fixes one character needs."""
    out = dict(base)
    for k, v in change.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def moments(data):
    """The key moments in their order: (name, where it is on the way from 0 to 1, for how many pictures it stops there)."""
    between = [(name, pose["at"], pose.get("stop", 0)) for name, pose in data.get("poses", {}).items() if "at" in pose]
    return [("start", 0, 0), *sorted(between, key=lambda m: m[1]), ("end", 1, 0)]


def whole(always, pose):
    """Everything that one pose says about the bones. First comes "always", then the pose. "LeftArm x" changes only that number.
    The right side copies the left one, until it says something else."""
    out = {}
    for side in ("Left", "Right"):
        for name in [n for n in out if n.startswith("Left")] if side == "Right" else ():
            x, *rest = out[name]
            out["Right" + name[4:]] = [x, *(-deg for deg in rest)]
        for part in (always, pose):
            mine = {k: v for k, v in part.items() if k.partition(" ")[0] in BONES and k.startswith("Right") == (side == "Right")}
            out |= {name: list(v) for name, v in mine.items() if " " not in name}
            for name, v in mine.items():
                bone, _, axis = name.partition(" ")
                if axis:
                    now = out.setdefault(bone, [0, 0, 0])
                    now += [0] * (AXES.index(axis) + 1 - len(now))
                    now[AXES.index(axis)] = v
    return out


def timing(data, body=None):
    """{move, hold_end, back, hold_start} in pictures, and the key moments. "back" can be slower than "move"."""
    t = {"move": 26, "hold_end": 6, "hold_start": 6} | data.get("timing", {}) | data.get("only", {}).get(body, {}).get("timing", {})
    return t | {"back": t.get("back", t["move"]), "moments": moments(data)}


def places(t):
    """Where the movement is in each picture of the video: 0 is the start, 1 is the end. It comes back the same way."""
    there = [i / t["move"] for i in range(t["move"] + 1)]
    back = [1 - i / t["back"] for i in range(1, t["back"] + 1)]
    for _, at, stop in t["moments"]:
        if stop:
            there = [k for k in there if k <= at] + [at] * stop + [k for k in there if k > at]
            back = [k for k in back if k >= at] + [at] * stop + [k for k in back if k < at]
    return there + [1] * t["hold_end"] + back + [0] * t["hold_start"]


def limited(a, b, before, after):
    """The speed of one number at a key moment. a, b: its speed before and after it. It is the middle of both, but never more
    than three times the slower one, and nothing where the number stands still or turns around. So it cannot swing past."""
    if a * b <= 0:
        return 0.0
    v = (a * after + b * before) / (before + after)
    return v * min(1, 3 * min(abs(a), abs(b)) / abs(v))


class Way:
    """The way through the key moments. It leaves the start, reaches the end and passes each stop softly. A place, or a turn
    about one axis, never swings past a key moment. A bone that turns about several axes can go a little past one of them,
    because such turns do not add up. In 600 random movements it was less than half a degree when the bone turned up to 30 degrees
    between two moments, and less than 3 when it turned up to 60. test_film.py measures that. With two moments this is the old curve, k * k * (3 - 2 * k).

    Between two moments it is a Bezier curve, which works for turns too (Shoemake, Animating rotation with quaternion curves,
    1985). Each direction has the speed limit of Fritsch and Carlson (Monotone piecewise cubic interpolation, 1980)."""

    def __init__(self, moments):
        self.at, self.stops = [at for _, at, _ in moments], [stop for *_, stop in moments]

    def speed(self, steps, n):
        """How fast a value goes through moment n. steps: how far it goes from each moment to the next."""
        if n in (0, len(self.at) - 1) or self.stops[n]:
            return steps[0] * 0
        before, after = self.at[n] - self.at[n - 1], self.at[n + 1] - self.at[n]
        a, b = steps[n - 1] * (1 / before), steps[n] * (1 / after)
        if not hasattr(a, "__len__"):
            return limited(a, b, before, after)
        return type(a)([limited(p, q, before, after) for p, q in zip(a, b)])

    def __call__(self, values, k, step=lambda a, b: b - a, add=lambda a, v: a + v, mix=lambda a, b, t: a + (b - a) * t):
        """The value at k, from 0 to 1. values: one for each moment. The three functions say how to go on with a value, such as a turn."""
        n = min(bisect.bisect_right(self.at, k), len(self.at) - 1) - 1
        long, steps = self.at[n + 1] - self.at[n], [step(a, b) for a, b in zip(values, values[1:])]
        line = [values[n], add(values[n], self.speed(steps, n) * (long / 3)),
                add(values[n + 1], self.speed(steps, n + 1) * (-long / 3)), values[n + 1]]
        t = (k - self.at[n]) / long
        while len(line) > 1:
            line = [mix(a, b, t) for a, b in zip(line, line[1:])]
        return line[0]


def progress(t):
    """How much of the way is done in each picture of the video. Its steps are the speed."""
    way = Way(t["moments"])
    return [way(way.at, k) for k in places(t)]


def longest(slug=""):
    """The most seconds that this video may have. "longer" in settings.json gives one exercise more, after Ben's yes."""
    return SETTINGS.get("longer", {}).get(slug, SETTINGS["max_seconds"])


def problems(data, plain=False, slug=""):
    """Every mistake in this movement. plain: a worker wrote it, so it may not name a file."""
    found = list(parts(data, ""))
    if not isinstance(data, dict):
        return found
    only = data.get("only", {})
    found += fields(only, dict.fromkeys(BODIES), "only")
    changes = [(b, x) for b, x in only.items() if b in BODIES] if isinstance(only, dict) else []
    for body, change in changes:
        found += parts(change, f"only, {body}", one=data)
    whole = [data, *(x for _, x in changes if isinstance(x, dict))]
    if any("file" in x for x in whole) and any("poses" in x for x in whole):
        found.append('"file" and "poses" are both there. The script would play the file and ignore the poses. Keep one of them')
    if "file" not in data and "poses" not in data:
        found.append('"poses" is missing')
    if plain:
        if any("file" in x or "frames" in x for x in whole):
            found.append('"file" is not allowed. Write the movement with "poses"')
        if any(isinstance(i, dict) and i.get("type") == "model" for x in whole for i in (x.get("equipment") or []) if isinstance(x.get("equipment"), list)):
            found.append('equipment of the type "model" is not allowed, because it opens a file. A new machine is a job for the film script')
    if not found and "file" not in data:
        for body in ["", *(b for b, _ in changes)]:
            seconds = len(places(timing(data, body))) / SETTINGS["fps"]
            if seconds > longest(slug):
                found.append(f"the video{' of ' + body if body else ''} would take {seconds:.1f} seconds. The most is {longest(slug)}")
    if not found and "file" not in data:
        for body in ["", *(b for b, _ in changes)]:
            found += together(merge(data, only.get(body, {})), f"only, {body}, " if body else "")
        if any("goals" in pose for x in whole for pose in x.get("poses", {}).values()):
            found += [f'only, {body}: "why" is missing. The goals fit every body. Say why this one needs something else' for body, x in changes if "why" not in x]
    return list(dict.fromkeys(found))


def together(data, where):
    """Mistakes that only show when the poses are put together."""
    poses, names = {"always": {}} | data["poses"], [name for name, *_ in moments(data)]
    has = [name for name in names if "hands" in poses["always"] | poses[name]]
    if has and has != names:
        yield f'{where}"hands" must be in every pose, or in none'
    if "at" in poses["always"] or len({at for _, at, _ in moments(data)}) < len(names):
        yield f"{where}poses: two key moments are at the same place of the way"
    used = {}
    for name in names:
        for what, (_, number_) in (poses["always"].get("goals", {}) | poses[name].get("goals", {})).items():
            bone = number_.partition(" ")[0]
            home = next((x for x in (name, "always") if {bone, number_} & poses[x].keys()), None)
            if not home:
                yield f'{where}poses, {name}, goals: {what} may change "{number_}", but {bone} is not there. Write a first guess for it in this pose or in "always"'
            elif (home, number_) in used:
                yield f'{where}poses: "{number_}" in "{home}" has two goals: {used[home, number_]} and {what}. One number can only serve one goal'
            used[home, number_] = what
            need, fits = HAS.get(what, ("", bool))
            if need and not any(fits(item) for item in data.get("equipment", [])):
                yield f'{where}poses, {name}, goals: {what} needs {need} in "equipment"'
    if used and "seat" not in used.values() and any(item.get("rest") for item in data.get("equipment", [])):
        yield f'{where}poses: this body has goals and a box with "rest": true, so it needs the goal "seat" too. Without it, the script moves the body onto the box afterwards, and the other goals are not true any more'


def read(path):
    """(the movement, its mistakes). It never raises an error for a broken file."""
    def twice(pairs):
        names = [k for k, _ in pairs]
        double = next((k for k in names if names.count(k) > 1), None)
        if double:
            raise ValueError(f'"{double}" is there twice in the same object')
        return dict(pairs)

    def strange(value):
        raise ValueError(f"{value} is not a number")
    try:
        if path.stat().st_size > 100_000:
            return None, ["the file is far too big for a movement text"]
        return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=twice, parse_constant=strange), []
    except FileNotFoundError:
        return None, ["there is no motion.json"]
    except (OSError, ValueError, RecursionError) as exc:
        return None, [f"it is not correct JSON: {exc}"]


def look(path, plain=False, slug=""):
    """What is wrong in this file? Its folder has the name of the exercise."""
    data, wrong = read(path)
    return wrong or problems(data, plain, slug or path.parent.name)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Name one exercise.")
    found = look(ROOT / "stages/03_animate/output" / sys.argv[1] / "motion.json")
    print("\n".join(found) or "fine")
    sys.exit(bool(found))
