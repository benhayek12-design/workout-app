#!/usr/bin/env python3
"""Copy an approved clip into the app and rebuild the clip list. Standard library only.

    python -I _tools/add_to_app.py hammer-curl [--body female | --body all]

Needs approved.md, naming each character on its first line, and a passing check-<body>.md in stages/04_render/output/<exercise>/.
Writes ../app/public/clips/<body>/<exercise>.mp4 and .webp, and ../app/public/clips/clips.json
"""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT.parent / "app/public/clips"


def first_line(path):
    return path.read_text(encoding="utf-8").splitlines()[0].strip() if path.exists() and path.stat().st_size else ""


def main():
    if len(sys.argv) < 2:
        sys.exit("Name one exercise.")
    exercise = sys.argv[1]
    settings = json.loads((ROOT / "_shared/settings.json").read_text(encoding="utf-8"))
    body = sys.argv[sys.argv.index("--body") + 1] if "--body" in sys.argv else settings["body"]
    known = {e["id"] for e in json.loads((ROOT.parent / "_shared/data/exercises.json").read_text(encoding="utf-8"))}
    if exercise not in known:
        sys.exit(f"'{exercise}' is not an exercise ID in the app.")
    source = ROOT / "stages/04_render/output" / exercise
    bodies = settings["bodies"] if body == "all" else [body]
    approved = re.split(r"[\s,:]+", first_line(source / "approved.md"))
    for b in bodies:  # stop before copying anything
        if first_line(source / f"check-{b}.md") != "pass":
            sys.exit(f"Stop: check-{b}.md does not say pass. Run check_clip.py.")
        if b not in approved:
            sys.exit(f"Stop: Ben has not approved this clip for '{b}'. approved.md must name it on its first line.")
    for b in bodies:
        (APP / b).mkdir(parents=True, exist_ok=True)
        for kind in (".mp4", ".webp"):
            shutil.copyfile(source / f"{b}{kind}", APP / b / f"{exercise}{kind}")
    clips = {d.name: sorted(f.stem for f in d.glob("*.mp4")) for d in sorted(APP.iterdir()) if d.is_dir()}
    (APP / "clips.json").write_text(json.dumps(clips, indent=1) + "\n", encoding="utf-8")
    total = sum(f.stat().st_size for f in APP.rglob("*") if f.is_file()) / 1e6
    print(f"Added. Clips in the app: {sum(map(len, clips.values()))}, {total:.1f} MB in total.")


main()
