#!/usr/bin/env python3
"""Compare the previews with the book form. Standard library only.

    python -I _tools/check_form.py incline-curl

First run: makes stages/03_animate/output/<exercise>/form-check.md, one row for each thing the brief says the clip
must and must not show. Someone looks at the previews and writes yes or no for each character.
Next runs: reads the answers and writes pass or fail on the first line.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def wanted(brief):
    form = re.search(r"^## Form from the books\s*\n(.*?)(?=^## |\Z)", brief, re.S | re.M)
    rows = []
    for title, word in (("Must see", "Shows"), ("Must not see", "Does not show")):
        part = re.search(rf"\*\*{title}\*\*\s*\n((?:- .*\n?)+)", form[1] + "\n") if form else None
        rows += [f"{word}: {x[2:].strip()}" for x in (part[1].splitlines() if part else []) if x.startswith("- ")]
    return rows


def main():
    if len(sys.argv) != 2:
        sys.exit("Name one exercise.")
    ex = sys.argv[1]
    bodies = json.loads((ROOT / "_shared/settings.json").read_text(encoding="utf-8"))["bodies"]
    brief = ROOT / "stages/02_brief/output" / f"{ex}.md"
    folder = ROOT / "stages/03_animate/output" / ex
    if not brief.exists() or not (folder / "motion.json").exists():
        sys.exit(f"{ex} needs a brief and a motion.json first.")
    text = brief.read_text(encoding="utf-8-sig")
    rows = wanted(text)
    out = folder / "form-check.md"
    old, notes = {}, ""
    if out.exists():
        before = out.read_text(encoding="utf-8-sig")
        for line in before.splitlines():
            cell = [c.strip() for c in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(cell) == len(bodies) + 1:
                old[cell[0]] = cell[1:]
        notes = before.split("## Notes", 1)[1].strip() if "## Notes" in before else ""
    answers = {r: old.get(r, ["?"] * len(bodies)) for r in rows}
    problems = []
    if not rows:
        problems.append("the brief has no list of what the clip must show")
    if "Not checked against the books yet" in text:
        problems.append("the brief is not checked against the books yet")
    for r, given in answers.items():
        problems += [f"{b}: {'not checked yet' if a in ('', '?') else 'fix this'}. {r}"
                     for b, a in zip(bodies, given) if a.lower() != "yes"]
    first = f"fail: {len(problems)} to do" if problems else "pass"
    out.write_text(f"{first}\n\n# {ex}: form check\n\nWrite yes or no under each character. Look at the previews first.\n\n"
                   f"| Check | {' | '.join(bodies)} |\n|{'---|' * (len(bodies) + 1)}\n"
                   + "".join(f"| {r} | {' | '.join(a)} |\n" for r, a in answers.items())
                   + f"\n## Notes\n\n{notes}\n", encoding="utf-8")
    print(f"{ex}: {first}")
    for p in problems:
        print("  " + p)
    sys.exit(1 if problems else 0)


main()
