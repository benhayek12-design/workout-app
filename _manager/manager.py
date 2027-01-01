"""Commands for the workout app manager."""
import sys

sys.dont_write_bytecode = True

import argparse
import json
import shutil
import sqlite3
import stat
import tempfile
from datetime import datetime
from pathlib import Path

if __package__:
    from . import delegate, steps, usage
    from .chats import Board
    from .core import AIS, OUTCOMES, READY, Manager, Refused, role, worker_ai
else:
    import delegate
    import steps
    import usage
    from chats import Board
    from core import AIS, OUTCOMES, READY, Manager, Refused, role, worker_ai

ROOT = Path(__file__).resolve().parent.parent


def show_json(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def print_status(status):
    for ai, name in AIS.items():
        if ai not in status:
            continue
        plan = status[ai]
        print(f"{name} had {plan['started_today']} of {plan['most_today']} starts today.")
        for used, reset in plan.get("windows", []):
            reading = "usage unknown" if used is None else f"{used}% used"
            when = "unknown" if reset is None else f"{datetime.fromtimestamp(reset):%Y-%m-%d %H:%M}"
            print(f"Last {name} reading {reading}. Resets {when}.")
        if plan.get("until"):
            print(f"{name} waits until {datetime.fromtimestamp(plan['until']):%Y-%m-%d %H:%M}.")
        if plan.get("reason"):
            print(plan["reason"])
    jobs = status["jobs"]
    if not jobs:
        print("There are no jobs yet.")
    else:
        print(f"Jobs done today: {status['done_today']}.")
        if all(job["state"] in {"done", "cancelled"} for job in jobs):
            print("All jobs are finished.")
    if status["paused"]:
        print("Everything is paused.")
    sections = {
        "Working now": {"working", "filming", "checking"},
        "Waiting": {"queued", "to_film", "to_fix", "to_check"},
        "Waiting for Ben": {"ben"},
        "Stuck": {"stuck"},
    }
    for label, states in sections.items():
        rows = [job for job in jobs if job["state"] in states]
        if rows:
            print(label)
        for job in rows:
            line = f"  {job['id']} {job['subject']} {job['step']}"
            detail = job["why_not"] or job["reason"] or job["ai"] or job["state"]
            print(f"{line}. {detail}")
    upcoming = status["exercises"]["next"]
    if upcoming:
        print("What comes next")
        words = {"write": "to make", "check": "needs the check by the other AI",
                 "fix": "needs a correction", "ask": "waits for Ben"}
        for entry in upcoming:
            print(f"  {entry['slug']} {entry['step']}. {words[entry['state']]}")
    else:
        print("There are no unfinished exercises.")


def print_score(score):
    """Two small tables: what each AI made, and what it found as the checker."""
    def table(title, rows, heads, cells):
        print(title)
        lines = [heads, *([AIS[ai], step, *cells(row)] for (ai, step), row in sorted(rows.items(), key=lambda item: item[0][::-1]))]
        wide = [max(len(str(line[n])) for line in lines) for n in range(len(heads))]
        for line in lines:
            print("  " + "  ".join(str(cell).ljust(size) for cell, size in zip(line, wide)).rstrip())

    def tokens(row):
        return f"{row['tokens'] // row['counted']:,}" if row["counted"] else "not known"

    table("What each AI made", score["made"], ["AI", "kind", "jobs", "right at once", "checks for each job", "Ben said no", "tokens for each job"],
          lambda row: [row["jobs"], row["at_once"], f"{row['checks'] / row['jobs']:.1f}" if row["jobs"] else "-", row["ben_no"], tokens(row)])
    table("What each AI found as the checker", score["checked"], ["AI", "kind", "jobs", "faults found", "Ben said no after its pass", "tokens for each job"],
          lambda row: [row["jobs"], row["faults"], row["ben_no"], tokens(row)])
    print("With fewer than ten jobs of one kind, the difference can be chance. Chats before January 1, 2027 did not write down their tokens.")


def print_items(items):
    """The list for Ben, in simple English. He says the numbers."""
    name = {"claude": "Claude", "codex": "ChatGPT"}
    if items["paused"]:
        print("Everything is paused.")
    print("You can start now" if items["ready"] else "Nothing can start right now.")
    for row in items["ready"]:
        then = f" Then this can go on: {', '.join(row['opens'])}." if row["opens"] else ""
        print(f"  {row['number']}. {row['title']}. {name[row['ai']]} {row['next']}.{then} [{row['id']}]")
    if items["working"]:
        print("Working now")
        for row in items["working"]:
            print(f"  {row['title']}. {name[row['ai']]}. [{row['id']}]")
    if items["ben"]:
        print("Only you can do this")
        for row in items["ben"]:
            print(f"  {row['title']}. {row['what'].rstrip('.')}. [{row['id']}]")
    if items["waiting"]:
        print(f"{sum(items['waiting'].values())} more jobs wait. Most often: {next(iter(items['waiting']))}.")
    if items["more"]:
        print(f"The texts of {len(items['more'])} or more exercises can be added: plan --until brief --next 3")


def print_usage(report, most=10):
    """The newest days, jobs and chats. One unit is one new word part that the AI reads. What it writes counts five times."""
    def line(title, row):
        print(f"  {title}: " + ", ".join(f"{AIS[ai]} {row[ai]['units']:,}" for ai in AIS if ai in row))

    print("By day, in units")
    for row in report["days"][-most:][::-1]:
        line(row["day"], row)
    print("By job")
    for row in report["jobs"][:most]:
        if row["ais"]:
            line(f"{row['job']} {row['subject']}", row["ais"])
    print("By chat")
    for row in report["chats"][:most]:
        print(f"  {row['title']}: {AIS[row['ai']]} {row['units']:,}")


def remove_readonly(function, path, error):
    if not isinstance(error, PermissionError) or Path(path).is_symlink():
        raise error
    Path(path).chmod(stat.S_IWRITE)
    function(path)


def demo(keep):
    if not (ROOT / "_manager/pretend.py").is_file():
        raise Refused("The pretend worker is missing")
    if __package__:
        from . import pretend
    else:
        import pretend
    folder = Path(tempfile.mkdtemp(prefix="workout-manager-"))
    try:
        pretend.build(folder)
        slugs = steps.batches(folder)[:4]
        scenarios = {
            f"{slugs[0]}.pose.check": ["fix", "pass"],
            f"{slugs[1]}.pose.write": ["crash", "ok"],
            f"{slugs[2]}.pose.check": ["ask"],
        }
        (folder / "pretend.json").write_text(json.dumps(scenarios), encoding="utf-8")
        manager = Manager(folder, pretend=True)
        plan = manager.plan(slugs, "pose", request="Demo")
        for id in plan["added"]:
            job = manager.show(id)
            print(f"Added {id} {job['subject']} {job['step']}.")
        manager.run()
        timeline = [event for slug in slugs for event in manager.history(slug)]
        for event in sorted(timeline, key=lambda row: row["time"]):
            print(f"{event['job']} {event['role']} ended in {event['result']}.")
        print_status(manager.status())
    finally:
        if keep:
            print(f"Demo folder: {folder}")
        else:
            shutil.rmtree(folder, onexc=remove_readonly)
    print("Exit state: 0.")


STATE_WORDS = {"to_check": "handed in. Now the other company checks it.", "to_fix": "the faults go back to the writer.",
               "queued": "free again.", "ben": "now Ben looks, or answers.", "stuck": "stopped. Tell Ben.",
               "done": "done.", "cancelled": "cancelled."}


def after_that(manager, ai):
    """Every report ends with the next free job, so a chat can keep going."""
    free = manager.free(ai)
    if free:
        return f"Next free job for {AIS[ai]}: {free}. Take it with: python -B _manager/manager.py take --ai {ai}"
    return f"There is no other free job for {AIS[ai]} right now."


def outside(items):
    """["FILE=why"] -> {"FILE": "why"}"""
    also = dict(item.split("=", 1) if "=" in item else (item, "") for item in items)
    if any(not why.strip() for why in also.values()):
        raise Refused("Write --also as FILE=why")
    return also


def form_answers(lines, bodies):
    """["1: yes yes no yes"] -> [{"question": 1, "muscle": "yes", ...}]"""
    found = []
    for line in lines:
        words = line.replace(":", " ").replace(",", " ").lower().split()
        if len(words) != len(bodies) + 1 or not words[0].isdigit() or set(words[1:]) - {"yes", "no"}:
            raise Refused(f'Write each answer like "1: {" ".join(["yes"] * len(bodies))}", in the order {", ".join(bodies)}')
        found.append({"question": int(words[0]), **dict(zip(bodies, words[1:]))})
    return found


def tell(manager, last):
    """One line for each job that started or ended, for the person who watches."""
    for id in dict.fromkeys(last["finished"] + last["started"]):
        job = manager.show(id)
        about = job["reason"] or {"working": f"{AIS[job['writer']]} writes", "checking": f"{AIS[job['reviewer']]} checks",
                                  "filming": "the film room works"}.get(job["state"], job["state"].replace("_", " "))
        print(f"{datetime.now():%H:%M} {id} {job['subject']} {job['step']}: {about}", flush=True)


def parser():
    cli = argparse.ArgumentParser(description="Manage workout app jobs.")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("status").add_argument("--json", action="store_true")
    plan = commands.add_parser("plan")
    plan.add_argument("--until", required=True)
    choice = plan.add_mutually_exclusive_group(required=True)
    choice.add_argument("--exercises", nargs="+")
    choice.add_argument("--next", type=int)
    plan.add_argument("--writer", choices=["claude", "codex"])
    plan.add_argument("--characters", nargs="+")
    plan.add_argument("--again", action="store_true")
    commands.add_parser("add").add_argument("file", type=Path)
    go = commands.add_parser("run", help="start every free job that a worker or the film room can do")
    go.add_argument("--keep-going", action="store_true",
                    help="stay, wait for plan resets and for Ben, and start the next free job. Stop it with Ctrl+C or pause")
    for name in ("show", "cancel"):
        commands.add_parser(name).add_argument("id")
    again = commands.add_parser("retry", help="let a stopped job go on. When it failed again and again, only with Ben's words")
    again.add_argument("id")
    again.add_argument("--ben-said")
    book = commands.add_parser("book", help="before a chat starts the other AI itself: count that start, or hear that it may not")
    book.add_argument("--ai", required=True, choices=list(AIS))
    book.add_argument("--why", required=True)
    commands.add_parser("history").add_argument("subject")
    for name in ("pause", "resume"):
        commands.add_parser(name).add_argument("id", nargs="?")
    answer = commands.add_parser("answer")
    answer.add_argument("id")
    answer.add_argument("--ben-said", required=True)
    word = answer.add_mutually_exclusive_group()
    word.add_argument("--yes", action="store_true")
    word.add_argument("--no", action="store_true")
    commands.add_parser("items", help="the numbered list for Ben: what he can start, and what only he can do").add_argument("--json", action="store_true")
    commands.add_parser("open", help="open a fresh chat for this job. ChatGPT: it waits until the chat is finished. Claude: "
                                     "it says what the session tool of the app needs").add_argument("id")
    commands.add_parser("usage", help="how much each day, job and chat used").add_argument("--json", action="store_true")
    take = commands.add_parser("take", help="for a chat: take the next free job, or this one")
    take.add_argument("id", nargs="?")
    take.add_argument("--ai", required=True, choices=list(AIS))
    commands.add_parser("card", help="show the card of one job").add_argument("id")
    hand = commands.add_parser("hand-in", help="for a chat: hand in the job that it took")
    hand.add_argument("id")
    hand.add_argument("--model", required=True)
    hand.add_argument("--result", required=True, choices=sorted(OUTCOMES["write"] | OUTCOMES["check"]))
    for name, about in (("did", "what changed"), ("tested", "what you tested"), ("unsure", "what you are not sure about"),
                        ("source", "a page or a book that you used"), ("fix", "one fault that you found"),
                        ("ask", "one question for Ben"), ("also", "FILE=why, for a change outside the job")):
        hand.add_argument(f"--{name}", action="append", default=[], help=about)
    hand.add_argument("--checked", default="", help="what you compared")
    hand.add_argument("--question", default="", help="the question that only Ben can answer")
    hand.add_argument("--answer", action="append", default=[], help='for the check of a pose: "1: yes yes no yes", once for each question')
    back = commands.add_parser("give-back", help="for a chat: give a job back that it cannot finish")
    back.add_argument("id")
    back.add_argument("--why", required=True)
    back.add_argument("--also", action="append", default=[], help="FILE=why, for a change outside the job")
    commands.add_parser("score", help="how well each AI does each kind of job").add_argument("--json", action="store_true")
    commands.add_parser("publish", help="write the table and the cards again")
    commands.add_parser("demo").add_argument("--keep", action="store_true")
    return cli


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = parser().parse_args()
    try:
        if args.command == "demo":
            demo(args.keep)
            return 0
        manager = Board(ROOT)
        if args.command == "take":
            print(manager.card(manager.take(args.ai, args.id)))
        elif args.command == "card":
            print(manager.card(args.id))
        elif args.command == "hand-in":
            also = outside(args.also)
            job = manager.show(args.id)
            report = ({"checked": args.checked, "fix": args.fix, "ask": args.ask, "answers": form_answers(args.answer, manager.records.bodies())}
                      if role(job) == "check" else
                      {"done": args.did, "checks": args.tested, "findings": args.unsure, "sources": args.source,
                       "question": args.question})
            state = manager.hand_in(args.id, args.result, args.model, also, **report)
            print(f"{args.id}: {STATE_WORDS[state]}")
            print(after_that(manager, worker_ai(job)))
        elif args.command == "items":
            items = delegate.open_items(manager)
            show_json(items) if args.json else print_items(items)
        elif args.command == "usage":
            report = usage.report(manager)
            show_json(report) if args.json else print_usage(report)
        elif args.command == "open":
            if about := delegate.for_claude(manager, args.id):
                print("Claude is next. Open the chat with the tool start_session of ccd_session, with exactly this:")
                show_json(about)
            else:
                state = delegate.open_chat(manager, args.id, say=lambda text: print(text, flush=True))
                print(f"{args.id}: {STATE_WORDS[state]}")
        elif args.command == "give-back":
            state = manager.give_back(args.id, args.why, also=outside(args.also))
            print(f"{args.id} is free again." if state in READY else f"{args.id}: {STATE_WORDS[state]}")
        elif args.command == "score":
            score = manager.score()
            show_json({kind: [dict(ai=ai, step=step, **row) for (ai, step), row in rows.items()] for kind, rows in score.items()}) if args.json else print_score(score)
        elif args.command == "publish":
            manager.publish()
        elif args.command == "status":
            (show_json if args.json else print_status)(manager.status(private=True))
        elif args.command == "plan":
            if args.next is not None and args.next < 1:
                raise Refused("Use a positive number for --next")
            slugs = args.exercises or manager.next_exercises(args.until, args.next, again=args.again)
            result = manager.plan(slugs, args.until, args.writer, args.characters, again=args.again)
            for id in result["added"]:
                print(f"Added {id}.")
            for note in result["notes"]:
                print(note)
            if not result["added"] and not result["notes"]:
                print("There are no jobs to add.")
        elif args.command == "add":
            print(manager.add(json.loads(args.file.read_text(encoding="utf-8-sig"))))
        elif args.command == "show":
            show_json(manager.show(args.id))
        elif args.command == "history":
            show_json(manager.history(args.subject))
        elif args.command == "run":
            manager.run(keep=args.keep_going, say=lambda last: tell(manager, last))
        elif args.command == "retry":
            manager.retry(args.id, args.ben_said)
        elif args.command == "book":
            started, most = manager.book(args.ai, args.why)
            print(f"Counted. This is start {started} of {most} for {AIS[args.ai]} today.")
        elif args.command == "answer":
            manager.answer(args.id, args.ben_said, True if args.yes else False if args.no else None)
        else:
            getattr(manager, args.command)(args.id)
    except sqlite3.Error as exc:
        print(f"Could not use the manager database. {exc}", file=sys.stderr)
        return 1
    except (Refused, OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
