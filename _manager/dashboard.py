"""The local workout dashboard. Run with python -B _manager/dashboard.py."""
import argparse
import contextlib
import errno
import hashlib
import hmac
import http.client
import json
import os
import re
import secrets
import shutil
import socket
import sqlite3
import stat
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote

if __package__:
    from . import pretend, steps
    from .chats import Board
    from .core import CLOSED, Refused, check_path, now, safe
    from .manager import remove_readonly
else:
    import pretend
    import steps
    from chats import Board
    from core import CLOSED, Refused, check_path, now, safe
    from manager import remove_readonly

ROOT = Path(__file__).resolve().parent.parent
JOB_FIELDS = ("id subject step workspace stage state paused ai writer writer_model reviewer rounds failures "
              "started updated needs after characters request goal done_when outputs delivered findings question answers usage "
              "title look").split()
LOG_FIELDS = "time role ai model result round summary checks findings question remaining next usage".split()
TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml",
         ".mp4": "video/mp4", ".pdf": "application/pdf"}
MEDIA = ("animations/stages/", "app/public/")
BOOKS = "exercise-cards/sources/"
PORTS = 5
LIMIT = 64 * 1024
CHUNK = 32 * 1024
CSP = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "connect-src 'self' https://api.github.com https://raw.githubusercontent.com; "
       "img-src 'self' blob: data: https://raw.githubusercontent.com; "
       "media-src 'self' blob: data: https://raw.githubusercontent.com; "
       "base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
SKIP_WATCH = {"progress.html", "exercise-cards/tracker.json", "exercise-cards/sources", "_shared/body"}
RESTART = "The rules on this computer changed. Close the dashboard and start it again."
MANAGER_FILES = "chats core dashboard film_room manager pretend steps workers".split()
TRACKER_FILES = "check_briefs check_cards check_forms common make_tracker record_review".split()


def allowlisted_paths(root, names):
    paths = []
    for name in names:
        try:
            check_path(root, name, output=True)
        except (OSError, Refused):
            continue
        paths.append(name)
    return paths


def public_fields(row, fields):
    result = {key: row[key] for key in fields if key in row}
    # Worker usage can contain arbitrary provider data. Only publish counts.
    if "usage" in result:
        result["usage"] = {key: n for key, n in result["usage"].items()
                           if type(n) is int and n >= 0 and re.fullmatch(r"[a-z_]+", key)}
    return result


def manager_snapshot(root, manager=None):
    """The same public manager data for the saved report and the live dashboard."""
    try:
        manager = manager or Board(root)
        if manager.db.is_file():
            with manager.reader() as db:
                if db is None:
                    return None
        status = manager.status(extra_fields=JOB_FIELDS)
        rows = status["jobs"]
        # A prerequisite may be older than the twenty closed jobs shown below.
        references = {row["id"]: public_fields(row, ("id", "subject", "step", "state")) for row in rows}
        closed = sorted((row for row in rows if row["state"] in CLOSED),
                        key=lambda row: (row["updated"], int(row["id"].rsplit("-", 1)[1])), reverse=True)
        rows = [row for row in rows if row["state"] not in CLOSED] + closed[:20]
        jobs, histories = [], {}
        for job in rows:
            subject = job["subject"]
            if subject not in histories:
                histories[subject] = manager.history(subject)
            result = public_fields(job, JOB_FIELDS)
            for field in ("needs", "after"):
                result[field] = [references.get(key, key) for key in job[field]]
            result.update(why=job["why_not"] or job["reason"],
                          outputs=allowlisted_paths(root, job["outputs"]),
                          delivered=allowlisted_paths(root, job["delivered"]),
                          log=[public_fields(entry, LOG_FIELDS)
                               for entry in histories[subject] if entry.get("job") == job["id"]])
            jobs.append(result)
        return safe({**{key: status[key] for key in ("made", "paused", "running", "done_today", "counts")},
                     "connected": {ai: bool(worker["connected"]) for ai, worker in manager.settings["workers"].items()},
                     "jobs": jobs, "next": status["exercises"]["next"]}, root, 4000)
    except (sqlite3.Error, Refused, OSError, ValueError, TypeError, KeyError, AttributeError):
        return None


