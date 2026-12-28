# 01-index: find the pages for each exercise

One job: make a list that says which pages of which book cover each exercise.

## Inputs

| Source | File | Part to load | Why |
|---|---|---|---|
| Books | `sources/` | the script reads them, not you | to find the pages |
| Book list | `shared/books.csv` | all | file names and codes |
| Exercise list | `shared/exercises.csv` | the script reads it | search terms |

## Process

1. Run `python tools/find_pages.py`.
2. Show Ben the report: how many exercises each book has, and which have no page.
3. For the exercises you will do next, open the pages in the `pages` column. Look at `weak` rows first.
4. If a page is wrong, try the `other_pages`. Then correct the `pages` column.
5. If the `match` column says `mention`, the book only names the exercise in a sentence. Look at `other_pages` only if no other book has it.
6. Write `yes` in the `checked` column. The script keeps those rows when you run it again.

Page numbers are PDF page numbers. They can differ from the number printed on the page.

## Scanned books

If the script warns that a book has no text, it is a set of pictures. Do one of these:

- Make the text readable with OCR, for example `ocrmypdf old.pdf new.pdf`. Then run the script again.
- Or look at the contents and index pages, and add rows to `page-map.csv` yourself. Write `by hand` in the `match` column. The script keeps those rows.

Delavier and NSCA Essentials are scans, and their rows are already added by hand. The PDF page is the printed page plus 5 for Delavier, and plus 14 for NSCA Essentials.

## Outputs

| File | Location | Format |
|---|---|---|
| `page-map.csv` | `stages/01-index/output/` | id, name, book, pages, muscle_table_pages, other_pages, match, checked |

## Checkpoint

| After step | AI shows | Ben decides |
|---|---|---|
| 2 | the report | if a book needs OCR, or an exercise needs another source |

## Audit

| Check | Pass condition |
|---|---|
| Pages are correct | every exercise in the next batch has `yes` in `checked` |
