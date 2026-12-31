#!/usr/bin/env python3
"""Save the result of one AI check. The rules are in stages/04-check/ai-check.md.
For a brief they are in ../animations/stages/02_brief/ai-check.md. Who may check is in ../AGENTS.md, "Checks and approvals".

Run from the workspace folder:
  python tools/record_review.py incline-curl notes --writer claude --reviewer codex --reviewer-model gpt-6.2-sol --checked "All 15 facts against 5 pages"
  python tools/record_review.py incline-curl card --writer ... --checked "..." --fix "what is wrong" --ask "a question for Ben"

The writer and the reviewer must be two different AI companies. ChatGPT counts as codex.
It keeps the version of each file it depends on. If one of them changes later, the result does not count any more.
The check that was there before goes to stages/04-check/review-history/, so nothing is lost.
"""
import argparse
import datetime
import json
import secrets
import sys
from pathlib import Path

from common import find_exercise

sys.path.append(str(Path(__file__).resolve().parents[2] / "_tools"))
import records  # noqa: E402
from records import REVIEWERS, STEPS, WRITERS, files, fingerprint, review  # noqa: E402,F401


def ai(name):
    name = name.strip().lower()
    return {"chatgpt": "codex", "openai": "codex", "anthropic": "claude"}.get(name, name)


@records.one_at_a_time()
def save(slug, step, result, versions=None):
    """Write the new check. Keep the old one in the history. versions: the files that the checker really saw."""
    records.REVIEWS.mkdir(parents=True, exist_ok=True)
    path = records.REVIEWS / f"{slug}.{step}.json"
    history = records.REVIEWS.parent / "review-history" / f"{slug}.{step}.jsonl"
    seen, old, now = records.stamp(path), records.read(path), records.inputs(slug, step)
    if versions is not None and versions != now:
        changed = min(name for name in {*versions, *now} if versions.get(name) != now.get(name))
        sys.exit(f"Not saved: {changed} changed after the check, so it has to be checked again.")
    # Every check gets its own number, so two equal checks stay two lines and a second try never adds a line again.
    text = json.dumps({"check_id": secrets.token_hex(6), "exercise": slug, "step": step,
                       "date": datetime.date.today().isoformat(), **result, "inputs": now}, indent=2, ensure_ascii=False) + "\n"
    before = json.loads(old) if old else None

    def write():
        if before and before not in records.json_lines(history):
            records.add_line(history, before)
        path.write_text(text, encoding="utf-8", newline="\n")
    records.when_free(write, watch=path, seen=seen)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("exercise")
    a.add_argument("step", choices=STEPS)
    a.add_argument("--writer", required=True, type=ai, choices=list(WRITERS), help="the AI that made this version of the file")
    a.add_argument("--writer-model", default="unknown")
    a.add_argument("--reviewer", required=True, type=ai, choices=REVIEWERS, help="the AI that checked it")
    a.add_argument("--reviewer-model", required=True)
    a.add_argument("--checked", required=True, help="what you compared, in one line")
    a.add_argument("--fix", action="append", default=[])
    a.add_argument("--ask", action="append", default=[])
    a.add_argument("--versions", type=json.loads, help="for the manager: the versions that the checker saw, as JSON")
    x = a.parse_args()
    if not records.different(x.writer, x.reviewer):
        sys.exit(f"Not saved: {WRITERS[x.writer]} made this, so {WRITERS[x.writer]} cannot check it. "
                 "Use the other company's AI. If it is not available, leave the file as waiting for its check.")
    slug = find_exercise(x.exercise)["slug"]
    missing = [name for name, v in records.inputs(slug, x.step).items() if not v]
    if missing:
        sys.exit("There is nothing to check yet. Missing: " + ", ".join(missing))
    if x.step == "film" and not any(p.suffix == ".mp4" for p in files(slug, "film")):
        sys.exit("There is nothing to check yet: no video is filmed.")
    save(slug, x.step, {"writer": {"ai": x.writer, "model": x.writer_model}, "reviewer": {"ai": x.reviewer, "model": x.reviewer_model},
                        "checked": x.checked, "fix": x.fix, "ask": x.ask}, x.versions)
    print(f"{slug} {x.step}: {review(slug, x.step)[0]}")
    import auto_approve
    import make_tracker
    auto_approve.main()
    make_tracker.main()


if __name__ == "__main__":
    main()
