#!/usr/bin/env python3
"""Stage 4. Approve each card that passes every check. Ben asked for this rule on 2026-12-27.

Run from the workspace folder:  python tools/auto_approve.py
check_cards.py and record_review.py also run it, so nobody has to remember it.

A card is approved when the script finds no problem, and the AI check of its notes and of the card both say pass.
If the card or its notes change later, the approval goes away until they pass again. It never changes a card that Ben approved himself.
"""
import re

from common import CARDS, books, exercises, split_card
from record_review import review

BY = "approved_by: AI check"


def main():
    from check_cards import check_card
    codes = [b["code"] for b in books()]
    for e in exercises():
        path = CARDS / f"{e['slug']}.md"
        if not path.exists():
            continue
        problems, status = check_card(e, codes)
        text = path.read_text(encoding="utf-8-sig")
        automatic = split_card(text)[0].get("approved_by") == "AI check"
        passed = not problems and all(review(e["slug"], s)[0] == "pass" for s in ("notes", "card"))
        if passed and status == "draft":
            text = re.sub(r"(?m)^approved_by:.*\n", "", text)
            text = re.sub(r"(?m)^status:.*$", f"status: approved\n{BY}", text, count=1)
            print(f"{e['name']}: approved, because it passed every check.")
        elif automatic and not passed:
            text = re.sub(r"(?m)^approved_by:.*\n", "", re.sub(r"(?m)^status:.*$", "status: draft", text, count=1))
            print(f"{e['name']}: back to draft, because it does not pass every check now.")
        else:
            continue
        path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
