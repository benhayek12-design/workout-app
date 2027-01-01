"""Files and project checks for each exercise step."""
import csv
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

CARDS = "exercise-cards"
ANIM = "animations"
SHARED = f"{CARDS}/shared"
STAGES = f"{CARDS}/stages"
ASTAGES = f"{ANIM}/stages"
ASHARED = f"{ANIM}/_shared"
CATALOG = f"{SHARED}/exercises.csv"
BATCHES = f"{ASHARED}/batches.json"
MOVES = f"{ASTAGES}/01_character/moves/moves.json"
NOTE = f"{ASTAGES}/03_animate/notes/{{slug}}.md"
EXAMPLES = ("barbell-curl", "lateral-raise", "overhead-extension")  # texts with goals. The stage page says which one fits
AI_CHECK = f"{STAGES}/04-check/ai-check.md"
BRIEF_CHECK = f"{ASTAGES}/02_brief/ai-check.md"
NEEDS = {
    "notes": {"workspace": "cards", "stage": "02", "guide": f"{STAGES}/02-notes/CONTEXT.md",
              "output": f"{STAGES}/02-notes/output/{{slug}}.md", "check": AI_CHECK, "name": "notes"},
    "card": {"workspace": "cards", "stage": "03", "guide": f"{STAGES}/03-cards/CONTEXT.md",
             "output": f"{STAGES}/03-cards/output/{{slug}}.md", "check": AI_CHECK, "name": "exercise card"},
    "form": {"workspace": "cards", "stage": "05", "guide": f"{STAGES}/05-animations/CONTEXT.md",
             "output": f"{STAGES}/05-animations/output/{{slug}}.md", "check": AI_CHECK, "name": "form sheet"},
    "brief": {"workspace": "animations", "stage": "02", "guide": f"{ASTAGES}/02_brief/CONTEXT.md",
              "output": f"{ASTAGES}/02_brief/output/{{slug}}.md", "check": BRIEF_CHECK, "name": "brief"},
    "pose": {"workspace": "animations", "stage": "03", "guide": f"{ASTAGES}/03_animate/CONTEXT.md",
             "output": f"{ASTAGES}/03_animate/output/{{slug}}/", "check": AI_CHECK, "name": "pose"},
    "film": {"workspace": "animations", "stage": "04", "guide": f"{ASTAGES}/04_render/CONTEXT.md",
             "output": f"{ASTAGES}/04_render/output/{{slug}}/", "check": AI_CHECK, "name": "videos"},
}


# Jobs that are not a step of one exercise. Only a chat does them: they need free tests, or they change a script that
# a worker in the background may not touch. The guide is the page that every such job reads first.
KINDS = {
    "move": {"workspace": "animations", "stage": "01", "prefix": "MOVE", "name": "body move",
             "guide": f"{ASTAGES}/01_character/moves/CONTEXT.md"},
    "script": {"workspace": "animations", "stage": "tools", "prefix": "SCRIPT", "name": "change of a film script",
               "guide": f"{ANIM}/_tools/CONTEXT.md"},
    "install": {"workspace": "animations", "stage": "05", "prefix": "INST", "name": "videos for the app",
                "guide": f"{ASTAGES}/05_add-to-app/CONTEXT.md"},
    "manager": {"workspace": "manager", "stage": "manager", "prefix": "MAN", "name": "change of the manager",
                "guide": "_manager/AGENTS.md"},
    "page": {"workspace": "project", "stage": "pages", "prefix": "PAGE", "name": "page", "guide": "CONTEXT.md"},
}


def load_records(root, source=None):
    path = (source or root) / "_tools/records.py"
    spec = importlib.util.spec_from_file_location(f"_manager_records_{id(root)}", path)
    records = importlib.util.module_from_spec(spec)
    # records.py locates the data relative to __file__. Only the manager supplies code.
    records.__file__ = str(root / "_tools/records.py")
    exec(compile(spec.loader.get_source(spec.name), str(path), "exec"), records.__dict__)
    return records


