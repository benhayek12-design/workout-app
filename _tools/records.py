"""Which checks and approvals count right now. Standard library only. It changes no file.

The scripts in exercise-cards/tools and animations/_tools all ask this file, so they follow the same rules.
The rules are in AGENTS.md, under "Checks and approvals".

A check or an approval belongs to exact files. If one of those files changes, it does not count any more.
earlier-records.json holds the versions of the checks and approvals from before December 29, 2026. They stay valid
while their files stay the same. Nobody knows for sure which AI made those old checks, so no name was added.
"""
import hashlib
import json
import re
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

STEPS = ("notes", "card", "form", "brief", "pose", "film")
WRITERS = {"claude": "Claude", "codex": "Codex", "gemini": "Gemini", "local": "Local AI"}
REVIEWERS = ("claude", "codex")
NAMES = {"david": "David", "muscle": "Hercules", "female": "Luna", "gym_girl": "Athena"}  # the names in the app


def read(path):
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n") if path.is_file() else ""


def first_line(path):
    return read(path).partition("\n")[0].strip()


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


def preview(slug, body):
    return POSES / slug / ("preview.png" if body == settings()["body"] else f"preview-{body}.png")


def pose_version(slug, body):
    """The picture and the movement. The dashboard shows the same code."""
    return version(preview(slug, body), POSES / slug / "motion.json")


def film_version(slug, body):
    return version(FILMS / slug / f"{body}.mp4", FILMS / slug / f"{body}.webp")


def rig_version(body):
    return version(RIGS / body / "rigged.glb")


# ---------- checks by an AI ----------

def files(slug, step):
    """The files that a check depends on. The first one is the file that was checked."""
    note, card, form, brief = (d / f"{slug}.md" for d in (NOTES, CARDS, FORMS, BRIEFS))
    motion = POSES / slug / "motion.json"
    return {"notes": [note], "card": [card, note], "form": [form, card, note], "brief": [brief, form],
            "pose": [motion, form, brief, *sorted((POSES / slug).glob("preview*.png"))],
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
    return {b for b, a in approval(kind, slug).items() if a["version"] and a["version"] == now(slug, b)}


def brief_problem(slug):
    """Why this brief may not be posed or filmed, or "" when it may."""
    text = read(BRIEFS / f"{slug}.md")
    front = text.split("\n---", 1)[0]
    if not re.search(r"(?m)^status: approved\s*$", front):
        return "the brief is not approved"
    by_ben = not re.search(r"(?m)^approved_by: AI check\s*$", front)
    if by_ben and earlier("briefs").get(slug) == version(BRIEFS / f"{slug}.md"):
        return ""
    if review(slug, "form")[0] == "pass" and review(slug, "brief")[0] == "pass":
        return ""
    return "the brief or its form sheet changed after its approval, so the other AI has to check it again"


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


def can_render(slug, chosen):
    """Everything that stops the final filming of these characters. An empty list means: go."""
    stop = [x for x in (brief_problem(slug), form_check_problem(slug)) if x]
    result = review(slug, "pose")[0]
    if result != "pass":
        stop.append(f"the independent pose check {CHECK_WORDS[result]}")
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
    return stop


def can_install(slug, chosen):
    """Everything that stops these videos from going into the app."""
    stop = []
    given, valid = approval("film", slug), approved("film", slug)
    for b in chosen:
        name, now = NAMES.get(b, b), film_version(slug, b)
        check = FILMS / slug / f"check-{b}.md"
        seen = re.search(r"(?m)^version: (\w+)$", read(check))
        seen = seen[1] if seen else earlier("clip_checks").get(slug, {}).get(b)
        if not now:
            stop.append(f"the video or the still picture of {name} is missing")
            continue
        if first_line(check) != "pass":
            stop.append(f"check-{b}.md does not say pass. Run check_clip.py")
        elif seen != now:
            stop.append(f"the video of {name} changed after check_clip.py. Run it again")
        result = review(slug, "film", b)[0]
        if result != "pass" and earlier("installed").get(slug, {}).get(b) != now:
            stop.append(f"the independent check of {name}'s video {CHECK_WORDS[result]}")
        if b not in given:
            stop.append(f"Ben has not approved the video of {name}")
        elif not given[b]["version"]:
            stop.append(f"approved.md does not say which video of {name} Ben saw. Record his answer with _tools/approve.py")
        elif b not in valid:
            stop.append(f"the video of {name} changed after Ben approved it")
    return stop
