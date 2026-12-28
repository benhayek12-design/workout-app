#!/usr/bin/env python3
"""Show how far every exercise is. Reads the files on disk, stores nothing. Standard library only.

    python -I _tools/status.py          counts per batch, and what to do next
    python -I _tools/status.py --all    one line per exercise
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS = ["not started", "brief waiting for Ben", "brief approved", "poses waiting for Ben", "poses approved"]


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def step(ex):
    s = ROOT / "stages"
    if (s / "03_animate/output" / ex / "approved.md").exists():
        return 4
    if (s / "03_animate/output" / ex / "motion.json").exists():
        return 3
    brief = s / "02_brief/output" / f"{ex}.md"
    if brief.exists():
        return 2 if "status: approved" in brief.read_text(encoding="utf-8") else 1
    return 0


def form(ex):
    """Where the form in this brief comes from, and if the previews were compared with it."""
    s = ROOT / "stages"
    brief = s / "02_brief/output" / f"{ex}.md"
    text = brief.read_text(encoding="utf-8-sig") if brief.exists() else ""
    if "## Form from the books" not in text or "Not checked against the books yet" in text:
        return "Form: not from the books yet"
    check = s / "03_animate/output" / ex / "form-check.md"
    passed = check.exists() and check.read_text(encoding="utf-8-sig").startswith("pass")
    return "Form: from the books, " + ("previews match" if passed else "previews not checked")


def main():
    bodies = read(ROOT / "_shared/settings.json")["bodies"]
    batches = read(ROOT / "_shared/batches.json")["batches"]
    ids = [e["id"] for e in read(ROOT.parent / "_shared/data/exercises.json")]
    listed = [e for b in batches for e in b["exercises"]]
    if sorted(ids) != sorted(listed):
        print("batches.json does not match the app's exercises:", sorted(set(ids) ^ set(listed)))

    def made(ex, b):
        return (ROOT / f"stages/04_render/output/{ex}/{b}.mp4").exists()

    def inside(ex, b):
        return (ROOT.parent / f"app/public/clips/{b}/{ex}.mp4").exists()

    for b in bodies:
        rig = (ROOT / f"stages/01_character/output/{b}/rigged.glb").exists()
        print(f"{b}: {'rigged' if rig else 'NOT rigged, do stage 01'}. {sum(made(e, b) for e in ids)} rendered, "
              f"{sum(inside(e, b) for e in ids)} of {len(ids)} in the app")
    for b in batches:
        n = [step(e) for e in b["exercises"]]
        done = sum(all(inside(e, x) for x in bodies) for e in b["exercises"])
        print(f"{b['name']}: {done} of {len(n)} finished for every character")
        for e, x in zip(b["exercises"], n):
            if "--all" in sys.argv or x:
                here = [c for c in bodies if made(e, c)]
                print(f"   {e}: {STEPS[x]}. Rendered: {', '.join(here) or 'none'}"
                      + (f". {form(e)}" if x else ""))


main()
