#!/usr/bin/env python3
"""Read-only status for all three workspaces. Run with python -B tools/status.py."""
import sys

sys.dont_write_bytecode = True

import json
from common import ANIMATIONS, APP_DATA, ROOT
from make_tracker import BODIES, activity, collect, matches, read, saved_data, stages


def main():
    project = ROOT.parent
    print("APP")
    app_stages = stages()
    for stage in app_stages:
        print(f"  {stage['id']}  {stage['line'] or 'No stage check yet'}")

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
    animation_stages = ANIMATIONS / "stages"
    print("  Local rigs", sum((animation_stages / "01_character/output" / b / "rigged.glb").is_file() for b in BODIES))
    print("  Briefs written", sum(bool(e["brief"]) for e in rows))
    print(f"  Briefs approved  {sum(e['steps']['brief']['s'] == 'done' for e in rows)}/{total}")
    print("  Poses", sum((animation_stages / "03_animate/output" / s / "motion.json").is_file() for s in slugs))
    print("  Clips rendered", sum(len(e["films"]) for e in rows))
    batches = json.loads(read(ANIMATIONS / "_shared/batches.json"))["batches"]
    if sorted(slugs) != sorted(s for batch in batches for s in batch["exercises"]):
        sys.exit("Animation batches must include every catalog slug exactly once")

    saved = read(ROOT / "tracker.json").strip()
    page = read(project / "progress.html")
    template = read(ROOT / "tools/tracker-template.html")
    if (not matches(saved_data(), {"list": rows, "stages": app_stages, "activity": activity(rows)})
            or not template or template.replace("/*DATA*/", saved) not in page):
        sys.exit("Tracker differs from local inputs. Review the differences before refreshing.")
    print("\nSaved exercise list, stages, activity and dashboard match local inputs.")


if __name__ == "__main__":
    main()
