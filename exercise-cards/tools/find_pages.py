#!/usr/bin/env python3
"""Stage 1. Find the pages about each exercise in every book.

Run from the workspace folder:  python tools/find_pages.py
Reads the PDFs in sources/ and writes stages/01-index/output/page-map.csv.
Rows that you marked checked = yes are kept as they are. So are rows with match = by hand,
which were set from a book's own exercise list or page titles.
"""
import re

from common import (PAGE_MAP, ROOT, SOURCES, books, exercises, open_pdf,
                    page_numbers, read_csv, words, write_csv)

FIELDS = ["id", "name", "book", "pages", "muscle_table_pages", "other_pages", "match", "checked"]
MUSCLES = ["latissimus", "gluteus", "deltoid", "pectoralis", "brachii", "brachialis", "trapezius",
           "rhomboid", "erector", "rectus", "vastus", "semitendinosus", "gastrocnemius", "soleus"]


def norm(text):
    text = re.sub(r"-\s*\n\s*(?=[a-z])", "", text)  # join words split across lines
    # drop plural endings, so "curls" matches "curl" and "presses" matches "press"
    return " ".join(re.sub(r"(ss|sh|ch)es$", r"\1", w) if re.search(r"(ss|sh|ch)es$", w)
                    else re.sub(r"(?<=[a-z]{2})(?<!s)s$", "", w) for w in words(text))


def has(term, text):
    return f" {term} " in f" {text} "


def scan(reader, exs):
    """Return hits {id: {page: score}}, muscle table pages {id: [pages]}, and the empty page count."""
    hits, tables, empty = {}, {}, 0
    for n, page in enumerate(reader.pages, 1):
        try:
            raw = page.extract_text() or ""
        except Exception:
            raw = ""
        if len(raw.strip()) < 40:
            empty += 1
            continue
        lines = [x.strip() for x in raw.split("\n") if x.strip()]
        body = norm(raw)
        ends_in_number = sum(bool(re.search(r"[a-zA-Z.,\s]\d{1,3}(?:[-\u2013]\d{1,3})?$", x)) for x in lines)
        headings = [norm(x) for x in lines if len(x.split()) <= 8 and not re.search(r"\d$|[.,;]$", x)]
        # A workout plan, a table or a chapter list also has short lines with exercise names.
        # They are not headings, so the page counts only as a mention.
        if (re.search(r"\bsets\s*/?\s*reps\b|^\s*table\s+\d", raw, re.I | re.M)
                or ends_in_number > 0.3 * len(lines)):
            headings = []
        found = {}
        for e in exs:
            score = 0
            for rank, term in enumerate(e["terms"]):
                count = body.count(term) if has(term, body) else 0
                if not count:
                    continue
                heading = 0
                for h in headings:
                    if h == term:
                        heading = 30
                    elif has(term, h):
                        heading = max(heading, 12)
                score = max(score, min(count, 6) + heading - rank)
            if score > 0:
                found[e["id"]] = score
        if len({e["name"] for e in exs if e["id"] in found}) >= 5:
            # A page that names many exercises is a contents page, an index page or a table.
            if ends_in_number > 0.3 * len(lines):
                continue
            if sum(m in raw.lower() for m in MUSCLES) >= 4:
                for i in found:
                    tables.setdefault(i, []).append(n)
                continue
        for i, s in found.items():
            hits.setdefault(i, {})[n] = s
    return hits, tables, empty


def main():
    exs = exercises()
    for e in exs:
        e["terms"] = [norm(t) for t in e["search_terms"].split(";") if t.strip()]
    kept = {}
    if PAGE_MAP.exists():
        kept = {(r["id"], r["book"]): r for r in read_csv(PAGE_MAP) if r["checked"].strip().lower() == "yes" or r["match"] == "by hand"}
    rows, report = [], []
    for b in books():
        path = SOURCES / b["file"]
        if not path.exists():
            report.append(f"SKIPPED  {b['title']}: sources/{b['file']} is not there")
            rows += [r for (_, book), r in kept.items() if book == b["code"]]
            continue
        try:
            reader = open_pdf(path)
        except ValueError as err:
            report.append(f"WARNING  {err}")
            rows += [r for (_, book), r in kept.items() if book == b["code"]]
            continue
        total = len(reader.pages)
        print(f"Reading {b['title']} ({total} pages)...", flush=True)
        hits, tables, empty = scan(reader, exs)
        count = 0
        for e in exs:
            old = kept.get((e["id"], b["code"]))
            if old:
                rows.append(old)
                count += bool(old["pages"].strip())
                continue
            ranked = sorted(hits.get(e["id"], {}).items(), key=lambda x: (-x[1], x[0]))
            table = tables.get(e["id"], [])[:2]
            if not ranked and not table:
                continue
            pages, other, match = "", "", "table only"
            if ranked:
                top, score = ranked[0]
                last = min(top + 1, total)
                if score >= 25:    # the heading is the exercise name
                    match, pages = "strong", f"{top}-{last}" if last > top else str(top)
                elif score >= 10:  # the heading includes the name, or a similar name
                    match, pages = "weak", str(top)
                else:              # the name is only in a sentence
                    match = "mention"
                shown = page_numbers(pages)
                other = " ".join(str(p) for p, _ in ranked[:6] if p not in shown)
            count += bool(pages)
            rows.append({"id": e["id"], "name": e["name"], "book": b["code"], "pages": pages,
                         "muscle_table_pages": " ".join(map(str, table)), "other_pages": other,
                         "match": match, "checked": "no"})
        report.append(f"FOUND    {b['title']}: {count} of {len(exs)} exercises")
        if empty > 0.4 * total:
            report.append(f"WARNING  {b['title']}: {empty} of {total} pages have no text. "
                          "This looks like a scan. See stages/01-index/CONTEXT.md, Scanned books.")
    rows.sort(key=lambda r: (int(r["id"]), r["book"]))
    write_csv(PAGE_MAP, rows, FIELDS)
    print("\n".join([""] + report))
    have = {r["id"] for r in rows if r["pages"].strip()}
    missing = [f"{e['id']}. {e['name']}" for e in exs if e["id"] not in have]
    print(f"\nExercises with no page of their own in any book: {len(missing)}")
    for m in missing:
        print("  " + m)
    print(f"\nSaved {PAGE_MAP.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
