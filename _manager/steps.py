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
              "output": f"{ASTAGES}/02_brief/output/{{slug}}.md", "check": BRIEF_CHECK, "name": "animation brief"},
    "pose": {"workspace": "animations", "stage": "03", "guide": f"{ASTAGES}/03_animate/CONTEXT.md",
             "output": f"{ASTAGES}/03_animate/output/{{slug}}/", "check": AI_CHECK, "name": "pose previews"},
    "film": {"workspace": "animations", "stage": "04", "guide": f"{ASTAGES}/04_render/CONTEXT.md",
             "output": f"{ASTAGES}/04_render/output/{{slug}}/", "check": AI_CHECK, "name": "video clips"},
}


def load_records(root, source=None):
    path = (source or root) / "_tools/records.py"
    spec = importlib.util.spec_from_file_location(f"_manager_records_{id(root)}", path)
    records = importlib.util.module_from_spec(spec)
    # records.py locates the data relative to __file__. Only the manager supplies code.
    records.__file__ = str(root / "_tools/records.py")
    exec(compile(spec.loader.get_source(spec.name), str(path), "exec"), records.__dict__)
    return records


def catalog(root):
    path = root / CATALOG
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as file:
        return [row["slug"] for row in csv.DictReader(file)]


def batches(root):
    path = root / BATCHES
    if not path.is_file():
        return catalog(root)
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    return list(dict.fromkeys(slug for batch in data["batches"] for slug in batch["exercises"]))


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
        support += [f"{ANIM}/_tools/brief.py", "_shared/data/exercises.json",
                    "_shared/data/form-tips.json", "_shared/data/muscles.json"]
    if step in {"pose", "film"}:
        inputs += [form, brief, f"{ASHARED}/settings.json"]
        support += [f"{ANIM}/_tools/", f"{ASHARED}/stance.json", f"{ASHARED}/joints/",
                    f"{STAGES}/04-check/earlier-records.json"]
        support += [f"{ANIM}/stages/01_character/output/{body}/rigged.glb" for body in records.bodies()]
    if step == "pose":
        inputs += [f"{ASHARED}/motion-format.md"]
    if step == "film":
        inputs += [pose + "motion.json", *(path.relative_to(root).as_posix()
                   for path in sorted((root / pose).glob("preview*.png")))]
        support += [pose + "form-check.md", pose + "approved.md",
                    *(f"{STAGES}/04-check/reviews/{slug}.{s}.json" for s in ("form", "brief", "pose"))]
    name = info["name"]
    return {"inputs": inputs, "support": support, "outputs": [output(slug, step)],
            "goal": f"Make the {name} for {slug}.",
            "done_when": f"The {name} meet the stage guide.",
            "stop_when": "You need a missing source or an answer from Ben."}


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
        front = re.match(r"\A---\n(.*?)\n---(?:\n|$)", records.read(root / output(slug, "card")), re.S)
        if not front or not re.search(r"(?m)^status: approved[ \t]*$", front[1]):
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
        return records.brief_problem(slug)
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


def script_check(step, slug, folder, source):
    """Import only the project's checks. Point them at the proposed output as data."""
    folder = Path(folder)
    root = source if folder == source else folder / "project"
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
            (root.parent / "script-check.log").write_text(exc.stderr or exc.stdout, encoding="utf-8")
            return [f"The {step} script could not finish."]
        except (OSError, ValueError):
            return [f"The {step} script could not finish."]
    if step == "pose":
        records = load_records(root, source)
        missing = [f"{path.name} is missing" for body in records.bodies()
                   if not (path := records.preview(slug, body)).is_file()]
        problem = records.form_check_problem(slug)
        return missing + ([problem] if problem else [])
    if step == "film":
        records = load_records(root, source)
        job = root.parent / "job.json"
        chosen = json.loads(job.read_text(encoding="utf-8"))["characters"] if job.is_file() else []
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