def file_stamp(path):
    try:
        info = path.stat()
        return info.st_size, info.st_mtime_ns
    except OSError:
        return None


def source_stamps(root):
    stamps = {}
    folders = [""]
    while folders:
        parent = folders.pop()
        try:
            with os.scandir(root / parent) as entries:
                for entry in entries:
                    name = parent + entry.name
                    if entry.name.startswith(".") or entry.name in {"node_modules", "__pycache__"} or name in SKIP_WATCH:
                        continue
                    try:
                        info = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        continue
                    if (stat.S_ISLNK(info.st_mode) or
                            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT or
                            (stat.S_ISREG(info.st_mode) and info.st_nlink > 1)):
                        if name.endswith((".md", ".json", ".jsonl", ".csv")) or entry.is_dir():
                            raise Refused("The report cannot use linked project files.")
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        folders.append(name + "/")
                    elif not name.endswith(".py"):
                        stamps[name] = info.st_size, info.st_mtime_ns
        except (FileNotFoundError, NotADirectoryError, PermissionError):
            continue
    return stamps


def load_tracker(root):
    # A demo uses the tools and files in its own copy, within this process.
    previous = sys.path[:]
    try:
        sys.path[:0] = [str(root / "exercise-cards/tools"), str(root / "_tools")]
        import make_tracker
    finally:
        sys.path[:] = previous
    if (make_tracker.ROOT.parent != root or make_tracker.records.ROOT != root or
            any(Path(sys.modules[name].__file__).resolve().parent != root / "exercise-cards/tools"
                for name in TRACKER_FILES)):
        raise Refused("Start the dashboard in a new window for this project.")
    return make_tracker


def rule_stamps(root):
    files = {base / "_manager" / f"{name}.py" for base in (ROOT, root) for name in MANAGER_FILES}
    files.update(root / "exercise-cards/tools" / f"{name}.py" for name in TRACKER_FILES)
    files.update((root / "_tools/records.py", root / "_tools/approve.py", ROOT / "_tools/records.py"))
    return {path: (file_stamp(path), hashlib.sha256(path.read_bytes()).digest()) for path in files}


def check_local_file(root, path):
    try:
        check_path(root, path.relative_to(root).as_posix())
        if path.is_file() and path.stat().st_nlink > 1:
            raise Refused("Linked file")
    except Refused:
        raise Refused("The project files could not be used safely.") from None


