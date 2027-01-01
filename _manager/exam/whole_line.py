#!/usr/bin/env python3
"""The Hammer curl goes through the whole line once more, in a private copy, with real AIs and the real film room.

    python -B _manager/exam/whole_line.py pose      from the brief to a checked pose. It stops where Ben would look
    python -B _manager/exam/whole_line.py film      from the pose that Ben approved to four checked videos
    python -B _manager/exam/whole_line.py report    writes whole-line.md

Each half gets its own copy, so both can run at the same time. In the first one the pose of the Hammer curl is missing, as if
nobody had made it yet. In the second one only the videos are missing. Nobody writes an answer of Ben: the first half ends before
his look, and the second one uses the pose that he really approved. The copies hold the 3D bodies, so they stay in
_manager/.local, with a log beside them. The real bodies and the live videos are only read. Real AIs start only while they are
switched on. Outside of its own folder the test writes two things: whole-line.md, and its starts into the daily count of the real
manager. Without that count, the two copies could start more AIs on one day than Ben allowed.
"""
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ask import AIS, PLACE, ROOT, Board, Refused  # noqa: E402
import steps  # noqa: E402
import workers  # noqa: E402

SLUG = "hammer-curl"
PAGE = Path(__file__).resolve().parent / "whole-line.md"
POSE, FILM = (f"animations/stages/{stage}/output/{SLUG}/" for stage in ("03_animate", "04_render"))
REVIEWS = "exercise-cards/stages/04-check/reviews/"
# What is missing in each copy, so that somebody has to make it
MISSING = {"pose": [POSE, FILM, f"{REVIEWS}{SLUG}.pose.json", f"{REVIEWS}{SLUG}.film.json"], "film": [FILM, f"{REVIEWS}{SLUG}.film.json"]}
WRITER = {"pose": "claude", "film": "codex"}   # so each company writes once and checks once


