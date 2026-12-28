#!/usr/bin/env python3
"""Update the Exercises tab in ../progress.html. It shows all the exercises and the 8 steps.

Run from the workspace folder:  python tools/make_tracker.py
It changes only the part between the two exercises: marks in progress.html, and tracker.json, the same data for the GitHub update.
The design of the tab is in tools/tracker-template.html.
"""
import datetime
import json
import re

from check_cards import check_card
from check_forms import check as check_form_sheet, details
from common import (ANIMATIONS, APP_COPY, APP_DATA, CARDS, MOTION, NOTES, PAGE_MAP, ROOT, books, exercises, open_questions, read_csv,
                    section, split_card)
from record_review import fingerprint, review

PROGRESS = ROOT.parent / "progress.html"
START, END = "<!-- exercises:start -->", "<!-- exercises:end -->"
BODIES = ["muscle", "david", "female", "gym_girl"]
# A step is: done, you (Ben), check (needs an AI check), fix (needs a correction), part, or todo.


def read(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n") if path.exists() else ""


def cell(state, text):
    return {"s": state, "t": text}


def checked(slug, step, problems=()):
    """The state of a file that an AI wrote: script problems first, then the AI check."""
    if problems:
        return cell("fix", "The script found a problem")
    result = review(slug, step)[0]
    return {"none": cell("check", "Waiting for the AI check"), "old": cell("check", "Changed since its check, so check again"),
            "fix": cell("fix", "The AI check found a mistake"), "ask": cell("you", "The AI check has a question for you"),
            "pass": cell("done", "AI check passed")}[result]


def pages_step(rows):
    found = [r for r in rows if r["pages"].strip()]
    if not found:
        return cell("part", "No book page found. It needs a web page")
    if any(r["checked"] == "yes" for r in found) and all(r["checked"] == "yes" for r in found):
        return cell("done", "Pages found and checked")
    return cell("part", "Pages found by script. Checked when the notes are written")


def pose_step(slug, form_done):
    stages = ANIMATIONS / "stages"
    brief, work = read(stages / "02_brief/output" / f"{slug}.md"), stages / "03_animate/output" / slug
    if (work / "motion.json").exists():
        if not form_done:
            return cell("part", "A pose exists, but it is not compared with the books")
        state = checked(slug, "pose")
        if state["s"] != "done":
            return state
        return cell("done", "You approved the pose") if (work / "approved.md").exists() else cell("you", "Look at the pose")
    if not brief:
        return cell("todo", "Not started")
    if not form_done:
        return cell("part", "A draft plan exists. It waits for the form sheet")
    return cell("part", "Ready to pose") if "status: approved" in brief else cell("you", "Look at the plan for the pose")


def app_step(slug, card, clips):
    """Compare the card with the words that the app has now."""
    tips, exs = (json.loads(read(APP_DATA / n)) for n in ("form-tips.json", "exercises.json"))
    now = next((e for e in exs if e["id"] == slug), {})
    body = split_card(card)[1]
    line = lambda t: " ".join(t.split())
    steps = [line(x) for x in re.findall(r"^\d\. (.+)$", section(body, "Steps"), re.M)]
    words = bool(card) and tips.get(slug, {}).get("steps") == steps and now.get("description") == line(section(body, "Description"))
    if words and clips == len(BODIES):
        return cell("done", "Words and videos are in the app")
    if words or clips:
        return cell("part", f"Words: {'in the app' if words else 'not sent'}. Videos: {clips} of {len(BODIES)}")
    return cell("todo", "Not sent")


def main():
    codes, wanted, out = [b["code"] for b in books()], details(), []
    page_map = read_csv(PAGE_MAP) if PAGE_MAP.exists() else []
    app = ROOT.parent / "app/public"
    for e in exercises():
        slug = e["slug"]
        note, card, form = (read(d / f"{slug}.md") for d in (NOTES, CARDS, MOTION))
        problems, status = check_card(e, codes) if card else ([], "")
        form_problems = check_form_sheet(e, codes, wanted.get(slug, []))[0] if form else []
        rows = [r for r in page_map if r["id"] == e["id"]]
        s = {"pages": pages_step(rows)}
        s["notes"] = checked(slug, "notes") if note else cell("todo", "Not written")
        s["card"] = checked(slug, "card", problems) if card else cell("todo", "Not written")
        if status == "approved":
            s["approve"] = cell("done", "Approved automatically, because it passed the AI check" if split_card(card)[0].get("approved_by") else "You approved it")
        elif card and s["notes"]["s"] in ("done", "you") and s["card"]["s"] in ("done", "you"):
            s["approve"] = cell("you", "It has a question for you")
        else:
            s["approve"] = cell("todo", "Waits for the AI checks" if card else "No card yet")
        s["form"] = checked(slug, "form", form_problems) if form else cell("todo", "Not written")
        s["pose"] = pose_step(slug, s["form"]["s"] == "done")
        films = [b for b in BODIES if (ANIMATIONS / f"stages/04_render/output/{slug}/{b}.mp4").exists()]
        watched = (ANIMATIONS / f"stages/04_render/output/{slug}/approved.md").exists()
        s["film"] = (cell("todo", "Not filmed") if not films else cell("part", f"{len(films)} of {len(BODIES)} videos") if len(films) < len(BODIES)
                     else cell("done", "You approved the videos") if watched else cell("you", "Watch the 4 videos"))
        s["app"] = app_step(slug, card, sum((app / f"clips/{b}/{slug}.mp4").exists() for b in BODIES))
        questions = open_questions(note)
        reviews = {}
        for step in ("notes", "card", "form", "pose"):
            result, r = review(slug, step)
            if r:
                reviews[step] = {"result": result, **{k: r[k] for k in ("date", "checked", "fix", "ask")}}
        body = split_card(card)[1]
        shots = [p for folder in ("output", "examples") for p in sorted((ANIMATIONS / "stages/03_animate" / folder / slug).glob("preview*.png"))]
        if any("/output/" in p.as_posix() for p in shots):
            shots = [p for p in shots if "/output/" in p.as_posix()]
        out.append({
            "id": int(e["id"]), "slug": slug, "name": e["name"], "gear": e["equipment"], "form": e["form"],
            "muscles": [e["main"], e["works_hard"], e["helps"]], "group": e["main"].split(";")[0].rsplit(" ", 1)[0],
            "steps": s, "questions": questions, "reviews": reviews, "problems": problems + form_problems, "note": note, "sheet": form,
            "print": fingerprint(slug, "card") if card else "",
            "card": card and {"text": section(body, "Description"), "steps": re.findall(r"^\d\. (.+)$", section(body, "Steps"), re.M),
                              "mistake": section(body, "Mistake"), "sources": section(body, "Sources")},
            "pages": [[r["book"], r["pages"]] for r in rows if r["pages"].strip()],
            "pictures": [f"app/public/pictures/{slug}-{w}.webp" for w in ("start", "end") if (app / f"pictures/{slug}-{w}.webp").exists()],
            "shots": [{"src": p.relative_to(ROOT.parent).as_posix(), "draft": "/examples/" in p.as_posix(),
                       "who": p.stem.replace("preview", "").strip("-").replace("_", " ") or "muscle"} for p in shots]})
    data = {"made": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "books": {b["code"]: [b["title"], b["file"]] for b in books()}, "list": out}
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (ROOT / "tracker.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    part = (ROOT / "tools/tracker-template.html").read_text(encoding="utf-8").replace("/*DATA*/", text)
    page = PROGRESS.read_bytes().decode("utf-8")
    if page.count(START) != 1 or page.count(END) != 1:
        raise SystemExit("progress.html does not have the two exercises: marks, so nothing was changed in it.")
    page = page.replace("\r\n", "\n") if (crlf := "\r\n" in page) else page
    new = page[:page.index(START) + len(START)] + "\n" + part + page[page.index(END):]
    PROGRESS.write_bytes((new.replace("\n", "\r\n") if crlf else new).encode("utf-8"))
    print("Tracker: the Exercises tab in progress.html is up to date.")


if __name__ == "__main__":
    main()
