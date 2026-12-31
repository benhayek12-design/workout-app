#!/usr/bin/env python3
"""Stage 3. Put the words of one approved card in the app's data.

Run from the workspace folder:  python tools/send_to_app.py barbell-row
Changes the description in ../_shared/data/exercises.json, and the steps and mistake in ../_shared/data/form-tips.json.
It keeps the copies in ../app/src/data/ the same. It does not change any percentage.
"""
import json
import re
import sys

from common import APP_COPY, APP_DATA, CARDS, books, find_exercise, records, section, split_card
from check_cards import check_card


def change(name, slug, new):
    """Rewrite one exercise's line and nothing else. Each exercise has one line in these files."""
    path = APP_DATA / name
    lines = path.read_bytes().decode("utf-8").splitlines(keepends=True)
    for i, line in enumerate(lines):
        m = re.match(rf'(\s*(?:"{re.escape(slug)}": )?)(\{{.*\}})(,?\s*)$', line)
        if not m:
            continue
        entry = json.loads(m[2])
        if not (m[1].strip() or entry.get("id") == slug):
            continue
        marks = (",", ":") if '":"' in m[2] or '":[' in m[2] else (", ", ": ")
        entry.update(new)
        lines[i] = m[1] + json.dumps(entry, ensure_ascii=False, separators=marks) + m[3]
        text = "".join(lines)
        json.loads(text)
        path.write_bytes(text.encode("utf-8"))
        if (APP_COPY / name).exists():
            (APP_COPY / name).write_bytes(text.encode("utf-8"))
        return
    sys.exit(f"{slug} is not in {name}, or that file has a new layout. Nothing was changed in it.")


def main():
    if len(sys.argv) != 2:
        sys.exit("Give one exercise, for example: python tools/send_to_app.py barbell-row")
    e = find_exercise(sys.argv[1])
    card = CARDS / f"{e['slug']}.md"
    if not card.exists():
        sys.exit(f"There is no card for {e['name']} yet.")
    problems, _ = check_card(e, [b["code"] for b in books()])
    if not records.card_approved(e["slug"]):
        sys.exit("Stop: this card is not approved, or one of its checks is old.")
    if problems:
        sys.exit("Stop: correct the card first.\n- " + "\n- ".join(problems))
    _, body = split_card(card.read_text(encoding="utf-8-sig"))
    line = lambda t: " ".join(t.split())
    steps = [line(x) for x in re.findall(r"^\d\. (.+)$", section(body, "Steps"), re.M)]
    change("form-tips.json", e["slug"], {"steps": steps, "mistake": line(section(body, "Mistake"))})
    change("exercises.json", e["slug"], {"description": line(section(body, "Description"))})
    print(f"{e['name']}: the words are in the app's data. Now run python _tools/check_data.py from the app's main folder.")


if __name__ == "__main__":
    main()
