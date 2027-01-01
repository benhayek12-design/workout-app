"""Which checks and approvals count right now. Standard library only. It changes no record.

The scripts in exercise-cards/tools and animations/_tools all ask this file, so they follow the same rules.
The rules are in AGENTS.md, under "Checks and approvals".

A check or an approval belongs to exact files. If one of those files changes, it does not count any more.
earlier-records.json holds the versions of the checks and approvals from before December 29, 2026. They stay valid
while their files stay the same. Nobody knows for sure which AI made those old checks, so no name was added.
"""
import errno
import hashlib
import json
import re
import sqlite3
import threading
import time
from contextlib import closing, contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKS = ROOT / "exercise-cards/stages/04-check"
NOTES = ROOT / "exercise-cards/stages/02-notes/output"
CARDS = ROOT / "exercise-cards/stages/03-cards/output"
FORMS = ROOT / "exercise-cards/stages/05-animations/output"
REVIEWS = CHECKS / "reviews"
EARLIER = CHECKS / "earlier-records.json"
SETTINGS = ROOT / "animations/_shared/settings.json"
RIGS = ROOT / "animations/stages/01_character/output"
BRIEFS = ROOT / "animations/stages/02_brief/output"
POSES = ROOT / "animations/stages/03_animate/output"
FILMS = ROOT / "animations/stages/04_render/output"
MOVES = ROOT / "animations/stages/01_character/moves/moves.json"
TOOLS = ROOT / "animations/_tools"
# These five were posed before the film room existed. Ben looks at still pictures of them, and that stays valid.
# The Overhead extension is not here: he said no to it, so its new pose goes through the film room.
BY_STILLS = ("hammer-curl", "barbell-curl", "cross-body-hammer-curl", "reverse-curl", "lateral-raise")

STEPS = ("notes", "card", "form", "brief", "pose", "film")
WRITERS = {"claude": "Claude", "codex": "Codex", "gemini": "Gemini", "local": "Local AI"}
REVIEWERS = ("claude", "codex")
NAMES = {"david": "David", "muscle": "Hercules", "female": "Luna", "gym_girl": "Athena"}  # the names in the app


_turn, _inside = threading.RLock(), []


@contextmanager
def one_at_a_time(seconds=30):
    """Only one program at a time saves checks, approvals and the tracker. The lock ends by itself after a crash."""
    with _turn:
        if _inside:  # this program already has the lock
            yield
            return
        place = ROOT / "_manager/.local"
        place.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(place / "records.lock", timeout=seconds)) as lock:
            try:
                lock.execute("BEGIN EXCLUSIVE")
            except sqlite3.OperationalError as exc:
                raise OSError(errno.EBUSY, "Another program is still saving. Try again") from exc
            _inside.append(1)
            try:
                yield
            finally:
                _inside.pop()


def stamp(path):
    """Changes when somebody writes or replaces this file. It also works while another program holds the file."""
    try:
        info = path.stat()
    except FileNotFoundError:
        return ()
    return info.st_ino, info.st_size, info.st_mtime_ns


def when_free(action, seconds=5, watch=None, seen=None):
    """Do this now, or as soon as the file is free. Windows refuses to overwrite a file while Git, a virus scanner or
    another program reads it. SQLite and Git for Windows also wait a moment and try again.
    watch: the file that gets overwritten. When somebody else changes it, stop and keep their version.
    seen: its stamp from the moment you read it. Without it, the stamp from now."""
    end, wait = time.monotonic() + seconds, 0.02
    if watch and seen is None:
        seen = stamp(watch)
    while True:
        if watch and stamp(watch) != seen:
            raise OSError(errno.EBUSY, "Somebody else changed this file at the same moment", str(watch))
        try:
            return action()
        except OSError as exc:
            left = end - time.monotonic()
            if exc.errno not in {errno.EINVAL, errno.EACCES} or left <= 0:
                raise
        time.sleep(min(wait, left))
        wait = min(wait * 2, 0.25)