@contextlib.contextmanager
def decision_lock(root):
    # Two dashboards on different ports must not overwrite each other's approved.md.
    path = root / "_manager/.local/dashboard.lock"
    check_local_file(root, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.closing(sqlite3.connect(path, timeout=60)) as lock:
        lock.execute("BEGIN EXCLUSIVE")
        yield


class Project:
    def __init__(self, root, manager=None):
        self.root = root.resolve()
        self.manager = manager
        if manager and manager.root != self.root:
            raise Refused("The manager belongs to another project.")
        self.pretend = bool(manager and manager.pretend)
        self.token = secrets.token_urlsafe(32)
        self.rules = rule_stamps(self.root)
        self.restart = False
        self.tracker = load_tracker(self.root)
        self.lock = threading.Lock()
        self.stamps = self.saved_stamp = self.data = self.saved = self.version = None
        self.manager_due = 0
        self.snapshot = None

    def rules_changed(self):
        if not self.restart:
            try:
                self.restart = self.rules != rule_stamps(self.root)
            except OSError:
                self.restart = True
        return self.restart

    def collect(self):
        stamps = source_stamps(self.root)
        if self.data is None or self.stamps != stamps:
            data = self.tracker.collect_report()
            contents = {**data, "made": ""}
            version = hashlib.sha256(json.dumps(contents, sort_keys=True).encode()).hexdigest()[:16]
            if version != self.version:
                self.data, self.version = data, version
            self.stamps = stamps
        # Creating a Manager loads records.py from disk, even in a running service.
        if self.rules_changed():
            self.snapshot = None
        elif time.monotonic() >= self.manager_due:
            self.snapshot = manager_snapshot(self.root, self.manager)
            self.manager_due = time.monotonic() + 3
        return {**self.data, "manager": self.snapshot}

    def live(self, version):
        with self.lock:
            data = self.collect()
            stamp = file_stamp(self.tracker.SAVED)
            if self.saved is None or stamp != self.saved_stamp:
                try:
                    check_local_file(self.root, self.tracker.SAVED)
                    self.saved = self.tracker.saved_data()
                except Refused:
                    self.saved = {}
                self.saved_stamp = stamp
            made = self.saved.get("made")
            if not isinstance(made, str) or not re.fullmatch(r"[0-9T:.+Z-]{10,40}", made):
                made = None
            reply = {"now": now(), "version": self.version, "manager": data["manager"], "restart": self.restart,
                     "saved": {"made": made, "matches": self.tracker.matches(self.saved, data)}}
            if version != self.version:
                reply["tracker"] = data
            return reply

    def command(self, request):
        if not isinstance(request, dict) or not isinstance(request.get("do"), str):
            raise Refused("Choose an action first.")
        if self.token in json.dumps(request):
            raise Refused("That answer could not be saved.")
        with self.lock:
            action = request["do"]
            if self.rules_changed():
                raise Refused(RESTART)
            self.manager_due = 0
            if action == "decide" and request.keys() <= {"do", "kind", "slug", "yes", "no"}:
                with decision_lock(self.root):
                    return self.decide(request)
            if action == "refresh" and request.keys() == {"do"}:
                for path in (self.tracker.PROGRESS, self.tracker.SAVED, self.tracker.ROOT / "tools/tracker-template.html"):
                    check_local_file(self.root, path)
                with self.tracker.records.one_at_a_time():
                    data = self.collect()
                    if self.rules_changed():
                        raise Refused(RESTART)
                    self.tracker.main({**data, "made": now()})
                self.saved = None
                self.manager_due = 0
                return "The saved report is up to date."
            messages = {"pause": "Paused.", "resume": "Ready to go on.", "cancel": "Job stopped.",
                        "retry": "The job can try again.", "answer": "Your answer was saved."}
            if action not in messages:
                raise Refused("That action is not available.")
            allowed = {"do", "id", "text", "yes"} if action == "answer" else {"do", "id"}
            job = request.get("id")
            if request.keys() - allowed or (("id" in request or action not in {"pause", "resume"}) and
                                            (not isinstance(job, str) or not re.fullmatch(r"[A-Z]+-[0-9]+", job))):
                raise Refused("Choose a job first.")
            args = [job]
            if action == "answer":
                yes, text = request.get("yes"), request.get("text")
                if "yes" in request and type(yes) is not bool:
                    raise Refused("Choose yes or no first.")
                if yes and isinstance(text, str) and not text.strip():
                    text = "Pressed “It is good” in the dashboard."
                args += [answer_text(text, self.root), yes]
            try:
                manager = self.manager or Board(self.root)
                if action in {"pause", "resume"} and job is None and not manager.db.is_file():
                    return "There are no jobs yet."
                if action == "retry":  # only Ben can press this button
                    args.append("Pressed “Try again” in the dashboard.")
                getattr(manager, action)(*args)
            except Refused:
                raise Refused("The job could not take that action. Check its current state.") from None
            return messages[action]

    def decide(self, request):
        kind, slug = request.get("kind"), request.get("slug")
        if kind not in ("pose", "film") or not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9-]+", slug):
            raise Refused("Choose a pose or video for an exercise.")
        if slug not in steps.catalog(self.root):
            raise Refused("Choose an exercise from the list.")
        records = self.tracker.records
        yes, no = request.get("yes", {}), request.get("no", {})
        bodies = set(records.bodies())
        if (not isinstance(yes, dict) or not isinstance(no, dict) or not (yes or no) or
                set(yes) & set(no) or (yes.keys() | no.keys()) - bodies):
            raise Refused("Give one answer for each character you reviewed.")
        reasons = {}
        for body, item in no.items():
            if not isinstance(item, dict) or item.keys() != {"print", "why"}:
                raise Refused("Add a reason for each change you asked for.")
            if not isinstance(item["why"], str) or not item["why"].strip():
                raise Refused(f"Write what should change for {records.NAMES[body]}.")
            reasons[body] = answer_text(item["why"], self.root)
        folder = (records.POSES if kind == "pose" else records.FILMS) / slug
        paths = [folder / "approved.md", records.POSES.parents[1] / "approval-history.jsonl"]
        if kind == "pose":
            paths += [folder / "motion.json", *(records.preview(slug, b) for b in bodies), *(records.moving(slug, b) for b in bodies)]
        else:
            paths += [folder / f"{b}.{ext}" for b in bodies for ext in ("mp4", "webp")]
        for path in paths:
            check_local_file(self.root, path)
        version = records.pose_version if kind == "pose" else records.film_version
        for body, code in {**yes, **{b: item["print"] for b, item in no.items()}}.items():
            if not isinstance(code, str) or not re.fullmatch(r"[0-9a-f]{12}", code) or version(slug, body) != code:
                raise Refused("The version changed. Open the review and look again.")
        if any(records.approval_problems(kind, slug, body) for body in yes):
            raise Refused("This version is not ready for approval. Open the review for details.")
        args = [sys.executable, "-I", "-B", "_tools/approve.py", kind, slug]
        words = []
        if yes:
            args.extend(f"{b}={code}" for b, code in yes.items())
            words.append("Pressed Approve in the dashboard for " + ", ".join(records.NAMES[b] for b in yes) + ".")
        if no:
            for body, item in no.items():
                args.extend(["--no", f"{body}={item['print']}: {reasons[body]}"])
            words.append("Pressed Not approved in the dashboard. " +
                         " ".join(f"{records.NAMES[b]}: {reason}" + ("" if reason.endswith((".", "!", "?")) else ".")
                                  for b, reason in reasons.items()))
        if self.rules_changed():
            raise Refused(RESTART)
        result = subprocess.run([*args, "--ben-said", " ".join(words)], cwd=self.root, capture_output=True, timeout=60)
        if result.returncode:
            raise Refused("Your review could not be saved. Open it again and check the version.")
        return "Your review was saved."


