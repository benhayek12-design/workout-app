#!/usr/bin/env python3
"""Update the Exercises tab in ../progress.html and its matching tracker data.

Run from the workspace folder:  python tools/make_tracker.py
It changes only the part between the two exercises: marks in progress.html, and tracker.json, the same data for the GitHub update.
The design of the tab is in tools/tracker-template.html.
"""
import datetime
import json
import re
import sys

from check_briefs import check_brief
from check_cards import check_card
from check_forms import check as check_form_sheet, details
from common import (ANIMATIONS, APP_DATA, CARDS, MOTION, NOTES, PAGE_MAP, ROOT, books, exercises, open_questions, read_csv,
                    character_ids, section, split_card)
from record_review import fingerprint, records, review

PROGRESS = ROOT.parent / "progress.html"
SAVED = ROOT / "tracker.json"
START, END = "<!-- exercises:start -->", "<!-- exercises:end -->"
BODIES = character_ids()
NAMES = records.NAMES
# A step is: done, you (Ben), check (needs an AI check), fix (needs a correction), part, or todo.


def read(path):
    if path.is_file() and (path.stat().st_nlink > 1 or path.resolve() != path.absolute()):
        raise ValueError("The report cannot use linked project files.")
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n") if path.exists() else ""


def public_document(text):
    return records.public_text(text, ROOT.parent, len(text))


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


def change_requested(said):
    return cell("fix", "You asked for a change: " + ", ".join(NAMES[b] for b in BODIES if b in said))


def film_step(slug, said=None):
    if said:
        return change_requested(said)
    films = [b for b in BODIES if (records.FILMS / slug / f"{b}.mp4").exists()]
    if not films:
        return cell("todo", "Not filmed")
    if len(films) < len(BODIES):
        return cell("part", f"{len(films)} of {len(BODIES)} videos")
    stop = records.can_install(slug, films)
    if not stop:
        return cell("done", "You approved the videos")
    if any("still picture" in x for x in stop):
        return cell("part", "A video still is missing")
    if any("check_clip" in x or "say pass" in x for x in stop):
        return cell("part", "Video checks are incomplete")
    if any("independent check" in x for x in stop):
        return checked(slug, "film") if review(slug, "film")[0] != "pass" else cell("check", "Waiting for the AI check")
    remaining = [NAMES[b] for b in films if b not in records.approved("film", slug)]
    changed = any("after Ben" in x for x in stop)
    return cell("you", ("Changed after you approved it. " if changed else "") + "Review videos for " + ", ".join(remaining))


def brief_step(slug, brief, form_done):
    if not brief:
        return cell("todo", "Not started")
    if not records.brief_problem(slug):
        by_ai = "approved_by" in records.header(brief)
        return cell("done", "Approved automatically, because it passed the AI check" if by_ai else "You approved the brief")
    if not form_done:
        return cell("part", "Draft. It waits for the form sheet")
    state = checked(slug, "brief", check_brief(slug))
    return state if state["s"] != "done" else cell("part", "The brief waits for approval")


def pose_step(slug, form_done, brief=None, said=None):
    if said:
        return change_requested(said)
    work = records.POSES / slug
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
    if brief is None:
        brief = brief_step(slug, read(records.BRIEFS / f"{slug}.md"), form_done)
    return cell("todo", "Ready to pose" if brief["s"] == "done" else "Waits for the brief")


def readiness(kind, slug, body):
    problems = records.approval_problems(kind, slug, body)
    why = ". ".join(p[0].upper() + p[1:] for p in problems)
    return {"ready": not problems, "why": records.public_text(why, ROOT.parent, 4000)}


def previews(folder):
    """The still pictures in this folder, Hercules first. The film room makes WebP, and that one counts when both are there."""
    found = {p.stem: p for kind in ("png", "webp") for p in folder.glob(f"preview*.{kind}")}
    return sorted(found.values(), key=lambda p: (len(p.stem) > 7, p.stem))


