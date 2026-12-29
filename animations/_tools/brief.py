#!/usr/bin/env python3
"""Start a brief: copy the template and fill in what the app already knows. Standard library only.

    python -I _tools/brief.py lateral-raise
    python -I _tools/brief.py lateral-raise --refresh    put the newest book form in a brief that exists

The book form comes from ../exercise-cards/stages/05-animations/output/<exercise>.md, when it says status: ready.
Ben's own details come from ../exercise-cards/shared/form-details.md.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT.parent / "_shared/data"
CARDS = ROOT.parent / "exercise-cards"


def section(text, name):
    m = re.search(rf"^## {re.escape(name)}\s*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m[1].strip() if m else ""


def book_form(ex):
    """The positions with their book pages, then what the clip must and must not show."""
    sheet = CARDS / "stages/05-animations/output" / f"{ex}.md"
    text = sheet.read_text(encoding="utf-8-sig") if sheet.exists() else ""
    ready = bool(re.search(r"^status: ready\s*$", text, re.M))
    must = section(text, "Must see").splitlines() if ready else []
    details = CARDS / "shared/form-details.md"
    for line in details.read_text(encoding="utf-8-sig").splitlines() if details.exists() else []:
        cell = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cell) >= 4 and cell[0] == ex and not any(cell[2].lower() in m.lower() for m in must):
            must.append(f"- {cell[3][:1].upper()}{cell[3][1:]}: {cell[2][:1].lower()}{cell[2][1:]}. (Ben's detail)")
    parts = [section(text, "Positions") if ready else "**Not checked against the books yet.** Do exercise-cards stage 5 for this exercise."]
    if must:
        parts.append("**Must see**\n" + "\n".join(must))
    if ready:
        parts.append("**Must not see**\n" + section(text, "Must not see"))
    return "\n\n".join(parts)


def refresh(out, form, tips):
    before = text = out.read_text(encoding="utf-8-sig")
    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(tips["steps"], 1))
    text = re.sub(r"(\*\*Steps the app teaches\*\*\n)(?:\d\. .*\n)+", lambda m: m[1] + steps + "\n", text)
    text = re.sub(r"(\*\*Common mistake\. Never show this:\*\*).*", lambda m: f"{m[1]} {tips['mistake']}", text)
    old = section(text, "Form from the books")
    if form.startswith("**Not checked") and "**Must see**" not in form and not old:
        form = ""  # nothing new to bring in, so keep the approval
    if form and old:
        start = text.index("## Form from the books")
        text = text[:start] + f"## Form from the books\n{form}\n\n" + text[text.index("\n## ", start) + 1:]
    elif form:
        text = text.replace("## Start\n", f"## Form from the books\n{form}\n\n## Start\n", 1)
    if text == before:
        print(f"{out.name}: nothing new from the books or the cards.")
        return
    text = re.sub(r"^approved_by: .*\n", "", text, count=1, flags=re.M)
    text = re.sub(r"^status: .*$", "status: draft", text, count=1, flags=re.M)
    out.write_text(text, encoding="utf-8")
    print(f"{out.name}: the form or the steps are new, so the status is draft again. Make Start and End match it. Set status: ready. Then another AI checks it.")


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("-")]
    if len(names) != 1:
        sys.exit("Name one exercise.")
    ex = names[0]
    read = lambda name: json.loads((DATA / name).read_text(encoding="utf-8"))
    entry = next((e for e in read("exercises.json") if e["id"] == ex), None)
    if not entry:
        sys.exit(f"No app entry for {ex}. Check the catalog handoff in ../CONTEXT.md before briefing.")
    tips = read("form-tips.json").get(ex)
    if not tips:
        sys.exit(f"No app tips for {ex}. Check the catalog handoff in ../CONTEXT.md before briefing.")
    out = ROOT / "stages/02_brief/output" / f"{ex}.md"
    if "--refresh" in sys.argv:
        if not out.exists():
            sys.exit(f"There is no brief for {ex} yet. Run this without --refresh.")
        return refresh(out, book_form(ex), tips)
    if out.exists():
        sys.exit(f"{out.name} already exists. Edit it, or add --refresh to bring in new book form.")
    names = {m["id"]: m["name"] for m in read("muscles.json")}
    text = (ROOT / "_templates/brief.md").read_text(encoding="utf-8")
    for key, value in {
        "{id}": ex, "{name}": entry["name"], "{muscle}": names[entry["mainMuscle"]],
        "{equipment}": ", ".join(entry["equipment"]) or "none",
        "{pictures}": ", ".join(f"`../app/public/{p}`" for p in entry["pictures"]),
        "{steps}": "\n".join(f"{i}. {s}" for i, s in enumerate(tips["steps"], 1)),
        "{mistake}": tips["mistake"], "{form}": book_form(ex),
    }.items():
        text = text.replace(key, value)
    out.write_text(text, encoding="utf-8")
    print(f"stages/02_brief/output/{out.name}")


main()
