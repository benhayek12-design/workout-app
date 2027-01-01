"""Queue jobs, collect worker results, and keep the manager's records."""
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing, contextmanager, nullcontext, redirect_stdout, suppress
from datetime import date, datetime
from pathlib import Path, PureWindowsPath

if __package__:
    from . import steps, workers
else:
    import steps
    import workers

HERE = Path(__file__).resolve().parent
STATES = ("queued", "working", "to_film", "filming", "to_check", "checking", "to_fix", "ben", "stuck", "cancelled", "done")
ACTIVE = {"working", "filming", "checking"}
READY = {"queued", "to_film", "to_check", "to_fix"}
FIRST = {"write": "queued", "check": "to_check", "fix": "to_fix", "ask": "ben", "look": "ben"}  # where a new job begins
# What a job that waits for another one says about it.
NOT_YET = {"queued": "is not done yet", "working": "is not done yet", "to_film": "is in the film room", "filming": "is in the film room",
           "to_check": "is not checked yet", "checking": "is not checked yet", "to_fix": "needs a correction", "ben": "waits for Ben",
           "stuck": "is stopped", "cancelled": "is cancelled"}
CLOSED = {"done", "cancelled"}
AWAY = {"state": "cancelled"}  # a needed job that did not come back from the public list. The list leaves out the done ones before
AFTER = CLOSED | {"ben", "stuck"}
AIS = {"claude": "Claude", "codex": "Codex"}
ASK_AGAIN = 1800
COPY_SECONDS = 4  # to wait for busy files. Copying and putting back together stay below the 10 seconds of the database
PREFIX = {"cards": "CARDS", "animations": "ANIM", "app": "APP"}
REQUIRED = {"subject", "step", "goal", "inputs", "outputs", "writer", "reviewer", "done_when", "stop_when"}
DEFAULTS = {"support": [], "start": "write", "findings": [], "needs": [], "after": [],
            "characters": [], "request": "", "title": "", "tests": [], "next": "", "look": "", "question": "", "rank": 0}
# Nobody hands these in as work. Tools write them, or Ben does.
ANSWERS = ("exercise-cards/tracker.json", "progress.html", "exercise-cards/stages/04-check/reviews/",
           "exercise-cards/stages/04-check/review-history/", "animations/stages/approval-history.jsonl",
           "_manager/.local/", "_manager/jobs/", "_manager/handovers/", "_manager/decisions.jsonl")
PROTECTED = ("progress.html", "exercise-cards/tracker.json",
             "exercise-cards/stages/04-check/", "animations/stages/approval-history.jsonl", "app/public/clips/")
OUTPUT_TYPES = {".md", ".txt", ".csv", ".json", ".png", ".jpg", ".jpeg", ".webp", ".mp4",
                ".ts", ".tsx", ".css"}
RESULTS = {
    "write": {"result": "done", "model": "", "done": [], "sources": [], "checks": [], "findings": [],
              "question": "", "remaining": [], "next": "", "usage": {}},
    "check": {"result": "pass", "model": "", "checked": "", "fix": [], "ask": [],
              "files_read": [], "pictures_seen": [], "usage": {}},
}
OUTCOMES = {"write": {"done", "ask", "blocked"}, "check": {"pass", "fix", "ask", "blocked"}}
WAITS = {"queued", "to_check", "to_fix"}   # from here an AI starts
COUNTS = ("rounds", "starts", "stops")   # failed checks, starts of an AI or of a video, and how often the job stopped
LAST_TRY = ("This is the last try before the job stops. The repairs so far did not work, so do not do the same kind again. "
            "Find the cause first, and choose another way. If you find none, say so.")