def shot(path):
    """One preview picture: which character it shows, whether Ben approved it, and a print that changes with the picture."""
    body = path.stem.removeprefix("preview-") if path.stem != "preview" else records.settings()["body"]
    slug = path.parent.name
    draft = not path.is_relative_to(records.POSES)
    current = not draft and body in BODIES and path == records.preview(slug, body)
    moving = records.moving(slug, body)
    if current:
        ready = readiness("pose", slug, body)
    else:
        ready = {"ready": False, "why": "This is an early example" if draft else "This is an extra picture"}
    return {"src": path.relative_to(ROOT.parent).as_posix(), "draft": draft, "body": body,
            "who": NAMES.get(body, body.replace("_", " ")), "ok": current and body in records.approved("pose", slug),
            "print": records.pose_version(slug, body) if current else "", **ready,
            **({"moving": moving.relative_to(ROOT.parent).as_posix()} if current and moving.is_file() else {})}


def films_for(slug):
    folder = records.FILMS / slug
    approved = records.approved("film", slug)
    for body in BODIES:
        video, still = folder / f"{body}.mp4", folder / f"{body}.webp"
        if video.is_file():
            yield {"src": video.relative_to(ROOT.parent).as_posix(),
                   "still": still.relative_to(ROOT.parent).as_posix() if still.is_file() else "",
                   "body": body, "who": NAMES[body], "ok": body in approved,
                   "print": records.film_version(slug, body), **readiness("film", slug, body)}


def ai_name(who):
    company = records.WRITERS.get(who.get("ai"))
    return f"{company} ({who.get('model') or 'unknown'})" if company else "unknown"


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
    history = list(records.json_lines(records.POSES.parents[1] / "approval-history.jsonl"))
    for e in exercises():
        slug = e["slug"]
        if not re.fullmatch(r"[a-z0-9-]+", slug):
            raise ValueError("An exercise name cannot be used as a file name.")
        note, card, form = (read(d / f"{slug}.md") for d in (NOTES, CARDS, MOTION))
        problems, status = check_card(e, codes) if card else ([], "")
        rows = [r for r in page_map if r["id"] == e["id"]]
        s = {"pages": pages_step(rows)}
        s["notes"] = checked(slug, "notes") if note else cell("todo", "Not written")
        s["card"] = checked(slug, "card", problems) if card else cell("todo", "Not written")
        if status == "approved" and records.card_approved(slug):
            s["approve"] = cell("done", "Approved automatically, because it passed the AI check" if "approved_by" in split_card(card)[0] else "You approved it")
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
        form_done = s["form"]["s"] == "done"
        brief = read(records.BRIEFS / f"{slug}.md")
        s["brief"] = brief_step(slug, brief, form_done)
        said = {step: records.declined(step, slug, history) for step in ("pose", "film")}
        s["pose"] = pose_step(slug, form_done, s["brief"], said["pose"])
        s["film"] = film_step(slug, said["film"])
        entry = entries.get(slug, {})
        clips = [b for b in BODIES if (app / f"clips/{b}/{slug}.mp4").is_file()]
        s["app"] = app_step(card, len(clips), entry, tips.get(slug))
        questions = open_questions(note)
        reviews = {}
        for step in records.STEPS:
            result, r = review(slug, step)
            if r:
                info = {"result": result, **{k: r[k] for k in ("date", "checked", "fix", "ask")}}
                for source, key in (("reviewer", "by"), ("writer", "writer")):
                    if r.get(source):
                        info[key] = ai_name(r[source])
                reviews[step] = records.public_text(info, ROOT.parent, 4000)
        body = split_card(card)[1]
        shots = [p for folder in ("output", "examples") for p in previews(ANIMATIONS / "stages/03_animate" / folder / slug)]
        if any(p.is_relative_to(records.POSES) for p in shots):
            shots = [p for p in shots if p.is_relative_to(records.POSES)]
        if any(p.startswith("this wording is copied from a book:") for p in problems):
            card = ""  # Do not publish the same passage in the card itself.
        out.append({
            "id": int(e["id"]), "slug": slug, "name": e["name"], "gear": e["equipment"], "form": e["form"],
            "muscles": [e["main"], e["works_hard"], e["helps"]], "group": e["main"].split(";")[0].rsplit(" ", 1)[0],
            "steps": s, "questions": records.public_text(questions, ROOT.parent, 4000), "reviews": reviews,
            "problems": records.public_text(problems + form_problems, ROOT.parent, 4000),
            "note": public_document(note), "sheet": public_document(form),
            "print": fingerprint(slug, "card") if card else "",
            "card": card and records.public_text({"text": section(body, "Description"),
                                                  "steps": re.findall(r"^\d\. (.+)$", section(body, "Steps"), re.M),
                                                  "mistake": section(body, "Mistake"), "sources": section(body, "Sources")},
                                                 ROOT.parent, 4000),
            "pages": [[r["book"], r["pages"]] for r in rows if r["pages"].strip()],
            "pictures": [f"app/public/{pic}" for pic in entry.get("pictures", [])
                         if re.fullmatch(r"[\w./ -]+", pic) and not pic.startswith("/") and ".." not in pic.split("/")
                         and (app / pic).is_file()],
            "shots": [shot(p) for p in shots], "brief": public_document(brief), "films": list(films_for(slug)), "clips": clips,
            "said": records.public_text(said, ROOT.parent, 4000)})
    return out


