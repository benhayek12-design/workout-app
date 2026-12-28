#!/usr/bin/env python3
"""Stage 2. Copy only the pages about one exercise out of the big books.

Run from the workspace folder:  python tools/get_pages.py 32    or: python tools/get_pages.py barbell-row
Writes two files to stages/02-notes/pages/: a small PDF (with the drawings) and its text.
"""
import sys

from common import PAGE_MAP, PAGES, ROOT, SOURCES, books, find_exercise, open_pdf, page_numbers, read_csv

LIMIT = 12  # pages for each exercise, so that a chat can read all of them


def main():
    if len(sys.argv) != 2:
        sys.exit("Give one exercise, for example: python tools/get_pages.py 32")
    e = find_exercise(sys.argv[1])
    if not PAGE_MAP.exists():
        sys.exit("Run stage 1 first: python tools/find_pages.py")
    from pypdf import PdfWriter
    info = {b["code"]: b for b in books()}
    writer, text, used, left_out = PdfWriter(), [], [], []
    wanted = []
    for r in read_csv(PAGE_MAP):
        if r["id"] != e["id"]:
            continue
        for p in page_numbers(r["pages"]):
            wanted.append((0, r["book"], p, "exercise page"))
        for p in page_numbers(r["muscle_table_pages"]):
            wanted.append((1, r["book"], p, "muscle table"))
    readers = {}
    for _, code, p, kind in sorted(set(wanted)):
        if code not in info:
            sys.exit(f"page-map.csv uses the book code '{code}', but shared/books.csv does not have it.")
        path = SOURCES / info[code]["file"]
        if not path.exists():
            left_out.append(f"{code} page {p} (the PDF is not in sources/)")
            continue
        if code not in readers:
            try:
                readers[code] = open_pdf(path)
            except ValueError as err:
                sys.exit(str(err))
        reader = readers[code]
        if p < 1 or p > len(reader.pages):
            left_out.append(f"{code} page {p} (the book has {len(reader.pages)} pages)")
            continue
        if len(used) >= LIMIT:
            left_out.append(f"{code} page {p} (over the limit of {LIMIT} pages)")
            continue
        page = reader.pages[p - 1]
        writer.add_page(page)
        body = (page.extract_text() or "").strip() or "[No text on this page. Look at it in the PDF.]"
        text.append(f"===== {info[code]['title']} | code {code} | PDF page {p} | {kind} =====\n{body}")
        used.append(f"{code} p. {p}")
    if not used:
        for x in left_out:
            print("Left out: " + x)
        sys.exit(f"No pages for {e['name']}. In the notes, write: Not found in the books.")
    PAGES.mkdir(parents=True, exist_ok=True)
    pdf, txt = PAGES / f"{e['slug']}.pdf", PAGES / f"{e['slug']}.txt"
    writer.write(str(pdf))
    txt.write_text("\n\n".join(text) + "\n", encoding="utf-8")
    print(f"{e['id']}. {e['name']}: {len(used)} pages")
    for i, u in enumerate(used, 1):
        print(f"  page {i} of the small PDF = {u}")
    for x in left_out:
        print("Left out: " + x)
    print(f"Saved {pdf.relative_to(ROOT)} and {txt.name}")


if __name__ == "__main__":
    main()
