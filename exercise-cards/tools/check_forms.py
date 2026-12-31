#!/usr/bin/env python3
"""Stage 5. Check every form sheet, and show how far its animation is.

Run from the workspace folder:  python tools/check_forms.py
It writes stages/05-animations/output/check.md and refreshes the tracker. With --look it only prints and changes no file.
"""
import re
import sys

from pathlib import Path

from common import ANIMATIONS, CARDS, MOTION, SHARED, character_ids, books, exercises, section, split_card

sys.path.append(str(Path(__file__).resolve().parents[2] / "_tools"))
import records  # noqa: E402

MOMENTS = ["Start", "Way up", "Top", "Way down"]


def table(text):
    rows = [[c.strip() for c in x.strip().strip("|").split("|")] for x in text.split("\n") if x.strip().startswith("|")]
    return {r[0]: r[1:] for r in rows[2:]}


def details():
    out = {}
    for row in table(section((SHARED / "form-details.md").read_text(encoding="utf-8-sig").replace("# Form details", "## Form details", 1),
                             "Form details that Ben wants in the animations")).items():
        out.setdefault(row[0], []).append(row[1][1])
    return out


def read(path):
    return path.read_text(encoding="utf-8-sig") if path.exists() else ""


def animation(slug):
    """What ../animations/ has for this exercise."""
    if not ANIMATIONS.exists():
        return "the animations folder is not here"
    stages = ANIMATIONS / "stages"
    brief, work = read(stages / "02_brief/output" / f"{slug}.md"), stages / "03_animate/output" / slug
    if not brief:
        return "no brief yet"
    if "## Form from the books" not in brief or "Not checked against the books yet" in brief:
        return "the brief does not have the book form yet"
    if records.brief_problem(slug):
        return "the brief waits for its AI check"
    if not (work / "motion.json").exists():
        return "ready to pose"
    if records.form_check_problem(slug):
        return "posed, but not checked against the book form"
    if records.approved("pose", slug) != set(character_ids()):
        return "matches the book form, and waits for Ben"
    films = len(list((stages / "04_render/output" / slug).glob("*.mp4")))
    return f"matches the book form. Filmed: {films}"


def check(e, codes, wanted):
    front, body = split_card(read(MOTION / f"{e['slug']}.md"))
    bad = [f"{k} is '{front.get(k, '')}', but the list says '{e[k]}'" for k in ("id", "slug", "name") if front.get(k, "") != e[k]]
    if split_card(read(CARDS / f"{e['slug']}.md"))[0].get("status") != "approved":
        bad.append("the card is not approved yet, so finish stages 2 to 4 first")
    moments = table(section(body, "Positions"))
    for m in MOMENTS:
        cells = moments.get(m, [])
        if len(cells) < 3 or not all(cells[:2]):
            bad.append(f"the position '{m}' is not complete")
        elif not any(re.search(rf"\b{re.escape(c)} p\. [1-9]", cells[2]) for c in codes) and "http" not in cells[2]:
            bad.append(f"the position '{m}' needs a book page or a web link")
    bad += [f"'{n}' is empty" for n in ("Must see", "Must not see") if not re.search(r"^- \S", section(body, n), re.M)]
    see = section(body, "Must see").lower()
    bad += [f"'Must see' needs this detail, in the same words: {d}" for d in wanted if d.lower().rstrip(".") not in see]
    if front.get("status") not in ("draft", "ready"):
        bad.append("status must be draft or ready")
    if bad and front.get("status") == "ready":
        bad.append("the status is ready, but there are problems, so change it to draft")
    return bad, front.get("status", "")


def main():
    codes, wanted = [b["code"] for b in books()], details()
    fails, rows, ready = [], [], 0
    for e in exercises():
        state = "to do"
        if (MOTION / f"{e['slug']}.md").exists():
            bad, status = check(e, codes, wanted.get(e["slug"], []))
            state = "needs a fix" if bad else status
            ready += state == "ready"
            if bad:
                fails.append(f"## {e['id']}. {e['name']}\n\n" + "\n".join(f"- {x}" for x in bad) + "\n")
        rows.append(f"| {e['id']} | {e['name']} | {state} | {animation(e['slug'])} |")
    first = "pass" if not fails else f"fail: {len(fails)} to fix"
    summary = f"Form sheets ready: {ready} of {len(rows)}. Validation covers existing sheets only."
    if "--look" not in sys.argv:
        MOTION.mkdir(parents=True, exist_ok=True)
        (MOTION / "check.md").write_text(
            f"{first}\n\n# Form check\n\n{summary}\n\n" + ("\n".join(fails) or "No problems found.\n")
            + "\n## All exercises\n\n| No. | Exercise | Form sheet | Animation |\n|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"{summary}\nCheck: {first}.")
    for f in fails:
        print("\n" + f.strip())
    if "--look" not in sys.argv:
        import make_tracker
        make_tracker.main()
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
