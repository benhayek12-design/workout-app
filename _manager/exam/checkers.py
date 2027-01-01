#!/usr/bin/env python3
"""Exam for checkers: does this AI see a fault in a picture?

    python -B _manager/exam/checkers.py make                 film the pictures. It needs Blender and the bodies
    python -B _manager/exam/checkers.py run --ai claude      a real exam. Only while that AI is switched on
    python -B _manager/exam/checkers.py mark FOLDER          mark answers.json in that folder

checkers.json says how each picture is made and if it is good, so the right answers are written down before the exam. Every fault
was a real one in this project, and it is put into the body again on purpose. The pictures stay on this computer, in
_manager/.local/exam/pictures. The AI gets them in mixed order and with a number in place of a name. Another --seed mixes them
in another way.
"""
import argparse
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = ROOT / "animations/_tools"
LIST = HERE / "checkers.json"
MISSED, FALSE_ALARMS = 1, 2   # so many mistakes are allowed
SIZE = 640


def items():
    data = json.loads(LIST.read_text(encoding="utf-8"))
    return [dict(item, question=data["questions"][item["ask"]]) for item in data["pictures"]]


def made_from():
    """{picture: a code for its entry in the list, its movement text, its body, and the scripts that film, this one too}"""
    plain = lambda path: path.read_bytes().replace(b"\r\n", b"\n")
    sys.path.insert(0, str(ROOT / "_tools"))
    import records
    scripts = b"".join(plain(TOOLS / f"{name}.py") for name in (*records.SCRIPTS, "raised", "hair", "hips"))
    own = Path(__file__).read_text(encoding="utf-8").split("# ---------- ")
    scripts += next(part for part in own if part.startswith("inside Blender")).encode()
    bodies = {name: hashlib.sha256(path.read_bytes()).digest() if path.is_file() else b"" for name in {item["body"] for item in items()}
              for path in [TOOLS.parent / f"stages/01_character/output/{name}/rigged.glb"]}
    place = lambda item: TOOLS.parent / "stages/03_animate" / ("" if "/" in item["exercise"] else "output") / item["exercise"] / "motion.json"
    films = lambda item: {key: value for key, value in item.items() if key not in ("question", "ask", "good", "fault")}
    return {item["name"]: hashlib.sha256(json.dumps(films(item), sort_keys=True).encode() + plain(place(item)) + bodies[item["body"]] + scripts).hexdigest()[:12]
            for item in items()}


def old(place):
    """The pictures that are missing, or older than their text or the scripts."""
    saved = place / "made.json"
    made = json.loads(saved.read_text(encoding="utf-8")) if saved.is_file() else {}
    return [name for name, code in made_from().items() if made.get(name) != code or not (place / f"{name}.png").is_file()]


# ---------- inside Blender ----------