def answer_text(text, root):
    if not isinstance(text, str) or not text.strip() or "\x00" in text:
        raise Refused("Write a reason or answer first.")
    text = text.strip()
    if safe(text, root, len(text)) != text:
        raise Refused("This answer may contain an email address, a file path or a password. Remove it before saving.")
    return text


def media_path(root, target):
    if not target.startswith("/") or re.search(r"%(?:2e|2f|5c|25)", target, re.I):
        return None
    try:
        name = unquote(target[1:], errors="strict")
        ext = Path(name).suffix.lower()
        if not ((name.startswith(MEDIA) and ext in TYPES and ext != ".pdf") or
                (name.startswith(BOOKS) and ext == ".pdf")):
            return None
        if any(part.startswith(".") for part in name.split("/")):
            return None
        check_path(root, name)
        path = root / name
        if not path.resolve(strict=True).is_relative_to(root):
            return None
        for part in (path, *path.parents):
            if part == root:
                break
            info = part.stat()
            if getattr(info, "st_file_attributes", 0) & (stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_REPARSE_POINT):
                return None
        info = path.stat()
        if stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            return path, TYPES[ext]
    except (OSError, RuntimeError, ValueError, Refused):
        pass
    return None


def byte_range(value, size):
    match = re.fullmatch(r"bytes=([0-9]{0,20})-([0-9]{0,20})", value)
    if not match or not size:
        return None
    left, right = match.groups()
    if left:
        start, end = int(left), min(int(right), size - 1) if right else size - 1
    elif right and int(right):
        start, end = max(0, size - int(right)), size - 1
    else:
        return None
    return (start, end) if start <= end else None


