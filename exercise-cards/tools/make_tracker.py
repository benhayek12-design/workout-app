#!/usr/bin/env python3
"""Update the Exercises tab in ../progress.html. It shows all the exercises and the 8 steps.

Run from the workspace folder:  python tools/make_tracker.py
It changes only the part between the two exercises: marks in progress.html, and tracker.json, the same data for the GitHub update.
The design of the tab is in tools/tracker-template.html.
"""
import datetime
import json
import re

from check_briefs import check_brief
from check_cards import check_card
from check_forms import check as check_form_sheet, details
from common import (ANIMATIONS, APP_DATA, CARDS, MOTION, NOTES, PAGE_MAP, ROOT, books, exercises, open_questions, read_csv,
                    character_ids, section, split_card)
from record_review import fingerprint, records, review

PROGRESS = ROOT.parent / "progress.html"
START, END = "<!-- exercises:start -->", "<!-- exercises:end -->"
BODIES = character_ids()
NAMES = records.NAMES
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
            "same": cell("check", "Needs a check by the other AI company"),
            "fix": cell("fix", "The AI check found a mistake"), "ask": cell("you", "The AI check has a question for you"),
            "pass": cell("done", "AI check passed")}[result]


def pages_step(rows):
    found = [r for r in rows if r["pages"].strip()]
    if not found:
        return cell("part", "No book page found. It needs a web page")
    if any(r["checked"] == "yes" for r in found) and all(r["checked"] == "yes" for r in found):
        return cell("done", "Pages found and checked")
    return cell("part", "Pages found by script. Checked when the notes are written")


def film_step(slug):
    films = [b for b in BODIES if (records.FILMS / slug / f"{b}.mp4").exists()]
    if not films:
        return cell("todo", "Not filmed")
    if len(films) < len(BODIES):
        return cell("part", f"{len(films)} of {len(BODIES)} videos")
    stop = records.can_install(slug, films)
    if not stop:
        return cell("done", "You approved the videos")
    if any("check_clip" in x or "say pass" in x for x in stop):
        return cell("part", "Video checks are incomplete")
    if any("independent check" in x for x in stop):
        return checked(slug, "film") if review(slug, "film")[0] != "pass" else cell("check", "Waiting for the AI check")
    remaining = [NAMES[b] for b in films if b not in records.approved("film", slug)]
    changed = any("after Ben" in x for x in stop)
    return cell("you", ("Changed after you approved it. " if changed else "") + "Review videos for " + ", ".join(remaining))


def pose_step(slug, form_done):
    stages = ANIMATIONS / "stages"
    brief, work = read(stages / "02_brief/output" / f"{slug}.md"), stages / "03_animate/output" / slug
    if (work / "motion.json").exists():
        if not form_done:
            return cell("part", "A pose exists, but it is not compared with the books")
        if records.brief_problem(slug) or records.form_check_problem(slug):
            return cell("part", "Needs an approved brief and a passing form check")
        state = checked(slug, "pose")
        if state["s"] != "done":
            return state
        valid = records.approved("pose", slug)
        if valid == set(BODIES):
            return cell("done", "You approved the pose")
        changed = set(records.approval("pose", slug)) - valid
        return cell("you", "Changed after you approved it, so look again" if changed else "Review the remaining poses")
    if not brief:
        return cell("todo", "Not started")
    if not form_done:
        return cell("part", "A draft plan exists. It waits for the form sheet")
    if not records.brief_problem(slug):
        return cell("part", "Ready to pose")
    state = checked(slug, "brief", check_brief(slug))
    return cell(state["s"] if state["s"] != "done" else "part", "Plan for the pose. " + state["t"])


def shot(path):
    """One preview picture: which character it shows, whether Ben approved it, and a print that changes with the picture."""
    body = path.stem.replace("preview", "").strip("-") or "muscle"
    return {"src": path.relative_to(ROOT.parent).as_posix(), "draft": "/examples/" in path.as_posix(), "body": body,
            "who": NAMES.get(body, body.replace("_", " ")), "ok": "/output/" in path.as_posix() and body in records.approved("pose", path.parent.name),
            "print": records.version(path, path.parent / "motion.json")}


def app_step(card, clips, now, tips):
    """Track exported text and installed clips separately from approval."""
    if not now or not tips:
        return cell("todo", "Pending app data or tips")
    body = split_card(card)[1]
    line = lambda t: " ".join(t.split())
    steps = [line(x) for x in re.findall(r"^\d\. (.+)$", section(body, "Steps"), re.M)]
    words = (bool(card) and tips.get("steps") == steps and tips.get("mistake") == line(section(body, "Mistake"))
             and now.get("description") == line(section(body, "Description")))
    if words and clips == len(BODIES):
        return cell("done", "Words and videos are in the app")
    if words or clips:
        return cell("part", f"Words: {'in the app' if words else 'not sent'}. Videos: {clips} of {len(BODIES)}")
    return cell("todo", "Not sent")


def collect():
    """Build the exercise list in memory. No writes or approval changes."""
    entries = {e["id"]: e for e in json.loads(read(APP_DATA / "exercises.json"))}
    tips = json.loads(read(APP_DATA / "form-tips.json"))
    codes, wanted, out = [b["code"] for b in books()], details(), []
    page_map = read_csv(PAGE_MAP) if PAGE_MAP.exists() else []
    app = ROOT.parent / "app/public"
    for e in exercises():
        slug = e["slug"]
        note, card, form = (read(d / f"{slug}.md") for d in (NOTES, CARDS, MOTION))
        problems, status = check_card(e, codes) if card else ([], "")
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
        if form:
            form_problems, form_state = check_form_sheet(e, codes, wanted.get(slug, []))
            s["form"] = checked(slug, "form", form_problems)
            if not form_problems and form_state != "ready":
                s["form"] = cell("part", "Form sheet is still a draft")
        else:
            form_problems = []
            s["form"] = cell("todo", "Not written")
        s["pose"] = pose_step(slug, s["form"]["s"] == "done")
        s["film"] = film_step(slug)
        entry = entries.get(slug, {})
        clips = sum((app / f"clips/{b}/{slug}.mp4").exists() for b in BODIES)
        s["app"] = app_step(card, clips, entry, tips.get(slug))
        questions = open_questions(note)
        reviews = {}
        for step in records.STEPS:
            result, r = review(slug, step)
            if r:
                who = r.get("reviewer", {})
                reviews[step] = {"result": result, **{k: r[k] for k in ("date", "checked", "fix", "ask")},
                                 **({"by": f"{records.WRITERS[who['ai']]} ({who['model']})"} if who else {})}
        body = split_card(card)[1]
        shots = [p for folder in ("output", "examples") for p in sorted((ANIMATIONS / "stages/03_animate" / folder / slug).glob("preview*.png"), key=lambda p: (len(p.stem) > 7, p.stem))]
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
            "pictures": [f"app/public/{pic}" for pic in entry.get("pictures", []) if (app / pic).is_file()],
            "shots": [shot(p) for p in shots]})
    return out


def main():
    out = collect()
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
