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
from contextlib import closing, contextmanager, suppress
from datetime import date, datetime
from pathlib import Path, PureWindowsPath

if __package__:
    from . import steps, workers
else:
    import steps
    import workers

HERE = Path(__file__).resolve().parent
STATES = ("queued", "working", "to_check", "checking", "to_fix", "ben", "stuck", "cancelled", "done")
ACTIVE = {"working", "checking"}
READY = {"queued", "to_check", "to_fix"}
CLOSED = {"done", "cancelled"}
AFTER = CLOSED | {"ben", "stuck"}
AIS = {"claude": "Claude", "codex": "Codex"}
COPY_SECONDS = 4  # to wait for busy files. Copying and putting back together stay below the 10 seconds of the database
PREFIX = {"cards": "CARDS", "animations": "ANIM", "app": "APP"}
REQUIRED = {"subject", "step", "goal", "inputs", "outputs", "writer", "reviewer", "done_when", "stop_when"}
DEFAULTS = {"support": [], "start": "write", "findings": [], "needs": [], "after": [],
            "characters": [], "request": ""}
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


def linked(path):
    return path.is_symlink() or path.is_junction()


def check_path(root, name, output=False):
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
    if output and protected(name):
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
    return "check" if job["state"] in {"to_check", "checking"} else "write"


def worker_ai(job):
    return job["reviewer"] if role(job) == "check" else job["writer"]


