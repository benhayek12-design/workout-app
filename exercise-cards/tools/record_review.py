#!/usr/bin/env python3
"""Stage 4. Save the result of one AI check. The rules are in stages/04-check/ai-check.md.
For a brief they are in ../animations/stages/02_brief/ai-check.md.

Run from the workspace folder:
  python tools/record_review.py incline-curl notes --checked "All 15 facts against 5 pages"
  python tools/record_review.py incline-curl card --checked "..." --fix "what is wrong" --ask "a question for Ben"

It keeps a fingerprint of the files. If one of them changes later, the result does not count any more.
"""
import argparse
import datetime
import hashlib
import json
import re
import sys

from common import ANIMATIONS, BRIEFS, CARDS, MOTION, NOTES, REVIEWS, find_exercise

STEPS = ("notes", "card", "form", "brief", "pose")


def files(slug, step):
    """The files that a check depends on. The first one is the file that was checked."""
    note, card, form = (d / f"{slug}.md" for d in (NOTES, CARDS, MOTION))
    work = ANIMATIONS / "stages/03_animate/output" / slug
    return {"notes": [note], "card": [card, note], "form": [form, card, note],
            "brief": [BRIEFS / f"{slug}.md", form],
            "pose": [work / "motion.json", form, *sorted(work.glob("preview*.png"))]}[step]


def fingerprint(slug, step):
    h = hashlib.sha256()
    for p in files(slug, step):
        data = p.read_bytes() if p.exists() else b""
        if p.suffix == ".json":
            data = data.replace(b"\r\n", b"\n")
        if p.suffix == ".md":  # an approval changes only these two lines, so leave them out
            data = re.sub(rb"(?m)^approved_by:.*\n", b"", data.replace(b"\r\n", b"\n"), count=1)
            data = re.sub(rb"(?m)^status:.*$", b"", data, count=1)
        h.update(p.name.encode() + b"\0" + data + b"\0")
    return h.hexdigest()[:16]


def review(slug, step):
    """(result, saved check). The result is none, old, pass, fix or ask."""
    path = REVIEWS / f"{slug}.{step}.json"
    if not path.exists():
        return "none", {}
    r = json.loads(path.read_text(encoding="utf-8"))
    if r["fingerprint"] != fingerprint(slug, step):
        return "old", r
    return "fix" if r["fix"] else "ask" if r["ask"] else "pass", r


def main():
    a = argparse.ArgumentParser()
    a.add_argument("exercise")
    a.add_argument("step", choices=STEPS)
    a.add_argument("--checked", required=True, help="what you compared, in one line")
    a.add_argument("--fix", action="append", default=[])
    a.add_argument("--ask", action="append", default=[])
    x = a.parse_args()
    slug = find_exercise(x.exercise)["slug"]
    first = files(slug, x.step)[0]
    if not first.exists():
        sys.exit(f"There is nothing to check yet: {first.name} does not exist.")
    REVIEWS.mkdir(parents=True, exist_ok=True)
    (REVIEWS / f"{slug}.{x.step}.json").write_text(json.dumps({
        "exercise": slug, "step": x.step, "date": datetime.date.today().isoformat(), "checked": x.checked,
        "fix": x.fix, "ask": x.ask, "fingerprint": fingerprint(slug, x.step)}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{slug} {x.step}: {review(slug, x.step)[0]}")
    import auto_approve
    import make_tracker
    auto_approve.main()
    make_tracker.main()


if __name__ == "__main__":
    main()
