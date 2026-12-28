# 02-notes: read the pages and write short notes

One job: write one notes file for one exercise.

## Inputs

| Source | File | Part to load | Why |
|---|---|---|---|
| Small PDF | `stages/02-notes/pages/{slug}.pdf` | all, it has 12 pages at most | the drawings show muscles |
| Page text | `stages/02-notes/pages/{slug}.txt` | all | easier to search |
| Exercise list | `shared/exercises.csv` | one row | our form and muscles |
| Muscle names | `shared/muscle-names.md` | all | to change book names to ours |
| Ben's details | `shared/form-details.md` | rows for this exercise | details to find in the books |
| Writing rules | `shared/writing-rules.md` | all | how to write |

Do not load: the full books, or the notes for other exercises.

## Process

1. Run `python tools/get_pages.py {number}`. It copies only the right pages.
2. Check that each page shows the same exercise and the same form as our list. If it is only a close match, say so in the notes.
3. Write the notes in the format below. Use your own words. Give a book code and PDF page for each fact.
4. Look at the drawings and describe the movement, with the hands and wrists. Stage 5 uses this to fix the animations. If a book does not show a part, write `not shown`.
5. Look for each of Ben's details for this exercise. Write the page in `shared/form-details.md`, or write `not found in the books`.
6. Compare the muscles and the form with our list. Write each difference under `Different from our list`. Under it, write a `Most sources:` line. Follow "When the sources disagree" in `shared/writing-rules.md`.
7. If the books do not have the exercise, write `Not found in the books`. Then check the ACE Exercise Library or ExRx.net, and give the web link.

## Outputs

| File | Location | Format |
|---|---|---|
| `{slug}.md` | `stages/02-notes/output/` | below |

```
# 32. Barbell row: notes

## Form
- One fact in your own words. (nsca-technique p. 120)

## Movement
- Start: body, arms, hands and wrists. (nsca-technique p. 120)
- Way up: what moves, and what stays still. (nsca-technique p. 121)
- Top: body, arms, hands and wrists. (delavier p. 85)
- Way down: what moves, and how fast. (nsca-technique p. 121)

## Muscles in the books
- nsca-technique p. 118: Lats, Mid back, Rear shoulders

## Common mistakes
- One mistake. (delavier p. 85)

## Different from our list
- One difference, or: none
  - Most sources: the answer that wins, and how many sources say it. (web link, if you needed one)
```

## Audit

| Check | Pass condition |
|---|---|
| Every fact has a source | each line ends with a code and page, or a web link |
| Movement is complete | all 4 lines are there, with hands and wrists |
| Own words | no sentence is copied from a book |
| Differences are recorded | the last section has a line for each one with a `Most sources:` line under it, or `none` |