ROOM = "The film room"
CODES = "made.json"   # what the film room used. Only scripts read it
ANSWERED = "form-check.md"   # the manager writes the answers of the checker into it
GONE = "gone"   # instead of a version: this job took the file away
SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (number INTEGER PRIMARY KEY, id TEXT UNIQUE, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS written (
    path TEXT PRIMARY KEY, version TEXT NOT NULL, ai TEXT NOT NULL, model TEXT NOT NULL, job TEXT NOT NULL
);
"""


class Refused(Exception):
    pass


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def dump(data):
    return json.dumps(data, ensure_ascii=False)


def read_json(path):
    def invalid_constant(value):
        raise ValueError(f"Invalid JSON value: {value}")

    return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=invalid_constant)


def append_line(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as file:
        file.write(dump(data) + "\n")


safe = steps.load_records(HERE.parent).public_text


def includes(rule, path):
    rule, path = rule.lower(), path.lower()
    return path.rstrip("/") == rule.rstrip("/") or (rule.endswith("/") and path.startswith(rule))


def overlap(first, second):
    return includes(first, second) or includes(second, first)


def protected(path):
    parts = path.lower().rstrip("/").split("/")
    return (bool(set(parts) & {"approved.md", ".git", ".github", "_manager", "_tools", "tools"})
            or (not path.endswith("/") and Path(parts[-1]).suffix not in OUTPUT_TYPES)
            or any(overlap(path, name.rstrip("/") + "/") for name in PROTECTED))


def protected_for_chats(path):
    """A chat may change scripts, but never an answer from Ben, a saved check or the list of jobs."""
    return (bool(set(path.lower().rstrip("/").split("/")) & {"approved.md", ".git"})
            or any(overlap(path, name) for name in ANSWERS))


def linked(path):
    return path.is_symlink() or path.is_junction()


def check_path(root, name, output=False, chat=False):
    parts = name.rstrip("/").split("/")
    if set(name.lower().split("/")) & {"auth.json", ".codex", ".agents", ".claude", ".claude.json"}:
        raise Refused("Private or configuration files cannot be job files")
    if (not name or PureWindowsPath(name).drive or name.startswith("/") or name.endswith("//") or "\\" in name
            or any(not part or part in {".", ".."} or part.endswith((" ", ".")) or
                   re.search(r'[:*?"<>|\x00-\x1f]', part) or
                   re.fullmatch(r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³]",
                                part.split(".", 1)[0].rstrip(), re.I)
                   for part in parts)):
        raise Refused(f"Unsafe path: {name}")
    path = root
    for part in parts:
        path /= part
        if linked(path):
            raise Refused(f"Linked path: {name}")
    if "~" in name and path.resolve() != path:
        raise Refused(f"Use the full path: {name}")
    if output and (protected_for_chats if chat else protected)(name):
        raise Refused(f"Protected output: {name}")


def tree(root, folder):
    """List files and links without walking through a link."""
    def unreadable(error):
        raise error

    if linked(folder):
        yield folder.relative_to(root).as_posix()
    elif folder.is_dir():
        for directory, dirs, files in os.walk(folder, onerror=unreadable):
            path = Path(directory)
            for name in sorted(dirs):
                child = path / name
                if linked(child):
                    dirs.remove(name)
                    yield child.relative_to(root).as_posix()
            for name in sorted(files):
                yield (path / name).relative_to(root).as_posix()


def content_hash(path):
    if linked(path) or not path.is_file():
        return ""
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def python_cache(name):
    path = Path(name)
    return path.suffix == ".pyc" and "__pycache__" in path.parts


def first_change(before, after):
    return next((name for name in sorted(before.keys() | after.keys()) if before.get(name) != after.get(name)), "")


def without_approval(path, step):
    if step not in {"card", "brief"} or path.suffix.lower() != ".md":
        return
    data = path.read_bytes()
    front = re.match(rb"(\xef\xbb\xbf)?---\r?\n.*?(?:\r?\n---(?:\r?\n|$))", data, re.S)
    if not front:
        return
    state = b"ready" if step == "brief" else b"draft"
    header = re.sub(rb"(?m)^status:[ \t]*approved[ \t]*(?=\r?$)", b"status: " + state, front[0])
    header = re.sub(rb"(?m)^approved_by:[^\r\n]*\r?\n", b"", header)
    if header != front[0]:
        path.write_bytes(header + data[front.end():])


def says_approved(path):
    return path.suffix.lower() == ".md" and re.search(
        rb"(?im)^[ \t]*(?:status:[ \t]*approved[ \t]*\r?$|approved_by[ \t]*:)",
        path.read_bytes().removeprefix(b"\xef\xbb\xbf"))


def role(job):
    """write: an AI makes it. film: the film room does, which is Blender and no AI. check: the other company looks."""
    if job["state"] in {"to_check", "checking"}:
        return "check"
    return "film" if job["step"] == "film" or job["state"] in {"to_film", "filming"} else "write"


def own(job):
    """What the AI itself may write. For a pose that is only the movement text. The film room makes the rest."""
    return [steps.output(job["subject"], "pose") + "motion.json"] if job["step"] == "pose" else job["outputs"]


def blank(current, step):
    """An empty report. The checker of a pose also answers each question of the form check."""
    return {**RESULTS["check" if current == "check" else "write"],
            **({"answers": []} if (current, step) == ("check", "pose") else {})}


def whole(result, empty):
    """Does this report have exactly the fields that belong to it, each of the right kind?"""
    return (isinstance(result, dict) and set(result) == set(empty)
            and all(type(result[key]) is type(value) for key, value in empty.items())
            and all(isinstance(item, str) for key, value in empty.items() if isinstance(value, list) and key != "answers"
                    for item in result[key]))


def worker_ai(job):
    return job["reviewer"] if role(job) == "check" else job["writer"]


def result_schema(current, step, bodies, returns_files=False):
    """What the last message of an AI must look like. returns_files: this AI cannot write files, so it returns their text."""
    def record(**fields):
        return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}

    fields = {}
    for key, value in blank(current, step).items():
        if key == "answers":
            word = {"type": "string", "enum": ["yes", "no"]}
            fields[key] = {"type": "array", "items": record(question={"type": "integer"}, **dict.fromkeys(bodies, word))}
        elif isinstance(value, list):
            fields[key] = {"type": "array", "items": {"type": "string"}}
        elif isinstance(value, dict):
            fields[key] = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}
        else:
            fields[key] = {"type": "string"}
    fields["result"]["enum"] = sorted(OUTCOMES[current])
    if returns_files:
        fields["files"] = {"type": "array", "items": record(path={"type": "string"}, text={"type": "string"})}
    return record(**fields)


class Manager:
    def __init__(self, root, pretend=False, settings=None):
        self.root = Path(root).resolve()
        if pretend and (self.root == HERE.parent or not (self.root / "THROWAWAY").is_file()):
            raise Refused("Pretend workers need a throwaway project")
        self.pretend = pretend
        self.local = self.root / "_manager/.local"
        self.db = self.local / "manager.db"
        for path in ("_manager/.local/manager.db", "_manager/.local/work",
                     "_manager/handovers", "_manager/decisions.jsonl"):
            check_path(self.root, path)
        file = self.root / "_manager/settings.json"
        self.settings = read_json(file if file.is_file() else HERE / "settings.json")
        self.settings.update(settings or {})
        self.records = steps.load_records(self.root)

    @contextmanager
    def transaction(self, create=False):
        if create:
            (self.local / "work").mkdir(parents=True, exist_ok=True)
        mode = "rwc" if create else "rw"
        with closing(sqlite3.connect(self.db.as_uri() + f"?mode={mode}", uri=True, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if create:
                for statement in SCHEMA.strip().rstrip(";").split(";"):
                    db.execute(statement)
            yield db

    @contextmanager
    def reader(self):
        if not self.db.is_file():
            yield None
            return
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True, timeout=10)) as db:
            db.execute("BEGIN")
            ready = db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'jobs'").fetchone()
            yield db if ready else None

    @staticmethod
    def _jobs(db):
        return [{**DEFAULTS, **json.loads(row[0])} for row in db.execute("SELECT data FROM jobs ORDER BY number")] if db else []

    @staticmethod
    def _meta(db, key, default=None):
        row = db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone() if db else None
        return json.loads(row[0]) if row else default

    @staticmethod
    def _set_meta(db, key, value):
        db.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, dump(value)))

    def _save(self, db, job, **changes):
        state = changes.get("state", job["state"])
        if state != job["state"]:
            handed_in = state == "to_check" and job.get("worker_role") != "check"  # finished work always gets its check
            if self._too_often(dict(job, **changes), state) and not handed_in:
                why = changes.get("reason", "")
                changes.update(state="stuck", return_state=state, reason=self._often(job) + (f". The last reason: {why}" if why else ""))
                state = "stuck"
            if state == "done":
                changes["done_at"] = now()
            self._count_stops(job, state, changes)
        job.update(changes, updated=now())
        db.execute("UPDATE jobs SET data = ? WHERE id = ?", (dump(job), job["id"]))

    @staticmethod
    def _job(db, id):
        row = db.execute("SELECT data FROM jobs WHERE id = ?", (id,)).fetchone() if db else None
        if not row:
            raise Refused(f"There is no job {id}")
        return {**DEFAULTS, **json.loads(row[0])}  # a job from an older version may miss a newer field

    @staticmethod
    def _written(db, path, version):
        return db.execute("SELECT ai, model FROM written WHERE path = ? AND version = ?",
                          (path, version)).fetchone() if db and version else None

    def _from_job(self, db, path):
        """The job that wrote this file as it is now, or ""."""
        row = db.execute("SELECT job FROM written WHERE path = ? AND version = ?",
                         (path, self.records.version(self.root / path) or GONE)).fetchone()
        return row[0] if row else ""

    def _remember(self, db, job, versions):
        db.executemany("INSERT OR REPLACE INTO written VALUES (?, ?, ?, ?, ?)",
                       [(name, version, job["writer"], job["writer_model"], job["id"])
                        for name, version in versions.items() if version])

    def _files(self, rules, root=None, outputs=False, chat=False):
        root = self.root if root is None else root
        closed = protected_for_chats if chat else protected
        paths = set()
        for rule in rules:
            check_path(root, rule, outputs, chat)
            if rule.endswith("/"):
                paths.update(name for name in tree(root, root / rule)
                             if not python_cache(name) and (not outputs or not closed(name)))
            else:
                paths.add(rule)
        for name in paths:
            check_path(root, name, outputs, chat)
        return sorted(paths)

    def _versions(self, rules, outputs=False, chat=False):
        return {name: self.records.version(self.root / name) for name in self._files(rules, outputs=outputs, chat=chat)}

    def _delivery(self, job):
        """The outputs of this job as they are now."""
        return self._versions(job["outputs"], outputs=True, chat=job["step"] in steps.KINDS)

    def _missing(self, rule, root=None, output=False, chat=False):
        root = self.root if root is None else root
        path = root / rule
        if rule.endswith("/"):
            return not path.is_dir() or (output and not self._files([rule], root, outputs=True, chat=chat))
        return not path.is_file()

    def _validate(self, data):
        if not isinstance(data, dict):
            raise Refused("The job must be an object")
        missing = sorted(REQUIRED - data.keys())
        if missing:
            raise Refused(f"Missing field: {missing[0]}")
        unknown = sorted(data.keys() - REQUIRED - DEFAULTS.keys(), key=str)
        if unknown:
            raise Refused(f"Unknown field: {unknown[0]}")
        job = {**DEFAULTS, **data}
        for field in REQUIRED - {"inputs", "outputs"} | {"start", "request"}:
            value = job[field]
            if not isinstance(value, str) or "\n" in value or "\r" in value or (not value.strip() and field != "request"):
                raise Refused(f"Use one line for {field}")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", job["subject"]):
            raise Refused("Use letters, numbers, dashes or underscores for the subject")
        check_path(self.root / "_manager/handovers", job["subject"] + ".jsonl")
        if job["step"] not in {*steps.NEEDS, *steps.KINDS, "app"}:
            raise Refused(f"Unknown step: {job['step']}")
        if job["step"] in steps.NEEDS and job["subject"] not in steps.catalog(self.root):
            raise Refused(f"Unknown exercise: {job['subject']}")
        chat = job["step"] in steps.KINDS
        for field in ("title", "next", "look", "question"):
            if not isinstance(job[field], str) or "\n" in job[field] or "\r" in job[field]:
                raise Refused(f"Use one line for {field}")
        if type(job["rank"]) is not int:
            raise Refused("Use a whole number for rank")
        if (job["writer"] not in AIS or job["reviewer"] not in AIS
                or not self.records.different(job["writer"], job["reviewer"])):
            raise Refused("The writer and checker must be from different AI companies")
        if job["start"] not in {"write", "check", "fix", "ask", "look"} or (job["start"] == "look" and job["step"] not in {"pose", "film"}):
            raise Refused(f"Unknown start: {job['start']}")
        if job["start"] == "ask" and not job["question"]:
            raise Refused("Write the question for Ben")
        for field in ("inputs", "support", "outputs", "needs", "after", "characters", "findings", "tests"):
            value = job[field]
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                raise Refused(f"Use a list of text for {field}")
            if field in {"inputs", "support", "outputs"}:
                self._files(value, outputs=field == "outputs", chat=chat)
        for test in job["tests"]:
            name = test.split(" ")[0]
            check_path(self.root, name)
            if not re.fullmatch(r"[\w./-]+\.py(?: [\w./=-]+)*", test) or not (self.root / name).is_file():
                raise Refused(f"A test is a Python file of this project: {test}")
        if chat and steps.KINDS[job["step"]]["guide"] not in job["inputs"]:
            job["inputs"] = [steps.KINDS[job["step"]]["guide"], *job["inputs"]]
        if job["step"] in {"pose", "film"}:
            bodies = self.records.bodies()
            job["characters"] = list(dict.fromkeys(job["characters"] or bodies))
            if any(body not in bodies for body in job["characters"]):
                raise Refused("Unknown character")
        if job["start"] in {"check", "fix", "look"}:
            for name in job["outputs"]:
                if self._missing(name, output=True, chat=chat):
                    raise Refused(f"Missing output: {name}")
        return job

    def _author(self, db, slug, step, fallback=None):
        files = self.records.files(slug, step)
        if not files:
            return fallback, ""
        first = files[0]
        path, version = first.relative_to(self.root).as_posix(), self.records.version(first)
        _, saved = self.records.review(slug, step)
        return self._file_author(db, path, version, saved) or (fallback, "")

    def _file_author(self, db, path, version, saved):
        author = saved.get("writer", {})
        if version and saved.get("inputs", {}).get(path) == version and author.get("ai") in AIS:
            return author["ai"], author.get("model", "")
        return self._written(db, path, version)

    def _insert(self, db, job):
        rows = {row["id"]: row for row in self._jobs(db)}
        for id in job["needs"] + job["after"]:
            if id not in rows:
                raise Refused(f"There is no job {id}")
        if any(row["state"] not in CLOSED and row["subject"] == job["subject"] and row["step"] == job["step"]
               for row in rows.values()):
            raise Refused(f"{job['subject']} already has an open {job['step']} job")
        info = {**steps.NEEDS, **steps.KINDS}.get(job["step"], {"workspace": "app", "stage": "app"})
        number = max(db.execute("SELECT COALESCE(MAX(number), 0) + 1 FROM jobs").fetchone()[0],
                     self._meta(db, "next_number", 1))
        id = f"{info.get('prefix') or PREFIX[info['workspace']]}-{number:04d}"
        start = job["start"]
        before = self._failed(db, rows.values()).get(f"{job['subject']} {job['step']}", {})  # a new number is no new beginning
        counts = {key: before.get(key, 0) for key in COUNTS}
        model = ""
        versions = self._delivery(job)
        delivered = versions if start in {"check", "fix", "look"} else {}
        replaced = {name: GONE for name in (self._git_changes() if delivered else None) or ()  # old pictures that the new ones replaced
                    if not (self.root / name).is_file() and any(includes(rule, name) for rule in job["outputs"])}
        for path in delivered | replaced:
            owner = self._from_job(db, path)
            if owner and rows[owner]["state"] not in CLOSED:  # the record of who wrote it has to stay with that job
                raise Refused(f"{path} is unfinished work of {owner}. Finish or cancel that job first")
        if any(versions.values()) and job["step"] not in steps.KINDS:  # a page or a script may have had both writers
            saved = self.records.review(job["subject"], job["step"])[1] if job["step"] != "app" else {}
            for path, version in versions.items():
                author = self._file_author(db, path, version, saved)
                if author:
                    writer, saved_model = author
                    if writer != job["writer"]:
                        raise Refused(f"{path} was written by {AIS[writer]}, not by {AIS[job['writer']]}")
                    model = model or saved_model
        job = dict(job, id=id, workspace=info["workspace"], stage=info["stage"],
                   state=FIRST[start],
                   reason=self._look_at(job) if start == "look" else "", failures=0, attempt=0, pid=None, pid_started=None, folder="",
                   started="", updated=now(), base={}, delivered=delivered, answers=[], writer_model=model if delivered else "",
                   usage={}, paused=False, **counts)
        if (job["state"] in WAITS or start == "look") and self._needs_ben(job):  # a look can go back to the check by itself
            job.update(state="stuck", return_state=FIRST[start],
                       reason=f"{before['id']} was the same work, and it failed again and again. Ben decides how it goes on")
        db.execute("INSERT INTO jobs VALUES (?, ?, ?)", (number, id, dump(job)))
        self._remember(db, job, delivered | replaced)
        return id

    def add(self, job):
        job = self._validate(job)
        with self.transaction(create=True) as db:
            return self._insert(db, job)

    @staticmethod
    def _other(ai):
        return next(name for name in AIS if name != ai)

    def _drafts(self, db, slugs, until, writer, characters, request, again):
        drafts, notes = [], []
        open_jobs = {(j["subject"], j["step"]): j for j in self._jobs(db) if j["state"] not in CLOSED}
        for slug in slugs:
            draft = []
            for step in list(steps.NEEDS)[:list(steps.NEEDS).index(until) + 1]:
                existing = open_jobs.get((slug, step))
                if existing:
                    notes.append(f"{slug} {step} already has the open job {existing['id']}")
                    draft.append(existing["id"])
                    continue
                action = steps.state(self.records, self.root, slug, step, characters)
                if action == "done":
                    if not (again and step == until):
                        continue
                    action = "check"
                if action == "ask":
                    if step not in {"pose", "film"} or self.records.review(slug, step)[0] != "pass":
                        notes.append(f"{slug} {step} waits for Ben's answer")
                        break
                    action = "look"  # made and checked. His answer in Approvals moves this job, and the next one waits for it
                job = steps.make(self.records, self.root, slug, step)
                findings = steps.findings(self.records, slug, step, characters) if action == "fix" else []
                if step == "film" and action == "fix":
                    # The same movement gives the same video, so the pose gets corrected first. Then it is filmed again.
                    if not any(isinstance(entry, str) or entry["step"] == "pose" for entry in draft[-1:]):
                        ai, _ = self._author(db, slug, "pose", writer)
                        if ai is None:
                            notes.append(f"I do not know which AI wrote the pose of {slug}. Say it with --writer.")
                            break
                        draft.append(self._validate(dict(
                            steps.make(self.records, self.root, slug, "pose"), subject=slug, step="pose", start="fix", writer=ai,
                            reviewer=self._other(ai), findings=findings, characters=characters or [], request=request)))
                    action, findings = "write", []
                if step == "film":
                    bodies = self.records.bodies()
                    chosen = characters or bodies
                    job["outputs"] = steps.film_files(slug, chosen)
                    job["inputs"] += [name for name in steps.film_files(slug, [b for b in bodies if b not in chosen])
                                      if (self.root / name).is_file()]
                if action in {"check", "fix", "look"}:
                    ai, _ = self._author(db, slug, step, writer)
                    if ai is None:
                        files = self.records.files(slug, step)
                        name = files[0].relative_to(self.root).as_posix() if files else job["outputs"][0]
                        notes.append(f"I do not know which AI wrote {name}. Say it with --writer.")
                        draft = []
                        break
                    jobs_roles = {"writer": ai, "reviewer": self._other(ai)}
                else:
                    jobs_roles = {"writer": writer, "reviewer": self._other(writer)} if writer else dict(self.settings["roles"][step])
                    if step == "film":  # the film room makes it from this pose, so the company of the pose is the writer
                        pose = next((job for job in reversed(draft) if isinstance(job, dict) and job["step"] == "pose"), None)
                        ai = pose["writer"] if pose else (self._author(db, slug, "pose") or ("", ""))[0]
                        if ai in AIS:
                            jobs_roles = {"writer": ai, "reviewer": self._other(ai)}
                draft.append(self._validate(dict(job, **jobs_roles, subject=slug, step=step, start=action,
                                                 findings=findings, characters=characters or [], request=request)))
            drafts.append(draft)
        return drafts, notes

    def plan(self, slugs, until, writer=None, characters=None, request="", again=False):
        if until not in steps.NEEDS:
            raise Refused(f"Unknown step: {until}")
        if again and until in {"pose", "film"}:
            raise Refused("You cannot use --again for a pose or film")
        known = set(steps.catalog(self.root))
        slugs = list(dict.fromkeys(slugs))
        for slug in slugs:
            if slug not in known:
                raise Refused(f"Unknown exercise: {slug}")
        if writer is not None and writer not in AIS:
            raise Refused(f"Unknown writer: {writer}")
        if characters and any(body not in self.records.bodies() for body in characters):
            raise Refused("Unknown character")
        with self.reader() as db:
            drafts, notes = self._drafts(db, slugs, until, writer, characters, request, again)
        if not any(isinstance(job, dict) for chain in drafts for job in chain):
            return {"added": [], "notes": notes}
        added, poses = [], []
        with self.transaction(create=True) as db:
            drafts, notes = self._drafts(db, slugs, until, writer, characters, request, again)
            for chain in drafts:
                previous = []
                for job in chain:
                    if isinstance(job, str):
                        previous = [job]
                        continue
                    job["needs"] = previous
                    if job["step"] == "pose":
                        size = self.settings["pose_group"]
                        boundary = len(poses) // size * size
                        job["after"] = poses[max(0, boundary - size):boundary]
                    id = self._insert(db, job)
                    added.append(id)
                    previous = [id]
                    if job["step"] == "pose":
                        poses.append(id)
        return {"added": added, "notes": notes}

    def next_exercises(self, until, limit, again=False):
        if until not in steps.NEEDS:
            raise Refused(f"Unknown step: {until}")
        with self.reader() as db:
            open_slugs = {job["subject"] for job in self._jobs(db) if job["state"] not in CLOSED}
        names = list(steps.NEEDS)[:list(steps.NEEDS).index(until) + 1]
        return [slug for slug in steps.order(self.records, self.root, until) if slug not in open_slugs and
                (again or any(steps.state(self.records, self.root, slug, step) != "done" for step in names))][:limit]


    def _git_changes(self):
        try:
            (self.root / ".git").lstat()
        except FileNotFoundError:
            return [] if self.pretend else None
        except OSError:
            return None
        try:
            result = subprocess.run(["git", "--no-optional-locks", "--git-dir=.git", "--work-tree=.",
                                     "status", "--porcelain", "-z", "-uall"],
                                    cwd=self.root, env=workers.git_env(self.pretend), capture_output=True, check=True)
        except (OSError, subprocess.CalledProcessError):
            return None
        entries = iter(result.stdout.decode("utf-8", errors="surrogateescape").split("\0"))
        paths = set()
        for entry in entries:
            if not entry:
                continue
            paths.add(entry[3:])
            if "R" in entry[:2] or "C" in entry[:2]:
                paths.add(next(entries, ""))
        return sorted(paths - {""})

    def _check_ignored(self, names):
        if self.pretend or not names:
            return
        if any(".git" in name.lower().split("/") or includes("_manager/.local/", name) for name in names):
            raise Refused("Git metadata and private manager files cannot be worker files")
        # Include new files and paths that were once added to Git by force.
        try:
            result = subprocess.run(["git", "--git-dir=.git", "--work-tree=.", "check-ignore",
                                     "--no-index", "-z", "--stdin"], cwd=self.root, env=workers.git_env(False),
                                    input=("\0".join(names) + "\0").encode(), capture_output=True, timeout=15)
        except (OSError, subprocess.SubprocessError, UnicodeError):
            raise Refused("Git could not check which files are ignored") from None
        if result.returncode == 0:
            raise Refused("Git ignores a job file. Private files cannot go to a worker")
        if result.returncode != 1 or result.stderr or result.stdout:
            raise Refused("Git could not check which files are ignored")

    def _still_needs(self, job):
        """The files of others that this job needs as they are. While it only waits for Ben, these are the ones that its check
        is about. The pages of its writer are free then. After a no, the writer reads them again, as they are at that time."""
        if job["state"] != "ben":
            return job["inputs"]
        if job["step"] not in steps.NEEDS:
            return []
        return [path.relative_to(self.records.ROOT).as_posix() for path in self.records.files(job["subject"], job["step"])]

    def _ownership(self, db, job, other, changes):
        """The file of this job that another job still needs. Where nobody works now, because the job was given back or needs a
        fix, only the unsaved work of that job counts. Its next writer reads everything else again. A stopped job holds no more
        than that, so the others go on. Only its finished work, which still needs a check or Ben, keeps all its files."""
        if (other["id"] == job["id"] or other["state"] in CLOSED
                or job["id"] in other["needs"]):  # a video waits for the correction of its pose, so it does not hold the pose
            return ""
        makes, reads, extra = other["outputs"], [], list((other.get("report") or {}).get("also", {}))  # extra: changed outside that job
        if other["state"] == "ben" and other.get("question", "") in ("", other["look"]):
            extra = []   # checked, and it only waits for Ben's look. After a no it needs a fix, and then they count again
        stopped = other["state"] == "stuck" and not other.get("cancel_pending")
        if other["state"] in ("queued", "to_fix") or stopped and other.get("return_state") not in ("to_check", "ben"):
            unsaved = lambda rules: [name for name in changes or () if any(overlap(name, path) for path in rules) and self._from_job(db, name) == other["id"]]
            makes, extra = unsaved(makes), unsaved(extra)
        elif not stopped:
            reads = self._still_needs(other)
        if role(job) != "check":   # a checker changes nothing, so two checks never wait for each other
            makes = makes + extra
        for name in job["outputs"]:
            if any(overlap(name, path) for path in reads + makes):
                return name
        return next((name for name in job["inputs"] if any(overlap(name, path) for path in makes)), "")

    def _budget(self, db, ai, current, dispatch):
        limits = self.settings.get("limits", {}).get(ai, {})
        daily, percent = limits.get("jobs_per_day"), limits.get("stop_at_percent")
        minutes = self.settings["max_minutes"].get(current)
        if (type(daily) is not int or daily < 1 or type(percent) not in (int, float) or not 0 < percent <= 100
                or type(minutes) not in (int, float) or not 0 < minutes * 60 < 2**31):
            return f"Invalid or missing {AIS[ai]} limits"
        if self._meta(db, ai + "_day_" + str(date.today()), 0) >= daily:
            return f"{AIS[ai]} reached the daily job limit. Resets at local midnight"
        plan = self._meta(db, ai + "_plan", {})
        if plan.get("until", 0) > time.time() or ("until" not in plan and (not dispatch or ai in self._plan_blocked)):
            return plan.get("reason", "")
        return ""

    def _why(self, db, job, jobs, changes, dispatch=False, chat=False):
        if self._meta(db, "paused", False):
            return "Everything is paused"
        if job["paused"]:
            return "This job is paused"
        for key, allowed in (("needs", {"done"}), ("after", AFTER)):
            for id in job[key]:
                other = jobs.get(id, AWAY)
                if other["state"] not in allowed or other.get("cancel_pending"):
                    return f"Job {id} {NOT_YET[other['state']]}"
        problem = steps.gate(self.records, self.root, job["subject"], job["step"], job["characters"])
        if problem:
            return problem
        try:
            for name in job["inputs"]:
                check_path(self.root, name)
                if self._missing(name):
                    return f"Missing input: {name}"
        except Refused as exc:
            return str(exc)
        current = role(job)
        ai = worker_ai(job)
        if not chat and job["step"] in steps.KINDS:
            return f"A {AIS[ai]} chat takes this job"
        if not chat and current == "film" and not self.pretend and workers.throwaway(self.root):
            return "Pretend projects cannot start Blender"
        if chat and job["state"] == "to_film":
            return "The film room makes the pictures now. It works while the manager runs"
        if not self.pretend and not chat and current != "film":
            if self.settings["workers"].get(ai, {}).get("connected") is not True:
                return f"{AIS[ai]} is not connected yet"
            if workers.throwaway(self.root):
                return "Pretend projects cannot start a real AI"
            if not workers.WINDOWS:
                return f"Real {AIS[ai]} jobs require Windows"
            if reason := self._budget(db, ai, current, dispatch):
                return reason
        for other in jobs.values():
            path = self._ownership(db, job, other, changes)
            if path:
                return f"Job {other['id']} owns {path}"
        blender = current == "film"
        output_rules = job["outputs"] + (["animations/_tools/", "animations/_shared/"] if blender else [])
        if changes is None:
            return "Git could not say which files have unsaved work"
        for name in changes:
            # Ben's approval lives beside the pose, but is never a worker output.
            if job["step"] in {"pose", "film"} and name == steps.output(job["subject"], job["step"]) + "approved.md":
                continue
            if any(includes(path, name) for path in output_rules):
                if not self._written(db, name, self.records.version(self.root / name) or GONE):
                    return f"Another chat has unsaved work in {name}"
        if chat:
            return ""
        active = [row for row in jobs.values()
                  if (row["state"] in ACTIVE and not row.get("chat")) or row.get("cancel_pending")]
        if len(active) >= self.settings["max_workers"]:
            return "All worker places are taken"
        if blender and sum(row["worker_role"] == "film" for row in active) >= self.settings["max_blender"]:
            return "All Blender places are taken"
        return ""

    def _failed(self, db, jobs):
        """{"subject step": how often it failed} for work whose last job was cancelled. The list of a lost folder counts too."""
        last = {f"{job['subject']} {job['step']}": job for job in jobs}  # the later number wins
        failed = {work: counts for work, counts in self._meta(db, "failed", {}).items() if work not in last}
        return failed | {work: {key: job.get(key, 0) for key in ("id", *COUNTS)} for work, job in last.items()
                         if job["state"] == "cancelled" and any(job.get(key, 0) for key in COUNTS)}

    def _count_stops(self, job, state, changes):
        """Keep count of how often this job stopped, until its work is finished. A stopped job never holds up the others."""
        question = changes.get("question", job.get("question", ""))
        good = state == "done" or state == "ben" and question in {"", job["look"]}  # Ben only has to look. A question is not finished work
        if good:
            changes.update(starts=0, stops=0)
        elif state == "stuck" and not changes.get("cancel_pending"):  # a job that Ben stops is no fault
            changes["stops"] = job.get("stops", 0) + 1

    def _too_often(self, job, state):
        return state in WAITS and job.get("starts", 0) >= self.settings["max_starts"]

    @staticmethod
    def _often(job):
        return f"this work was started {job['starts']} times, and it is still not finished. Ben decides how it goes on"

    def _needs_ben(self, job):
        """Only Ben lets a job go on when the same work failed again and again."""
        return any(job.get(key, 0) >= self.settings["max_" + key] for key in COUNTS)

    def why_not(self, id):
        with self.reader() as db:
            job = self._job(db, id)
            if job["state"] not in READY:
                return job["reason"] or f"This job is {job['state']}"
            return self._why(db, job, {row["id"]: row for row in self._jobs(db)}, self._git_changes())

    def _manifest(self, project):
        return {name: content_hash(project / name) for name in tree(project, project)
                if not self.pretend or not python_cache(name)}

    def _prompt(self, file, job):
        text = file.read_text(encoding="utf-8-sig")
        start = "## Write\n" if job["role"] == "write" else "## Check\n"
        part = text.split(start, 1)[1].split("\n## ", 1)[0].strip()
        delivery = ("Write result.json beside job.json." if self.pretend else
                    "You are inside project. Return only this JSON in your last message. Leave usage empty. "
                    "Attached PNGs follow the picture list in order. Report their original paths.")
        if job.get("returns_files"):
            delivery += (" You have no tool to write. Put the whole text of each file into `files`, with its path and its text. "
                         "The manager writes it for you.")
        questions = [f"{n}. {text}" for n, text in enumerate(job.get("questions", []), 1)]
        about = ("" if not questions else "\nAnswer each of these questions for each character, from the pictures only. "
                 "They are the rows of form-check.md. In `answers`, give one object for each question, with its number and yes or no "
                 "for each character. A no belongs into `fix` too, with the reason:\n" + "\n".join(questions) + "\n")
        if any(name.endswith(".mp4") for name in job["inputs"] + job["outputs"] + job["pictures"]) or job["step"] in {"pose", "film"}:
            about += ("\nYou do not have to open an MP4. Its pictures are on the sheets in the list above, each with its number and "
                      "its time. A script measured the speed.\n" if job["role"] == "check" else "")
        fields = dict(job, delivery=delivery, questions=about,
                      result=json.dumps(blank(job["role"], job["step"]), ensure_ascii=False, indent=2))
        for key, value in fields.items():
            if isinstance(value, list):
                fields[key] = "\n".join("- " + " ".join(str(entry).splitlines()) for entry in value) or "- none"
        return part.format_map(fields) + "\n"

    def _new_folder(self, job):
        """A private folder for this try. A left folder of an older list never gets used again."""
        attempt = job["attempt"] + 1
        while True:
            folder = self.local / "work" / f"{job['id']}-{attempt}"
            try:
                folder.mkdir()
                (folder / "project").mkdir()
                return attempt, folder
            except FileExistsError:
                attempt += 1

    def _start_room(self, job, changes):
        """Start Blender for this job. A pose stays in the folder of its writer. A finished video gets a new folder."""
        fields = {}
        if job["step"] == "pose":
            folder = Path(job["folder"])
            if not (folder / "project" / own(job)[0]).is_file():
                self._settle(job, self._save, state=job.get("wrote_from", "queued"), reason="The private copy is gone, so it is written again")
                return False
        else:
            attempt, folder = self._new_folder(job)
            outputs = self._versions(job["outputs"], outputs=True)
            inputs = self._versions(job["inputs"])
            fields = dict(attempt=attempt, folder=str(folder), base_inputs=inputs, base_outputs=outputs, base=inputs | outputs,
                          raw_outputs={name: content_hash(self.root / name) for name in outputs}, manifest={})
        (folder / "room.json").unlink(missing_ok=True)
        details = {key: job[key] for key in ("id", "subject", "step", "characters")}
        (folder / "room-job.json").write_text(dump(details) + "\n", encoding="utf-8")
        fields.update(return_state=job["state"], worker_role="film", worker_model=ROOM, pid=None, pid_started=None)
        if job["step"] == "film":  # no AI writes a video, so the visits count. For a pose the starts of its writer count
            fields["starts"] = job.get("starts", 0) + 1
        with self._current(job) as (db, fresh):
            if fresh is None or self._why(db, fresh, {row["id"]: row for row in self._jobs(db)}, changes, True):
                return False
            self._save(db, fresh, **fields)
            try:
                pid, pid_started = workers.start_room(folder, self.root, self._minutes("film") * 60, self.pretend)
                if pid_started is None:
                    raise OSError("Could not identify the film room")
            except (OSError, ValueError) as exc:
                self._failure(db, fresh, f"The film room could not start. {exc}")
                return False
            self._save(db, fresh, state="filming", reason="", started=now(), started_at=time.time(), pid=pid, pid_started=pid_started)
        return True

    def _minutes(self, current):
        return self.settings["max_minutes"][current]

    def _seen(self, job):
        """The files that a check is about, as they are now. The checker answers form-check.md, so that one may change."""
        files = self._versions(job["inputs"]) | self._versions(job["outputs"], outputs=True)
        return {name: code for name, code in files.items() if job["step"] != "pose" or Path(name).name not in {ANSWERED, CODES}}

    def _start(self, job, changes):
        current = role(job)
        if current == "film":
            return self._start_room(job, changes)
        ai = worker_ai(job)
        try:
            inputs = self._files(job["inputs"])
            outputs = self._files(job["outputs"], outputs=True)
            files = sorted(set(inputs + outputs + self._files(job["support"])))
            self._check_ignored(files + job["inputs"] + job["outputs"] + job["support"])
        except (OSError, Refused) as exc:
            self._settle(job, self._save, state="stuck", return_state=job["state"], reason=self._reason(str(exc)))
            return False
        if not self.pretend:
            adapter = workers.adapter(ai)
            binary, plan = adapter.plan(self.settings["limits"][ai]["stop_at_percent"])
            if ai == "codex" and not plan["reason"] and binary != self._sandbox_binary:
                if adapter.sandbox_ok(binary):
                    self._sandbox_binary = binary
                else:
                    plan["reason"] = "Codex could not prove the Windows sandbox uses another user and blocks writes"
            with self.transaction() as db:
                if self._meta(db, ai + "_plan", {}).get("until", 0) > time.time():
                    return None
                self._set_meta(db, ai + "_plan", plan)
            if plan["reason"]:
                self._plan_blocked.add(ai)
                return None  # the job waits. The next look at the plan is after the reset, or after half an hour
        attempt, folder = self._new_folder(job)
        project = folder / "project"
        draft = Path(job["draft"]) if current == "write" and job.get("draft") else None  # the last try, which the film room sent back
        model = "pretend" if self.pretend else self.settings["workers"][ai]["model"]
        attempt_fields = dict(attempt=attempt, folder=str(folder), return_state=job["state"], worker_role=current,
                              worker_model=model, pid=None, pid_started=None, review_before=None, review_process=None)
        try:
            inputs = self._versions(inputs)
            outputs = self._versions(outputs, outputs=True)
            raw = {name: content_hash(self.root / name) for name in outputs}
            if draft and draft.is_dir():
                files = sorted({*files, *self._files(job["outputs"], draft, outputs=True)})
            for name in files:
                source = self.root / name
                if draft and any(includes(rule, name) for rule in job["outputs"]) and (draft / name).is_file():
                    source = draft / name
                if source.is_file():
                    target = project / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                    if name in outputs:
                        without_approval(target, job["step"])
            pictures = []
            if current == "check":
                pictures = [name for name in sorted(inputs.keys() | outputs.keys()) if Path(name).suffix.lower() in {".png", ".webp"}]
                if job["step"] in {"pose", "film"}:
                    pictures += self._sheets(job, project)
            fields = ("id", "attempt", "subject", "step", "goal", "inputs", "outputs", "characters",
                      "findings", "answers", "done_when", "stop_when")
            details = {key: job[key] for key in fields}
            details.update(attempt=attempt, role=current, pictures=pictures, ai=ai, model=model, outputs=job["outputs"] if current == "check" else own(job))
            returns_files = ai == "claude" and current == "write" and not self.pretend
            if returns_files:
                details["returns_files"] = True
            if current == "write" and self._last_try(job):
                details["findings"] = [*details["findings"], LAST_TRY]
            if current == "check":
                details["findings"] = []
                if job["step"] == "pose":
                    details["questions"] = steps.questions(self.root, job["subject"])
            if not self.pretend:
                details = safe(details, self.root, 4000)
                schema = result_schema(current, job["step"], self.records.bodies() if job["step"] == "pose" else (), returns_files)
                (folder / "schema.json").write_text(dump(schema), encoding="utf-8")
                args = adapter.command(binary[0], folder, current, self.settings["workers"][ai])
            (folder / "job.json").write_text(dump(details) + "\n", encoding="utf-8")
            prompt = self.root / "_manager/worker.md"
            fields = dict(details, writer=job["writer"])
            (folder / "prompt.md").write_text(self._prompt(prompt if prompt.is_file() else HERE / "worker.md", fields),
                                              encoding="utf-8")
            manifest = self._manifest(project)
        except (OSError, ValueError, Refused) as exc:
            with self._current(job) as (db, fresh):
                if fresh is not None:
                    self._save(db, fresh, **attempt_fields)
                    self._failure(db, fresh, f"The worker could not start. {exc}")
            return False
        with self._current(job) as (db, fresh):
            if fresh is not None and not self._why(db, fresh, {row["id"]: row for row in self._jobs(db)}, changes, True):
                self._save(db, fresh, **attempt_fields)
                try:
                    seconds = self._minutes(current) * 60
                    pid, pid_started = workers.start(ai, model, folder, self.pretend, seconds)
                    if not self.pretend:
                        if pid_started is None:
                            raise OSError(f"Could not identify the {AIS[ai]} wrapper")
                        key = ai + "_day_" + str(date.today())
                        self._set_meta(db, key, self._meta(db, key, 0) + 1)
                except (OSError, ValueError, workers.NotConnected) as exc:
                    self._failure(db, fresh, f"The worker could not start. {exc}")
                    return False
                self._save(db, fresh, state="checking" if current == "check" else "working", reason="", starts=fresh.get("starts", 0) + 1,
                           started=now(), started_at=time.time(), pid=pid, pid_started=pid_started,
                           base=self._seen(job) if current == "check" else inputs | outputs,
                           base_inputs=inputs, base_outputs=outputs, raw_outputs=raw,
                           manifest=manifest, pictures=pictures, real=not self.pretend,
                           resets=[reset for _, reset in plan["windows"]] if not self.pretend else [])
            else:
                shutil.rmtree(folder)
                return False
        if not self.pretend:
            workers.release(pid, [args, binary[1], model, pictures, own(job) if returns_files else []])
        return True

    def _sheets(self, job, project):
        """An AI cannot play an MP4. It gets sheets with pictures from exactly these videos."""
        stand_in = None
        if self.pretend:
            stand_in = workers.pretend_picture()
        return steps.sheets(project, self.root, job["step"], job["subject"], job["characters"] or self.records.bodies(), stand_in)

    def _handover(self, job, result, state):
        current = job["worker_role"]
        fields = ("request", "workspace", "stage", "step", "subject")
        data = {key: job[key] for key in fields}
        data.update(time=now(), job=job["id"], role=current,
                    ai="room" if current == "film" else job["reviewer" if current == "check" else "writer"],
                    model=result.get("model") or job["worker_model"] or "unknown", result=state, round=job["rounds"],
                    summary=result.get("done", result.get("checked", "")),
                    files=job.get("base", {}) if current == "check" else job["delivered"],
                    sources=result.get("sources", []), checks=result.get("checks", []),
                    findings=result.get("findings", result.get("fix", [])),
                    question=result.get("question") or "\n".join(result.get("ask", [])),
                    remaining=result.get("remaining", []), next=result.get("next", ""), usage=result.get("usage", {}))
        data = safe(data, self.root)
        if re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", result.get("chat", "")):
            data["chat"] = result["chat"]   # after safe, which takes out long codes. The usage page never counts a chat twice
        append_line(self.root / "_manager/handovers" / f"{job['subject']}.jsonl", data)

    def _last_try(self, job):
        return bool(job["findings"]) and job["rounds"] == self.settings["max_rounds"] - 1

    def _failure(self, db, job, reason):
        failures = job["failures"] + 1
        state = "stuck" if failures >= self.settings["max_failures"] else job["return_state"]
        self._save(db, job, state=state, reason=self._reason(reason), failures=failures, pid=None, pid_started=None)
        self._handover(job, {"checked": reason}, "failed")

    def _finish(self, db, job, result, state, reason="", **changes):
        self._save(db, job, state=state, reason=self._reason(reason), pid=None, pid_started=None,
                   usage=result["usage"], **changes)
        self._handover(job, result, job["state"])

    def _reason(self, reason):
        return safe(" ".join(reason.splitlines()), self.root)

    def _fix(self, db, job, result, findings):
        rounds = job["rounds"] + 1
        stuck = rounds >= self.settings["max_rounds"]
        changes = dict(state="stuck" if stuck else "to_fix", rounds=rounds, findings=findings,
                       reason=f"still wrong after {rounds} checks" if stuck else findings[0],
                       return_state="to_fix")
        if job["step"] == "film" and not stuck:
            # Filming again gives the same video. The movement has to change, so the pose gets a job, and the film waits for it.
            try:
                id = self._correct_pose(db, job, findings)
                changes.update(state="queued", return_state="queued", needs=list(dict.fromkeys([*job["needs"], id])),
                               reason=f"{id} corrects the pose first. {findings[0]}")
            except Refused as exc:
                changes.update(state="stuck", reason=f"The pose has to be corrected first, and that job could not be added. {exc}")
        if result is None:
            # Ben's decision already has a history entry. It isn't an AI handover.
            changes["reason"] = self._reason(changes["reason"])
            self._save(db, job, **changes, starts=0, stops=0)
            return
        if job["worker_role"] == "check":
            result = dict(result, fix=findings)
        else:
            result = dict(result, findings=findings)
        self._finish(db, job, result, **changes)

    def _correct_pose(self, db, film, findings):
        """The job that corrects the pose of this video. It starts with what is wrong in the video."""
        slug = film["subject"]
        for row in self._jobs(db):
            if (row["subject"], row["step"]) == (slug, "pose") and row["state"] not in CLOSED:
                return row["id"]
        ai = self._author(db, slug, "pose", film["writer"])[0]
        return self._insert(db, self._validate(dict(
            steps.make(self.records, self.root, slug, "pose"), subject=slug, step="pose", start="fix", writer=ai,
            reviewer=self._other(ai), findings=findings, characters=film["characters"], request=film["request"])))

    @contextmanager
    def _current(self, job):
        with self.transaction() as db:
            current = self._job(db, job["id"])
            if (current["state"], current["attempt"]) == (job["state"], job["attempt"]):
                yield db, current
            else:
                yield None, None

    def _settle(self, job, method, *args, **changes):
        with self._current(job) as (db, current):
            if current is not None:
                method(db, current, *args, **changes)

    def _collect_room(self, job):
        """What the film room left. Nothing goes into the project before every number is good and every picture is there."""
        folder = Path(job["folder"])
        project = folder / "project"
        pose = job["step"] == "pose"
        try:
            found = read_json(folder / "room.json")
            kind, lines = found["result"], [safe(str(x), self.root) for x in found["lines"]]
        except FileNotFoundError:
            self._settle(job, self._failure, "The film room stopped before it finished")
            return
        except (OSError, ValueError, KeyError, TypeError):
            self._settle(job, self._failure, "The film room did not leave a complete room.json")
            return
        result = dict(RESULTS["write"], model=ROOM, checks=lines)
        if kind == "missing":  # nothing is wrong with the work. After the repair of this computer: retry
            self._settle(job, self._finish, result, "stuck", lines[0])
        elif kind == "broken":
            self._settle(job, self._failure, f"Blender stopped. {lines[-1] if lines else ''}")
        elif kind == "wrong" and pose:
            self._settle(job, self._send_back, result, lines, project)
        elif kind == "wrong":
            self._settle(job, self._finish, result, "stuck", f"The finished video is not right. {lines[0]}")
        elif kind != "done":
            self._settle(job, self._failure, "The film room did not leave a complete room.json")
        else:
            self._deliver_room(job, dict(result, done=[f"{ROOM} made the {'previews' if pose else 'videos'}."]), project)

    def _send_back(self, db, job, result, lines, project):
        """The writer corrects its own last version, although that one never reached the project."""
        self._save(db, job, draft=str(project))
        self._fix(db, job, result, lines)

    def _deliver_room(self, job, result, project):
        manifest, old, raw = self._manifest(project), job["manifest"], job["raw_outputs"]
        belongs = {name for name in manifest if not protected(name) and any(includes(rule, name) for rule in job["outputs"])}
        if stray := [name for name in sorted(old.keys() | manifest.keys()) if old.get(name) != manifest.get(name)
                     and name not in belongs and name not in raw]:
            self._settle(job, self._finish, result, "stuck", f"The film room made a file that does not belong to it: {stray[0]}")
            return
        changes = sorted(name for name in belongs | raw.keys() if manifest.get(name, "") != raw.get(name, ""))
        if changed := first_change(job["base_inputs"], self._versions(job["inputs"])):
            again = job.get("wrote_from", "queued")
            self._settle(job, self._finish, result, again, f"{changed} changed while the film room worked", return_state=again)
            return
        if job["step"] == "pose":
            history = self.records.json_lines(self.root / "animations/stages/approval-history.jsonl")
            declined = steps.load_records(project, self.root).declined("pose", job["subject"], history)
            if reasons := [declined[b]["why"] for b in job["characters"] if b in declined]:
                self._settle(job, self._send_back, result, reasons, project)
                return
        if problems := steps.script_check(job["step"], job["subject"], project.parent, self.root, job["characters"]):
            self._settle(job, self._failure, problems[0])
            return
        if changed := self._write_conflict(job, manifest, changes):
            self._settle(job, self._finish, result, "stuck", f"Somebody else changed {changed} while the film room worked. "
                         f"Its version is in {job['folder']}", output_conflict=True)
            return
        try:
            self._deliver(job, project, changes)
        except Refused as exc:
            self._settle(job, self._finish, result, "stuck", str(exc), output_conflict=True)
            return
        except OSError as exc:
            self._settle(job, self._finish, result, "stuck", f"Could not copy the outputs. {exc}")
            return
        gone = {name for name in changes if not manifest.get(name)}
        delivered = {name: code for name, code in (job["base_outputs"] | {
            name: self.records.version(project / name) for name in changes}).items() if name not in gone}
        with self._current(job) as (db, current):
            if current is not None:
                self._finish(db, current, result, "to_check", delivered=delivered, return_state="to_check", question="",
                             failures=0, draft="")
                self._remember(db, current, delivered | dict.fromkeys(gone, GONE))
        clear = project.parent / "clear"  # the see-through copies, 23 MB each. Only for a later change of the background
        for path in sorted(clear.rglob("*.mkv")) if job["step"] == "film" else ():
            target = self.root / "animations/stages/04_render/clear" / job["subject"] / path.name
            with suppress(OSError):
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(path, target)

    def _collect(self, job, timed_out=False):
        if timed_out:
            self._settle(job, self._failure, f"{ROOM if job['worker_role'] == 'film' else 'The worker'} ran out of time")
            return
        if job["worker_role"] == "film":
            self._collect_room(job)
            return
        folder = Path(job["folder"])
        file = folder / "result.json"
        current = job["worker_role"]
        try:
            if job.get("real") and (folder / "problem").is_file():
                ai = worker_ai(job)
                code = (folder / "problem").read_text(encoding="ascii")
                if code == "limit":
                    with self._current(job) as (db, fresh):
                        if fresh is not None:
                            reason = f"{AIS[ai]} reported the plan is used up"
                            plan = self._meta(db, ai + "_plan", {})
                            resets = job["resets"]
                            if None in resets:
                                resets = [time.time() + 1800]
                            until = max(resets + [plan.get("until", 0), time.time() + 60])
                            self._set_meta(db, ai + "_plan", dict(plan, reason=reason, until=until))
                            self._save(db, fresh, state=job["return_state"], reason=reason, pid=None, pid_started=None)
                    return
                reason = workers.adapter(ai).PROBLEMS.get(code, f"{AIS[ai]} stopped")
                if code in {"sandbox", "program", "picture"}:
                    self._settle(job, self._save, state="stuck", reason=reason, pid=None, pid_started=None)
                else:
                    self._settle(job, self._failure, reason)
                return
            result = read_json(file)
            if not whole(result, blank(current, job["step"])) or result["result"] not in OUTCOMES[current]:
                raise ValueError
            if job.get("real"):
                result = safe(result, self.root, 4000)
        except FileNotFoundError:
            self._settle(job, self._failure, "The worker stopped before it finished")
            return
        except (ValueError, OSError):
            self._settle(job, self._failure, "The worker did not leave a complete result.json")
            return
        project = folder / "project"
        try:
            manifest = self._manifest(project)
            if current == "write":
                self._collect_write(job, result, project, manifest)
            else:
                self._collect_check(job, result, manifest)
        except (OSError, Refused) as exc:
            self._settle(job, self._finish, result, "stuck", str(exc))

    def _delivery_problem(self, job):
        """The first delivered file that somebody changed. New codes of a pose do not count: compare.py writes them when it
        proved that the pictures are still the same, and every film looks at the codes itself."""
        work = lambda files: {name: code for name, code in files.items() if job["step"] != "pose" or Path(name).name != CODES}
        return first_change(work(job["delivered"]), work(self._delivery(job)))

    def _still_in_the_way(self, job):
        """The file of somebody else that stopped this job, when it is still not right. A job that stopped while it was written
        had delivered nothing yet. Then the files have to be what they were when the writing began."""
        if job.get("return_state") in {"to_check", "ben"}:
            return self._delivery_problem(job)
        began = job.get("raw_outputs") or {}
        names = began.keys() | set(self._files(job["outputs"], outputs=True))
        return first_change({name: began.get(name, "") for name in names}, {name: content_hash(self.root / name) for name in names})

    def _write_conflict(self, job, manifest, changes):
        names = self._files(job["outputs"], outputs=True)
        raw = job["raw_outputs"]
        return next((name for name in sorted(raw.keys() | set(names))
                     if (present := content_hash(self.root / name)) != raw.get(name, "")
                     and (name not in changes or present != manifest.get(name, ""))), "")

    def _collect_write(self, job, result, project, manifest):
        old = job["manifest"]
        rules = own(job)
        changes = [name for name in sorted(old.keys() | manifest.keys()) if old.get(name) != manifest.get(name)]
        self._check_ignored(changes)
        for name in changes:
            if (not manifest.get(name) or protected(name) or not any(includes(path, name) for path in rules)
                    or says_approved(project / name)):
                self._settle(job, self._finish, result, "stuck", f"The writer made a change it was not allowed to make in {name}")
                return
        outcome = result["result"]
        if outcome == "ask":
            if not result["question"].strip():
                self._settle(job, self._failure, "The worker did not give a question")
            else:
                self._settle(job, self._finish, result, "ben", result["question"], question=result["question"])
            return
        if outcome == "blocked":
            reason = next(iter(result["remaining"] or result["findings"]), "The writer is blocked")
            self._settle(job, self._finish, result, "stuck", str(reason))
            return
        changed = first_change(job["base_inputs"], self._versions(job["inputs"]))
        if changed:
            self._settle(job, self._finish, result, job["return_state"], f"{changed} changed while the AI worked")
            return
        changed = self._write_conflict(job, manifest, changes)
        if changed:
            self._settle(job, self._finish, result, "stuck",
                         f"Somebody else changed {changed} while the AI worked. Its version is in {job['folder']}",
                         output_conflict=True)
            return
        for name in rules:
            if self._missing(name, project, output=True):
                self._settle(job, self._failure, f"The writer did not make {name}")
                return
        if job["return_state"] == "to_fix" and not any(
                self.records.version(project / name) != job["base_outputs"].get(name, "") for name in changes):
            self._settle(job, self._failure, "The writer did not change anything in the fix")
            return
        if job["step"] == "pose":  # the pictures are the work of the film room. A wrong text never gets there
            if problems := steps.motion_problems(self.root, project / rules[0]):
                self._settle(job, self._send_back, result, problems, project)
                return
            self._settle(job, self._finish, result, "to_film", writer_model=result["model"] or "unknown", return_state="to_film",
                         wrote_from=job["return_state"], question="", failures=0)
            return
        problems = self._script_check(job, project.parent)
        if problems:
            self._settle(job, self._fix, result, problems)
            return
        changed = first_change(job["base_inputs"], self._versions(job["inputs"]))
        if changed:
            self._settle(job, self._finish, result, job["return_state"], f"{changed} changed while the AI worked")
            return
        if changed := self._write_conflict(job, manifest, changes):
            self._settle(job, self._finish, result, "stuck",
                         f"Somebody else changed {changed} while the AI worked. Its version is in {job['folder']}",
                         output_conflict=True)
            return
        try:
            self._deliver(job, project, changes)
        except Refused as exc:
            self._settle(job, self._finish, result, "stuck", str(exc), output_conflict=True)
            return
        except OSError as exc:
            self._settle(job, self._finish, result, "stuck", f"Could not copy the outputs. {exc}")
            return
        # The versions that were compared. Read again now, an edit by somebody else would count as the work of the AI.
        delivered = job["base_outputs"] | {name: self.records.version(project / name) for name in changes}
        model = result["model"] or "unknown"
        with self._current(job) as (db, current):
            if current is not None:
                self._finish(db, current, result, "to_check", delivered=delivered, writer_model=model,
                             return_state="to_check", question="", failures=0)
                self._remember(db, current, delivered)

    def _deliver(self, job, project, changes):
        """Stage all replacements first. Keep a private copy of any replaced file."""
        staged, replaced = {}, []
        backup = project.parent / "before"
        try:
            for name in changes:
                check_path(self.root, name, output=True)
                target = self.root / name
                present = content_hash(target)
                if present == content_hash(project / name):
                    continue
                gone = not (project / name).is_file()
                if present != job["raw_outputs"].get(name, ""):
                    raise Refused(f"Somebody else changed {name} while the AI worked")
                if target.is_file():
                    old = backup / name
                    old.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(target, old)
                target.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as file:
                    staged[name] = Path(file.name)
                    if not gone:
                        with (project / name).open("rb") as source:
                            shutil.copyfileobj(source, file)
                shutil.copymode(target if target.is_file() else project / name, staged[name])
            with self._current(job) as (_, current):
                if current is None:
                    return
                end = time.monotonic() + COPY_SECONDS

                def when_free(action):
                    return self.records.when_free(action, max(0, end - time.monotonic()))
                try:
                    for name, file in staged.items():
                        if when_free(lambda: self._swap(job, name, file, project / name)):
                            replaced.append(name)
                    copied = {name: content_hash(project / name) for name in changes}
                    if name := self._write_conflict(job, copied, changes) or first_change(
                            copied, {name: content_hash(self.root / name) for name in changes}):
                        raise Refused(f"Somebody else changed {name} while the AI worked")
                except (OSError, Refused) as exc:
                    end, kept = time.monotonic() + COPY_SECONDS, []
                    for name in reversed(replaced):
                        try:
                            when_free(lambda: self._put_back(name, project / name, backup / name, staged[name]))
                        except (OSError, Refused):
                            kept.append(name)
                    if kept:
                        raise Refused(f"{exc}. Not put back: {', '.join(kept)}") from exc
                    raise
        finally:
            for file in staged.values():
                with suppress(OSError):  # a left copy must not hide the real problem
                    self.records.when_free(lambda: file.unlink(missing_ok=True), 1)

    def _swap(self, job, name, file, wanted):
        """Replace one output. Look again at each try, because somebody may change the file while we wait."""
        target = self.root / name
        check_path(self.root, name, output=True)
        present = content_hash(target)
        if present == content_hash(wanted):
            return False
        if present != job["raw_outputs"].get(name, ""):
            raise Refused(f"Somebody else changed {name} while the AI worked")
        if wanted.is_file():
            os.replace(file, target)
        else:
            target.unlink()
        return True

    def _put_back(self, name, delivered, old, spare):
        """Take back one output. Never touch it when somebody changed it after us."""
        target = self.root / name
        check_path(self.root, name, output=True)
        if content_hash(target) != content_hash(delivered):
            raise Refused(f"Somebody else changed {name}")
        if old.is_file():
            shutil.copyfile(old, spare)
            os.replace(spare, target)
        else:
            target.unlink()

    def _script_check(self, job, folder, answered=False):
        try:
            if job["step"] == "film":
                details = read_json(folder / "job.json")
                if not isinstance(details, dict) or details.get("characters") != job["characters"]:
                    return ["The film check lost its character list"]
            return steps.script_check(job["step"], job["subject"], folder, self.root, answered=answered)
        except (OSError, ValueError, KeyError):
            return [f"The {job['step']} script could not finish."]

    def _record_review(self, job, result):
        subject, step = job["subject"], job["step"]
        folder = Path(job["folder"])
        # From the private copy, so a file that is deleted or added in the project now is noticed too.
        expected = steps.load_records(folder / "project", self.root).inputs(subject, step)
        log = folder / "save.txt"  # private

        def failed(why):
            with suppress(OSError), log.open("a", encoding="utf-8") as file:
                file.write(f"{why}\n")
            return False

        if any(job["base"].get(path) != version for path, version in expected.items()):
            return failed("A file changed before the check was saved")
        fields = {"inputs": expected, "checked": safe(result["checked"], self.root, 4000)}
        command = [sys.executable, "-B", str(self.root / "exercise-cards/tools/record_review.py"),
                   subject, step, "--writer", job["writer"], "--reviewer", job["reviewer"]]
        command.append(f"--checked={fields['checked']}")
        for role, model in (("writer", job["writer_model"]), ("reviewer", result["model"])):
            model = safe(model or "unknown", self.root, 4000)
            fields[role] = {"ai": job[role], "model": model}
            command.append(f"--{role}-model={model}")
        for key in ("fix", "ask"):
            fields[key] = safe(result[key], self.root, 4000)
            command += [f"--{key}={value}" for value in fields[key]]
        command.append(f"--versions={json.dumps(expected)}")
        path = self.records.REVIEWS / f"{subject}.{step}.json"

        def stamp():
            try:
                return path.stat().st_mtime_ns
            except FileNotFoundError:
                return 0

        def matches():
            state, saved = self.records.review(subject, step)
            return state == result["result"] and all(saved.get(key) == value for key, value in fields.items())

        try:
            previous = job.get("review_process")
            if previous:
                while workers.alive(*previous):
                    time.sleep(0.05)
            recovered = job.get("review_before") not in {None, stamp()}
            if recovered and not matches():
                return failed("Another check was saved after this one started to save. The newer one stays")
            with self._current(job) as (db, current):
                if current is None:
                    return False
                if recovered:
                    return True
                # In the database before the save starts, so a new manager always knows which check was there.
                self._save(db, current, review_before=stamp(), review_process=None)
            with self._current(job) as (db, current):
                if current is None:
                    return False
                try:
                    errors = log.open("ab")
                except OSError:
                    errors = open(os.devnull, "wb")  # without a log it can still save
                with errors:
                    run = subprocess.Popen(command, cwd=self.root / "exercise-cards", stdout=subprocess.DEVNULL,
                                           stderr=errors, **workers.process_options())
                self._save(db, current, review_process=[run.pid, workers.process_started(run.pid)])
            if code := run.wait():
                return failed(f"The save ended with code {code}")
            return matches() or failed("The saved check is not the same as this check")
        except (OSError, ValueError) as exc:
            return failed(f"{type(exc).__name__}: {exc}")

    def _collect_check(self, job, result, manifest):
        changed = first_change(job["manifest"], manifest)
        if changed:
            self._settle(job, self._finish, result, "stuck", f"The checker changed {changed}")
            return
        changed = first_change(job["base"], self._seen(job))
        if changed:
            self._settle(job, self._finish, result, "to_check", f"{changed} changed during the check, so check again")
            return
        pictures = set(job["pictures"])
        needed = set(job["base"])
        if job["step"] != "app":
            needed.update(self.records.inputs(job["subject"], job["step"]))
        needed = {name for name in needed if not name.endswith(".mp4")}  # the sheets of exactly this video are in pictures
        pictures |= {name for name in needed if Path(name).suffix.lower() in {".png", ".webp"}}
        missing = (needed - pictures - set(result["files_read"])) | (pictures - set(result["pictures_seen"]))
        missing |= needed - set(manifest)
        outcome = result["result"]
        if outcome == "blocked" or missing:
            name = min(missing) if missing else next(iter(result["ask"] or result["fix"]), "the files")
            self._settle(job, self._finish, result, "stuck", f"The checker could not read or see {name}")
            return
        if (outcome == "pass" and (result["fix"] or result["ask"]) or
                outcome == "fix" and not result["fix"] or outcome == "ask" and not result["ask"]):
            self._settle(job, self._failure, "The check result does not match its findings")
            return
        if job["step"] == "pose" and outcome != "ask":
            if wrong := self._answer_form(job, result):
                self._settle(job, self._failure, wrong)
                return
        # Film checks use job.json to select characters from the verified copy.
        folder = Path(job["folder"]) if job["step"] == "film" else self.root
        problems = self._script_check(job, folder, answered=outcome == "pass")
        changed = first_change(job["base"], self._seen(job))
        if changed:
            self._settle(job, self._finish, result, "to_check", f"{changed} changed during the check, so check again")
            return
        if problems:
            self._settle(job, self._fix, result, problems)
            return
        saved = job["step"] == "app" or self._record_review(job, result)
        if not saved and (changed := first_change(job["base"], self._seen(job))):
            self._settle(job, self._finish, result, "to_check", f"{changed} changed during the check, so check again")
            return
        with self._current(job) as (db, current):
            if current is not None:
                self._finish_check(db, current, result, saved)

    def _answer_form(self, job, result, inside=None):
        """Write the answers of the checker into form-check.md. Returns what is wrong with them, or an empty text.
        inside: (db, job) of a transaction that is open already."""
        slug, bodies = job["subject"], self.records.bodies()
        asked, given = steps.questions(self.root, slug), {}
        for entry in result["answers"]:
            if (not isinstance(entry, dict) or set(entry) != {"question", *bodies} or type(entry["question"]) is not int
                    or any(entry[b] not in {"yes", "no"} for b in bodies) or entry["question"] in given):
                return "The checker did not answer the form check in the right way"
            given[entry["question"]] = entry
        if set(given) != set(range(1, len(asked) + 1)):
            return f"The checker answered {len(given)} of the {len(asked)} questions of the form check"
        if result["result"] == "pass" and any(entry[b] == "no" for entry in given.values() for b in bodies):
            return "The check says pass, but one answer in the form check is no"
        tool = steps.load_tool(self.root, "check_form")
        with open(os.devnull, "w", encoding="utf-8") as quiet, redirect_stdout(quiet):
            tool.fill(slug, [given[n] for n in sorted(given)])
        page = steps.output(slug, "pose") + ANSWERED
        written = {page: self.records.version(self.root / page)}
        with nullcontext(inside) if inside else self._current(job) as (db, current):  # it still belongs to this job, so nobody takes it for the work of a stranger
            if current is not None:
                self._save(db, current, delivered=current["delivered"] | written)
                self._remember(db, current, written)
        return ""

    @staticmethod
    def _look_at(job):
        return f"Look at the {'pose' if job['step'] == 'pose' else 'video'} in Approvals"

    def _finish_check(self, db, job, result, saved):
        outcome = result["result"]
        if not saved:
            log = Path(job["folder"]) / "save.txt"
            why = ". The reason is in save.txt in its private folder" if log.is_file() and log.stat().st_size else ""
            self._finish(db, job, result, "stuck", f"The check could not be saved{why}")
            return
        job["failures"] = 0
        if outcome == "fix":
            self._fix(db, job, result, result["fix"])
        elif outcome == "ask":
            question = "\n".join(result["ask"])
            self._finish(db, job, result, "ben", question, question=question)
        elif job["step"] in {"pose", "film"}:
            self._finish(db, job, result, "ben", self._look_at(job), question="")
        elif job["step"] == "brief" and (problem := self.records.brief_problem(job["subject"])):
            self._finish(db, job, result, "stuck", problem)
        else:
            self._finish(db, job, result, "done")


    def tick(self):
        # A single real tick needs the same cross-process lease as a full run.
        return self._tick() if self.pretend else self.run(limit=1)

    def _tick(self):
        started, finished = [], []
        if not self.db.is_file():
            return {"started": started, "finished": finished, "active": 0}
        with self.reader() as db:
            jobs = self._jobs(db)
        for job in jobs:
            if job["state"] not in ACTIVE or job.get("chat"):
                continue
            live = workers.alive(job["pid"], job["pid_started"])
            timed_out = live and time.time() - job["started_at"] >= self._minutes(role(job)) * 60
            if live and not timed_out:
                continue
            if timed_out:
                workers.stop(job["pid"], job["pid_started"])
            self._collect(job, timed_out)
            finished.append(job["id"])
        self._look_again(finished)
        with self.reader() as db:
            jobs = self._jobs(db)
        changes = self._git_changes() if any(job["state"] in READY for job in jobs) else []
        for job in jobs:
            if job["state"] not in READY:
                continue
            with self.reader() as db:
                rows = {row["id"]: row for row in self._jobs(db)}
                job = rows[job["id"]]
                ready = job["state"] in READY and not self._why(db, job, rows, changes, True)
            if ready:
                launched = self._start(job, changes)
                if launched is None:
                    continue
                if launched:
                    started.append(job["id"])
                elif job["id"] not in finished:
                    finished.append(job["id"])
        with self.reader() as db:
            active = sum(job["state"] in ACTIVE and not job.get("chat") for job in self._jobs(db))
        return {"started": started, "finished": finished, "active": active}

    def _look_again(self, finished):
        """Notice what changed outside the jobs: a delivered file that somebody edited, and Ben's answers."""
        with self.reader() as db:
            jobs = self._jobs(db)
        for job in jobs:
            state = job["state"]
            looks = state == "ben" and bool(job["look"]) and job.get("question") == job["look"]
            if state not in {"to_check", "ben"} or (state == "ben" and not looks and (job.get("question") or not job["delivered"])):
                continue
            try:
                changed = self._delivery_problem(job)
            except Refused as exc:
                changed = str(exc)
            if changed and looks:  # Ben's yes belongs to the exact files that he saw
                self._settle(job, self._save, state="to_check", question="", delivered=self._delivery(job),
                             reason=f"{changed} changed after the check")
            elif changed:
                self._settle(job, self._save, state="stuck", return_state=state, output_conflict=True,
                             reason=f"Somebody changed {changed} after the AI delivered it")
            elif state == "ben" and job["step"] in {"pose", "film"}:
                check, _ = self.records.review(job["subject"], job["step"])
                if check != "pass":
                    self._settle(job, self._save, state="to_check",
                                 reason=f"The {job['step']} check {self.records.CHECK_WORDS[check]}")
                else:
                    kind, slug = job["step"], job["subject"]
                    declined = self.records.declined(kind, slug)
                    approved = self.records.approved(kind, slug)
                    if set(job["characters"]) - approved - declined.keys():
                        continue
                    reasons = [declined[b]["why"] for b in job["characters"] if b in declined]
                    if reasons:
                        self._settle(job, self._fix, None, reasons)
                    else:
                        self._settle(job, self._save, state="done", reason="")
                    if job["id"] not in finished:
                        finished.append(job["id"])

    def _hope(self):
        """Can something still happen without a new command? A plan resets, Ben answers in the dashboard, or a chat hands in.
        It begins with the jobs where somebody is busy, and adds each job that waits only for these. The rest needs a person."""
        with self.reader() as db:
            jobs = {job["id"]: job for job in self._jobs(db)}
            if any(job.get("cancel_pending") for job in jobs.values()):
                return True  # a worker is being stopped, and then its files are free
            changes = self._git_changes()
            busy = {id for id, job in jobs.items() if not job["paused"] and job["state"] in ACTIVE | {"ben"}}
            repair = any(jobs[id]["step"] in steps.KINDS for id in busy)  # it can bring the body move or the skill that is missing
            waits = {}
            for id, job in jobs.items():
                if job["paused"] or job["state"] not in READY:
                    continue
                if not repair and steps.gate(self.records, self.root, job["subject"], job["step"], job["characters"]):
                    continue
                why = self._why(db, job, jobs, changes, True)
                if why.endswith("is not connected yet") or why.startswith("Missing input"):
                    continue
                waits[id] = ({other for other in job["needs"] if jobs.get(other, AWAY)["state"] != "done"}
                             | {other for other in job["after"] if jobs.get(other, AWAY)["state"] not in AFTER}
                             | {other for other in jobs if self._ownership(db, job, jobs[other], changes)})
            while more := {id for id, others in waits.items() if id not in busy and others <= busy}:
                busy |= more
            return any(jobs[id]["step"] not in steps.KINDS for id in busy)

    def run(self, limit=None, keep=False, say=None):
        """Work until nothing is free any more. keep: then wait, look again, and go on, until only stopped jobs are left."""
        last = {"started": [], "finished": [], "active": 0}
        if not self.db.is_file():
            return last
        pid = os.getpid()
        stamp = workers.process_started(pid)
        if stamp is None:
            raise Refused("The manager could not read its process start time")
        with self.transaction() as db:
            owner = self._meta(db, "run")
            if owner and workers.alive(*owner):
                raise Refused("The manager is already running")
            self._set_meta(db, "run", [pid, stamp])
        self._plan_blocked = set()
        self._sandbox_binary = None
        asked = time.time()
        try:
            while limit is None or limit > 0:
                last = self._tick()
                if say and (last["started"] or last["finished"]):
                    say(last)
                if not (last["active"] or last["finished"]):
                    if not keep or not self._hope():
                        break
                    if time.time() - asked > ASK_AGAIN:  # a plan without a known reset time
                        self._plan_blocked.clear()
                        asked = time.time()
                    time.sleep(self.settings["look_again_seconds"])
                    continue
                if limit is not None:
                    limit -= 1
                    if not limit:
                        break
                time.sleep(self.settings["poll_seconds"])
        finally:
            with self.transaction() as db:
                if self._meta(db, "run") == [pid, stamp]:
                    self._set_meta(db, "run", None)
        return last

    def _pause(self, id, paused):
        if id is None and not self.db.is_file():
            return
        if not self.db.is_file():
            raise Refused(f"There is no job {id}")
        with self.transaction() as db:
            if id is None:
                self._set_meta(db, "paused", paused)
            else:
                self._save(db, self._job(db, id), paused=paused)

    def pause(self, id=None):
        self._pause(id, True)

    def resume(self, id=None):
        self._pause(id, False)

    def cancel(self, id):
        if not self.db.is_file():
            raise Refused(f"There is no job {id}")
        with self.transaction() as db:
            job = self._job(db, id)
            if job["state"] == "cancelled":
                return
            if job["state"] == "done":
                raise Refused(f"Job {id} is {job['state']}")
            processes = []
            if job["state"] in ACTIVE or job.get("cancel_pending"):
                processes.append((job["pid"], job["pid_started"]))
                if job.get("review_process"):
                    processes.append(job["review_process"])
                self._save(db, job, state="stuck", cancel_pending=True, reason="Stopping the worker")
            else:
                self._save(db, job, state="cancelled", reason="")
                return
        try:
            for pid, started in processes:
                workers.stop(pid, started)
                if workers.alive(pid, started):
                    raise OSError("The worker did not stop")
        except OSError:
            self._settle(job, self._save, reason="The worker could not be stopped. Cancel again")
            raise
        self._settle(job, self._save, state="cancelled", reason="", cancel_pending=False,
                     pid=None, pid_started=None, review_process=None)

    def retry(self, id, ben_said=None):
        if not self.db.is_file():
            raise Refused(f"There is no job {id}")
        with self.transaction() as db:
            job = self._job(db, id)
            if job["state"] != "stuck":
                raise Refused("Only a stuck job can be retried")
            if job.get("cancel_pending"):
                raise Refused("The worker could not be stopped. Cancel again")
            words = ben_said.strip() if isinstance(ben_said, str) else ""
            if self._needs_ben(job) and not words:
                raise Refused(f"{id} failed again and again, so only Ben can let it go on. Show him the results side by side, and what "
                              "professionals do. Then: retry " + id + ' --ben-said "his words"')
            if job.get("output_conflict") and (changed := self._still_in_the_way(job)):
                raise Refused(f"Somebody changed {changed}. Put the old file back, or cancel this job and add it again with the right writer")
            if words:
                append_line(self.root / "_manager/decisions.jsonl", safe(dict(
                    date=date.today().isoformat(), job=id, subject=job["subject"], step=job["step"],
                    question=f"May it go on? {job['reason']}", ben_said=words), self.root, 4000))
            previous = job.get("return_state") or FIRST[job["start"]]
            self._save(db, job, state=previous, reason=(job["question"] or self._look_at(job)) if previous == "ben" else "",
                       failures=0, output_conflict=False, **{key: 0 if words else job.get(key, 0) for key in COUNTS})

    def book(self, ai, why):
        """A chat wants to start this AI itself, for a check. That start counts like every other one. (starts today, the most)"""
        if not why.strip():
            raise Refused("Say what this start is for")
        self.plan_allows(ai)
        with self.transaction(create=True) as db:
            return self._count_start(db, ai), self.settings["limits"][ai]["jobs_per_day"]

    def plan_allows(self, ai):
        """Refused when the plan of this AI is full, or when nobody can read it. This counts nothing."""
        plan = workers.adapter(ai).plan(self.settings["limits"][ai]["stop_at_percent"])[1]
        if plan["reason"]:
            raise Refused(f"{plan['reason']}. Do not start {AIS[ai]} now")

    def _count_start(self, db, ai):
        """Count one start of today, or Refused when the day is full. Inside a transaction, so two starts never share a place."""
        key = ai + "_day_" + str(date.today())
        started = self._meta(db, key, 0)
        if started >= self.settings["limits"][ai]["jobs_per_day"]:
            raise Refused(f"{AIS[ai]} had its {started} starts for today. Do not start it. The count begins again at midnight")
        self._set_meta(db, key, started + 1)
        return started + 1

    def answer(self, id, ben_said, yes=None):
        """Save what Ben said. yes: True or False when he looked at finished work, None for an answer to a question."""
        if not isinstance(ben_said, str) or not ben_said.strip():
            raise Refused("Write Ben's answer")
        if not self.db.is_file():
            raise Refused(f"There is no job {id}")
        self._look_again([])
        with self.transaction() as db:
            job = self._job(db, id)
            if job["state"] != "ben" or not job.get("question"):
                raise Refused("This job is not waiting for an answer")
            looks = bool(job["look"]) and job["question"] == job["look"]
            if looks and yes is None:
                raise Refused("Ben looked at finished work. Say if it is a yes or a no")
            decision = dict(date=date.today().isoformat(), job=id, subject=job["subject"], step=job["step"],
                            question=job["question"], ben_said=ben_said)
            if looks:
                decision["yes"] = yes
            append_line(self.root / "_manager/decisions.jsonl", safe(decision, self.root, 4000))
            if looks and yes:
                self._save(db, job, state="done", reason="", answers=job["answers"] + [ben_said], question="")
                return
            if looks:
                self._save(db, job, state="to_fix", reason=self._reason(ben_said), findings=[ben_said], rounds=0, starts=0, stops=0,
                           return_state="to_fix", question="")
                return
            has_output = any(self._delivery(job).values()) and job["step"] not in steps.KINDS
            state = "to_fix" if job.get("worker_role") == "check" or has_output else "queued"
            self._save(db, job, state=state, reason="", answers=job["answers"] + [ben_said], question="", starts=0, stops=0)

    def status(self, extra_fields=(), private=False):
        fields = ("id", "subject", "step", "workspace", "stage", "state", "reason", "writer",
                  "reviewer", "rounds", "failures", "started", "updated", "paused")
        with self.reader() as db:
            jobs = {job["id"]: job for job in self._jobs(db)}
            owner = self._meta(db, "run")
            paused = self._meta(db, "paused", False)
            usage = {}
            if private and not self.pretend:
                for ai in AIS:
                    started = self._meta(db, ai + "_day_" + str(date.today()), 0)
                    if started or self.settings["workers"].get(ai, {}).get("connected") is True:
                        usage[ai] = dict(self._meta(db, ai + "_plan", {}), started_today=started,
                                         most_today=self.settings["limits"].get(ai, {}).get("jobs_per_day"))
            changes = self._git_changes() if any(job["state"] in READY for job in jobs.values()) else []
            counts, rows = dict.fromkeys(STATES, 0), []
            for job in jobs.values():
                state = job["state"]
                counts[state] += 1
                row = {key: job[key] for key in (*fields, *extra_fields) if key in job}
                row["ai"] = job["writer"] if state == "working" else job["reviewer"] if state == "checking" else ""
                row["why_not"] = self._why(db, job, jobs, changes) if state in READY else job["reason"]
                rows.append(row)
        next_steps = []
        slugs = steps.batches(self.root)
        for slug in slugs:
            for step in steps.NEEDS:
                state = steps.state(self.records, self.root, slug, step)
                if state != "done":
                    if step != "pose" or not self.records.moves_problem(slug):
                        next_steps.append({"slug": slug, "step": step, "state": state})
                    break
            if len(next_steps) == 10:
                break
        today = date.today().isoformat()
        return {**usage, "made": now(), "paused": paused, "running": bool(owner and workers.alive(*owner)), "jobs": rows,
                "counts": counts, "done_today": sum(job["state"] == "done" and
                                                  job.get("done_at", job["updated"]).startswith(today)
                                                  for job in jobs.values()),
                "exercises": {"total": len(slugs), "next": next_steps}}

    def show(self, id):
        with self.reader() as db:
            job = self._job(db, id)
        return {key: value for key, value in job.items() if key != "manifest"}

    def history(self, subject):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", subject):
            raise Refused("Use letters, numbers, dashes or underscores for the subject")
        path = self.root / "_manager/handovers" / f"{subject}.jsonl"
        if not path.is_file():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

