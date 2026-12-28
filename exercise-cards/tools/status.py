#!/usr/bin/env python3
"""Read-only status for all three workspaces. Run with python -B tools/status.py."""
import sys

sys.dont_write_bytecode = True

import json
from common import ANIMATIONS, APP_DATA, ROOT
from make_tracker import BODIES, collect, read


def main():
    project = ROOT.parent
    print("APP")
    for stage in sorted((project / "stages").glob("[0-9][0-9]_*")):
        check = read(stage / "output/check.md").partition("\n")[0]
        print(f"  {stage.name}  {check or 'No stage check yet'}")

    rows = collect()
    total = len(rows)
    slugs = [e["slug"] for e in rows]
    ids = [e["id"] for e in rows]
    if not rows or len(set(slugs)) != total or len(set(ids)) != total:
        sys.exit("Missing catalog or duplicate exercise IDs or slugs")
    print(f"\nCARDS  {total} exercises")
    print("  Notes written", sum(bool(e["note"]) for e in rows))
    print("  Cards written", sum(bool(e["card"]) for e in rows))
    for key, label in [("pages", "Sources checked"), ("approve", "Cards approved"),
                       ("form", "Form sheets ready and reviewed"), ("pose", "Poses checked and approved"),
                       ("film", "Video sets checked and approved"), ("app", "Text and clips in app")]:
        print(f"  {label}  {sum(e['steps'][key]['s'] == 'done' for e in rows)}/{total}")

    def report(label, items):
        print(f"  {label}  " + (", ".join(map(str, items)) or "none"))

    report("Missing cards", [e["id"] for e in rows if not e["card"]])
    report("AI check or fix", [e["id"] for e in rows if any(x["s"] in ("check", "fix") for x in e["steps"].values())])
    report("Waiting for Ben", [e["id"] for e in rows if any(x["s"] == "you" for x in e["steps"].values())])
    print("  Nonblocking muscle questions", sum(len(e["questions"]) for e in rows))
    entries = {e["id"] for e in json.loads(read(APP_DATA / "exercises.json"))}
    tips = set(json.loads(read(APP_DATA / "form-tips.json")))
    report("Pending app data or tips", sorted(set(slugs) - (entries & tips)))
    report("App IDs outside catalog", sorted((entries | tips) - set(slugs)))

    print(f"\nANIMATIONS  {total * len(BODIES)} planned clips")
    stages = ANIMATIONS / "stages"
    print("  Local rigs", sum((stages / "01_character/output" / b / "rigged.glb").is_file() for b in BODIES))
    print("  Briefs", sum((stages / "02_brief/output" / s).with_suffix(".md").is_file() for s in slugs))
    print("  Poses", sum((stages / "03_animate/output" / s / "motion.json").is_file() for s in slugs))
    print("  Clips rendered", sum((stages / "04_render/output" / s / f"{b}.mp4").is_file() for s in slugs for b in BODIES))
    batches = json.loads(read(ANIMATIONS / "_shared/batches.json"))["batches"]
    if sorted(slugs) != sorted(s for batch in batches for s in batch["exercises"]):
        sys.exit("Animation batches must include every catalog slug exactly once")

    saved = read(ROOT / "tracker.json").strip()
    page = read(project / "progress.html")
    template = read(ROOT / "tools/tracker-template.html")
    try:
        matches = json.loads(saved).get("list") == rows
    except (ValueError, AttributeError):
        matches = False
    if not matches or not template or template.replace("/*DATA*/", saved) not in page:
        sys.exit("Tracker differs from local inputs. Review the differences before refreshing.")
    print("\nSaved exercise list and dashboard match local inputs.")


if __name__ == "__main__":
    main()