def load_tool(root, name, source=None):
    """A script of the animations, working with the rules of this folder: the project, or a private copy of it.
    source: where the code comes from. Only the manager supplies code, never a worker."""
    tools = (source or root) / "animations/_tools"
    spec = importlib.util.spec_from_file_location(f"_manager_{name}_{id(root)}", tools / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    before = list(sys.path)
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = before
    if hasattr(module, "records"):
        module.records = load_records(root, source)
    return module


def motion_problems(source, path):
    """What is wrong in the movement text of a worker. It may only be plain data."""
    return load_tool(source, "motion").look(path, plain=True)


def questions(root, slug):
    """The questions of the form check, in order. They come from the brief."""
    tool = load_tool(root, "check_form")
    return tool.questions(tool.records.read(tool.records.BRIEFS / f"{slug}.md"))


def sheets(project, source, step, slug, bodies, pretend=None):
    """Pictures from each video, for an AI that cannot play one. pretend: the bytes of a stand-in picture for the tests."""
    tool, made = load_tool(project, "sheets", source), []
    for body in bodies:
        if pretend is None:
            made += tool.make(step, slug, body)
            continue
        for path in tool.names(step, slug, body):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(pretend)
            made.append(path)
    return [path.relative_to(project).as_posix() for path in made]


def catalog(root):
    path = root / CATALOG
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as file:
        return [row["slug"] for row in csv.DictReader(file)]


def names(root):
    """{"barbell-row": "Barbell row"}"""
    path = root / CATALOG
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        return {row["slug"]: row["name"] for row in csv.DictReader(file)}


def batches(root):
    path = root / BATCHES
    if not path.is_file():
        return catalog(root)
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    return list(dict.fromkeys(slug for batch in data["batches"] for slug in batch["exercises"]))


def order(records, root, until):
    """The exercises in the order of the work: the group of their body moves first, then the old batches.
    For a pose or a video, an exercise whose moves are not ready is left out."""
    groups = records.moves().get("exercises", {})
    names = sorted(batches(root), key=lambda slug: groups.get(slug, {}).get("group", 0))
    return [slug for slug in names if until not in {"pose", "film"} or not records.moves_problem(slug)]


def output(slug, step):
    return NEEDS[step]["output"].format(slug=slug)


def film_files(slug, characters):
    folder = output(slug, "film")
    return [folder + name for body in characters for name in
            (f"{body}.mp4", f"{body}.webp", f"check-{body}.md")]


def make(records, root, slug, step):
    info = NEEDS[step]
    note, card, form, brief, pose = (output(slug, name) for name in list(NEEDS)[:5])
    inputs = [info["guide"], info["check"]]
    support = ["_tools/records.py"]
    if step == "notes":
        inputs += [CATALOG, f"{SHARED}/muscle-names.md", f"{SHARED}/form-details.md",
                   f"{SHARED}/writing-rules.md"]
        pages = root / STAGES / "02-notes/pages"
        inputs += [path.relative_to(root).as_posix() for path in sorted(pages.glob(f"{slug}.*"))
                   if path.is_file() and path.suffix.lower() in {".pdf", ".txt"}]
    if step == "card":
        inputs += [note, CATALOG, f"{SHARED}/card-template.md", f"{SHARED}/writing-rules.md"]
        support += [f"{CARDS}/tools/{name}.py" for name in ("check_cards", "common")]
        support.append(f"{SHARED}/books.csv")
    if step == "form":
        inputs += [note, card, CATALOG, f"{SHARED}/form-details.md", f"{SHARED}/form-sheet-template.md"]
        support += [f"{CARDS}/tools/{name}.py" for name in ("check_forms", "common")]
        support.append(f"{SHARED}/books.csv")
    if step == "brief":
        inputs += [form, card, f"{SHARED}/form-details.md", f"{ANIM}/_templates/brief.md",
                   f"{ASHARED}/look.md", f"{ASHARED}/motion-format.md"]
        data = root / "_shared/data/exercises.json"
        if data.is_file():
            for entry in json.loads(data.read_text(encoding="utf-8-sig")):
                if entry["id"] == slug:
                    inputs += [f"app/public/{path}" for path in entry.get("pictures", []) if isinstance(path, str)
                               and ((root / "app/public" / path).is_file() or not (root / "THROWAWAY").is_file())]
                    break
        support += [f"{CARDS}/tools/{name}.py" for name in ("check_briefs", "check_forms", "common")]
        support += [f"{ANIM}/_tools/brief.py", MOVES, "_shared/data/exercises.json",
                    "_shared/data/form-tips.json", "_shared/data/muscles.json"]
    if step in {"pose", "film"}:
        inputs += [form, brief, f"{ASHARED}/settings.json"]
        support += [f"{STAGES}/04-check/earlier-records.json"]
    if step == "pose":
        inputs += [f"{ASHARED}/motion-format.md", f"{ASHARED}/methods/hands-and-grip.md"]
        own = f"{ASTAGES}/03_animate/examples/{slug}/motion.json"  # an older draft of this exercise
        inputs += [name for name in (NOTE.format(slug=slug), own) if (root / name).is_file()]
        support += [f"{ASHARED}/methods/", MOVES, *(f"{ASTAGES}/03_animate/examples/{name}/motion.json" for name in EXAMPLES
                                                    if (root / f"{ASTAGES}/03_animate/examples/{name}/motion.json").is_file() and name != slug)]
    if step == "film":
        inputs += [pose + "motion.json", *(path.relative_to(root).as_posix() for kind in ("png", "webp")
                   for path in sorted((root / pose).glob(f"preview*.{kind}")))]
        support += [pose + "form-check.md"]
    name = info["name"]
    if step == "pose":
        return {"inputs": inputs, "support": support, "outputs": [output(slug, step)],
                "goal": f"Write the movement text for this exercise: {names(root).get(slug, slug)}. The film room makes the pictures and measures them.",
                "done_when": "Every number is inside its limit, and the other company answers yes to each question of the form check.",
                "stop_when": "A number or a form rule needs something that a movement text cannot do. Say what is missing."}
    return {"inputs": inputs, "support": support, "outputs": [output(slug, step)],
            "goal": f"Make the {name} for this exercise: {names(root).get(slug, slug)}.",
            "done_when": "Everything in the stage guide is true, and the other company found no mistake.",
            "stop_when": "You need a missing source or an answer from Ben."}


def install(records, root, slug, writer="claude"):
    """The last job of an exercise. Only a chat does it, because it tests the videos in the app."""
    name = names(root).get(slug, slug)
    return {"subject": slug, "step": "install", "title": f"{name}: videos for the app", "writer": writer,
            "reviewer": "codex" if writer == "claude" else "claude", "inputs": [KINDS["install"]["guide"]],
            "outputs": [f"app/public/clips/{body}/{slug}{kind}" for body in records.bodies() for kind in (".mp4", ".webp")]
            + ["app/public/clips/clips.json"],
            "goal": "The approved videos of this exercise play in the app, one for each character.",
            "done_when": "The status of the animations shows this exercise in the app for each character, and point 3 of the stage page is tested.",
            "stop_when": "Ben has not said yes to a video, or add_to_app.py refuses one.",
            "next": "Ask Ben if it may go online."}


def findings(records, slug, step, characters=None):
    if step in {"pose", "film"}:
        declined = records.declined(step, slug)
        reasons = [declined[body]["why"] for body in (characters or records.bodies()) if body in declined]
        if reasons:
            return reasons
    return records.review(slug, step)[1].get("fix", [])


def state(records, root, slug, step, characters=None):
    """Return the next action from the current project files."""
    result, _ = records.review(slug, step)
    if step == "brief" and not records.brief_problem(slug):
        return "done"
    if step in {"pose", "film"}:
        chosen = characters or records.bodies()
        if set(chosen) & records.declined(step, slug).keys():
            return "fix"
        if step == "pose":
            present = all(records.pose_version(slug, body) for body in chosen)
        else:
            present = all(records.film_version(slug, body) for body in chosen)
        if not present:
            return "write"
        if result == "pass":
            return "done" if set(chosen) <= records.approved(step, slug) else "ask"
    elif not (root / output(slug, step)).is_file():
        return "write"
    elif result == "pass" and step != "brief":
        return "done"
    return result if result in {"ask", "fix"} else "check"


def gate(records, root, slug, step, characters=None):
    if step == "form":
        if records.header(records.read(root / output(slug, "card"))).get("status") != "approved":
            return "the card is not approved yet, so finish stages 2 to 4 first"
        for name in ("notes", "card"):
            result, _ = records.review(slug, name)
            if result != "pass":
                return f"the {name} check {records.CHECK_WORDS[result]}"
    if step == "brief":
        result, _ = records.review(slug, "form")
        if result != "pass":
            return f"the form check {records.CHECK_WORDS[result]}"
    if step == "pose":
        return records.brief_problem(slug) or records.moves_problem(slug)
    if step == "film":
        return ". ".join(records.can_render(slug, characters or records.bodies()))
    return ""


SCRIPT = {
    "card": ("from check_cards import check_card; from common import books, find_exercise; "
             "problems = check_card(find_exercise(slug), [b['code'] for b in books()])[0]"),
    "form": ("from check_forms import check, details; from common import books, find_exercise; "
             "problems = check(find_exercise(slug), [b['code'] for b in books()], details().get(slug, []))[0]"),
    "brief": "from check_briefs import check_brief; problems = check_brief(slug)",
}


def script_check(step, slug, folder, source, characters=None, answered=False):
    """Import only the project's checks. Point them at the proposed output as data.
    answered: for a pose. The checker has answered the questions of the form check, so it has to say pass now."""
    folder = Path(folder)
    root = source if folder == source else folder / "project"
    private = source / "_manager/.local" if folder == source else folder
    if step in SCRIPT:
        target = {"card": "CARDS", "form": "MOTION", "brief": "BRIEFS"}[step]
        code = ("import json, sys; from pathlib import Path; sys.path.insert(0, 'tools'); "
                "import common; slug = sys.argv[1]; setattr(common, sys.argv[2], Path(sys.argv[3])); "
                f"{SCRIPT[step]}; print(json.dumps(problems))")
        try:
            data = (root / output(slug, step)).parent
            result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code, slug, target, str(data)],
                                    cwd=source / CARDS,
                                    capture_output=True, encoding="utf-8", errors="replace", check=True)
            return json.loads(result.stdout)
        except subprocess.CalledProcessError as exc:
            private.mkdir(parents=True, exist_ok=True)
            (private / "script-check.log").write_text(exc.stderr or exc.stdout, encoding="utf-8")
            return [f"The {step} script could not finish."]
        except (OSError, ValueError):
            return [f"The {step} script could not finish."]
    if step == "pose":
        records = load_records(source)  # what made the pictures: the scripts and the bodies of the project
        records.POSES = root / output(slug, "pose").rpartition(f"{slug}/")[0]
        wanted = [path for body in records.bodies() for path in (records.preview(slug, body), records.moving(slug, body))
                  if path.suffix != ".mp4" or records.by_room(slug)]
        lost = [path.stem if path.suffix == ".png" else path.name for path in wanted if not path.is_file()]
        problems = [f"These pictures are missing: {', '.join(lost)}. The film room makes them, so run room.py"] if lost else []
        return problems + [x for x in (records.numbers_problem(slug), answered and records.form_check_problem(slug)) if x]
    if step == "film":
        records = load_records(root, source)
        job = folder / "job.json"
        chosen = characters or (json.loads(job.read_text(encoding="utf-8"))["characters"] if job.is_file() else [])
        problems = []
        for body in chosen or records.bodies():
            check = records.FILMS / slug / f"check-{body}.md"
            seen = re.search(r"(?m)^version: (\w+)$", records.read(check))
            if records.first_line(check) != "pass":
                problems.append(f"{check.name} does not say pass. Run check_clip.py")
            elif not seen or seen[1] != records.film_version(slug, body):
                problems.append(f"the video of {records.NAMES.get(body, body)} changed after check_clip.py. Run it again")
        return problems
    return []
