"""Run a pretend worker, or build a small project for the manager tests."""
import sys

sys.dont_write_bytecode = True

import base64
import csv
import importlib.util
import json
import os
import re
import shutil
import subprocess
import time
from contextlib import redirect_stdout
from pathlib import Path

if __package__:
    from . import steps as rules
    from .workers import git_env
else:
    import steps as rules
    from workers import git_env

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent
SHARED = "exercise-cards/shared"
DATA = "_shared/data"
ANIM = "animations/_shared"
CHECKS = "exercise-cards/stages/04-check"
MOVES = "animations/stages/01_character/moves/moves.json"
PAGE_MAP = "exercise-cards/stages/01-index/output/page-map.csv"
PLACES = {
    "notes": "exercise-cards/stages/02-notes/output",
    "card": "exercise-cards/stages/03-cards/output",
    "form": "exercise-cards/stages/05-animations/output",
    "brief": "animations/stages/02_brief/output",
    "pose": "animations/stages/03_animate/output",
    "film": "animations/stages/04_render/output",
}
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAADAAAABACAIAAADTQmMRAAAA7klEQVR4nO3ZwQmAMAwFUFdxLIdw"
    "WBcQvHvTAbyKmFqbb/INgZ5E2keaNBW7ddupRucuSFBGKHMoqyzkOdQPIwuoH8bzcAZdNBBTINCt"
    "Rm8KFCFGEF2VXUz6qcAgigjRbRlXUv/jHGIEaUyftA6NCQmCHAGNoEJIlKZvQQ2mFpC0TdILpiBp"
    "7WYTEgQptxCgVzKLHJJYkF6Lv6D5nEM1EaK4MXo214KGDqSZMNZ3GRdIarFuW8YLKjyxA93Gw7Ps"
    "pYV9QIVI+LQOLtDjktbdngtUuZjdBY0XBHyTHjTNC9XI3+TYHDIYCcoI7dFy6ACzOCsm0fV/6wAA"
    "AABJRU5ErkJggg=="
)
# Second stick figure, arms raised. Alternate the pictures on corrections.
RAISED = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAADAAAABACAIAAADTQmMRAAAA0ElEQVR42u3ZyQ2EMBBE0QqGkIiB"
    "6LlBAHA3i+nq9kZJvsxIg56+UNvyYN32phYE+i1ompcmQKcjXdVAlxrShAgNYxLIAMp54qsm/wk+"
    "IL6QQOVB5BwKATGTOgpk3svCQeYx9gOQbUAPASqzBOJB5Dmk/iFfIIEEEkgggQQaGtTWDZqu9L6A"
    "0o+Vb9C83u5BQc9flgDdxeAjwTGPSyS4j2YyEnzz8JEQsXMxkeCeh4yEoI3dHAkReZhIiDv32CJ1"
    "CyIvEvN/1S1I/9sLJJAVdABNfrkqE6bhzQAAAABJRU5ErkJggg=="
)
EXAMPLE = "https://example.invalid/pretend"
FINDING = "Change the example in the output."
QUESTION = "Which example should I use?"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)


