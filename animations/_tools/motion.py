#!/usr/bin/env python3
"""Is this movement text written correctly? Standard library only, so the manager and the film room can ask it too.

    python -I _tools/motion.py barbell-shrug          prints each mistake with its place, or "fine"

A wrong name used to be ignored without a word: "LeftElbow" bent nothing. Now it is a mistake with a hint.
What a worker wrote may only be plain data: no file and no 3D model, so it can never open or start anything.
Only movements that a person put there may name a file. How to write a movement: ../_shared/motion-format.md
"""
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


def three(low, high):
    def check(v):
        ok = isinstance(v, list) and len(v) == 3 and all(not number(low, high)(x) for x in v)
        return "" if ok else f"must be three numbers from {low} to {high}, such as [0, 0, 0]"
    return check


def frames(low):
    return lambda v: "" if type(v) is int and low <= v <= 240 else f"must be a whole number of pictures from {low} to 240. 24 are one second"


def yes_or_no(v):
    return "" if isinstance(v, bool) else "must be true or false"


def one_of(*words):
    return lambda v: "" if isinstance(v, str) and v in words else "must be " + " or ".join(f'"{w}"' for w in words)


def words(v):
    return "" if isinstance(v, str) else "must be a text in quotes"


def file_name(v):
    ok = isinstance(v, str) and re.fullmatch(r"[\w-]+\.(?:glb|fbx)", v)
    return "" if ok else "must be the name of a GLB or FBX in the same folder"


PLACE, TURN, PALMS = three(-5, 5), three(-360, 360), one_of("in", "front", "back")
CAMERA = {"azimuth": number(-360, 360), "height": number(-1, 2)}
TIMING = {"move": frames(4), "hold_end": frames(0), "back": frames(4), "hold_start": frames(0)}
POSE = {"move": PLACE, "hands": PLACE, "palms": PALMS, "turn_out": number(-90, 90), **dict.fromkeys(BONES, TURN)}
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
       "raised": yes_or_no, "clear": yes_or_no, "check_angle": number(-360, 360), "file": file_name, "loops": yes_or_no}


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


def parts(data, where, one=False):
    """Problems in the camera, the timing, the equipment and the poses."""
    part = lambda name: f"{where}, {name}" if where else name
    more = {} if one else {"only": None}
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
    yield from fields(poses, {"start": None, "end": None}, part("poses"),
                      () if one or "file" in data else ("start", "end"))
    for name, pose in poses.items() if isinstance(poses, dict) else ():
        if name in ("start", "end"):
            yield from fields(pose, POSE, f"{part('poses')}, {name}")
    if "frames" in data and not (isinstance(data["frames"], list) and len(data["frames"]) == 2 and all(type(x) is int for x in data["frames"])):
        yield f"{part('frames')} must be two whole numbers"


def timing(data, body=None):
    """{move, hold_end, back, hold_start} in pictures. "back" can be slower than "move"."""
    t = {"move": 26, "hold_end": 6, "hold_start": 6} | data.get("timing", {}) | data.get("only", {}).get(body, {}).get("timing", {})
    return t | {"back": t.get("back", t["move"])}


def places(t):
    """Where the movement is in each picture of the video: 0 is the start, 1 is the end."""
    return [i / t["move"] for i in range(t["move"] + 1)] + [1] * t["hold_end"] + \
        [1 - i / t["back"] for i in range(1, t["back"] + 1)] + [0] * t["hold_start"]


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
        found += parts(change, f"only, {body}", one=True)
    whole = [data, *(x for _, x in changes if isinstance(x, dict))]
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
    poses = data.get("poses") if isinstance(data.get("poses"), dict) else {}
    if len([1 for p in poses.values() if isinstance(p, dict) and "hands" in p]) == 1:
        found.append('"hands" must be in both poses, or in neither')
    return found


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
