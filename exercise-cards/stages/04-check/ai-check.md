# The AI check

One job: a second AI looks for mistakes in work that it did not write.

**The main rule:** the AI that wrote the file never checks it. Use a new agent or a new chat. It starts with this page and the files below, and nothing else.

## What to check at each step

| Step | Compare | With | Look for |
|---|---|---|---|
| `notes` | `stages/02-notes/output/{slug}.md` | the pages in `stages/02-notes/pages/{slug}.pdf` | a fact that is not on its page, a wrong page number, a wrong muscle, an important mistake or safety point that is missing, a wrong count in a `Most sources:` line |
| `card` | `stages/03-cards/output/{slug}.md` | the notes and `shared/writing-rules.md` | a step that the notes do not support, a step for a different version, hard words, steps that a beginner could not follow, unsafe advice |
| `form` | `stages/05-animations/output/{slug}.md` | the notes, the card and `shared/form-details.md` | a position that does not match, missing hands or wrists, something that a picture cannot show |
| `brief` | `../animations/stages/02_brief/output/{slug}.md` | its own checklist: `../animations/stages/02_brief/ai-check.md` | the 12 points there |
| `pose` | the preview pictures in `../animations/stages/03_animate/output/{slug}/` | the form sheet | each `Must see` and `Must not see`, for all 4 characters |

## Process

1. Read the PDF pages as pictures. Two of the books are scans, so their text file is empty.
2. Check every line. Do not trust the page number until you have seen the page.
3. For each `Most sources:` line, count the sources yourself, and open each web link. The rule is in `shared/writing-rules.md`, under "When the sources disagree". Use `--fix` if the count or the answer is wrong, or if the line is missing. A question with a `Ben decided` line does not need one. Do not use `--ask` when most sources agree.
4. Do not change the file. Only report.
5. Save the result with one command for each step. The page number to give is the one in the book code, for example `stoppani p. 461`.

```
python tools/record_review.py incline-curl notes --checked "All 15 facts against 5 pages"
python tools/record_review.py incline-curl card --checked "..." --fix "Step 2 says X, but stoppani p. 461 says Y."
python tools/record_review.py incline-curl card --checked "..." --ask "The books disagree about X. Which one do you want?"
```

| Write | When | Result |
|---|---|---|
| no `--fix` and no `--ask` | nothing is wrong | `pass` |
| `--fix` | it is wrong, and the books or rules say what is right | an AI corrects it, then it is checked again |
| `--ask` | only Ben can choose, and the sources do not settle it | Ben sees it in the tracker |

## Do not report

- Small matters of taste.
- Something that Ben has already decided. It is in the notes, or in `shared/form-details.md`.
- Muscle differences that are already under `Different from our list`, if the `Most sources:` line is right. The boss chat handles those.
- Advice to use less weight. The writing rules ask for a correction, and the books often do not give one.
- Ben's own details in `shared/form-details.md`. He wants them even if no book shows them.

## What a pass means

The AI found no problem. A card is approved automatically when its notes and the card both pass. A brief is approved automatically when its form sheet and the brief both pass. Ben still approves each pose and video himself.
If someone changes a file after its check, the result no longer counts, and the tracker says `check again`.
