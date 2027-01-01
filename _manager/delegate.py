"""Opens a Codex chat for one job that Ben chose, waits for its answer, and hands the work in.

The chat uses Ben's ChatGPT plan through the program of the ChatGPT app on this computer, so he sees it in his app too.
It works in the project folder, like a chat that he opens himself. No folder is locked for it: what it may change stands on
its card and in job-card.md, and the manager compares the files afterwards. The manager takes the job and hands it in.

A first version. It never ran. See open-chats.md.
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

if __package__:
    from . import codex_worker, steps, usage, workers
    from .core import ACTIVE, AIS, CLOSED, Refused, now, result_schema, role, worker_ai
else:
    import codex_worker
    import steps
    import usage
    import workers
    from core import ACTIVE, AIS, CLOSED, Refused, now, result_schema, role, worker_ai

OWN = ("sandbox_workspace_write", "project_doc", "shell_environment", "web_search")   # a chat reads AGENTS.md, a worker does not
TRIES = 3   # so often the chat may correct what the manager does not accept
GONE = "The chat stopped in the middle, for example after a restart of the computer. Its half-done files are still there"


class Stopped(Exception):
    """The chat ended without an answer. The text says why."""


class Chat:
    """One Codex chat, over the line-by-line protocol of the program (codex app-server)."""

    def __init__(self, command, version, root, temp, log):
        path = [Path(sys.executable).parent, *(Path(found).parent for name in ("git", "ffmpeg") if (found := shutil.which(name)))]
        system = codex_worker.environment()
        self.process = codex_worker.launch(command, version, root, subprocess.DEVNULL, {
            "PATH": os.pathsep.join([*map(str, path), system["PATH"]]), "TEMP": str(temp), "TMP": str(temp),
            "GIT_CONFIG_PARAMETERS": "'safe.directory=*'", "PYTHONDONTWRITEBYTECODE": "1"})   # the chat is another Windows user
        self.log, self.number, self.thread, self.spent, self.late = log, 0, "", {}, False
        self.call("initialize", {"clientInfo": {"name": "workout_manager", "version": "1"}})
        self.send({"method": "initialized", "params": {}})

    def send(self, message):
        try:
            self.process.stdin.write(json.dumps(message).encode() + b"\n")
            self.process.stdin.flush()
        except OSError as exc:
            raise Stopped("The Codex program stopped") from exc

    def note(self, text):
        """Only what kind of thing happened, never what was said. A chat can read private files."""
        with self.log.open("a", encoding="utf-8") as stream:
            print(now(), text, file=stream)

    def read(self):
        for line in self.process.stdout:
            message = json.loads(line)
            method, params = message.get("method", ""), message.get("params") or {}
            if method and "id" in message:   # it asks for a right that it does not have
                self.send({"id": message["id"], "error": {"code": -32601, "message": "Nobody is here to allow this"}})
                self.note(f"asked for {method}, refused")
            elif method == "thread/tokenUsage/updated" and params["threadId"] == self.thread:
                total = params["tokenUsage"]["total"]
                self.spent = {"input_tokens": total["inputTokens"], "cached_input_tokens": total["cachedInputTokens"],
                              "output_tokens": total["outputTokens"]}
            elif method == "item/completed":
                self.note(params["item"]["type"])
            return message
        raise Stopped("The time is over" if self.late else "The Codex program stopped")

    def call(self, method, params):
        self.number += 1
        number = self.number
        self.send({"method": method, "params": params, "id": number})
        while True:
            message = self.read()
            if message.get("id") == number and "method" not in message:
                if "error" in message:
                    raise Stopped(f"Codex refused {method}: {message['error'].get('message', '')[:300]}")
                return message["result"]

    def open(self, root, config, title, writes, thread=""):
        about = {"cwd": str(root), "model": config["model"], "approvalPolicy": "never",
                 "sandbox": "workspace-write" if writes else "read-only"}   # the normal modes of Codex. A checker only reports
        if thread:
            self.thread = self.call("thread/resume", dict(about, threadId=thread))["thread"]["id"]
        else:
            self.thread = self.call("thread/start", dict(about, ephemeral=False))["thread"]["id"]
            self.call("thread/name/set", {"threadId": self.thread, "name": title})
        return self.thread

    def ask(self, text, pictures, schema, effort):
        """One question, and the last words of the answer."""
        items = [{"type": "text", "text": text}, *({"type": "localImage", "path": str(path)} for path in pictures)]
        turn = self.call("turn/start", {"threadId": self.thread, "input": items, "effort": effort, "outputSchema": schema})["turn"]["id"]
        words = ""
        while True:
            message = self.read()
            params = message.get("params") or {}
            if params.get("threadId") != self.thread:   # a helper of this chat
                continue
            if message.get("method") == "item/completed" and params["item"]["type"] == "agentMessage":
                words = params["item"]["text"]
            elif message.get("method") == "turn/completed" and params["turn"]["id"] == turn:
                if params["turn"]["status"] != "completed":
                    error = json.dumps(params["turn"].get("error") or {})
                    raise Stopped("The ChatGPT plan is used up for now" if codex_worker.error_code(error) == "limit"
                                  else f"Codex did not finish: {params['turn']['status']}")
                return words

    def limit(self, seconds):
        def stop():
            self.late = True
            self.process.kill()
        timer = threading.Timer(seconds, stop)
        timer.daemon = True
        timer.start()
        return timer

    def close(self):
        self.process.kill()
        self.process.wait()
        for stream in (self.process.stdin, self.process.stdout):
            try:
                stream.close()
            except OSError:
                pass


def command(prefix, job):
    kept = [setting for setting in codex_worker.CONFIG if not setting.startswith(OWN)]
    kept += [f'web_search="{"live" if role(job) == "write" else "disabled"}"', 'shell_environment_policy.inherit="all"']
    return [*prefix, "app-server", "--stdio", "--strict-config",
            *(word for name in codex_worker.DISABLED for word in ("--disable", name)),
            *(word for setting in kept for word in ("-c", setting))]


def schema(board, job):
    """The report of a worker, without what the manager knows itself, and with the changes outside the job."""
    form = result_schema(role(job), job["step"], board.records.bodies() if job["step"] == "pose" else ())
    for key in ("model", "usage", "remaining", "next"):
        form["properties"].pop(key, None)
    if role(job) == "write":
        text = {"type": "string"}
        form["properties"]["also"] = {"type": "array", "items": {"type": "object", "properties": {"file": text, "why": text},
                                                                "required": ["file", "why"], "additionalProperties": False}}
    form["required"] = list(form["properties"])
    return form


def question(job):
    """Only where to start. The instructions stand in the files."""
    return (f"The manager took {job['id']} for you. Your card is _manager/jobs/{job['id']}.md. "
            "Follow _manager/job-card.md, the part “When the manager opened your chat”.")


def pictures(board, job, folder):
    """The checker sees the pictures of its card. Codex reads PNG and JPG, so a WebP gets a copy."""
    found = []
    for name in board.reading(job)[1] if role(job) == "check" else ():
        if (board.root / name).is_file():
            found.append(board.root / name if Path(name).suffix.lower() in {".png", ".jpg", ".jpeg"}
                         else codex_worker.picture(folder, name, len(found), board.root))
    return found


def lost(board):
    """An opened chat whose program is gone gives its job back."""
    with board.reader() as db:
        rows = [] if db is None else [job for job in board._jobs(db) if job["state"] in ACTIVE and (job.get("chat") or {}).get("pid")]
    for job in rows:
        if not workers.alive(job["chat"]["pid"], job["chat"]["pid_started"]):
            board.give_back(job["id"], GONE)


def may_open(board, id):
    """The job, or Refused with the reason."""
    job = board.show(id)
    ai = worker_ai(job)
    if ai != "codex":
        raise Refused(f"{id} is for {AIS[ai]} now. Open a {AIS[ai]} chat in the app and tell it: take {id}")
    with board.reader() as db:
        jobs = {row["id"]: row for row in board._jobs(db)}
        chosen, reasons = board._next(db, ai, board._git_changes(), id)
        brake = board._brake(db)
    if chosen is None:
        raise Refused("\n".join(reasons))
    if brake:
        raise Refused(brake)
    opened = [row for row in jobs.values() if row["state"] in ACTIVE and (row.get("chat") or {}).get("pid")]
    if len(opened) >= board.settings["max_workers"]:
        raise Refused(f"{len(opened)} opened chats work already. Wait until one is finished")
    scripts = [row["id"] for row in opened if row["worker_role"] == "write" and row["step"] in steps.KINDS]
    if role(job) == "write" and job["step"] in steps.KINDS and scripts:
        raise Refused(f"{scripts[0]} is still being made, and both may change the same scripts. Open {id} after it")
    return job


def hand_in(board, job, chat, config, answer):
    """Give the answer of the chat to the manager. Refused when something about it is wrong."""
    try:
        report = json.loads(answer)
        also = {entry["file"].replace("\\", "/"): entry["why"] for entry in report.pop("also", [])}
        result = report.pop("result")
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise Refused("The answer was not the JSON that the manager can read") from exc
    if result == "blocked":
        raise Stopped("It could not go on: " + (" ".join(report.get("findings") or report.get("ask") or []) or report.get("checked", "") or "no reason given"))
    return board.hand_in(job["id"], result, config["model"], also, usage=used(job, chat), **report)


def used(job, chat):
    """Only the tokens since this job began, also when an older chat went on."""
    total, before = usage.from_report(chat.spent), (job.get("chat") or {}).get("before", {})
    return usage.to_report({kind: max(0, total[kind] - before.get(kind, 0)) for kind in usage.KINDS})


def open_chat(board, id, say=print):
    """Open the chat, wait until it is finished, and give back the new state of the job."""
    lost(board)
    job = may_open(board, id)
    config = board.settings["workers"]["codex"]
    binary = codex_worker.program()
    if not codex_worker.sandbox_ok(binary):
        raise Refused(codex_worker.PROBLEMS["sandbox"])
    codex_worker.contain()   # Windows ends the chat together with this program, so none goes on alone
    board.book("codex", f"a chat for {id}")
    old = job.get("thread", "") if role(job) == "write" and job.get("unfinished") else ""
    board.take("codex", id, {"pid": os.getpid(), "pid_started": workers.process_started(os.getpid())})
    job, chat = board.show(id), None
    folder = board.local / "chats" / f"{id}-{job['attempt']}"
    temp = folder / "temp"
    temp.mkdir(parents=True, exist_ok=True)
    try:
        chat = Chat(command(binary[0], job), binary[1], board.root, temp, folder / "log.txt")
        timer = chat.limit(board.settings["chat_minutes"]["check" if role(job) == "check" else "write"] * 60)
        title = f"{id} · {board._title(job)}"
        try:
            thread = chat.open(board.root, config, title, role(job) == "write", old)
        except Stopped:
            if not old:
                raise
            thread = chat.open(board.root, config, title, role(job) == "write")   # the old chat is gone. A new one reads the card
        ledger = usage.Ledger(board.root).update()
        ledger.name(thread, "codex", title)
        ledger.save()
        board.chat_is(id, thread, ledger.total(thread) if old else {})
        job = board.show(id)
        say(f"{id}: {'the Codex chat goes on' if old else 'opened a Codex chat'}, “{title}”.")
        text, shown = question(job), pictures(board, job, folder)
        for left in reversed(range(TRIES)):
            answer = chat.ask(text, shown, schema(board, job), config["effort"])
            try:
                state = hand_in(board, job, chat, config, answer)
                break
            except Refused as exc:
                if not left:
                    raise Stopped(f"The manager could not take the work. {exc}") from exc
                chat.note("the manager sent it back")
                text, shown = f"The manager could not take this:\n{exc}\n\nCorrect it, and answer with the whole JSON again.", []
        timer.cancel()
        say(f"{id}: {len(AIS) and state.replace('_', ' ')}. It used {usage.weigh(usage.from_report(used(job, chat))):,} units.")
        return state
    except (Stopped, Refused, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        if board.show(id)["state"] in ACTIVE:
            board.give_back(id, f"{exc or type(exc).__name__}", used(job, chat) if chat else {})
        raise Refused(f"{id}: the chat ended without a result. {exc or type(exc).__name__}") from exc
    finally:
        if chat:
            chat.close()
        shutil.rmtree(temp, ignore_errors=True)


def open_items(board):
    """What Ben can choose from: {"ready": jobs with a number, "ben": what only he can do, "waiting": how many, "more": texts to add}."""
    lost(board)
    status = board.status(private=True)
    with board.reader() as db:
        jobs = {} if db is None else {job["id"]: job for job in board._jobs(db)}
        changes = board._git_changes()
        why = {id: board._why(db, job, jobs, changes, chat=True) for id, job in jobs.items() if job["state"] in usage_states(job)}
    average = {}
    for row in usage.report(board)["jobs"]:
        for ai, counts in row["ais"].items():
            average.setdefault((ai, row["step"]), []).append(counts["units"])
    first = {"to_check": 0, "to_fix": 1, "queued": 2}
    ready = sorted((id for id, text in why.items() if not text), key=lambda id: (jobs[id]["rank"], first[jobs[id]["state"]]))
    follow = lambda id: [board._title(other) for other in jobs.values() if other["state"] not in CLOSED and id in other["needs"]]
    def row(number, id):
        job = jobs[id]
        ai = worker_ai(job)
        seen = average.get((ai, job["step"]), [])
        return {"number": number, "id": id, "title": board._title(job), "ai": ai, "next": {"to_check": "check", "to_fix": "correct"}.get(job["state"], "make"),
                "units": sum(seen) // len(seen) if seen else None, "opens": follow(id), "goes_on": bool(job.get("unfinished"))}
    return {"ready": [row(number, id) for number, id in enumerate(ready, 1)],
            "working": [{"id": id, "title": board._title(job), "ai": worker_ai(job), "since": job["started"]} for id, job in jobs.items() if job["state"] in ACTIVE],
            "ben": [{"id": id, "title": board._title(job), "what": board._state(job, "")[1]} for id, job in jobs.items()
                    if job["state"] in {"ben", "stuck"} or job["paused"]],
            "waiting": sum(bool(text) and not jobs[id]["paused"] for id, text in why.items()),
            "more": [entry for entry in status["exercises"]["next"] if entry["state"] == "write"],
            "brake": status["brake"], "paused": status["paused"]}


def usage_states(job):
    return {"queued", "to_check", "to_fix"}
