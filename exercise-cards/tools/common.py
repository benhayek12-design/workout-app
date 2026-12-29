"""Shared helpers for the tools in this folder."""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "shared"
SOURCES = ROOT / "sources"
PAGE_MAP = ROOT / "stages/01-index/output/page-map.csv"
PAGES = ROOT / "stages/02-notes/pages"
NOTES = ROOT / "stages/02-notes/output"
CARDS = ROOT / "stages/03-cards/output"
CHECK = ROOT / "stages/04-check/output"
REVIEWS = ROOT / "stages/04-check/reviews"
MOTION = ROOT / "stages/05-animations/output"
APP_DATA = ROOT.parent / "_shared/data"
APP_COPY = ROOT.parent / "app/src/data"
ANIMATIONS = ROOT.parent / "animations"
BRIEFS = ANIMATIONS / "stages/02_brief/output"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def character_ids():
    settings = ANIMATIONS / "_shared/settings.json"
    return json.loads(settings.read_text(encoding="utf-8-sig"))["bodies"]


def approved_bodies(folder):
    """Only the named characters on the approval record's first line count."""
    path = folder / "approved.md"
    if not path.is_file():
        return set()
    line = path.read_text(encoding="utf-8-sig").partition("\n")[0]
    if not line.startswith("approved:"):
        return set()
    return set(character_ids()).intersection(re.split(r"[\s,:]+", line))


def read_csv(path):
    # utf-8-sig also reads files that Excel has saved
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def exercises():
    return read_csv(SHARED / "exercises.csv")


def books():
    return read_csv(SHARED / "books.csv")


def find_exercise(name):
    """Find it by number (32) or by slug (barbell-row)."""
    for e in exercises():
        if name in (e["id"], e["slug"]):
            return e
    sys.exit(f"There is no exercise {name} in shared/exercises.csv.")


def muscles(text):
    """'Biceps 50; Abs 25' -> {'Biceps': 50, 'Abs': 25}"""
    out = {}
    for part in text.split(";"):
        m = re.match(r"\s*(.+?)\s+(\d+)%?\s*$", part)
        if m:
            out[m[1]] = int(m[2])
    return out


def page_numbers(text):
    """'12-14 20' -> [12, 13, 14, 20]"""
    out = []
    for part in re.split(r"[\s,;]+", text.strip()):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if m:
            out += range(int(m[1]), int(m[2] or m[1]) + 1)
    return sorted(set(out))


def open_pdf(path):
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("Install the PDF reader first: pip install pypdf")
    try:
        reader = PdfReader(str(path))
        locked = reader.is_encrypted and not reader.decrypt("")
    except Exception as err:
        raise ValueError(f"{path.name} cannot be opened: {err}")
    if locked:
        raise ValueError(f"{path.name} is locked with a password, so the tools cannot read it.")
    return reader


def words(text):
    text = text.lower().replace("\ufb01", "fi").replace("\ufb02", "fl")
    text = re.sub(r"['\u2019]", "", text)
    return re.findall(r"[a-z0-9]+", text)


def split_card(text):
    m = re.match(r"---\n(.*?)\n---\n(.*)", text.replace("\r\n", "\n"), re.S)
    if not m:
        return {}, text
    front = {}
    for line in m[1].split("\n"):
        if ":" in line:
            k, v = line.split(":", 1)
            front[k.strip()] = v.strip()
    return front, m[2]


def open_questions(note):
    """The differences from our list that Ben has not decided yet."""
    out = []
    for line in section(note.replace("\r\n", "\n"), "Different from our list").split("\n"):
        if line.startswith("- ") and line[2:].strip().lower().rstrip(".") != "none":
            out.append(line[2:])
        elif out and line.strip().startswith("- Ben decided"):
            out.pop()
    return out


def section(body, name):
    m = re.search(rf"^## {re.escape(name)}\s*\n(.*?)(?=^## |\Z)", body, re.S | re.M)
    return m[1].strip() if m else ""