def stages():
    return [{"id": p.name, "line": records.public_text(records.first_line(p / "output/check.md"), ROOT.parent, 4000)}
            for p in sorted((ROOT.parent / "stages").glob("[0-9][0-9]_*")) if p.is_dir()]


def activity(rows):
    events = []
    saved_checks = set()

    def add(date, area, slug, step, kind, who, result, text, points):
        events.append(dict(date=date or "unknown", area=area, slug=slug, step=step, kind=kind,
                           who=who, result=result, text=text, points=points))

    def checked_key(slug, step, date, who, text):
        return slug, step, (date or "")[:10], who, records.public_text(text, ROOT.parent)

    for row in rows:
        for step, r in row["reviews"].items():
            saved_checks.add(checked_key(row["slug"], step, r["date"], r.get("by", "unknown"), r["checked"]))

    for path in sorted((records.CHECKS / "review-history").glob("*.jsonl")):
        if "." not in path.stem:
            continue
        slug, step = path.stem.rsplit(".", 1)
        current = json.loads(read(records.REVIEWS / f"{path.stem}.json") or "{}")
        seen = []
        for r in records.json_lines(path):
            if r == current or r in seen:
                continue
            seen.append(r)
            points = r.get("fix", []) + r.get("ask", [])
            result = "fix" if r.get("fix") else "ask" if r.get("ask") else "pass"
            who = ai_name(r.get("reviewer", {}))
            add(r.get("date"), "cards" if step in ("notes", "card", "form") else "animations", slug, step,
                "check", who, result, r.get("checked", ""), points)
            saved_checks.add(checked_key(slug, step, r.get("date"), who, r.get("checked", "")))

    for r in records.json_lines(records.POSES.parents[1] / "approval-history.jsonl"):
        for key, result in (("approved", "approved"), ("not_approved", "not approved")):
            points = [NAMES.get(b, "unknown") + (f": {value['why']}" if isinstance(value, dict) and value.get("why") else "")
                      for b, value in r.get(key, {}).items()]
            if points:
                add(r.get("date"), "animations", r.get("exercise", ""), r.get("kind", ""), "approval", "Ben",
                    result, r.get("ben_said", ""), points)

    manager = ROOT.parent / "_manager"
    states = {"to_check": "done", "to_fix": "fix", "ben": "ask", "stuck": "failed"}
    for path in sorted((manager / "handovers").glob("*.jsonl")):
        for r in records.json_lines(path):
            if r.get("result") == "to_check" and r.get("role") != "write":
                continue  # A checker can be sent back because the inputs changed.
            result = states.get(r.get("result"), r.get("result"))
            if result not in {"pass", "fix", "ask", "done", "blocked", "failed"}:
                continue
            kind = "check" if r.get("role") == "check" else "work"
            summary = r.get("summary", "")
            if isinstance(summary, list):
                summary = "\n".join(summary)
            who = ai_name(r)
            slug, step = r.get("subject", ""), r.get("step", "")
            if kind == "check" and r.get("result") != "failed":
                if checked_key(slug, step, r.get("time"), who, summary) in saved_checks:
                    continue
                if result == "done" or (result == "ask" and not r.get("question")):
                    result = "pass"
            points = r.get("findings", []) + r.get("remaining", [])
            if r.get("question"):
                points.append(r["question"])
            add(r.get("time"), r.get("workspace", "app"), slug, step, kind, who, result, summary, points)
    for r in records.json_lines(manager / "decisions.jsonl"):
        step = r.get("step", "")
        area = "cards" if step in ("notes", "card", "form") else "animations" if step in ("brief", "pose", "film") else "app"
        add(r.get("date"), area, r.get("subject", ""), step, "decision", "Ben", "done",
            r.get("ben_said", ""), [r["question"]] if r.get("question") else [])

    def time_key(event):
        try:
            return datetime.datetime.fromisoformat(event["date"]).astimezone(datetime.timezone.utc)
        except (ValueError, TypeError, OSError, OverflowError):
            return datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)

    return records.public_text(sorted(reversed(events), key=time_key, reverse=True), ROOT.parent, 4000)