def dump(path, data):
    write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def copy(root, name):
    target = root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE / name, target)


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return reader.fieldnames, list(reader)


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def records_at(root):
    spec = importlib.util.spec_from_file_location("pretend_records", root / "_tools/records.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def front(e, keys, status):
    lines = [f"{key}: {e[key]}".rstrip() for key in keys.split()]
    return "\n".join(["---", *lines, f"status: {status}", "---", ""])


def document(project, slug, step, wrong=False):
    """Make a made-up example with the same shape as a real document."""
    if step == "notes":
        return f"# {slug}: pretend notes\n\n## Form\n- Example from {EXAMPLE}\n\n## Different from our list\n- none\n"
    if step == "brief":
        sheet = (project / PLACES["form"] / f"{slug}.md").read_text(encoding="utf-8")
        form = sheet.split("## Positions\n", 1)[1]
        form = form.replace("## Must see\n", "**Must see**\n").replace("## Must not see\n", "**Must not see**\n")
        angle = "From the front." if wrong else "50 degrees. The hands are visible."
        return (
            f"---\nexercise: {slug}\nstatus: ready\n---\n\n# Pretend brief\n\n## Form from the books\n{form}"
            "\n## Start\nThe palms face in and the wrists are straight.\n"
            "\n## End\nThe palms and wrists stay in place.\n"
            f"\n## Angle\n{angle}\n\n## Equipment in the scene\nA test prop.\n"
            "\n## Motion from\nPose file. The app's pictures show the same.\n"
        )
    _, rows = csv_rows(project / SHARED / "exercises.csv")
    e = next(row for row in rows if row["slug"] == slug)
    if step == "card":
        steps = "1. Get ready.\n2. Move the prop.\n" + ("" if wrong else "3. Put it back.\n")
        return (
            front(e, "id slug name equipment form main works_hard helps", "draft")
            + f"\n# {e['name']}\n\n## Description\nA test card.\n\n## Steps\n{steps}"
            + f"\n## Mistake\nKeep the prop steady.\n\n## Sources\n- {EXAMPLE}\n"
        )
    details = (project / SHARED / "form-details.md").read_text(encoding="utf-8-sig")
    wanted = [f"- {cells[3].strip()}\n" for line in details.splitlines()
              if line.startswith("|") and (cells := line.split("|"))[1].strip() == slug]
    positions = ["Start", "Way up", "Top", "Way down"]
    return (
        front(e, "id slug name", "ready") + f"\n# {e['name']}: form sheet\n\n## Positions\n"
        "| Moment | Body and arms | Hands and wrists | Source |\n|---|---|---|---|\n"
        + "".join(f"| {part} | Steady | Wrists straight | {EXAMPLE} |\n"
                  for part in (positions[:3] if wrong else positions))
        + "\n## Must see\n- The prop is steady.\n" + "".join(wanted)
        + "\n## Must not see\n- The prop tips.\n"
    )


def seed(root, slugs):
    """Give the sample exercises exact-file legacy checks and script approvals."""
    records = records_at(root)
    reviews = {}
    for index, slug in enumerate(slugs):
        steps = ["notes", "card"]
        if index % 6 < 4:
            steps.append("form")
        if index % 6 < 2:
            steps.append("brief")
        for step in steps:
            write(root / PLACES[step] / f"{slug}.md", document(root, slug, step))
            key = f"{slug}.{step}"
            reviews[key] = records.fingerprint(slug, step)
            dump(root / CHECKS / "reviews" / f"{key}.json", {
                "exercise": slug, "step": step, "date": "2026-12-28",
                "checked": "Pretend fixture", "fix": [], "ask": [], "fingerprint": reviews[key],
            })
    dump(root / CHECKS / "earlier-records.json", {"reviews": reviews})


def seed_pose(root, slug):
    """A pretend pose that passes both form and AI checks and waits for Ben."""
    records = records_at(root)
    produce(root, {"step": "pose", "subject": slug, "attempt": 1, "outputs": []}, False)
    room_pose(root, root, slug)
    tool = rules.load_tool(root, "check_form")
    quiet(tool.fill, slug, [dict.fromkeys(records.bodies(), "yes") for _ in rules.questions(root, slug)])
    dump(records.REVIEWS / f"{slug}.pose.json", {
        "exercise": slug, "step": "pose", "date": "2026-12-29", "checked": "Checked the pretend pictures.",
        "fix": [], "ask": [], "writer": {"ai": "codex", "model": "pretend"},
        "reviewer": {"ai": "claude", "model": "pretend"}, "inputs": records.inputs(slug, "pose"),
    })


def build(folder, slugs=None, dashboard=False):
    """Fill an empty folder with a small, committed project. Return its path."""
    root = Path(folder).resolve()
    if root.is_relative_to(SOURCE) or (root.exists() and any(root.iterdir())):
        raise ValueError("Use an empty throwaway folder.")
    batches = load(SOURCE / ANIM / "batches.json")
    order = [slug for batch in batches["batches"] for slug in batch["exercises"]]
    chosen = list(order[:6] if slugs is None else slugs)
    if not chosen or len(set(chosen)) != len(chosen) or set(chosen) - set(order):
        raise ValueError("Use known exercise names, once each.")
    selected = set(chosen)
    for directory in ("exercise-cards/tools", "_tools", "animations/_tools"):
        for path in (SOURCE / directory).iterdir():
            if path.is_file() and path.suffix in {".py", ".js", ".mjs", ".html"}:
                copy(root, path.relative_to(SOURCE))
    for directory in ("exercise-cards/stages", "animations/stages", "stages"):
        for pattern in ("*/CONTEXT.md", "*/ai-check.md", "*/notes/*.md", "*/moves/*"):
            for path in (SOURCE / directory).glob(pattern):
                copy(root, path.relative_to(SOURCE))
    for name in (
        "AGENTS.md", "_manager/settings.json", "_manager/worker.md",
        "exercise-cards/AGENTS.md", "animations/AGENTS.md",
        "_shared/characters.md", "_shared/contract.ts", f"{DATA}/muscles.json",
        f"{ANIM}/settings.json", f"{ANIM}/motion-format.md", f"{ANIM}/look.md", f"{ANIM}/stance.json",
        *(f"{ANIM}/joints/{path.name}" for path in (SOURCE / ANIM / "joints").glob("*.json")),
        f"{ANIM}/motion-sources.md", f"{ANIM}/methods/hands-and-grip.md", "animations/_templates/brief.md",
        *(f"{SHARED}/{name}" for name in ("books.csv", "writing-rules.md", "muscle-names.md",
                                         "card-template.md", "form-sheet-template.md")),
    ):
        copy(root, name)
    settings = load(root / "_manager/settings.json")
    for worker in settings["workers"].values():
        worker["connected"] = False  # whatever the real switch says, a pretend project has no real AI
    dump(root / "_manager/settings.json", settings)
    fields, rows = csv_rows(SOURCE / SHARED / "exercises.csv")
    rows = [row for row in rows if row["slug"] in selected]
    write_csv(root / SHARED / "exercises.csv", fields, rows)
    ids = {row["id"] for row in rows}
    fields, pages = csv_rows(SOURCE / PAGE_MAP)
    write_csv(root / PAGE_MAP, fields, [row for row in pages if row["id"] in ids])
    details = (SOURCE / SHARED / "form-details.md").read_text(encoding="utf-8-sig").splitlines()
    for index, line in enumerate(details):
        if line.startswith("| Slug"):
            table_start = index + 2
            break
    write(root / SHARED / "form-details.md", "\n".join(
        details[:table_start] + [line for line in details[table_start:]
                                 if line.startswith("|") and line.split("|")[1].strip() in selected]
    ) + "\n")
    for batch in batches["batches"]:
        batch["exercises"] = [slug for slug in batch["exercises"] if slug in selected]
    batches["batches"] = [batch for batch in batches["batches"] if batch["exercises"]]
    dump(root / ANIM / "batches.json", batches)
    dump(root / DATA / "exercises.json", [e for e in load(SOURCE / DATA / "exercises.json") if e["id"] in selected])
    dump(root / DATA / "form-tips.json", {k: v for k, v in load(SOURCE / DATA / "form-tips.json").items() if k in selected})
    for body in load(root / ANIM / "settings.json")["bodies"]:
        write(root / f"animations/stages/01_character/output/{body}/rigged.glb", f"Pretend rig for {body}\n")
    listed = load(root / MOVES)  # whatever really waits, a pretend project starts with everything ready
    for move in listed["moves"].values():
        move.update(dict.fromkeys(load(root / ANIM / "settings.json")["bodies"], "pass"))
    listed["film_script"] = dict.fromkeys(listed["film_script"], "ready")
    dump(root / MOVES, listed)
    write(root / "THROWAWAY", "For manager tests.\n")
    if dashboard:
        copy(root, "progress.html")
        for name in ("chats.py", "dashboard.py", "core.py", "film_room.py", "manager.py", "pretend.py", "steps.py", "workers.py"):
            copy(root, f"_manager/{name}")
        dump(root / "pretend.json", {"_default": ["dashboard"]})
    else:
        write(root / "progress.html", "<!doctype html>\n<head></head>\n<!-- exercises:start -->\n<!-- exercises:end -->\n")
    seed(root, chosen)
    run(root / "exercise-cards", sys.executable, "-B", "tools/auto_approve.py")
    if dashboard:
        seed_pose(root, chosen[0])
    run(root / "exercise-cards", sys.executable, "-B", "tools/make_tracker.py")
    shutil.rmtree(root / "_manager/.local", ignore_errors=True)  # only the lock of these scripts
    commit(root)
    if run(root, "git", "status", "--porcelain", "-uall"):
        raise RuntimeError("The throwaway project has unsaved work.")
    return root


def commit(root):
    """Save every file in one Git pack. Windows sometimes blocks the hundreds of small files that git add makes."""
    data = [b"commit refs/heads/main\ncommitter Pretend Test <pretend@example.invalid> 0 +0000\ndata 7\nproject\n"]
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        content = path.read_bytes()
        data.append(f"M 100644 inline {path.relative_to(root).as_posix()}\ndata {len(content)}\n".encode() + content + b"\n")
    run(root, "git", "init", "-q", "--template=")
    run(root, "git", "config", "core.autocrlf", "false")
    subprocess.run(["git", "fast-import", "--quiet"], cwd=root, env=git_env(),
                   input=b"".join(data), check=True, capture_output=True, timeout=60)
    run(root, "git", "symbolic-ref", "HEAD", "refs/heads/main")
    run(root, "git", "reset", "-q")


def run(root, *command):
    env = git_env() if command[0] == "git" else None
    result = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=60)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return result.stdout