def read(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n") if path.is_file() else ""


def first_line(path):
    return read(path).partition("\n")[0].strip()


def json_lines(path):
    """Read complete records, also while another process adds a line, and after a crash in the middle of one."""
    for line in path.read_bytes().split(b"\n") if path.is_file() else ():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            yield entry


def add_line(path, entry):
    """Add one record to a history. A crash can leave half a line there, so that one gets its line end first."""
    path.parent.mkdir(exist_ok=True)
    half = path.is_file() and path.read_bytes()[-1:] not in (b"", b"\n")
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write("\n" * half + json.dumps(entry, ensure_ascii=False) + "\n")


def public_text(value, root, limit=400):
    """Clean text for the manager's public records and the dashboard."""
    if isinstance(value, str):
        value = re.sub(r"(?i)this wording is copied from a book:.*", "Some wording matches the book too closely", value)
        value = re.sub(r"(?i)\b(?:bearer\s+|(?:token|password|api[_-]?key)\s*[:=]\s*)\S+", "[removed]", value)
        for place, mark in ((root, "."), (Path.home(), "~")):
            for name in {str(place), place.as_posix()}:
                value = re.sub(re.escape(name), lambda _: mark, value, flags=re.IGNORECASE)
        value = re.sub(r"(?i)(?<![\w/\\])(?:[a-z]:[/\\]Users[/\\]|/(?:mnt/)?[a-z]/Users/|/(?:home|Users)/)"
                       r"""[^/\\\s"'<>:]+""", "~", value)
        value = re.sub(r"""(?i)(?:file:/+|[a-z]:[/\\](?!/)|\\\\|(?<![\w./\\~])/(?!/))[^\s"'<>]+""",
                       "[removed]", value)
        value = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[removed]", value)
        value = re.sub(r"\b(?:sk-|gh[pousr]_|github_pat_)[\w-]+", "[removed]", value)
        value = re.sub(r"(?<![\w./\\-])(?:[A-Za-z0-9_+=-]{32,}|[A-Za-z0-9+/]{32,}={1,2})(?![\w./\\-])",
                       lambda m: "[removed]" if re.search(r"[A-Za-z]", m[0]) and re.search(r"[0-9]", m[0])
                       else m[0], value)
        return value[:limit]
    if isinstance(value, list):
        return [public_text(item, root, limit) for item in value]
    if isinstance(value, dict):
        return {public_text(key, root, limit): public_text(item, root, limit) for key, item in value.items()}
    return value


def settings():
    return json.loads(read(SETTINGS))


def bodies():
    return settings()["bodies"]


def earlier(kind):
    return json.loads(read(EARLIER) or "{}").get(kind, {})


# ---------- versions ----------

def clean(path):
    """The bytes that count. Line endings do not, and neither do the two lines that an approval changes."""
    data = path.read_bytes() if path.exists() else b""
    if path.suffix == ".json":
        data = data.replace(b"\r\n", b"\n")
    if path.suffix == ".md":
        data = re.sub(rb"(?m)^approved_by:.*\n", b"", data.replace(b"\r\n", b"\n"), count=1)
        data = re.sub(rb"(?m)^status:.*$", b"", data, count=1)
    return data


def version(*paths):
    """A short code for these files together, or "" when one is missing."""
    if not all(p.is_file() for p in paths):
        return ""
    return hashlib.sha256(b"".join(clean(p) for p in paths)).hexdigest()[:12]


def preview(slug, body, new=False):
    """The still picture of a pose. The film room saves it as WebP, which is eight times smaller. The six old ones are PNG.
    new: the name that the film room uses, also when there is no picture yet."""
    name = "preview" if body == settings()["body"] else f"preview-{body}"
    small = POSES / slug / f"{name}.webp"
    return small if new or small.is_file() else POSES / slug / f"{name}.png"


def moving(slug, body):
    """The small video of the whole movement. Ben says yes to this one before the real film."""
    return POSES / slug / f"moving-{body}.mp4"


def by_room(slug):
    """Did the film room make the previews of this exercise? Five older ones have still pictures only, until they are made again."""
    return slug not in BY_STILLS or any((POSES / slug).glob("moving-*.mp4"))


def pose_version(slug, body):
    """The still picture, the movement, and the moving preview when there is one. The dashboard shows the same code."""
    small = moving(slug, body)
    return version(preview(slug, body), POSES / slug / "motion.json", *[small] * small.is_file())


def film_version(slug, body):
    return version(FILMS / slug / f"{body}.mp4", FILMS / slug / f"{body}.webp")


def rig_version(body):
    return version(RIGS / body / "rigged.glb")


# ---------- what made a picture ----------

SCRIPTS = ("common", "body", "goals", "equipment", "look", "film", "measure", "elbows", "motion")


def recipe(slug, body):
    """A short code for everything that makes the pictures of this character: the movement, the film scripts, the standard
    stance, the joints and the body itself. A new code means that the pictures can look different now."""
    motion = json.loads(read(POSES / slug / "motion.json") or "{}")
    bones = {bone for part in (motion, motion.get("only", {}).get(body, {})) for pose in part.get("poses", {}).values() for bone in pose}
    names = [*SCRIPTS, *["raised"] * bool(motion.get("raised")), *["hair"] * any(bone.startswith("Hair") for bone in bones),
             *["hips"] * (body in ("david", "muscle") and any("Leg" in bone for bone in bones))]
    shared = ROOT / "animations/_shared"
    parts = [POSES / slug / "motion.json", *(TOOLS / f"{name}.py" for name in names), shared / "stance.json",
             shared / f"joints/{body}.json", RIGS / body / "rigged.glb"]
    if not all(p.is_file() for p in parts):
        return ""
    h = hashlib.sha256()
    for p in parts:
        data = p.read_bytes()
        h.update(p.name.encode() + b"\0" + (data if p.suffix == ".glb" else data.replace(b"\r\n", b"\n")) + b"\0")
    return h.hexdigest()[:12]


def made(slug):
    """{character: {"picture": the version of the preview, "filmed": what made it, "measured": what its numbers are about}}"""
    return json.loads(read(POSES / slug / "made.json") or "{}")


def save_made(slug, body, filmed=False, measured=False):
    """Write down what made the preview or the numbers of this character. compare.py uses it too, when it proved that
    changed scripts still give the same picture. It is not a file of the pose check, so that check stays valid."""
    code = recipe(slug, body)
    more = {"picture": pose_version(slug, body), "filmed": code} if filmed else {}
    if measured:
        more["measured"] = code
    with one_at_a_time():
        now = made(slug)
        now[body] = now.get(body, {}) | more
        path = POSES / slug / "made.json"
        text = json.dumps({b: now[b] for b in bodies() if b in now}, indent=1) + "\n"
        when_free(lambda: path.write_text(text, encoding="utf-8", newline="\n"))


def look_problem(slug, body):
    """Would a film made now look like the preview? Previews from before December 31, 2026 have no code. For them
    nobody can tell, so they stay valid until compare.py writes one down."""
    entry = made(slug).get(body, {})
    if not entry.get("filmed"):
        return f"the preview of {NAMES[body]} was not made by the film room" if by_room(slug) else ""
    if by_room(slug) and not moving(slug, body).is_file():
        return f"the moving preview of {NAMES[body]} is missing"
    if entry["picture"] != pose_version(slug, body):
        return f"the preview of {NAMES[body]} was changed without the film room"
    if entry["filmed"] != recipe(slug, body):
        return (f"a film script or the body of {NAMES[body]} changed after the preview. "
                f"Run compare.py {slug} --save from animations/_tools")
    return ""


def over_the_limit(page):
    """The numbers of this numbers.md that are over their limit, as sentences: "Luna: The feet slide: 3.1, left at 2.1 s. Limit 1 mm"."""
    found = []
    for line in read(page).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if line.startswith("| ") and len(cells) == len(bodies()) + 2:
            found += [(b, f"{NAMES[b]}: {cells[0]}: {c.replace('**', '')}. Limit {cells[1]}") for b, c in zip(bodies(), cells[2:]) if "**" in c]
    return [text for b in bodies() for body, text in found if body == b]


def numbers_problem(slug):
    """Every picture was measured, no number is over its limit, and nothing changed after that."""
    page, seen = POSES / slug / "numbers.md", made(slug)
    if not page.is_file():
        return "numbers.md is missing. Run room.py" if by_room(slug) else ""
    if first_line(page) != "pass":
        return "numbers.md does not say pass"
    old = [NAMES[b] for b in bodies() if not seen.get(b, {}).get("measured") or seen[b]["measured"] != recipe(slug, b)]
    return f"the numbers are old: {', '.join(old)}. Run room.py" if old else ""


# ---------- checks by an AI ----------

def files(slug, step):
    """The files that a check depends on. The first one is the file that was checked."""
    note, card, form, brief = (d / f"{slug}.md" for d in (NOTES, CARDS, FORMS, BRIEFS))
    motion = POSES / slug / "motion.json"
    pose = POSES / slug
    room = [*sorted(pose.glob("preview*.webp")), *sorted(pose.glob("moving-*.mp4")),
            *[pose / "numbers.md"] * (by_room(slug) and (pose / "numbers.md").is_file())]
    return {"notes": [note], "card": [card, note], "form": [form, card, note], "brief": [brief, form],
            "pose": [motion, form, brief, *sorted(pose.glob("preview*.png")), *room],
            "film": [*sorted((FILMS / slug).glob("*.mp4")), *sorted((FILMS / slug).glob("*.webp")), motion, form, brief]}[step]


def inputs(slug, step):
    """{path from the main folder: version}. The full path, because a note, a card and a brief share one file name."""
    return {p.relative_to(ROOT).as_posix(): version(p) for p in files(slug, step)}


def fingerprint(slug, step):
    """The code that the checks before December 29, 2026 used. Never change it: 68 cards depend on it."""
    h = hashlib.sha256()
    for p in files(slug, step):
        if step == "pose" and p.parent == BRIEFS:
            continue  # the old pose checks did not include the brief
        h.update(p.name.encode() + b"\0" + clean(p) + b"\0")
    return h.hexdigest()[:16]


def different(writer, reviewer):
    """Is this a real second look? Two chats or two models of one company do not count."""
    return writer in WRITERS and reviewer in REVIEWERS and writer != reviewer


def review(slug, step, body=None):
    """(result, saved check). The result is none, old, same, pass, fix or ask.

    same: the check does not name two different AI companies, so it does not count.
    body: for the videos. Look only at the files of this character.
    """
    path = REVIEWS / f"{slug}.{step}.json"
    if not path.exists():
        return "none", {}
    r = json.loads(read(path))
    if "inputs" in r:
        others = {b for b in bodies() if b != body} if body else set()
        mine = lambda d: {k: v for k, v in d.items() if not (Path(k).suffix in (".mp4", ".webp") and Path(k).stem in others)}
        now = mine(inputs(slug, step))
        if mine(r["inputs"]) != now or not all(now.values()):
            return "old", r
        if not different(r.get("writer", {}).get("ai"), r.get("reviewer", {}).get("ai")):
            return "same", r
    elif r["fingerprint"] != fingerprint(slug, step):
        return "old", r
    elif earlier("reviews").get(f"{slug}.{step}") != r["fingerprint"]:
        return "same", r
    return "fix" if r["fix"] else "ask" if r["ask"] else "pass", r


# ---------- approvals ----------

def approval(kind, slug):
    """{character: the version that Ben approved}, for kind pose or film. Only names on the first line count."""
    path = {"pose": POSES, "film": FILMS}[kind] / slug / "approved.md"
    text = read(path)
    line = text.partition("\n")[0]
    if not line.startswith("approved:"):
        return {}
    named = set(re.split(r"[\s,:]+", line))
    saved = {b: {"version": v, "rig": rig} for b, v, rig in re.findall(r"(?m)^- (\w+): ([0-9a-f]{12})(?:, rig ([0-9a-f]{12}))?\s*$", text)}
    old = {b: {"version": v, "rig": ""} for b, v in earlier("approvals").get(f"{kind}/{slug}", {}).items()}
    return {b: saved.get(b) or old.get(b) or {"version": "", "rig": ""} for b in bodies() if b in named}


def approved(kind, slug):
    """The characters with an approval from Ben that still fits the files."""
    now = {"pose": pose_version, "film": film_version}[kind]
    valid = {b for b, a in approval(kind, slug).items() if a["version"] and a["version"] == now(slug, b)}
    # The history is written first. A crash before approved.md is replaced must not undo a no.
    return valid.difference(declined(kind, slug)) if valid else valid


def declined(kind, slug, history=None):
    """Ben's latest no for each current version. A later yes for it takes precedence."""
    if history is None:
        history = json_lines(POSES.parents[1] / "approval-history.jsonl")
    latest = {}
    for entry in history:
        if entry.get("kind") != kind or entry.get("exercise") != slug:
            continue
        for body, code in entry.get("approved", {}).items():
            latest[body, code] = None
        for body, decision in entry.get("not_approved", {}).items():
            latest[body, decision.get("version")] = {"date": entry.get("date", "unknown"), "why": decision.get("why", "")}
    if not latest:
        return {}
    version_now = pose_version if kind == "pose" else film_version
    return {body: decision for body in bodies() if any(b == body for b, _ in latest)
            and (code := version_now(slug, body)) and (decision := latest.get((body, code)))}


def header(text):
    """The lines above a card, a form sheet or a brief. Every script reads them here, so two scripts never disagree.
    One line that is not exactly "name: value", or a name that comes twice, and the whole header counts as missing.
    Then nothing is approved. Guessing is not safe: a script that cannot change such a line could turn an automatic
    approval into one from Ben. RFC 9413 explains why professionals stopped accepting almost-right input."""
    top = re.match(r"---\n(.*?)\n---\n", text, re.S)
    lines = [re.fullmatch(r"([a-z][a-z0-9_]*):(?: (\S|\S.*\S))?", line) for line in top[1].split("\n")] if top else []
    front = {line[1]: line[2] or "" for line in lines if line}
    return front if len(front) == len(lines) else {}


def card_approved(slug):
    """Ben approved this card himself, or the script did and both checks still pass. Ben's own approval has no approved_by line."""
    front = header(read(CARDS / f"{slug}.md"))
    return front.get("status") == "approved" and (
        "approved_by" not in front or all(review(slug, step)[0] == "pass" for step in ("notes", "card")))


def brief_problem(slug):
    """Why this brief may not be posed or filmed, or "" when it may."""
    front = header(read(BRIEFS / f"{slug}.md"))
    if front.get("status") != "approved":
        return "the brief is not approved"
    if "approved_by" not in front and earlier("briefs").get(slug) == version(BRIEFS / f"{slug}.md"):
        return ""
    if review(slug, "form")[0] == "pass" and review(slug, "brief")[0] == "pass":
        return ""
    return "the brief or its form sheet changed after its approval, so the other AI has to check it again"


def moves():
    """Which body passed which move, and which moves each exercise needs."""
    return json.loads(read(MOVES) or "{}")


def moves_problem(slug):
    """What this exercise still waits for before anybody poses or films it, or "" when nothing is missing. An exercise
    that is not in the list waits too, because nobody has said yet what it needs. Ben says yes to a new move with the
    first pose that uses it. So a pose that is there already may be corrected when the checks of the move passed."""
    enough = {"pass", "ben"} if (POSES / slug / "motion.json").is_file() else {"pass"}
    data = moves()
    needs = data.get("exercises", {}).get(slug)
    if needs is None:
        return f"{slug} is not in moves.json, so nobody knows which body moves it needs"
    stop = []
    for key in needs["moves"]:
        move = data["moves"][key]
        late = [NAMES.get(b, b) for b in bodies() if move.get(b) not in enough]
        if late:
            who = "" if len(late) == len(bodies()) else f" for {', '.join(late)}"
            stop.append(f"the body move “{move['name']}” is not ready{who}")
    stop += [f"the film script cannot do “{skill}” yet" for skill in needs["also"] if data["film_script"].get(skill) != "ready"]
    return ". ".join(stop)


def answered_versions(slug):
    """{character: the version that the answers in form-check.md are about}"""
    line = re.search(r"(?m)^Versions: (.+)$", read(POSES / slug / "form-check.md"))
    return dict(x.split(" ", 1) for x in line[1].split(", ") if " " in x) if line else earlier("form_checks").get(slug, {})


def form_check_problem(slug):
    if first_line(POSES / slug / "form-check.md") != "pass":
        return "form-check.md does not say pass"
    seen = answered_versions(slug)
    changed = [NAMES.get(b, b) for b in bodies() if not seen.get(b) or seen[b] != pose_version(slug, b)]
    return f"the pictures changed after the form check: {', '.join(changed)}. Run check_form.py" if changed else ""


CHECK_WORDS = {"none": "is missing", "old": "is old, because a file changed after it", "fix": "found a mistake",
               "ask": "has a question for Ben", "same": "does not come from a different AI company"}


def pose_problems(slug):
    stop = [x for x in (brief_problem(slug), moves_problem(slug), numbers_problem(slug), form_check_problem(slug)) if x]
    result = review(slug, "pose")[0]
    if result != "pass":
        stop.append(f"the independent pose check {CHECK_WORDS[result]}")
    return stop


def approval_problems(kind, slug, body):
    """What needs to be fixed before Ben can say yes to this version."""
    if kind == "film":
        return film_problems(slug, body)
    name = NAMES[body]
    if not pose_version(slug, body):
        return [f"The pose of {name} is missing"]
    stop = [*pose_problems(slug), *filter(None, [look_problem(slug, body)])]
    if not (RIGS / body / "rigged.glb").is_file():
        stop.append(f"The body file for {name} is missing")
    return stop


def can_render(slug, chosen):
    """Everything that stops the final filming of these characters. An empty list means: go."""
    stop = pose_problems(slug)
    given, valid = approval("pose", slug), approved("pose", slug)
    for b in chosen:
        name = NAMES.get(b, b)
        if b not in given:
            stop.append(f"Ben has not approved the pose of {name}")
        elif not given[b]["version"]:
            stop.append(f"approved.md does not say which pose of {name} Ben saw. Record his answer with _tools/approve.py")
        elif b not in valid:
            stop.append(f"the pose of {name} changed after Ben approved it")
        elif not given[b]["rig"] or given[b]["rig"] != rig_version(b):
            stop.append(f"the body of {name} may have changed after Ben approved the pose. Make a new preview and ask Ben again")
        elif look_problem(slug, b):
            stop.append(look_problem(slug, b))
    return stop


def film_problems(slug, body):
    name, now = NAMES.get(body, body), film_version(slug, body)
    if not now:
        return [f"the video or the still picture of {name} is missing"]
    stop = []
    check = FILMS / slug / f"check-{body}.md"
    seen = re.search(r"(?m)^version: (\w+)$", read(check))
    seen = seen[1] if seen else earlier("clip_checks").get(slug, {}).get(body)
    if first_line(check) != "pass":
        stop.append(f"check-{body}.md does not say pass. Run check_clip.py")
    elif seen != now:
        stop.append(f"the video of {name} changed after check_clip.py. Run it again")
    result = review(slug, "film", body)[0]
    if result != "pass" and earlier("installed").get(slug, {}).get(body) != now:
        stop.append(f"the independent check of {name}'s video {CHECK_WORDS[result]}")
    return stop


def can_install(slug, chosen):
    """Everything that stops these videos from going into the app."""
    stop = []
    given, valid = approval("film", slug), approved("film", slug)
    for b in chosen:
        name = NAMES.get(b, b)
        stop += film_problems(slug, b)
        if not film_version(slug, b):
            continue
        if b not in given:
            stop.append(f"Ben has not approved the video of {name}")
        elif not given[b]["version"]:
            stop.append(f"approved.md does not say which video of {name} Ben saw. Record his answer with _tools/approve.py")
        elif b not in valid:
            stop.append(f"the video of {name} changed after Ben approved it")
    return stop