def result_schema(current):
    fields = {}
    for key, value in RESULTS[current].items():
        if isinstance(value, list):
            fields[key] = {"type": "array", "items": {"type": "string"}}
        elif isinstance(value, dict):
            fields[key] = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}
        else:
            fields[key] = {"type": "string"}
    fields["result"]["enum"] = sorted(OUTCOMES[current])
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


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
        return [json.loads(row[0]) for row in db.execute("SELECT data FROM jobs ORDER BY number")] if db else []

    @staticmethod
    def _meta(db, key, default=None):
        row = db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone() if db else None
        return json.loads(row[0]) if row else default

    @staticmethod
    def _set_meta(db, key, value):
        db.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, dump(value)))

    @staticmethod
    def _save(db, job, **changes):
        if changes.get("state") == "done" and job["state"] != "done":
            changes["done_at"] = now()
        job.update(changes, updated=now())
        db.execute("UPDATE jobs SET data = ? WHERE id = ?", (dump(job), job["id"]))

    @staticmethod
    def _job(db, id):
        row = db.execute("SELECT data FROM jobs WHERE id = ?", (id,)).fetchone() if db else None
        if not row:
            raise Refused(f"There is no job {id}")
        return json.loads(row[0])

    @staticmethod
    def _written(db, path, version):
        return db.execute("SELECT ai, model FROM written WHERE path = ? AND version = ?",
                          (path, version)).fetchone() if db and version else None

    def _remember(self, db, job, versions):
        db.executemany("INSERT OR REPLACE INTO written VALUES (?, ?, ?, ?, ?)",
                       [(name, version, job["writer"], job["writer_model"], job["id"])
                        for name, version in versions.items() if version])

    def _files(self, rules, root=None, outputs=False):
        root = self.root if root is None else root
        paths = set()
        for rule in rules:
            check_path(root, rule, outputs)
            if rule.endswith("/"):
                paths.update(name for name in tree(root, root / rule)
                             if not python_cache(name) and (not outputs or not protected(name)))
            else:
                paths.add(rule)
        for name in paths:
            check_path(root, name, outputs)
        return sorted(paths)

    def _versions(self, rules, outputs=False):
        return {name: self.records.version(self.root / name) for name in self._files(rules, outputs=outputs)}

    def _missing(self, rule, root=None, output=False):
        root = self.root if root is None else root
        path = root / rule
        if rule.endswith("/"):
            return not path.is_dir() or (output and not self._files([rule], root, outputs=True))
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
        if job["step"] not in {*steps.NEEDS, "app"}:
            raise Refused(f"Unknown step: {job['step']}")
        if job["step"] != "app" and job["subject"] not in steps.catalog(self.root):
            raise Refused(f"Unknown exercise: {job['subject']}")
        if (job["writer"] not in AIS or job["reviewer"] not in AIS
                or not self.records.different(job["writer"], job["reviewer"])):
            raise Refused("The writer and checker must be from different AI companies")
        if job["start"] not in {"write", "check", "fix"}:
            raise Refused(f"Unknown start: {job['start']}")
        for field in ("inputs", "support", "outputs", "needs", "after", "characters", "findings"):
            value = job[field]
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                raise Refused(f"Use a list of text for {field}")
            if field in {"inputs", "support", "outputs"}:
                self._files(value, outputs=field == "outputs")
        if job["step"] in {"pose", "film"}:
            bodies = self.records.bodies()
            job["characters"] = list(dict.fromkeys(job["characters"] or bodies))
            if any(body not in bodies for body in job["characters"]):
                raise Refused("Unknown character")
        if job["start"] in {"check", "fix"}:
            for name in job["outputs"]:
                if self._missing(name, output=True):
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
        info = steps.NEEDS.get(job["step"], {"workspace": "app", "stage": "app"})
        number = db.execute("SELECT COALESCE(MAX(number), 0) + 1 FROM jobs").fetchone()[0]
        id = f"{PREFIX[info['workspace']]}-{number:04d}"
        start = job["start"]
        model = ""
        versions = self._versions(job["outputs"], outputs=True)
        if any(versions.values()):
            saved = self.records.review(job["subject"], job["step"])[1] if job["step"] != "app" else {}
            for path, version in versions.items():
                author = self._file_author(db, path, version, saved)
                if author:
                    writer, saved_model = author
                    if writer != job["writer"]:
                        raise Refused(f"{path} was written by {AIS[writer]}, not by {AIS[job['writer']]}")
                    model = model or saved_model
        delivered = versions if start != "write" else {}
        job = dict(job, id=id, workspace=info["workspace"], stage=info["stage"],
                   state={"write": "queued", "check": "to_check", "fix": "to_fix"}[start],
                   reason="", rounds=0, failures=0, attempt=0, pid=None, pid_started=None, folder="",
                   started="", updated=now(), base={}, delivered=delivered, answers=[], writer_model=model if delivered else "",
                   usage={}, paused=False)
        db.execute("INSERT INTO jobs VALUES (?, ?, ?)", (number, id, dump(job)))
        self._remember(db, job, delivered)
        return id

    def add(self, job):
        job = self._validate(job)
        if not self.db.exists() and (job["needs"] or job["after"]):
            raise Refused(f"There is no job {(job['needs'] + job['after'])[0]}")
        with self.transaction(create=True) as db:
            return self._insert(db, job)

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
                    notes.append(f"{slug} {step} waits for Ben's answer")
                    break
                job = steps.make(self.records, self.root, slug, step)
                if step == "film":
                    bodies = self.records.bodies()
                    chosen = characters or bodies
                    job["outputs"] = steps.film_files(slug, chosen)
                    job["inputs"] += [name for name in steps.film_files(slug, [b for b in bodies if b not in chosen])
                                      if (self.root / name).is_file()]
                if action in {"check", "fix"}:
                    ai, _ = self._author(db, slug, step, writer)
                    if ai is None:
                        files = self.records.files(slug, step)
                        name = files[0].relative_to(self.root).as_posix() if files else job["outputs"][0]
                        notes.append(f"I do not know which AI wrote {name}. Say it with --writer.")
                        draft = []
                        break
                    jobs_roles = {"writer": ai, "reviewer": next(other for other in AIS if other != ai)}
                else:
                    jobs_roles = self.settings["roles"][step]
                findings = steps.findings(self.records, slug, step, characters) if action == "fix" else []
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
        return [slug for slug in steps.batches(self.root) if slug not in open_slugs and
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

    @staticmethod
    def _ownership(job, other):
        if (other["id"] == job["id"] or not other["attempt"] or other["state"] in CLOSED):
            return ""
        for name in job["outputs"]:
            if any(overlap(name, path) for path in other["inputs"] + other["outputs"]):
                return name
        return next((name for name in job["inputs"] if any(overlap(name, path) for path in other["outputs"])), "")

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

    def _why(self, db, job, jobs, changes, dispatch=False):
        if self._meta(db, "paused", False):
            return "Everything is paused"
        if job["paused"]:
            return "This job is paused"
        for key, allowed in (("needs", {"done"}), ("after", AFTER)):
            for id in job[key]:
                if jobs[id]["state"] not in allowed or jobs[id].get("cancel_pending"):
                    return f"Job {id} is {jobs[id]['state']}"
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
        if not self.pretend:
            if ai == "claude" and current == "write":
                return "Claude only checks. Codex writes"
            if self.settings["workers"].get(ai, {}).get("connected") is not True:
                return f"{AIS[ai]} is not connected yet"
            if workers.throwaway(self.root):
                return "Pretend projects cannot start a real AI"
            if not workers.WINDOWS:
                return f"Real {AIS[ai]} jobs require Windows"
            if reason := self._budget(db, ai, current, dispatch):
                return reason
        for other in jobs.values():
            path = self._ownership(job, other)
            if path:
                return f"Job {other['id']} owns {path}"
        blender = current == "write" and job["step"] in {"pose", "film"}
        output_rules = job["outputs"] + (["animations/_tools/", "animations/_shared/"] if blender else [])
        if changes is None:
            return "Git could not say which files have unsaved work"
        for name in changes:
            # Ben's approval lives beside the pose, but is never a worker output.
            if job["step"] in {"pose", "film"} and name == steps.output(job["subject"], job["step"]) + "approved.md":
                continue
            if any(includes(path, name) for path in output_rules):
                if not self._written(db, name, self.records.version(self.root / name)):
                    return f"Another chat has unsaved work in {name}"
        active = [row for row in jobs.values() if row["state"] in ACTIVE or row.get("cancel_pending")]
        if len(active) >= self.settings["max_workers"]:
            return "All worker places are taken"
        if blender and sum(row["worker_role"] == "write" and row["step"] in {"pose", "film"}
                           for row in active) >= self.settings["max_blender"]:
            return "All Blender places are taken"
        return ""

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
        fields = dict(job, delivery=delivery, result=json.dumps(RESULTS[job["role"]], ensure_ascii=False, indent=2))
        for key, value in fields.items():
            if isinstance(value, list):
                fields[key] = "\n".join("- " + " ".join(str(entry).splitlines()) for entry in value) or "- none"
        return part.format_map(fields) + "\n"

    def _start(self, job, changes):
        current = role(job)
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
                return None
        attempt = job["attempt"] + 1
        folder = self.local / "work" / f"{job['id']}-{attempt}"
        while True:
            try:
                folder.mkdir()
                break
            except FileExistsError:
                attempt += 1
                folder = self.local / "work" / f"{job['id']}-{attempt}"
        project = folder / "project"
        project.mkdir()
        model = "pretend" if self.pretend else self.settings["workers"][ai]["model"]
        attempt_fields = dict(attempt=attempt, folder=str(folder), return_state=job["state"], worker_role=current,
                              worker_model=model, pid=None, pid_started=None, review_before=None, review_process=None)
        try:
            inputs = self._versions(inputs)
            outputs = self._versions(outputs, outputs=True)
            raw = {name: content_hash(self.root / name) for name in outputs}
            for name in files:
                source = self.root / name
                if source.is_file():
                    target = project / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                    if name in outputs:
                        without_approval(target, job["step"])
            pictures = [name for name in sorted(inputs.keys() | outputs.keys())
                        if Path(name).suffix.lower() in {".png", ".webp"}] if current == "check" else []
            fields = ("id", "attempt", "subject", "step", "goal", "inputs", "outputs", "characters",
                      "findings", "answers", "done_when", "stop_when")
            details = {key: job[key] for key in fields}
            details.update(attempt=attempt, role=current, pictures=pictures, ai=ai, model=model)
            if current == "check":
                details["findings"] = []
            if not self.pretend:
                details = safe(details, self.root, 4000)
                (folder / "schema.json").write_text(dump(result_schema(current)), encoding="utf-8")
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
                    seconds = self.settings["max_minutes"][current] * 60
                    pid, pid_started = workers.start(ai, model, folder, self.pretend, seconds)
                    if not self.pretend:
                        if pid_started is None:
                            raise OSError(f"Could not identify the {AIS[ai]} wrapper")
                        key = ai + "_day_" + str(date.today())
                        self._set_meta(db, key, self._meta(db, key, 0) + 1)
                except (OSError, ValueError, workers.NotConnected) as exc:
                    self._failure(db, fresh, f"The worker could not start. {exc}")
                    return False
                self._save(db, fresh, state="checking" if current == "check" else "working", reason="",
                           started=now(), started_at=time.time(), pid=pid, pid_started=pid_started,
                           base=inputs | outputs, base_inputs=inputs, base_outputs=outputs, raw_outputs=raw,
                           manifest=manifest, pictures=pictures, real=not self.pretend,
                           resets=[reset for _, reset in plan["windows"]] if not self.pretend else [])
            else:
                shutil.rmtree(folder)
                return False
        if not self.pretend:
            workers.release(pid, [args, binary[1], model, pictures])
        return True

    def _handover(self, job, result, state):
        current = job["worker_role"]
        fields = ("request", "workspace", "stage", "step", "subject")
        data = {key: job[key] for key in fields}
        data.update(time=now(), job=job["id"], role=current, ai=job["reviewer" if current == "check" else "writer"],
                    model=result.get("model") or job["worker_model"] or "unknown", result=state, round=job["rounds"],
                    summary=result.get("done", result.get("checked", "")),
                    files=job.get("base", {}) if current == "check" else job["delivered"],
                    sources=result.get("sources", []), checks=result.get("checks", []),
                    findings=result.get("findings", result.get("fix", [])),
                    question=result.get("question") or "\n".join(result.get("ask", [])),
                    remaining=result.get("remaining", []), next=result.get("next", ""), usage=result.get("usage", {}))
        append_line(self.root / "_manager/handovers" / f"{job['subject']}.jsonl", safe(data, self.root))

    def _failure(self, db, job, reason):
        failures = job["failures"] + 1
        state = "stuck" if failures >= self.settings["max_failures"] else job["return_state"]
        self._save(db, job, state=state, reason=self._reason(reason), failures=failures, pid=None, pid_started=None)
        self._handover(job, {"checked": reason}, "failed")

    def _finish(self, db, job, result, state, reason="", **changes):
        self._save(db, job, state=state, reason=self._reason(reason), pid=None, pid_started=None,
                   usage=result["usage"], **changes)
        self._handover(job, result, state)

    def _reason(self, reason):
        return safe(" ".join(reason.splitlines()), self.root)

    def _fix(self, db, job, result, findings):
        rounds = job["rounds"] + 1
        stuck = rounds >= self.settings["max_rounds"]
        changes = dict(state="stuck" if stuck else "to_fix", rounds=rounds, findings=findings,
                       reason=f"still wrong after {rounds} checks" if stuck else findings[0],
                       return_state="to_fix")
        if result is None:
            # Ben's decision already has a history entry. It isn't an AI handover.
            changes["reason"] = self._reason(changes["reason"])
            self._save(db, job, **changes)
            return
        if job["worker_role"] == "write":
            result = dict(result, findings=findings)
        else:
            result = dict(result, fix=findings)
        self._finish(db, job, result, **changes)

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

    def _collect(self, job, timed_out=False):
        if timed_out:
            self._settle(job, self._failure, "The worker ran out of time")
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
            blank = RESULTS[current]
            if (not isinstance(result, dict)
                    or any(type(result.get(key)) is not type(value) for key, value in blank.items())
                    or result["result"] not in OUTCOMES[current]
                    or set(result) != set(blank)
                    or any(not isinstance(item, str) for key in blank if isinstance(blank[key], list)
                           for item in result[key])):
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
        return first_change(job["delivered"], self._versions(job["outputs"], outputs=True))

    def _write_conflict(self, job, manifest, changes):
        names = self._files(job["outputs"], outputs=True)
        raw = job["raw_outputs"]
        return next((name for name in sorted(raw.keys() | set(names))
                     if (present := content_hash(self.root / name)) != raw.get(name, "")
                     and (name not in changes or present != manifest[name])), "")

    def _collect_write(self, job, result, project, manifest):
        old = job["manifest"]
        rules = job["outputs"]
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
        if job["return_state"] == "to_fix" and job["step"] in {"pose", "film"}:
            # Compare the proposed media with Ben's history before copying it back.
            # Changing only a check file must not turn an old no into a new review.
            history = self.records.json_lines(self.root / "animations/stages/approval-history.jsonl")
            declined = steps.load_records(project, self.root).declined(job["step"], job["subject"], history)
            reasons = [declined[b]["why"] for b in job["characters"] if b in declined]
            if reasons:
                self._settle(job, self._fix, result, reasons)
                return
        if job["return_state"] == "to_fix" and not any(
                self.records.version(project / name) != job["base_outputs"].get(name, "") for name in changes):
            self._settle(job, self._failure, "The writer did not change anything in the fix")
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
                if present != job["raw_outputs"].get(name, ""):
                    raise Refused(f"Somebody else changed {name} while the AI worked")
                if target.is_file():
                    old = backup / name
                    old.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(target, old)
                target.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as file:
                    staged[name] = Path(file.name)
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
                        if when_free(lambda: self._swap(job, name, file)):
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

    def _swap(self, job, name, file):
        """Replace one output. Look again at each try, because somebody may change the file while we wait."""
        target = self.root / name
        check_path(self.root, name, output=True)
        present = content_hash(target)
        if present == content_hash(file):
            return False
        if present != job["raw_outputs"].get(name, ""):
            raise Refused(f"Somebody else changed {name} while the AI worked")
        os.replace(file, target)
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

    def _script_check(self, job, folder):
        try:
            if job["step"] == "film":
                details = read_json(folder / "job.json")
                if not isinstance(details, dict) or details.get("characters") != job["characters"]:
                    return ["The film check lost its character list"]
            return steps.script_check(job["step"], job["subject"], folder, self.root)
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
        changed = first_change(job["base"], self._versions(job["inputs"]) | self._versions(job["outputs"], outputs=True))
        if changed:
            self._settle(job, self._finish, result, "to_check", f"{changed} changed during the check, so check again")
            return
        pictures = set(job["pictures"])
        needed = set(job["base"])
        if job["step"] != "app":
            needed.update(self.records.inputs(job["subject"], job["step"]))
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
        # Film checks use job.json to select characters from the verified copy.
        folder = Path(job["folder"]) if job["step"] == "film" else self.root
        problems = self._script_check(job, folder)
        changed = first_change(job["base"], self._versions(job["inputs"]) | self._versions(job["outputs"], outputs=True))
        if changed:
            self._settle(job, self._finish, result, "to_check", f"{changed} changed during the check, so check again")
            return
        if problems:
            self._settle(job, self._fix, result, problems)
            return
        saved = job["step"] == "app" or self._record_review(job, result)
        if not saved and (changed := first_change(
                job["base"], self._versions(job["inputs"]) | self._versions(job["outputs"], outputs=True))):
            self._settle(job, self._finish, result, "to_check", f"{changed} changed during the check, so check again")
            return
        with self._current(job) as (db, current):
            if current is not None:
                self._finish_check(db, current, result, saved)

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
            item = "pose" if job["step"] == "pose" else "video"
            self._finish(db, job, result, "ben", f"Look at the {item} in Approvals", question="")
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
            if job["state"] not in ACTIVE:
                continue
            live = workers.alive(job["pid"], job["pid_started"])
            timed_out = live and time.time() - job["started_at"] >= self.settings["max_minutes"][role(job)] * 60
            if live and not timed_out:
                continue
            if timed_out:
                workers.stop(job["pid"], job["pid_started"])
            self._collect(job, timed_out)
            finished.append(job["id"])
        with self.reader() as db:
            jobs = self._jobs(db)
        for job in jobs:
            state = job["state"]
            if state not in {"to_check", "ben"} or (state == "ben" and job.get("question")):
                continue
            try:
                changed = self._delivery_problem(job)
            except Refused as exc:
                changed = str(exc)
            if changed:
                self._settle(job, self._save, state="stuck", output_conflict=True,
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
            active = sum(job["state"] in ACTIVE for job in self._jobs(db))
        return {"started": started, "finished": finished, "active": active}

    def run(self, limit=None):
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
        try:
            while limit is None or limit > 0:
                last = self._tick()
                if not (last["active"] or last["finished"]):
                    break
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

    def retry(self, id):
        if not self.db.is_file():
            raise Refused(f"There is no job {id}")
        with self.transaction() as db:
            job = self._job(db, id)
            if job["state"] != "stuck":
                raise Refused("Only a stuck job can be retried")
            if job.get("cancel_pending"):
                raise Refused("The worker could not be stopped. Cancel again")
            if job.get("output_conflict"):
                raise Refused("Somebody changed the output. Cancel this job and add it again with the right writer")
            previous = job.get("return_state", "queued")
            self._save(db, job, state=previous, reason="", failures=0, rounds=0)

    def answer(self, id, ben_said):
        if not isinstance(ben_said, str) or not ben_said.strip():
            raise Refused("Write Ben's answer")
        if not self.db.is_file():
            raise Refused(f"There is no job {id}")
        with self.transaction() as db:
            job = self._job(db, id)
            if job["state"] != "ben" or not job.get("question"):
                raise Refused("This job is not waiting for an answer")
            decision = dict(date=date.today().isoformat(), job=id, subject=job["subject"], step=job["step"],
                            question=job["question"], ben_said=ben_said)
            append_line(self.root / "_manager/decisions.jsonl", safe(decision, self.root, 4000))
            has_output = any(self._versions(job["outputs"], outputs=True).values())
            state = "to_fix" if job.get("worker_role") == "check" or has_output else "queued"
            self._save(db, job, state=state, reason="", answers=job["answers"] + [ben_said], question="")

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
                    if self.settings["workers"].get(ai, {}).get("connected") is True:
                        plan = self._meta(db, ai + "_plan", {})
                        usage[ai] = dict(plan, started_today=self._meta(db, ai + "_day_" + str(date.today()), 0))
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