def files(project, paths):
    """Expand a folder entry into its files and ignore missing entries."""
    for name in paths:
        path = project / name
        if path.is_file():
            yield path
        elif path.is_dir():
            yield from sorted(p for p in path.rglob("*") if p.is_file())


def produce(project, job, wrong):
    step, slug, attempt = (job[k] for k in ("step", "subject", "attempt"))
    paths = job["outputs"]
    marker = f"Pretend work, attempt {attempt}.\n"
    if step == "pose":
        motion = project / PLACES["pose"] / slug / "motion.json"
        before = load(motion)["poses"]["end"]["LeftForeArm"][0] if motion.is_file() else -90
        dump(motion, {"about": f"Pretend attempt {attempt}", "poses": {
            "start": {}, "end": {"LeftForeArm": [before - 1, 0, 0], **({"LeftElbow": [1, 1, 1]} if wrong else {})}}})
    else:
        text = marker if step == "app" else document(project, slug, step, wrong) + "\n" + marker
        for name in paths:
            write(project / (name + "pretend.txt" if name.endswith("/") else name), text)


def quiet(action, *words):
    with open(os.devnull, "w", encoding="utf-8") as nothing, redirect_stdout(nothing):
        return action(*words)


def room_pose(root, project, slug):
    """What the film room makes from the movement text: pictures, moving previews, numbers and the empty form check."""
    records = records_at(root)
    records.POSES = project / PLACES["pose"]
    folder = records.POSES / slug
    write(folder / "numbers.md", "pass\n\n# Pretend numbers\n")
    for body in records.bodies():
        picture = records.preview(slug, body, new=True)
        write(picture, RAISED if picture.is_file() and picture.read_bytes() == PNG else PNG)
        picture.with_suffix(".png").unlink(missing_ok=True)
        write(records.moving(slug, body), f"Pretend moving preview of {body}. {(folder / 'motion.json').read_text(encoding='utf-8')}")
        records.save_made(slug, body, filmed=True, measured=True)
    tool = rules.load_tool(root, "check_form")
    tool.records = records
    quiet(tool.fill, slug)