class Server(ThreadingHTTPServer):
    # Let in-flight file reads finish before the demo removes its project.
    daemon_threads = False
    # On Windows SO_REUSEADDR can let two listeners share the very same port.
    allow_reuse_address = os.name != "nt"

    def __init__(self, project, port):
        self.project = project
        super().__init__(("127.0.0.1", port), Handler)
        port = self.server_port
        self.hosts = (f"127.0.0.1:{port}", f"localhost:{port}")

    def handle_error(self, request, client_address):
        # A closed browser connection or a file error must never dump request details.
        pass

    def shutdown_request(self, request):
        # On Windows, closing with unread request bytes can reset the connection
        # before the browser receives the response, especially after a size refusal.
        # Web servers call this a lingering close, and wait up to 5 seconds: nginx.org, lingering_timeout.
        try:
            request.shutdown(socket.SHUT_WR)
            end = time.monotonic() + 5
            remaining = 2 * LIMIT
            while remaining and (seconds := end - time.monotonic()) > 0:
                request.settimeout(seconds)
                data = request.recv(min(remaining, 8192))
                if not data:
                    break
                remaining -= len(data)
        except OSError:
            pass
        finally:
            self.close_request(request)


class Handler(BaseHTTPRequestHandler):
    def parse_request(self):
        return super().parse_request() and self.allowed()

    def setup(self):
        self.request.settimeout(60)
        super().setup()

    def log_message(self, *args):
        pass

    def send_error(self, code, *_):
        self.reply(code, {"ok": False, "message": "That request could not be used."})

    def headers_for(self, code, size, content_type, extra=None):
        self.send_response(code)
        self.send_header("Connection", "close")
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        policy = CSP + "; sandbox" if content_type == "image/svg+xml" else CSP
        self.send_header("Content-Security-Policy", policy)
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()

    def reply(self, code, data):
        body = json.dumps(data, allow_nan=False).encode("utf-8")
        self.headers_for(code, len(body), "application/json; charset=utf-8")
        if self.command != "HEAD":
            self.write_body(body)

    def write_body(self, data):
        body = memoryview(data)
        for offset in range(0, len(body), CHUNK):
            self.wfile.write(body[offset:offset + CHUNK])

    def reject(self, code, message):
        self.reply(code, {"ok": False, "message": message})

    def allowed(self):
        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1 or hosts[0] not in self.server.hosts:
            self.reject(403, "Open the dashboard on this computer.")
            return False
        if self.headers.get("Sec-Fetch-Site", "none") not in {"same-origin", "none"}:
            self.reject(403, "Open the dashboard on this computer.")
            return False
        if self.target == "/api" or self.target.startswith("/api/"):
            token = self.headers.get_all("X-Dashboard-Token", [])
            if len(token) != 1 or not hmac.compare_digest(token[0].encode(), self.server.project.token.encode()):
                self.reject(403, "Reload the dashboard and try again.")
                return False
        return True

    @property
    def target(self):
        return self.requestline.split()[1].partition("?")[0]

    def do_GET(self):
        project = self.server.project
        if self.target == "/":
            self.headers_for(302, 0, "text/plain", {"Location": "/progress.html",
                                                    "X-Workout-Dashboard": dashboard_id(project)})
        elif self.target == "/progress.html":
            try:
                with project.lock:
                    check_local_file(project.root, project.tracker.PROGRESS)
                    page = project.tracker.PROGRESS.read_bytes()
                meta = f'\n<meta name="dashboard-token" content="{project.token}">'
                if project.pretend:
                    meta += '\n<meta name="dashboard-pretend" content="yes">'
                page, replaced = re.subn(rb"<head>", lambda m: m[0] + meta.encode(), page, count=1, flags=re.I)
                if not replaced:
                    raise ValueError("Missing head")
            except (OSError, ValueError, Refused):
                self.reject(500, "The dashboard page could not be opened.")
                return
            self.headers_for(200, len(page), "text/html; charset=utf-8")
            self.write_body(page)
        elif self.target == "/api/live":
            try:
                version = parse_qs(self.path.partition("?")[2]).get("v", [""])[0]
                self.reply(200, project.live(version))
            except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, Refused):
                self.reject(500, "The live report could not be read. Try again in a moment.")
        elif media := media_path(project.root, self.target):
            self.send_media(*media)
        else:
            self.reject(404, "That file could not be found.")

    def send_media(self, path, content_type):
        try:
            file = path.open("rb")
        except OSError:
            self.reject(404, "That file could not be opened.")
            return
        with file:
            info = os.fstat(file.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                self.reject(404, "That file could not be opened.")
                return
            size = info.st_size
            ranges = self.headers.get_all("Range", [])
            extra = {"Accept-Ranges": "bytes"}
            if not ranges:
                start, end, code = 0, size - 1, 200
            elif len(ranges) == 1 and (part := byte_range(ranges[0], size)):
                start, end = part
                code = 206
                extra["Content-Range"] = f"bytes {start}-{end}/{size}"
            else:
                self.headers_for(416, 0, content_type, {**extra, "Content-Range": f"bytes */{size}"})
                return
            remaining = end - start + 1
            self.headers_for(code, remaining, content_type, extra)
            file.seek(start)
            while remaining and (chunk := file.read(min(remaining, CHUNK))):
                self.wfile.write(chunk)
                remaining -= len(chunk)

    def do_POST(self):
        if self.target != "/api/do":
            self.reject(404, "That action could not be found.")
            return
        if self.headers.get_all("Origin") != [f"http://{self.headers['Host']}"]:
            self.reject(403, "Send answers from the dashboard on this computer.")
            return
        types = self.headers.get_all("Content-Type", [])
        if len(types) != 1 or types[0].split(";", 1)[0].strip().lower() != "application/json":
            self.reject(415, "This action needs a JSON answer.")
            return
        lengths = self.headers.get_all("Content-Length", [])
        if "Transfer-Encoding" in self.headers or len(lengths) != 1 or not re.fullmatch(r"[0-9]+", lengths[0]):
            self.reject(400, "This answer has no usable size.")
            return
        length = lengths[0].lstrip("0") or "0"
        if len(length) > 5 or int(length) > LIMIT:
            self.reject(413, "This answer is too large.")
            return
        try:
            raw = self.rfile.read(int(length))
            if len(raw) != int(length):
                raise ValueError("Incomplete answer")
            request = json.loads(raw.decode("utf-8"), parse_constant=bad_constant, object_pairs_hook=unique_keys)
            message = self.server.project.command(request)
        except Refused as exc:
            self.reject(400, str(exc))
        except (ValueError, RecursionError):
            self.reject(400, "This answer could not be read.")
        except (OSError, KeyError, TypeError, sqlite3.Error, subprocess.SubprocessError, SystemExit):
            self.reject(500, "This action could not finish. Try again in a moment.")
        else:
            self.reply(200, {"ok": True, "message": message})


def bad_constant(_):
    raise ValueError("Invalid JSON")


def unique_keys(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Repeated key")
    return data


class PortBusy(Refused):
    pass


def dashboard_id(project):
    # A second launch must not open a different checkout, a demo or a dashboard with old rules by mistake.
    if project.restart:
        return "old"  # it refuses every answer now
    rules = sorted((str(path), stamp) for path, stamp in project.rules.items())
    return "demo" if project.pretend else hashlib.sha256(repr((str(project.root), rules)).encode()).hexdigest()[:24]


def already_running(project, port):
    try:
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=3)) as conn:
            conn.request("GET", "/")
            with conn.getresponse() as response:
                return (response.status == 302 and response.getheader("Location") == "/progress.html"
                        and response.getheader("X-Workout-Dashboard") == dashboard_id(project))
    except (OSError, http.client.HTTPException):
        return False


