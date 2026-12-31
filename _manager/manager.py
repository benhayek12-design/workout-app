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
    from . import steps
    from .core import AIS, Manager, Refused
else:
    import steps
    from core import AIS, Manager, Refused

ROOT = Path(__file__).resolve().parent.parent


def show_json(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def print_status(status):
    for ai, name in AIS.items():
        if ai not in status:
            continue
        plan = status[ai]
        print(f"{name} started {plan['started_today']} jobs today.")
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
        "Working now": {"working", "checking"},
        "Waiting": {"queued", "to_fix", "to_check"},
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
    commands.add_parser("run")
    for name in ("show", "cancel", "retry"):
        commands.add_parser(name).add_argument("id")
    commands.add_parser("history").add_argument("subject")
    for name in ("pause", "resume"):
        commands.add_parser(name).add_argument("id", nargs="?")
    answer = commands.add_parser("answer")
    answer.add_argument("id")
    answer.add_argument("--ben-said", required=True)
    commands.add_parser("demo").add_argument("--keep", action="store_true")
    return cli


def main():
    args = parser().parse_args()
    try:
        if args.command == "demo":
            demo(args.keep)
            return 0
        manager = Manager(ROOT)
        if args.command == "status":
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
            manager.run()
        elif args.command == "answer":
            manager.answer(args.id, args.ben_said)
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
