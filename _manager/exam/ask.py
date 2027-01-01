"""Ask one real AI the questions of an exam. It goes through the same doors as a job of the manager: the same program, the same
limits and the same private folder. It starts nothing while that AI is switched off in settings.json."""
import json
import shutil
import sys
import time
from datetime import date, datetime
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "_manager"))
import workers  # noqa: E402
from chats import Board  # noqa: E402
from core import AIS, Refused  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results.md"
PLACE = ROOT / "_manager/.local/exam"   # private, and not in Git
TEXT = {"type": "string"}
TEXTS = {"type": "array", "items": TEXT}


def record(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def rows(**fields):
    return {"type": "array", "items": record(**fields)}


def new_folder(name):
    folder = PLACE / f"{datetime.now():%Y-%m-%d-%H%M%S}-{name}"
    folder.mkdir(parents=True)
    return folder


def ask(ai, folder, current, prompt, schema, pictures=(), files=()):
    """The answer of this AI. current: "check" may only read. "write" may also change the files, in its private copy."""
    manager = Board(ROOT)
    config, limits = manager.settings["workers"][ai], manager.settings["limits"][ai]
    if config.get("connected") is not True:
        raise Refused(f"{AIS[ai]} is switched off. Only Ben's yes switches it on. See _manager/workers.md")
    adapter = workers.adapter(ai)
    binary, plan = adapter.plan(limits["stop_at_percent"])
    if not plan["reason"] and ai == "codex" and not adapter.sandbox_ok(binary):
        plan["reason"] = "Codex could not prove its Windows sandbox"
    if plan["reason"]:
        raise Refused(plan["reason"])
    schema = record(**{**schema["properties"], "files_read": TEXTS, "pictures_seen": TEXTS, "model": TEXT, "usage": record(),
                       **({"files": rows(path=TEXT, text=TEXT)} if files and ai == "claude" else {})})
    (folder / "schema.json").write_text(json.dumps(schema), encoding="utf-8")
    (folder / "prompt.md").write_text(prompt, encoding="utf-8")
    args = adapter.command(binary[0], folder, current, config)
    minutes = manager.settings["max_minutes"][current]
    day = f"{ai}_day_{date.today()}"
    with manager.transaction(create=True) as db:
        if manager._meta(db, day, 0) >= limits["jobs_per_day"]:
            raise Refused(f"{AIS[ai]} reached its limit for today")
        pid, started = workers.start(ai, config["model"], folder, False, minutes * 60)
        manager._set_meta(db, day, manager._meta(db, day, 0) + 1)
    workers.release(pid, [args, binary[1], config["model"], list(pictures), list(files) if ai == "claude" else []])
    while workers.alive(pid, started):
        time.sleep(1)
    if not (folder / "result.json").is_file():
        problem = folder / "problem"
        reason = problem.read_text(encoding="ascii") if problem.is_file() else "failed"
        raise Refused(adapter.PROBLEMS.get(reason, f"{AIS[ai]} stopped: {reason}"))
    return json.loads((folder / "result.json").read_text(encoding="utf-8"))


def tokens(result):
    return sum(result["usage"].get(key, 0) for key in ("input_tokens", "output_tokens"))


def save_result(exam, ai, model, seed, points, passed, wrong, used=0):
    """One row for each exam that an AI took. The newest one is at the bottom."""
    head = ("# Results of the exams\n\nOne row for each exam that an AI took. A script writes it. "
            "[What the exams are](CONTEXT.md).\n\n"
            "| Date | Exam | AI | Model | Questions | Points | Result | What it got wrong | Tokens |\n"
            "|---|---|---|---|---|---|---|---|---|\n")
    text = RESULTS.read_text(encoding="utf-8") if RESULTS.is_file() else head
    clean = " ".join("; ".join(wrong).replace("|", "/").split()) or "nothing"
    row = (f"| {date.today()} | {exam} | {AIS[ai]} | {model} | set {seed} | {points} | "
           f"{'**passed**' if passed else '**not passed**'} | {clean} | {used:,} |\n")
    RESULTS.write_text(text + row, encoding="utf-8", newline="\n")


def remove(folder):
    """Only a folder that this exam made."""
    def writable(function, path, error):
        Path(path).chmod(0o666)
        function(path)
    if PLACE in folder.resolve().parents:
        shutil.rmtree(folder, onexc=writable)