def serve(project, port, open_browser):
    # Another program can hold the first port, or an old dashboard without a window. After a change to the rules
    # that one refuses every answer, so Ben needs a new one beside it. So look at all ports before a new one starts.
    server = None
    try:
        for number in range(port, min(port + PORTS, 65536)):
            try:
                listener = Server(project, number)
            except OSError as exc:
                if exc.errno not in (errno.EADDRINUSE, errno.EACCES):
                    raise
                if already_running(project, number):
                    url = f"http://127.0.0.1:{number}/"
                    print(f"Dashboard already open: {url}", flush=True)
                    if open_browser:
                        webbrowser.open(url)
                    return
                continue
            if server:
                listener.server_close()
            else:
                server = listener
        if not server:
            raise PortBusy(f"Port {port} and the ports after it are busy, so close a program using one or choose another port with --port.")
        url = f"http://{server.hosts[0]}/"
        print(f"Dashboard: {url}", flush=True)
        if open_browser:
            webbrowser.open(url)
        server.serve_forever()
    finally:
        if server:
            server.server_close()


def demo(port, open_browser):
    root = Path(tempfile.mkdtemp(prefix="workout-dashboard-"))
    try:
        pretend.build(root, dashboard=True)
        manager = Board(root, pretend=True)
        first, *slugs = steps.batches(root)[:4]
        # The ready example needs a job too, so a no goes back to its writer.
        manager.add({**steps.make(manager.records, root, first, "pose"), **manager.settings["roles"]["pose"],
                     "subject": first, "step": "pose", "start": "check", "request": "Pretend dashboard jobs"})
        manager.plan(slugs, "pose", request="Pretend dashboard jobs")
        stop = threading.Event()

        def work():
            while not stop.wait(0.5):
                try:
                    manager.run()
                except (OSError, Refused, sqlite3.Error, ValueError, KeyError, RuntimeError):
                    stop.set()
                    print("The pretend jobs stopped.", file=sys.stderr)

        worker = threading.Thread(target=work, daemon=True)
        worker.start()
        try:
            serve(Project(root, manager), port, open_browser)
        finally:
            stop.set()
            try:
                manager.pause()
                for job in manager.status()["jobs"]:
                    if job["state"] in {"working", "checking"}:
                        try:
                            manager.cancel(job["id"])
                        except Refused:
                            if manager.show(job["id"])["state"] in {"working", "checking"}:
                                raise
            finally:
                worker.join(60)
    finally:
        shutil.rmtree(root, onexc=remove_readonly)


def main():
    cli = argparse.ArgumentParser(description="Open the workout dashboard on this computer.")
    cli.add_argument("mode", nargs="?", choices=["demo"])
    cli.add_argument("--port", type=int, default=8765)
    cli.add_argument("--no-open", action="store_true")
    args = cli.parse_args()
    if not 0 <= args.port <= 65535:
        cli.error("Choose a port from 0 to 65535.")
    try:
        if args.mode == "demo":
            demo(args.port, not args.no_open)
        else:
            serve(Project(ROOT), args.port, not args.no_open)
    except KeyboardInterrupt:
        return 0
    except PortBusy as exc:
        print(exc, file=sys.stderr)
        return 1
    except (OSError, Refused, ValueError, RuntimeError, sqlite3.Error, subprocess.SubprocessError):
        print("The dashboard could not start or finish. Close it and try again.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