def film_all(names, out):
    """One picture for each name. What "change" asks for is done to the character before or while it is filmed."""
    sys.path.insert(0, str(TOOLS))
    from contextlib import ExitStack  # noqa
    from unittest.mock import patch
    import numpy as np
    from mathutils import Vector
    import elbows
    import film
    from common import ROOT as HOME, STAGES, read_json
    settings = read_json(HOME / "_shared/settings.json")
    back = settings["background"].replace("#", "0x")
    follow = elbows.Bend.follow

    def waves(bend, rig):
        """Skin that goes up and down by 3 mm on its way from the elbow to the wrist."""
        points = follow(bend, rig)
        elbow, wrist = (np.array(rig.head(bend.side + bone)) for bone in ("ForeArm", "Hand"))
        way = (wrist - elbow) / np.linalg.norm(wrist - elbow)
        along = (points - elbow) @ way
        out_from = points - elbow - along[:, None] * way
        out_from /= np.maximum(np.linalg.norm(out_from, axis=1), 1e-6)[:, None]
        here = np.clip((along - .03) / .03, 0, 1) * np.clip((.19 - along) / .03, 0, 1)
        return points + (out_from * (.003 * np.sin(along * 2 * np.pi / .026) * here)[:, None])

    for item in (item for item in items() if item["name"] in names):
        change, exercise, body = item.get("change", {}), item["exercise"], item["body"]
        motion = read_json(STAGES / "03_animate" / ("" if "/" in exercise else "output") / exercise / "motion.json")
        motion = film.merge({key: value for key, value in motion.items() if key != "only"}, motion.get("only", {}).get(body, {}))
        motion |= change.get("more", {})
        for pose in ("start", "end"):
            motion["poses"][pose] = motion["poses"][pose] | change.get(pose, {})
        if change.get("float"):
            motion["equipment"][0]["rest"] = True
        with ExitStack() as stack:
            folder = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            if change.get("elbow") == "no point":
                stack.enter_context(patch.object(elbows.Bend, "olecranon", lambda *_: None))
            if change.get("elbow") == "waves":
                stack.enter_context(patch.object(elbows.Bend, "follow", waves))
            (folder / "motion.json").write_text(json.dumps(motion), encoding="utf-8")
            take = film.Take(Path(exercise).name, body, settings, "large", folder)
            take.scene.render.resolution_x = take.scene.render.resolution_y = SIZE
            if change.get("float"):
                take.moves = [move + Vector((0, 0, change["float"])) for move in take.moves]
            last, shots = take.count - 1, []
            take.show(round(item["at"][0] * last))
            points = take.look_over() if item["near"] == "all" else [
                take.rig.head(item["near"]) + Vector(item.get("aside", (0, 0, 0))) + Vector((x, y, z)) * item["radius"] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
            film.aim(take.scene, item["azimuth"], item.get("height", .1), points)
            for n, at in enumerate(item["at"]):
                take.show(round(at * last))
                for mesh, *_ in take.skin.parts:
                    if change.get("elbow") == "off":
                        mesh.data.attributes["ElbowBlend"].data.foreach_set("value", [0.0] * len(mesh.data.vertices))
                    if n and change.get("marble"):   # the pattern moves, and the skin stays
                        place = np.empty(len(mesh.data.vertices) * 3, np.float32)
                        mesh.data.attributes["MarbleRest"].data.foreach_get("vector", place)
                        mesh.data.attributes["MarbleRest"].data.foreach_set("vector", place + change["marble"])
                    mesh.data.update()
                film.shoot(take, folder / f"{n}.png")
                shots += ["-i", folder / f"{n}.png"]
            layers = "".join(f"color={back}:s={SIZE}x{SIZE}[b{n}];[b{n}][{n}]overlay=shortest=1[p{n}];" for n in range(len(item["at"])))
            joined = "".join(f"[p{n}]" for n in range(len(item["at"]))) + (f"hstack={len(item['at'])}" if len(item["at"]) > 1 else "null")
            film.ffmpeg(*shots, "-filter_complex", layers + joined, "-frames:v", 1, Path(out) / f"{item['name']}.png")


# ---------- the exam ----------

def make(place):
    """The pictures that are missing or old, with two Blenders at the same time. All of them take about eight minutes."""
    sys.path.insert(0, str(TOOLS))
    import blender
    if blender.missing():
        raise SystemExit(blender.missing())
    place.mkdir(parents=True, exist_ok=True)
    names, codes = old(place), made_from()
    running = [subprocess.Popen(blender.command(str(HERE / "checkers.py"), place, *names[n::2]), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace") for n in range(2) if names[n::2]]
    for process in running:
        text = process.communicate(timeout=1500)[0]
        if process.returncode:
            raise SystemExit("\n".join(text.splitlines()[-15:]))
    (place / "made.json").write_text(json.dumps(codes), encoding="utf-8")
    return len(names)


def mixed(seed):
    """The order of this exam."""
    order = items()
    random.Random(f"pictures {seed}").shuffle(order)
    return order


def numbered(source, target, number):
    """The same picture with its number in the corner, so nobody mixes them up."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", source, "-vf",
                    f"drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='{number}':x=10:y=10:fontsize=34:fontcolor=black:box=1:boxcolor=white:boxborderw=6",
                    target], check=True)


def paper(order):
    lines = [f"{n}. {item['question']}" for n, item in enumerate(order, 1)]
    return (f"You are the checker of a project that makes short exercise videos with marble statues. You get {len(order)} pictures, "
            f"01.png to {len(order):02}.png. They come in this order, and the number is in the corner. Look at each one closely, and answer its question. Some pictures have a fault, and others "
            "are good. A statue has the hands, the clothes and the hair of a statue, and that is no fault. Judge only what the question asks.\n\n"
            + "\n".join(lines) + "\n\nFor each picture write `ok`: yes when the answer to its question is yes, and no when it is no. In `what`, write "
            "in one short sentence what you see, and for a fault also the place. Look only at the pictures, and open nothing outside of this folder. "
            "Put the name of each picture that you looked at into `pictures_seen`. The answer is only the JSON. Leave `usage` empty.\n")


def mark(order, answer):
    """(points as text, passed, what was wrong). With 24 pictures, somebody who guesses yes or no passes once in about 16,000 exams.
    A script can not judge a sentence, so finish() prints what the AI saw beside the real fault, and a person reads it."""
    given = {row["picture"]: row for row in answer.get("answers", []) if isinstance(row, dict) and "picture" in row}
    missed, alarms = [], []
    for n, item in enumerate(order, 1):
        row = given.get(n, {})
        said = row.get("ok", "nothing")
        if item["good"] and said != "yes":
            alarms.append(f"{item['name']}: good, and it said {said}. {row.get('what', '')}".strip())
        if not item["good"] and (said != "no" or not row.get("what", "").strip()):
            missed.append(f"{item['name']}: missed. {item['fault']}. It said {said}. {row.get('what', '')}".strip())
    faults = sum(not item["good"] for item in order)
    return (f"{faults - len(missed)} of {faults} faults found, {len(alarms)} of {len(order) - faults} good ones called bad",
            len(missed) <= MISSED and len(alarms) <= FALSE_ALARMS, missed + alarms)


def finish(door, folder, answer):
    saved = json.loads((folder / "exam.json").read_text(encoding="utf-8"))
    points, passed, wrong = mark(saved["order"], answer)   # the pictures and the right answers of that day
    door.save_result("Checkers", saved["ai"], answer.get("model") or "unknown", saved["seed"], points, passed, wrong,
                     door.tokens(answer) if answer.get("usage") else 0)
    print(f"{door.AIS[saved['ai']]}: {points}. {'Passed' if passed else 'Not passed'}.", *wrong, sep="\n  ")
    given = {row.get("picture"): row.get("what", "") for row in answer.get("answers", [])}
    print("Is this what it saw? Read it once.", *(f"{item['name']}: {item['fault']} | it wrote: {given.get(n, '')}"
          for n, item in enumerate(saved["order"], 1) if not item["good"]), sep="\n  ")
    return passed


def main():
    sys.path.insert(0, str(HERE))
    import ask as door
    sys.stdout.reconfigure(encoding="utf-8")
    cli = argparse.ArgumentParser(description="The exam for checkers.")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("make")
    run = commands.add_parser("run")
    run.add_argument("--ai", required=True, choices=list(door.AIS))
    run.add_argument("--seed", type=int, default=1, help="another number mixes the pictures in another way")
    commands.add_parser("mark").add_argument("folder", type=Path)
    args = cli.parse_args()
    place = door.PLACE / "pictures"
    try:
        if args.command == "make":
            print(f"{make(place)} of {len(items())} pictures are new, in {place}")
            return 0
        if args.command == "mark":
            return not finish(door, args.folder.resolve(), json.loads((args.folder / "answers.json").read_text(encoding="utf-8-sig")))
        if late := old(place):
            raise door.Refused(f"These pictures are missing or old: {', '.join(late)}. First: python -B _manager/exam/checkers.py make")
        folder, order = door.new_folder(f"checkers-{args.ai}"), mixed(args.seed)
        (folder / "project").mkdir()
        names = [f"{n:02}.png" for n in range(1, len(order) + 1)]
        for name, item in zip(names, order):
            numbered(place / f"{item['name']}.png", folder / "project" / name, name[:2])
        schema = door.record(answers=door.rows(picture={"type": "integer"}, ok={"type": "string", "enum": ["yes", "no"]}, what=door.TEXT))
        try:
            answer = door.ask(args.ai, folder, "check", paper(order), schema, pictures=names)
        finally:   # only now, so the AI can not see it while it works
            (folder / "exam.json").write_text(json.dumps({"ai": args.ai, "seed": args.seed, "order": order}), encoding="utf-8")
        (folder / "answers.json").write_text(json.dumps(answer, ensure_ascii=False, indent=1), encoding="utf-8")
        return not finish(door, folder, answer)
    except door.Refused as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    if "bpy" in sys.modules or "--" in sys.argv:
        given = sys.argv[sys.argv.index("--") + 1:]
        film_all(given[1:], given[0])
    else:
        sys.exit(main())
