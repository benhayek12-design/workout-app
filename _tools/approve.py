#!/usr/bin/env python3
"""Write down what Ben approved, for exactly the versions that he looked at. Standard library only.

Only for Ben's own words. Never run it because an AI thinks that something is good.
This project is public, so --ben-said holds only his words about these pictures or videos.

    python -I _tools/approve.py pose barbell-curl --show
    python -I _tools/approve.py pose barbell-curl David=1a2b3c4d5e6f Luna=9f8e7d6c5b4a --ben-said "I approve ..."
    python -I _tools/approve.py pose barbell-curl --no "Athena=9f8e7d6c5b4a: the wrist is bent" --ben-said "..."
    python -I _tools/approve.py film hammer-curl David=1a2b3c4d5e6f --ben-said "..."

The codes are in the answers that Ben copies from progress.html. --show prints the codes of the files that are here now.
A code that does not fit any more is refused: the picture changed after Ben looked, so he has to look again.
It writes approved.md in the folder of the pose or the video, and adds a line to animations/stages/approval-history.jsonl.
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import records  # noqa: E402

HISTORY = "approval-history.jsonl"


def who(name):
    for body, shown in records.NAMES.items():
        if name.strip().lower() in (body, shown.lower()):
            return body
    sys.exit(f"'{name}' is not a character. Use {', '.join(records.NAMES.values())}.")


def checked_by(slug, kind):
    """Which AI made these files and which one passed them, when that check still fits. Later Ben can see who misses what."""
    result, saved = records.review(slug, kind)
    return {key: saved[key]["ai"] for key in ("writer", "reviewer")} if result == "pass" and "inputs" in saved else {}


@records.one_at_a_time()
def decide(kind, slug, yes, no, words, today=None):
    """yes: {body: code}. no: {body: (code, reason)}. Stops before writing when one code is old."""
    now = {"pose": records.pose_version, "film": records.film_version}[kind]
    for b, code in {**yes, **{b: c for b, (c, _) in no.items()}}.items():
        if not now(slug, b):
            sys.exit(f"Nothing was saved. There is no {kind} of {records.NAMES[b]} for {slug}.")
        if code != now(slug, b):
            sys.exit(f"Nothing was saved. {records.NAMES[b]} changed after Ben looked. The version now is {now(slug, b)}. Show it to him again.")
    today = today or datetime.date.today().isoformat()
    folder = {"pose": records.POSES, "film": records.FILMS}[kind] / slug
    path = folder / "approved.md"
    seen = records.stamp(path)
    keep = {b: a for b, a in records.approval(kind, slug).items() if b in records.approved(kind, slug) and b not in no}
    for b in yes:
        keep[b] = {"version": yes[b], "rig": records.rig_version(b) if kind == "pose" else ""}
    records.add_line(records.POSES.parents[1] / HISTORY, {
        "date": today, "kind": kind, "exercise": slug, "approved": yes,
        "not_approved": {b: {"version": c, "why": w} for b, (c, w) in no.items()}, "check": checked_by(slug, kind),
        "before": records.read(path), "ben_said": words})
    if not keep:
        records.when_free(lambda: path.unlink(missing_ok=True), watch=path, seen=seen)
        return keep
    lines = [f"- {b}: {a['version']}" + (f", rig {a['rig']}" if a["rig"] else "") for b, a in keep.items()]
    text = (f"approved: {' '.join(keep)}, {today}\n\nBen approved exactly these versions. After a change he has to look again.\n\n"
            + "\n".join(lines) + "\n")
    records.when_free(lambda: path.write_text(text, encoding="utf-8", newline="\n"), watch=path, seen=seen)
    return keep


def main():
    a = argparse.ArgumentParser()
    a.add_argument("kind", choices=("pose", "film"))
    a.add_argument("exercise")
    a.add_argument("yes", nargs="*", metavar="NAME=CODE")
    a.add_argument("--no", action="append", default=[], metavar="NAME=CODE: reason")
    a.add_argument("--ben-said", default="")
    a.add_argument("--show", action="store_true")
    x = a.parse_args()
    if not re.fullmatch(r"[a-z0-9-]+", x.exercise):
        sys.exit("Name one exercise, for example: barbell-curl")
    if x.show:
        now, ok = {"pose": records.pose_version, "film": records.film_version}[x.kind], records.approved(x.kind, x.exercise)
        for b in records.bodies():
            print(f"{records.NAMES[b]}={now(x.exercise, b) or 'nothing here'}" + ("  approved" if b in ok else ""))
        return
    if not x.ben_said.strip() or not (x.yes or x.no):
        sys.exit("Give the characters with their codes, and Ben's own words in --ben-said.")
    try:
        yes = {who(n): c.strip() for n, c in (v.split("=", 1) for v in x.yes)}
        no = {who(n): (c.strip(), why.strip()) for n, c, why in (re.match(r"([^=]+)=(\w+):?\s*(.*)", v, re.S).groups() for v in x.no)}
    except (ValueError, AttributeError):
        sys.exit("Write each one as NAME=CODE. For --no: \"NAME=CODE: reason\".")
    if set(yes) & set(no):
        sys.exit("One character cannot be approved and not approved.")
    keep = decide(x.kind, x.exercise, yes, no, x.ben_said)
    print(f"{x.exercise}, {x.kind}: approved for {', '.join(records.NAMES[b] for b in keep) or 'nobody'}.")
    print("Now refresh the tracker: from exercise-cards/, python tools/make_tracker.py")


if __name__ == "__main__":
    main()