def made_now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def collect_report():
    rows = collect()
    sources = {b["code"]: [public_document(b["title"]), b["file"] if re.fullmatch(r"[\w .-]+\.pdf", b["file"]) else ""]
               for b in books()}
    return {"made": made_now(), "books": sources,
            "list": rows, "stages": stages(), "activity": activity(rows)}


def collect_data(manager=None):
    snapshot = None
    if (ROOT.parent / "_manager/dashboard.py").is_file():
        if str(ROOT.parent) not in sys.path:
            sys.path.append(str(ROOT.parent))
        try:
            from _manager.dashboard import manager_snapshot
            snapshot = manager_snapshot(ROOT.parent, manager)
        except ImportError:
            pass
    return {**collect_report(), "manager": snapshot}


def saved_data():
    try:
        data = json.loads(read(SAVED))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def matches(saved, live):
    return all(saved.get(key) == live[key] for key in ("list", "stages", "activity"))


@records.one_at_a_time()
def main(data=None):
    data = collect_data() if data is None else data
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    part = (ROOT / "tools/tracker-template.html").read_text(encoding="utf-8").replace("/*DATA*/", text)
    seen, seen_saved = records.stamp(PROGRESS), records.stamp(SAVED)
    page = PROGRESS.read_bytes().decode("utf-8")
    if page.count(START) != 1 or page.count(END) != 1:
        raise SystemExit("progress.html does not have the two exercises: marks, so nothing was changed in it.")
    page = page.replace("\r\n", "\n") if (crlf := "\r\n" in page) else page
    new = page[:page.index(START) + len(START)] + "\n" + part + page[page.index(END):]
    page = (new.replace("\n", "\r\n") if crlf else new).encode("utf-8")
    records.when_free(lambda: PROGRESS.write_bytes(page), watch=PROGRESS, seen=seen)
    records.when_free(lambda: SAVED.write_text(text + "\n", encoding="utf-8", newline="\n"), watch=SAVED, seen=seen_saved)


if __name__ == "__main__":
    main()
    print("Tracker: the Exercises tab in progress.html is up to date.")