def room_film(root, project, slug, bodies, note="visit 1"):
    """Pretend finished videos, each with its still picture and the page of check_clip.py."""
    records = records_at(root)
    records.FILMS = project / PLACES["film"]
    for body in bodies:
        place = records.FILMS / slug
        write(place / f"{body}.mp4", f"Pretend film of {body}, {note}.")
        write(place / f"{body}.webp", PNG)
        write(place / f"check-{body}.md", f"pass\n\nversion: {records.film_version(slug, body)}\n")


def film_room(root, folder):
    """The pretend film room. It leaves room.json like the real one."""
    job, project = load(folder / "room-job.json"), folder / "project"
    counter = folder.parent / f"{job['id']}-visits.txt"
    visits = len(counter.read_text()) if counter.is_file() else 0
    counter.write_text("x" * (visits + 1))
    table = load(root / "pretend.json") if (root / "pretend.json").is_file() else {}
    words = table.get(f"{job['subject']}.{job['step']}.film", ["ok"])
    word = words[min(visits, len(words) - 1)]
    slug = job["subject"]
    if word in {"hang", "slow"}:
        time.sleep(60 if word == "hang" else 0.6)
    if word == "broken":
        write(folder / "room.json", "This is not JSON.\n")
        return 0
    if job["step"] == "pose":
        room_pose(root, project, slug)
    else:
        chosen = job["characters"] or records_at(root).bodies()
        room_film(root, project, slug, chosen, f"visit {visits + 1}")
        for body in chosen:
            write(folder / f"clear/{slug}/{body}.mkv", "Pretend clear copy")
    if word == "crash":
        return 1
    if word == "outside":
        write(project / "app/public/clips/new.mp4", "Not mine.")
    lines = {"wrong": ["Luna: A foot slides on the floor: 9.0, left at 2.0 s. Limit 1 mm"], "missing": ["Blender 5.3 is missing"],
             "stopped": ["Error in the script"]}.get(word, [])
    kind = {"wrong": "wrong", "missing": "missing", "stopped": "broken"}.get(word, "done")
    dump(folder / "room.json", {"result": kind, "lines": lines})
    return 0


