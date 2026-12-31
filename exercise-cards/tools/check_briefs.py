#!/usr/bin/env python3
"""Find the problems in the animation briefs that a script can see. It changes no file.

Run from the workspace folder:  python -B tools/check_briefs.py
auto_approve.py uses it too. The rest is for the AI check: ../animations/stages/02_brief/ai-check.md
"""
import re

from check_forms import details
from common import BRIEFS, MOTION, NO_HEADER, exercises, section, split_card

PARTS = ("Start", "End", "Angle", "Equipment in the scene", "Motion from")


def read(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n") if path.exists() else ""


def check_brief(slug):
    """A list of problems. An empty list means that the script found none."""
    text, sheet = read(BRIEFS / f"{slug}.md"), read(MOTION / f"{slug}.md")
    if not text:
        return ["there is no brief"]
    front, body = split_card(text)
    if not front:
        return [NO_HEADER]
    part = {name: section(body, name).strip() for name in PARTS}
    bad = []
    if front.get("exercise") != slug:
        bad.append(f"exercise is '{front.get('exercise', '')}', but the file is for {slug}")
    if front.get("status") not in ("ready", "approved"):
        bad.append("the brief is still a draft")
    bad += [f"'{name}' is not filled in" for name, t in part.items() if not t or t.startswith("{")]
    for name in ("Start", "End"):
        for word, look in (("the palms or hands", r"\b(palm|hand)s?\b"), ("the wrists", r"\bwrists?\b")):
            if part[name] and not re.search(look, part[name], re.I):
                bad.append(f"'{name}' does not say how {word} are")
    degrees = re.match(r"(\d{1,3}) degrees\b", part["Angle"])
    if part["Angle"] and not (degrees and int(degrees[1]) < 360):
        bad.append("'Angle' must start with a number, such as '35 degrees'")
    if part["Motion from"] and not re.search(r"pose file|mixamo|meshy|blender", part["Motion from"], re.I):
        bad.append("'Motion from' must name a pose file, Mixamo, Meshy or Blender")
    if not re.search(r"\bapp's (first |second |start |end |two )?pictures?\b", " ".join(part.values()), re.I):
        bad.append("it does not say how the app's pictures are different, or that they are not")
    bad += [f"Ben's detail is missing: {d}" for d in details().get(slug, []) if d.lower().rstrip(".") not in body.lower()]
    if split_card(sheet)[0].get("status") != "ready":
        bad.append("the form sheet is not ready")
    else:
        form = section(sheet, "Positions").strip().split("\n")
        form += [x for name in ("Must see", "Must not see") for x in section(sheet, name).strip().split("\n")]
        have = {x.strip() for x in body.split("\n")}
        if any(x.strip() and x.strip() not in have for x in form):
            bad.append("the form in the brief is not the newest one. Run brief.py with --refresh")
    return bad


def main():
    for e in exercises():
        path = BRIEFS / f"{e['slug']}.md"
        if not path.exists():
            continue
        front = split_card(read(path))[0]
        if front.get("status") == "approved" and "approved_by" not in front:
            print(f"{e['slug']}: Ben approved it himself")
            continue
        print(f"{e['slug']}: " + ("; ".join(check_brief(e["slug"])) or "pass"))


if __name__ == "__main__":
    main()
