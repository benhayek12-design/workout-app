"""Which body moves are ready, and what each exercise waits for. It only reads.

    python -I _tools/moves.py                    every group, with what is ready and what waits
    python -I _tools/moves.py barbell-shrug      one exercise

The list is stages/01_character/moves/moves.json. The same rule stops a pose in ../_tools/records.py.
"""
import csv
import importlib.util
import sys
from pathlib import Path

ANIM = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("records", ANIM.parent / "_tools/records.py")
records = importlib.util.module_from_spec(spec)
spec.loader.exec_module(records)


def problems():
    """Mistakes in the list itself."""
    data, found = records.moves(), []
    with (ANIM.parent / "exercise-cards/shared/exercises.csv").open(encoding="utf-8-sig", newline="") as file:
        slugs = {row["slug"] for row in csv.DictReader(file)}
    found += [f"{slug} is missing in moves.json" for slug in sorted(slugs - data["exercises"].keys())]
    found += [f"{slug} is not in the catalog" for slug in sorted(data["exercises"].keys() - slugs)]
    for key, move in data["moves"].items():
        if not (records.MOVES.parent / f"{key}.md").is_file():
            found.append(f"the page of the move {key} is missing")
        found += [f"{key}: {body} says {move.get(body)}" for body in records.bodies() if move.get(body) not in data["states"]]
    for slug, needs in data["exercises"].items():
        found += [f"{slug} needs the unknown move {key}" for key in needs["moves"] if key not in data["moves"]]
        found += [f"{slug} needs the unknown skill {key}" for key in needs["also"] if key not in data["film_script"]]
    return found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    wrong = problems()
    if wrong:
        sys.exit("\n".join(wrong))
    data = records.moves()
    names = sys.argv[1:] or sorted(data["exercises"], key=lambda slug: (data["exercises"][slug]["group"], slug))
    if unknown := [slug for slug in names if slug not in data["exercises"]]:
        sys.exit(f"Unknown exercise: {unknown[0]}")
    if not sys.argv[1:]:
        print("Moves")
        for move in data["moves"].values():
            states = {move[body] for body in records.bodies()}
            print(f"  {move['name']}: {', '.join(sorted(data['states'][state] for state in states))}")
    group = None
    for slug in names:
        needs = data["exercises"][slug]
        if needs["group"] != group:
            group = needs["group"]
            print(f"Group {group}" if group else "Group 0, needs nothing new")
        waits = records.moves_problem(slug)
        print(f"  {slug}: {'waits. ' + waits if waits else 'ready to pose'}")


if __name__ == "__main__":
    main()