def first_output(project, job):
    name = job["outputs"][0]
    if name.endswith("/"):
        return next(files(project, [name]), project / name / "pretend.txt")
    return project / name


def writer(project, job, word):
    result = {"result": "done", "model": "pretend", "done": [], "sources": [], "checks": [],
              "findings": [], "question": "", "remaining": [], "next": "", "usage": {}}
    if word == "ask":
        result.update(result="ask", question=QUESTION)
    elif word == "blocked":
        result.update(result="blocked", remaining=["The writer needs an example."], next="Supply an example.")
    elif word == "delete":
        victim = next(files(project, job["outputs"] + job["inputs"]), None)
        if victim:
            victim.unlink()
    elif word != "empty":
        produce(project, job, word == "wrong")
        result["done"] = ["Wrote the pretend output."]
        if word == "outside":
            victim = next(files(project, job["inputs"]), project / "outside.txt")
            write(victim, "Changed outside the outputs.\n")
        elif word == "approve":
            path = first_output(project, job)
            text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
            text, count = re.subn(r"(?m)^status:.*$", "status: approved", text, count=1)
            write(path, text if count else "---\nstatus: approved\n---\n" + text)
    return result


def checker(project, job, word):
    checked = list(files(project, job["outputs"] + job["inputs"] + job["pictures"]))
    paths = sorted({p.relative_to(project).as_posix() for p in checked})
    pictures = {p for p in paths if Path(p).suffix.lower() in {".png", ".webp"}}
    result = {"result": "pass", "model": "pretend", "checked": "Read the pretend work.",
              "fix": [], "ask": [], "files_read": [p for p in paths if p not in pictures],
              "pictures_seen": sorted(pictures), "usage": {}}
    if job["step"] == "pose":
        bodies = [name for name in load(project / ANIM / "settings.json")["bodies"]]
        result["answers"] = [{"question": n, **dict.fromkeys(bodies, "yes")} for n in range(1, len(job["questions"]) + 1)]
        if word in {"no", "no but pass"}:
            result["answers"][0][bodies[0]] = "no"
            word = "fix" if word == "no" else "ok"
        elif word == "silent":
            result["answers"].pop()
    if word in {"fix", "mixed"}:
        result.update(result="fix" if word == "fix" else "pass", fix=[FINDING])
    elif word == "ask":
        result.update(result="ask", ask=[QUESTION])
    elif word == "blocked":
        result.update(result="blocked", checked="The checker could not read the work.", files_read=[], pictures_seen=[])
    elif word == "blind":
        result["files_read"] = []
    elif word == "edits":
        write(checked[0] if checked else project / "edit.txt", "Changed during a check.\n")
    return result


def behaviour(root, folder, job):
    path = root / "pretend.json"
    key = ".".join(job[k] for k in ("subject", "step", "role"))
    rules = load(path) if path.is_file() else {}
    words = rules.get(key, rules.get("_default", ["ok"]))
    count = 0
    for sibling in folder.parent.glob(f"{job['id']}-*/job.json"):
        try:
            other = load(sibling)
        except (ValueError, FileNotFoundError):
            continue
        count += other["role"] == job["role"] and other["attempt"] <= job["attempt"]
    return words[min(max(count - 1, 0), len(words) - 1)] if words else "ok"


def main(folder, kind=""):
    folder = Path(folder).resolve()
    root = next((p for p in folder.parents if (p / "THROWAWAY").is_file()), None)
    if root is None or root == SOURCE:
        return 2
    if kind == "film":
        return film_room(root, folder)
    job = load(folder / "job.json")
    project = folder / "project"
    word = behaviour(root, folder, job)
    if word in {"hang", "slow"}:
        time.sleep(60 if word == "hang" else 0.6)
    elif word == "dashboard":
        time.sleep(2)
    if word == "crash":
        return 1
    if word == "half":
        write(first_output(project, job), "Half of the output")
        return 1
    if word == "broken":
        write(folder / "result.json", "This is not JSON.\n")
        return 0
    work = writer if job["role"] == "write" else checker
    dump(folder / "result.json", work(project, job, word))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]) if len(sys.argv) in (2, 3) else 2)
