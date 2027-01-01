# The AI check

One job: the AI of the other company looks for mistakes in work that it did not write.

**The main rule:** Codex checks what Claude wrote, and Claude checks what Codex wrote. A new chat of the same company is not enough. The full rule is in [checks and approvals](../../../AGENTS.md#checks-and-approvals). The checker starts with this page and the files below, and nothing else.

## What to check at each step

| Step | Compare | With | Look for |
|---|---|---|---|
| `notes` | `stages/02-notes/output/{slug}.md` | the pages in `stages/02-notes/pages/{slug}.pdf` | a fact that is not on its page, a wrong page number, a wrong muscle, an important mistake or safety point that is missing, a wrong count in a `Most sources:` line |
| `card` | `stages/03-cards/output/{slug}.md` | the notes and `shared/writing-rules.md` | a step that the notes do not support, a step for a different version, hard words, steps that a beginner could not follow, unsafe advice |
| `form` | `stages/05-animations/output/{slug}.md` | the notes, the card and `shared/form-details.md` | a position that does not match, missing hands or wrists, something that a picture cannot show. For slow, stops, wrists and cables, use [the three rules below](#three-rules-for-a-form-sheet) |
| `brief` | `../animations/stages/02_brief/output/{slug}.md` | its own checklist: `../animations/stages/02_brief/ai-check.md` | the 12 points there |
| `pose` | in `../animations/stages/03_animate/output/{slug}/`: the large pictures and `numbers.md`. The sheets of the movement | the form sheet | each `Must see` and `Must not see`, for all 4 characters. Answer from the pictures only. In the second table of `numbers.md`: joints that bend further or less than the form sheet says. If you cannot open the pictures, do not save a result |
| `film` | the sheets of the videos in `../animations/stages/04_render/output/{slug}/`, and each `check-<body>.md` | the form sheet, the brief and the approved previews | the whole movement, not one moment. Look for a jump in the loop, a joint or weight that slips, body parts that go through each other, bad light and wrong background. The script measured the speed |

**Sheets.** You cannot play a video. From `animations/`, `python -B _tools/sheets.py {slug} --pose` puts the moving previews on sheets, with the time beside each picture. Without `--pose` it takes the finished videos, over two loops. Five older poses have no moving preview, so check their pictures only.

## Three rules for a form sheet

The writer has the same rules, in [the stage page](../05-animations/CONTEXT.md#rules-for-slow-stops-wrists-and-cables).

| On the sheet | Answer |
|---|---|
| "Slow", "stops for a moment" or "pause for a second" is there | right. The video shows it |
| One of these is missing, also when the notes or the card have it | right |
| It says the opposite of the notes, such as "fast" where the notes say "slow" | `--fix` |
| The notes give no wrist position from a book, and the sheet says "Wrists straight. Our choice, because no book shows them" | right. It needs no page |
| The notes give no wrist position from a book, and the sheet says `not shown`, or "wrists straight" as if a book shows it | `--fix`: use the sentence above |
| The notes give the wrists from a book, also from a close version, and the sheet says "our choice" or something different | `--fix`: use the book |
| A cable exercise (`cable` as equipment in `shared/exercises.csv`): `Must see` names the machine, the frame, the weight stack or a lifted weight | `--fix`: the video shows the pulley, the cable and the handle, and a seat, a bench or a pad that the body needs. It never shows the machine frame or the weight stack. Write "the pulley" and "The cable is tight" |
| A cable exercise: `Positions` says where the machine is, or that the weight is lifted off the stack | right. It explains where he stands |

In a pose or a video of a cable exercise, a missing frame or weight stack is right. A short holder for the pulley is right too, and so is a seat, a bench or a pad that the body needs. A frame or a stack in the picture is a `--fix`. Ben chose this on January 1, 2027.

Ben's details in `shared/form-details.md` come before the wrist rule. A saved pass stays valid while its files stay the same, also when the sheet uses older words for this. A sheet that is checked again follows the table.

## Process

1. Read the PDF pages as pictures. Two of the books are scans, so their text file is empty.
2. Check every line. Do not trust the page number until you have seen the page.
3. For each `Most sources:` line, count the sources yourself, and open each web link. The rule is in `shared/writing-rules.md`, under "When the sources disagree". Use `--fix` if the count or the answer is wrong, or if the line is missing. A question with a `Ben decided` line does not need one. Do not use `--ask` when most sources agree.
4. Do not change the file. Only report.
5. Save the result with one command for each step. The page number to give is the one in the book code, for example `stoppani p. 461`.

```
python tools/record_review.py incline-curl notes --writer claude --reviewer codex --reviewer-model {model} --checked "All 15 facts against 5 pages"
python tools/record_review.py incline-curl card ... --fix "Step 2 says X, but stoppani p. 461 says Y."
python tools/record_review.py incline-curl card ... --ask "The books disagree about X. Which one do you want?"
```

`--writer` is the AI that made this version. Look in the handover or in `git log`. The tool refuses a writer and a reviewer of the same company. A checker that can only read gives its result to the chat that asked, and that chat saves it word for word.

| Write | When | Result |
|---|---|---|
| no `--fix` and no `--ask` | nothing is wrong | `pass` |
| `--fix` | it is wrong, and the books or rules say what is right | an AI corrects it, then it is checked again |
| `--ask` | only Ben can choose, and the sources do not settle it | Ben sees it in the tracker |

## Do not report

- Small matters of taste.
- "Slow" or a short stop that is on a form sheet, or missing there, unless it says the opposite of the notes.
- Something that Ben has already decided. It is in the notes, or in `shared/form-details.md`.
- Muscle differences that are already under `Different from our list`, if the `Most sources:` line is right. The boss chat handles those.
- Advice to use less weight. The writing rules ask for a correction, and the books often do not give one.
- Ben's own details in `shared/form-details.md`. He wants them even if no book shows them.

## What a pass means

The AI found no problem. A card is approved automatically when its notes and the card both pass. A brief is approved automatically when its form sheet and the brief both pass. Ben still approves each pose and video himself.
If someone changes a file after its check, the result no longer counts, and the tracker says `check again`.