def git(root, *args):
    for _ in range(8):
        done = subprocess.run(["git", "-c", "user.name=exam", "-c", "user.email=exam@example.invalid", "-c", "core.autocrlf=false",
                               "-c", "core.safecrlf=false", "-c", "core.longpaths=true", *args], cwd=root, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", env=workers.git_env(False))
        if not done.returncode:
            return done.stdout
        if "denied" not in done.stderr:
            break
        time.sleep(.5)
    raise Refused(f"Git stopped. {done.stderr.strip()[-300:]}")


def copy(half):
    """The project of today with the 3D bodies, and without what this half has to make."""
    root = PLACE.parent / "line" / half    # a short name, because Windows counts the letters of a path
    if root.exists():
        raise Refused(f"{root} is there already. Look at it, then take it away")
    names = git(ROOT, "ls-files", "-co", "--exclude-standard", "-z").split("\0")
    bodies = [path.relative_to(ROOT).as_posix() for path in (ROOT / "animations/stages/01_character/output").glob("*/rigged.glb")]
    for name in filter(None, [*names, *bodies]):
        if (ROOT / name).is_file() and not any(name.startswith(gone) for gone in MISSING[half]):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, root / name)
    for name in ("_manager/jobs/list.json",):   # an empty list of jobs
        (root / name).unlink()
    settings = json.loads((ROOT / "_manager/settings.json").read_text(encoding="utf-8"))
    (root / "_manager/settings.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "the copy for the test of the whole line")
    return root


def prints(records):
    """The codes of everything that this test may only read."""
    files = [*sorted((ROOT / "animations/stages/01_character/output").glob("*/rigged.glb")), *sorted((ROOT / "app/public/clips").rglob("*")),
             ROOT / POSE / "approved.md", ROOT / FILM / "approved.md"]
    return {path.relative_to(ROOT).as_posix(): records.version(path) for path in files if path.is_file()}


def starts(board, ai):
    with board.reader() as db:
        return board._meta(db, f"{ai}_day_{date.today()}", 0) if db else 0


def count(board, ai, more):
    with board.transaction(create=True) as db:
        day = f"{ai}_day_{date.today()}"
        board._set_meta(db, day, board._meta(db, day, 0) + more)


def run(half):
    real = Board(ROOT)
    for ai in AIS:
        if real.settings["workers"][ai].get("connected") is not True:
            raise Refused(f"{AIS[ai]} is switched off. Only Ben's yes switches it on. See _manager/workers.md")
    before, begun = prints(real.records), time.time()
    root = copy(half)
    board = Board(root)
    used = {ai: starts(real, ai) for ai in AIS}
    for ai in AIS:   # a copy counts for itself, so it begins with the starts of today
        count(board, ai, used[ai])
    plan = board.plan([SLUG], half, WRITER[half], request="The test of the whole line")
    steps_seen = []

    def say(last):
        for id in dict.fromkeys(last["started"] + last["finished"]):
            job = board.show(id)
            words = job["reason"] or {"working": f"{AIS[job['writer']]} writes", "checking": f"{AIS[job['reviewer']]} checks",
                                      "filming": "the film room works"}.get(job["state"], job["state"].replace("_", " "))
            steps_seen.append([f"{datetime.now():%H:%M}", words])
            print(*steps_seen[-1], flush=True)
    board.run(say=say)
    for ai in AIS:
        count(real, ai, starts(board, ai) - used[ai])
    job = board.show(plan["added"][-1])
    told = [{key: entry[key] for key in ("time", "role", "ai", "model", "result", "summary", "findings", "usage")} for entry in board.history(SLUG)
            if entry["job"] == job["id"]]
    result = {"half": half, "minutes": round((time.time() - begun) / 60), "state": job["state"], "reason": job["reason"], "rounds": job["rounds"],
              "steps": steps_seen, "reports": told, "untouched": prints(real.records) == before,
              "compare": compare_pose(root) if half == "pose" else compare_films(root)}
    (root.parent / f"{half}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


def compare_pose(root):
    """The new movement text beside the one that Ben approved."""
    new, old = (json.loads((place / POSE / "motion.json").read_text(encoding="utf-8-sig")) if (place / POSE / "motion.json").is_file() else {} for place in (root, ROOT))
    made = sorted(path.name for path in (root / POSE).glob("*")) if (root / POSE).is_dir() else []
    return {"new": new, "approved": old, "files": made}


def alike(new, old):
    """How much two videos or pictures look the same, from 0 to 1."""
    done = subprocess.run(["ffmpeg", "-i", new, "-i", old, "-lavfi", "ssim", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    found = re.findall(r"All:([\d.]+)", done.stderr)
    return float(found[-1]) if found else 0.0


def seconds(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip() or 0)


def compare_films(root):
    """Each new video beside the one that is in the app today."""
    rows = {}
    for body, name in Board(ROOT).records.NAMES.items():
        new, live = root / FILM / f"{body}.mp4", ROOT / FILM / f"{body}.mp4"
        rows[name] = {"alike": alike(new, live), "seconds": [seconds(new), seconds(live)],
                      "check": (root / FILM / f"check-{body}.md").read_text(encoding="utf-8").split("\n")[0] if (root / FILM / f"check-{body}.md").is_file() else "missing",
                      "live is the app's": live.read_bytes() == (ROOT / f"app/public/clips/{body}/{SLUG}.mp4").read_bytes()
                      if (ROOT / f"app/public/clips/{body}/{SLUG}.mp4").is_file() else None} if new.is_file() else {"alike": 0, "check": "missing"}
    return rows


def report():
    """whole-line.md: what happened in both copies, in words that Ben can read."""
    place = PLACE.parent / "line"
    lines = ["# The Hammer curl through the whole line", "", f"A script wrote this on {date.today()}. [What this test is](CONTEXT.md).", "",
             "Real AIs and the real film room did every step. The test stops where Ben would look, and it never writes an answer for him.", ""]
    for half, title in (("pose", "From the brief to a checked pose"), ("film", "From the approved pose to four checked videos")):
        path = place / f"{half}.json"
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        ends = {"ben": "It stopped where Ben would look now", "done": "done"}.get(data["state"], f"**It stopped: {data['state']}.** {data['reason']}")
        lines += [f"## {title}", "", f"{data['minutes']} minutes. {ends}. Checks that found a mistake: {data['rounds']}. "
                  f"The real bodies, videos and approvals are {'unchanged' if data['untouched'] else '**not the same any more**'}.", "",
                  "| Time | Who | Result | Tokens |", "|---|---|---|---|"]
        for entry in data["reports"]:
            who = {"film": "the film room"}.get(entry["role"], f"{AIS.get(entry['ai'], entry['ai'])} {'checked' if entry['role'] == 'check' else 'wrote'}")
            # a writer says here what it did, and a checker what it found
            words = " ".join(" ".join((entry["role"] == "check" and entry["findings"]) or ([entry["summary"]] if isinstance(entry["summary"], str) else entry["summary"])).replace("|", "/").split())
            used = sum(entry["usage"].get(key, 0) for key in ("input_tokens", "output_tokens"))
            lines.append(f"| {entry['time'][11:16]} | {who} | {words[:300] or entry['result']} | {used:,} |")
        lines.append("")
        if half == "film":
            lines += ["| Character | How alike the new and the live video are, 1 is the same | Seconds, new and live | The numbers of the new one |", "|---|---|---|---|"]
            lines += [f"| {name} | {row['alike']:.4f} | {' and '.join(f'{x:.2f}' for x in row.get('seconds', []))} | {row['check']} |" for name, row in data["compare"].items()]
            lines.append("")
        else:
            lines += ["The movement text of today's run, and the one that Ben approved:", "", "```json", json.dumps(data["compare"]["new"]), "```", "",
                      "```json", json.dumps(data["compare"]["approved"]), "```", ""]
    PAGE.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"{PAGE.name} is written")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    word = sys.argv[1] if len(sys.argv) == 2 else ""
    try:
        if word in MISSING:
            run(word)
        elif word == "report":
            report()
        else:
            print(__doc__)
            return 1
    except Refused as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
