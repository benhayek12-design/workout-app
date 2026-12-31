#!/usr/bin/env python3
"""Stage 4. Check every card, and collect the questions for the trainer.

Run from the workspace folder:  python tools/check_cards.py
Applies automatic approvals before validation. For read-only status run python -B tools/status.py.
Writes check.md, questions.md, progress.md and numbers.md to stages/04-check/output/.
"""
import json
import re
import sys
from pathlib import Path

from common import (APP_DATA, CARDS, CHECK, NO_HEADER, NOTES, PAGES, books, exercises, muscles, open_questions, section,
                    split_card, words)

sys.path.append(str(Path(__file__).resolve().parents[2] / "_tools"))
import records  # noqa: E402

SAME_WORDS = 8          # this many words in a row, the same as a book, counts as copying
DESCRIPTION_LIMIT = 25  # words
STEP_LIMIT = 30         # words


def copied(text, source):
    a, b = words(text), words(source)
    runs = {tuple(b[i:i + SAME_WORDS]) for i in range(len(b) - SAME_WORDS + 1)}
    for i in range(len(a) - SAME_WORDS + 1):
        if tuple(a[i:i + SAME_WORDS]) in runs:
            return " ".join(a[i:i + SAME_WORDS])
    return ""


def check_card(e, codes):
    front, body = split_card((CARDS / f"{e['slug']}.md").read_text(encoding="utf-8-sig"))
    # Go on when the header is wrong. The tracker is public, so copied wording must always be found.
    problems = [] if front else [NO_HEADER]
    for key in ("id", "slug", "name", "equipment", "form") if front else ():
        if front.get(key, "") != e[key]:
            problems.append(f"{key} is '{front.get(key, '')}', but the list says '{e[key]}'")
    for key in ("main", "works_hard", "helps") if front else ():
        got = front.get(key, "")
        if muscles(got) != muscles(e[key]) or (got.lower() in ("", "none")) != (not e[key]):
            problems.append(f"{key} is '{got}', but the list says '{e[key] or 'none'}'")
    desc, steps, mistake = (section(body, x) for x in ("Description", "Steps", "Mistake"))
    n = len(desc.split())
    if not n:
        problems.append("the description is missing")
    elif n > DESCRIPTION_LIMIT:
        problems.append(f"the description has {n} words, and the limit is {DESCRIPTION_LIMIT}")
    listed = re.findall(r"^\d\. (.+)$", steps, re.M)
    if len(listed) != 3:
        problems.append(f"there are {len(listed)} steps, and the app needs exactly 3")
    problems += [f"step {i} has more than {STEP_LIMIT} words" for i, s in enumerate(listed, 1) if len(s.split()) > STEP_LIMIT]
    if not mistake or mistake.startswith("- ") or "\n" in mistake:
        problems.append("the mistake must be one paragraph, with no list")
    src = section(body, "Sources")
    if not any(re.search(rf"\b{re.escape(c)} p\. \d", src) for c in codes) and "http" not in src:
        problems.append("Sources needs a book code and page (nsca-technique p. 120) or a web link")
    if "\u2014" in body:
        problems.append("the card has an em dash")
    pages = PAGES / f"{e['slug']}.txt"
    if pages.exists():
        same = copied("\n".join((desc, steps, mistake)), pages.read_text(encoding="utf-8"))
        if same:
            problems.append(f"this wording is copied from a book: '{same}'")
    if front and front.get("status") not in ("draft", "approved"):
        problems.append("status must be draft or approved")
    return problems, front.get("status", "")


def numbers(exs):
    """List the percentages that are different in the app. The app keeps its own until Ben decides."""
    if not (APP_DATA / "exercises.json").exists():
        return None
    load = lambda name: json.loads((APP_DATA / name).read_text(encoding="utf-8"))
    names = {m["id"]: m["name"] for m in load("muscles.json")}
    app = {e["id"]: {names[k]: v for k, v in e["worked"].items() if k != "outer_quads"} for e in load("exercises.json")}
    rows, count = [], 0
    for e in exs:
        ours, theirs = muscles(";".join((e["main"], e["works_hard"], e["helps"]))), app.get(e["slug"], {})
        diff = [m for m in {**ours, **theirs} if ours.get(m) != theirs.get(m)]
        count += bool(diff)
        rows += [f"| {e['id']} | {e['name']} | {m} | {ours.get(m, 'none')} | {theirs.get(m, 'none')} |" for m in diff]
    save(
        "numbers.md", f"# Percentages that are different in the app\n\n{count} of {len(exs)} exercises are different. "
        "Ours come from the trainer review. Ben decides which ones the app uses.\n\n"
        "| No. | Exercise | Muscle | Ours | App |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    return count


def save(name, text):
    path = CHECK / name
    records.when_free(lambda: path.write_text(text, encoding="utf-8"), watch=path)


def save_report(fails):
    """check.md is public, so it never repeats words from a book. The screen shows them."""
    first = "pass" if not fails else f"fail: {len(fails)} to fix"
    text = "\n".join(records.public_text(f, records.ROOT, 4000) for f in fails) or "No problems found.\n"
    save("check.md", f"{first}\n\n# Card check\n\n{text}")
    return first


@records.one_at_a_time()
def main():
    import auto_approve
    auto_approve.main()
    exs, codes = exercises(), [b["code"] for b in books()]
    CHECK.mkdir(parents=True, exist_ok=True)
    fails, questions, table = [], [], []
    done = {"notes": 0, "card": 0, "approved": 0}
    for e in exs:
        note = NOTES / f"{e['slug']}.md"
        state = "to do"
        if note.exists():
            state = "notes done"
            done["notes"] += 1
            lines = ["- " + q for q in open_questions(note.read_text(encoding="utf-8-sig"))]
            if lines:
                questions.append(f"## {e['id']}. {e['name']}\n\n" + "\n".join(lines) + "\n\nYour decision:\n")
        if (CARDS / f"{e['slug']}.md").exists():
            problems, status = check_card(e, codes)
            done["card"] += 1
            if problems:
                state = "card needs a fix"
                fails.append(f"## {e['id']}. {e['name']}\n\n" + "\n".join(f"- {p}" for p in problems) + "\n")
            else:
                approved = status == "approved" and records.card_approved(e["slug"])
                state = "approved" if approved else "draft awaiting review"
                done["approved"] += approved
        table.append(f"| {e['id']} | {e['name']} | {e['main'].rsplit(' ', 1)[0]} | {state} |")
    known = {e["slug"] for e in exs}
    for p in sorted(CARDS.glob("*.md")):
        if p.stem not in known:
            fails.append(f"## {p.name}\n\n- this file name does not match a slug in shared/exercises.csv\n")
    first = save_report(fails)
    save(
        "questions.md", "# Questions for you or the trainer\n\nThe books and our list do not agree on these muscles.\n\n"
        + ("\n".join(questions) or "None yet.\n"))
    total = len(exs)
    summary = (f"Notes: {done['notes']} of {total}. Cards: {done['card']} of {total}. "
               f"Approved: {done['approved']} of {total}.")
    save(
        "progress.md", f"# Progress\n\n{summary}\n\n| No. | Exercise | Main muscle | State |\n|---|---|---|---|\n"
        + "\n".join(table) + "\n")
    print(summary)
    print(f"Check: {first}. Questions: {len(questions)}.")
    different = numbers(exs)
    if different is not None:
        print(f"Exercises with percentages that are different in the app: {different}. See numbers.md.")
    for f in fails:
        print("\n" + f.strip())
    import make_tracker
    make_tracker.main()
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
