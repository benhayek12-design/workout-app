"""Opens a Codex chat for one job that Ben chose, waits for its answer, and hands the work in.

The chat uses Ben's ChatGPT plan through the program of the ChatGPT app on this computer, so he sees it in his app too.
It works in the project folder, like a chat that he opens himself. No folder is locked for it: what it may change stands on
its card and in job-card.md, and the manager compares the files afterwards. The manager takes the job and hands it in.
Claude jobs go another way: only the Claude app can open a Claude Code chat, so for_claude says what the manager chat tells it.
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
    from .chats import PICTURES
    from .core import ACTIVE, CLOSED, READY, Refused, now, result_schema, role, worker_ai
else:
    import codex_worker
    import steps
    import usage
    import workers
    from chats import PICTURES
    from core import ACTIVE, CLOSED, READY, Refused, now, result_schema, role, worker_ai

OWN = ("sandbox_workspace_write", "project_doc", "shell_environment", "web_search")   # a chat reads AGENTS.md, a worker does not
TRIES = 3   # so often the chat may correct what the manager does not accept
GONE = "The chat stopped in the middle, for example after a restart of the computer. Its half-done files are still there"


class Stopped(Exception):
    """The chat ended without an answer. The text says why."""


class Waits(Stopped):
    """The chat works, but it cannot go on now. This is no crash."""


class Chat:
    """One Codex chat, over the line-by-line protocol of the program (codex app-server)."""

    def __init__(self, command, version, root, temp, log):
        path = [Path(sys.executable).parent, *(Path(found).parent for name in ("git", "ffmpeg") if (found := shutil.which(name)))]
        system = codex_worker.environment()
        self.process = codex_worker.launch(command, version, root, subprocess.DEVNULL, {
            "PATH": os.pathsep.join([*map(str, path), system["PATH"]]), "TEMP": str(temp), "TMP": str(temp),
            "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": root.as_posix(),   # the chat is another Windows user
            "PYTHONDONTWRITEBYTECODE": "1"})
        self.log, self.number, self.thread, self.spent, self.late, self.timer = log, 0, "", {}, False, None
        self.who = (self.process.pid, workers.process_started(self.process.pid))

    def start(self):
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
                    if codex_worker.error_code(error) == "limit":
                        raise Waits("The ChatGPT plan is used up for now")
                    raise Stopped(f"Codex did not finish: {params['turn']['status']}")
                return words

    def limit(self, seconds):
        def stop():
            self.late = True
            self.process.kill()
        self.timer = threading.Timer(max(0, seconds), stop)
        self.timer.daemon = True
        self.timer.start()

    def close(self):
        """Windows ends the commands of the chat together with its program. So nothing writes any more after this."""
        if self.timer:
            self.timer.cancel()
        self.process.kill()
        self.process.wait()
        for stream in (self.process.stdin, self.process.stdout):
            try:
                stream.close()
            except OSError:
                pass


def command(prefix, job):
    kept = [setting for setting in codex_worker.CONFIG if not setting.startswith(OWN)]
    kept += [f'web_search="{"disabled" if role(job) == "check" else "live"}"', 'shell_environment_policy.inherit="all"']
    return [*prefix, "app-server", "--stdio", "--strict-config",
            *(word for name in codex_worker.DISABLED for word in ("--disable", name)),
            *(word for setting in kept for word in ("-c", setting))]


def schema(board, job):
    """The report of a worker, without what the manager knows itself, and with the changes outside the job."""
    current = "check" if role(job) == "check" else "write"   # a chat starts the film room itself, and reports like a writer
    form = result_schema(current, job["step"], board.records.bodies() if job["step"] == "pose" else ())
    for key in ("model", "usage", "remaining", "next"):
        form["properties"].pop(key, None)
    if current == "write":
        text = {"type": "string"}
        form["properties"]["also"] = {"type": "array", "items": {"type": "object", "properties": {"file": text, "why": text},
                                                                "required": ["file", "why"], "additionalProperties": False}}
    form["required"] = list(form["properties"])
    return form


def question(job):
    """Only where to start. The instructions stand in the files."""
    return (f"The manager took {job['id']} for you. Your card is _manager/jobs/{job['id']}.md. "
            "Follow _manager/job-card.md, the part “When the manager opened your chat”.")


def needed(board, job):
    """(files, pictures) that a checker has to open before its pass counts: everything that this check is about, as for a worker
    in the background. Nobody can read a video, so sheets with its pictures take its place."""
    if role(job) != "check":
        return [], []
    names = set(job["base"]) | (set(board.records.inputs(job["subject"], job["step"])) if job["step"] in steps.NEEDS else set())
    names = {name for name in names if not name.endswith(".mp4") and (board.root / name).is_file()}
    shown = {name for name in names if Path(name).suffix.lower() in PICTURES}
    sheets = board._sheets(job, board.root) if job["step"] in {"pose", "film"} else []
    return sorted(names - shown), sorted(shown) + sheets


def not_opened(job, report, wanted):
    """What a pass left out of its two lists. A fault or a question counts also when the checker did not read everything."""
    left = []
    for key, names in zip(("files_read", "pictures_seen"), wanted):
        listed = {name.replace("\\", "/").removeprefix("./") for name in report.get(key, [])}
        left += [f"  {key}: {name}" for name in names if name not in listed]
    return left


def pictures(board, names, folder):
    """Codex reads PNG and JPG, so a WebP gets a copy as PNG."""
    found = []
    for name in names:
        if Path(name).suffix.lower() != ".webp":
            found.append(board.root / name)
            continue
        copy = folder / "project" / name   # the place where codex_worker looks for it
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(board.root / name, copy)
        found.append(codex_worker.picture(folder, name, len(found)))
    return found


def opened(job):
    """Does a chat that this program opened work on the job? A chat that Ben or the Claude app opened has no process here."""
    return job["state"] in ACTIVE and bool(job.get("chat")) and bool(job["pid"])


def lost(board):
    """An opened chat whose program is gone gives its job back."""
    with board.reader() as db:
        rows = [] if db is None else [job for job in board._jobs(db) if opened(job)]
    for job in rows:
        if not workers.alive(job["pid"], job["pid_started"]):
            try:
                board.give_back(job["id"], GONE, attempt=job["attempt"])
            except Refused:
                pass   # another program did it in the same moment, or another chat has the job already


def look_again(board):
    """What changed since the last look: a chat that is gone, and Ben's answers. An approved pose lets its video start.
    When the private list is missing, for example on a new computer, the open jobs come back from the public one."""
    board._open()
    lost(board)

    def states():
        with board.reader() as db:
            return {job["id"]: job["state"] for job in board._jobs(db)}

    before = states()
    board._look_again([])
    if states() != before:
        board.publish()


def may_open(board, id):
    """Which AI is next, or Refused with the reason. take asks all of it once more, because much can happen until then."""
    ai = worker_ai(board.show(id))
    with board.reader() as db:
        chosen, reasons = board._next(db, ai, board._git_changes(), id)
        reason = "\n".join(reasons) if chosen is None else board.crowded(db, chosen)
    if reason:
        raise Refused(reason)
    return ai


def hand_in(board, job, chat, config, answer, wanted, declared):
    """Give the answer of the chat to the manager. Refused when something about it is wrong.
    declared: collects the changes outside the job, so they are not lost when the job goes back."""
    try:
        report = json.loads(answer)
        also = {entry["file"].replace("\\", "/"): entry["why"] for entry in report.pop("also", [])}
        result = report.pop("result")
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise Refused("The answer was not the JSON that the manager can read") from exc
    declared.update(also)
    if result == "blocked":
        reason = " ".join(report.get("findings") or report.get("ask") or []) or report.get("checked", "") or "no reason given"
        raise Waits(f"It could not go on: {reason}")
    if result == "pass" and (left := not_opened(job, report, wanted)):
        raise Refused("\n".join(["A pass needs all of these. Open each one now, and then list it. Did you open it already? Then only list it. "
                                 "If you cannot open one, answer blocked:", *left]))
    return board.hand_in(job["id"], result, config["model"], also, attempt=job["attempt"], usage=used(job, chat), **report)


def used(job, chat):
    """Only the tokens since this job began, also when an older chat went on."""
    total, before = usage.from_report(chat.spent), (job.get("chat") or {}).get("before") or {}
    return usage.to_report({kind: max(0, total[kind] - before.get(kind, 0)) for kind in usage.KINDS})


def open_chat(board, id, say=print):
    """Open the chat, wait until it is finished, and give back the new state of the job."""
    look_again(board)
    if may_open(board, id) != "codex":
        raise Refused(f"{id} is for Claude now")
    config = board.settings["workers"]["codex"]
    binary = codex_worker.program()
    if not codex_worker.sandbox_ok(binary):
        raise Refused(codex_worker.PROBLEMS["sandbox"])
    codex_worker.contain()   # Windows ends the chat together with this program, so none goes on alone
    board.plan_allows("codex")
    job = board.claim("codex", id, opened=(os.getpid(), workers.process_started(os.getpid())))   # never read it from the list again
    chat, declared, writes = None, {}, role(job) != "check"
    old = job.get("unfinished", "") if role(job) != "check" else ""   # a chat that stopped in the middle goes on
    folder = board.local / "chats" / f"{id}-{job['attempt']}"
    temp = folder / "temp"
    until = time.monotonic() + board.settings["chat_minutes"]["write" if writes else "check"] * 60

    def connect(spent):
        nonlocal chat
        chat = Chat(command(binary[0], job), binary[1], board.root, temp, folder / "log.txt")
        chat.spent = spent
        chat.limit(until - time.monotonic())
        chat.start()

    try:
        temp.mkdir(parents=True, exist_ok=True)
        connect({})
        title = f"{id} · {board._title(job)}"
        try:
            thread = chat.open(board.root, config, title, writes, old)
        except Stopped:
            if not old or chat.process.poll() is not None or chat.late:
                raise
            old = ""
            thread = chat.open(board.root, config, title, writes)   # the old chat is gone. A new one reads the card
        job = board.chat_is(id, thread, board.tokens(thread) if old else {}, job["attempt"], chat.who)
        say(f"{id}: {'the Codex chat goes on' if old else 'opened a Codex chat'}, “{title}”. Ben sees it at codex://threads/{thread}")
        wanted = needed(board, job)
        text, shown = question(job), pictures(board, wanted[1], folder)
        for left in reversed(range(TRIES)):
            answer = chat.ask(text, shown, schema(board, job), config["effort"])
            chat.close()   # first the chat ends, and then the manager looks at the files and frees the job
            try:
                return hand_in(board, job, chat, config, answer, wanted, declared)
            except Refused as exc:
                now_there = board.show(id)
                if not left or not opened(now_there) or now_there["attempt"] != job["attempt"]:
                    raise Stopped(f"The manager could not take the work. {exc}") from exc
                chat.note("the manager sent it back")
                text, shown = f"The manager could not take this:\n{exc}\n\nCorrect it, and answer with the whole JSON again.", []
                connect(chat.spent)
                chat.open(board.root, config, title, writes, thread)
                job = board.chat_is(id, thread, job["chat"]["before"], job["attempt"], chat.who)
    except (Stopped, Refused, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        if chat:
            chat.close()   # first the chat ends, and then its job is free
        try:
            board.give_back(id, f"{exc or type(exc).__name__}", config["model"], used(job, chat) if chat else {}, job["attempt"], declared,
                            crashed=not isinstance(exc, Waits))
        except Refused:
            pass   # it is free already, or another chat has it
        raise Refused(f"{id}: the chat ended without a result. {exc or type(exc).__name__}") from exc
    finally:
        if chat:
            chat.close()
        shutil.rmtree(temp, ignore_errors=True)


def open_items(board):
    """What Ben can choose from: {"ready": jobs with a number, "working", "ben": what only he can do, "waiting": {reason: how many},
    "more": texts that can be added, "paused"}."""
    look_again(board)
    with board.reader() as db:
        jobs = {} if db is None else {job["id"]: job for job in board._jobs(db)}
        changes = board._git_changes()
        why = {id: board._why(db, job, jobs, changes, chat=True) or board.crowded(db, job) for id, job in jobs.items() if job["state"] in READY}
    first = {"to_check": 0, "to_fix": 1, "queued": 2}
    ready = sorted((id for id, text in why.items() if not text), key=lambda id: (jobs[id]["rank"], first[jobs[id]["state"]]))

    def row(id, **more):
        return {"id": id, "title": board._title(jobs[id]), "ai": worker_ai(jobs[id]), **more}

    waiting = {}
    for id, text in why.items():
        if text and not jobs[id]["paused"]:
            text = board.plain(text, jobs)
            waiting[text] = waiting.get(text, 0) + 1
    status = board.status()
    return {"ready": [row(id, number=number, next={"to_check": "checks it", "to_fix": "corrects it"}.get(jobs[id]["state"], "makes it"),
                          opens=[board._title(other) for other in jobs.values() if other["state"] not in CLOSED and id in other["needs"]])
                      for number, id in enumerate(ready, 1)],
            "working": [row(id) for id, job in jobs.items() if job["state"] in ACTIVE],
            "ben": [row(id, what="This job is paused" if job["paused"] else board._state(job, "")[1]) for id, job in jobs.items()
                    if job["state"] in {"ben", "stuck"} or job["paused"] and job["state"] in READY],
            "waiting": dict(sorted(waiting.items(), key=lambda entry: -entry[1])),
            "more": [entry for entry in status["exercises"]["next"] if entry["state"] == "write"],
            "paused": status["paused"]}


def for_claude(board, id):
    """What the manager chat gives to start_session, or None when ChatGPT is next. Only the Claude app can open a Claude Code
    chat, so no script can do it."""
    look_again(board)
    if may_open(board, id) != "claude":
        return None
    job = board.show(id)
    return {"initiation": "user_asked", "context": "fresh", "use_worktree": False, "title": f"{id} · {board._title(job)}"[:59],
            "prompt": f"Take {id}. Follow _manager/job-card.md.",
            "background": "The manager chat opened you for this one job. You are a Claude Code chat in the main folder of the project, so you "
                          "take the job and hand it in yourself. The manager chat starts what comes next."}
