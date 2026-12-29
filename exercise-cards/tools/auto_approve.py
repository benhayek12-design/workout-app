#!/usr/bin/env python3
"""Stage 4. Approve each card and each animation brief that passes every check. Ben asked for this rule for cards on 2026-12-27,
and for briefs on 2026-12-28.

Run from the workspace folder:  python tools/auto_approve.py
check_cards.py and record_review.py also run it, so nobody has to remember it.

A card is approved when the script finds no problem, and the AI check of its notes and of the card both say pass.
A brief is approved when the script finds no problem, and the AI check of its form sheet and of the brief both say pass.
A check counts only when a different AI company made it. See ../AGENTS.md, "Checks and approvals".
If one of those files changes later, the approval goes away until they pass again. It never changes a file that Ben approved himself.
It never approves a pose or a video. Only Ben does that.
"""
import re

from common import BRIEFS, CARDS, books, exercises, split_card
from record_review import review

BY = "approved_by: AI check"


def settle(path, name, passed, waiting):
    """Write or remove one automatic approval. `waiting` is the status of a file that is finished but not approved."""
    text = path.read_text(encoding="utf-8-sig")
    front = split_card(text)[0]
    if passed and front.get("status") == waiting:
        text = re.sub(r"(?m)^approved_by:.*\n", "", text)
        text = re.sub(r"(?m)^status:.*$", f"status: approved\n{BY}", text, count=1)
        print(f"{name}: approved, because it passed every check.")
    elif front.get("approved_by") == "AI check" and not passed:
        text = re.sub(r"(?m)^approved_by:.*\n", "", re.sub(r"(?m)^status:.*$", f"status: {waiting}", text, count=1))
        print(f"{name}: back to {waiting}, because it does not pass every check now.")
    else:
        return
    path.write_text(text, encoding="utf-8", newline="\n")


def main():
    from check_briefs import check_brief
    from check_cards import check_card
    codes = [b["code"] for b in books()]
    passes = lambda slug, *steps: all(review(slug, s)[0] == "pass" for s in steps)
    for e in exercises():
        slug = e["slug"]
        card, brief = CARDS / f"{slug}.md", BRIEFS / f"{slug}.md"
        if card.exists():
            settle(card, e["name"], not check_card(e, codes)[0] and passes(slug, "notes", "card"), "draft")
        if brief.exists():
            settle(brief, f"{e['name']}, brief", not check_brief(slug) and passes(slug, "form", "brief"), "ready")


if __name__ == "__main__":
    main()
