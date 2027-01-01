# 05-animations: give the book form to the animations

One job: write one form sheet for one exercise, then make the animation match it.

The animations live in `../animations/`. That workspace poses an exercise before it films it. So the book form goes in first, and nothing is filmed twice.

Do this stage only when the card has `status: approved`.

## Inputs

| Source | File | Part to load | Why |
|---|---|---|---|
| Notes | `stages/02-notes/output/{slug}.md` | Form, Movement, Common mistakes | the form, with book pages |
| Card | `stages/03-cards/output/{slug}.md` | steps and mistake | the video must agree with the card |
| Ben's details | `shared/form-details.md` | rows for this exercise | small details that he wants to see |
| Sheet format | `shared/form-sheet-template.md` | all | the exact format |

## Process

1. Write the form sheet from the notes. Describe the start, way up, top and way down. Always say what the hands and wrists do. Give a source for each one.
2. If the notes do not describe a position, go back to stage 2. Do not guess. If no book shows it, write `not shown` and give the closest source. For the wrists, use [rule 2](#rules-for-slow-stops-wrists-and-cables) instead.
3. If the book form is different from the `form` in `shared/exercises.csv`, stop and ask Ben. The percentages are for the form in that file.
4. Set `status: ready`. Run `python tools/check_forms.py`. Correct the problems it finds. Then get an AI check for the `form` step (`stages/04-check/ai-check.md`).
5. Confirm that the independent form review passed and the slug has app data and tips. For missing entries follow the [catalog handoff](../../../CONTEXT.md#exercise-catalog). Go to `../animations/`. Run `python -I _tools/brief.py {slug}`. If the brief already exists, add `--refresh`.
6. Follow `../animations/stages/02_brief/CONTEXT.md`, then `03_animate`. In stage 03, `check_form.py` compares each character with this sheet. The AI that posed it does not judge it: the [other company's AI](../../../AGENTS.md#checks-and-approvals) does the `pose` check before Ben looks.
7. If the previews do not match, change `motion.json` in `../animations/`. Do not change the sheet to match a wrong picture.

## Rules for slow, stops, wrists and cables

The writer and the checker use the same rules.

1. **Slow, and short stops.** Words such as "slow", "stops for a moment" or "pause for a second" may stand on the sheet, and they may be missing. Both are right, also when the notes or the card have them. One picture cannot show them, but the video does. They are wrong only when they say the opposite of the notes, such as "fast" where the notes say "slow".
2. **Wrists that no book shows.** This counts when the notes say `Wrists: not described`, or give no wrist position from a book. Then write this in `Hands and wrists`, at each of the four positions: "Wrists straight. Our choice, because no book shows them". Do not write `not shown` for the wrists. `Source` still names the page for the rest of the row. When the notes do give the wrists from a book, also from a close version of the exercise, write that with its page. Ben's details in `shared/form-details.md` always come first.
3. **Cable exercises.** These are the exercises with `cable` as equipment in `shared/exercises.csv`. Ben chose this on January 1, 2027, for all of them: the video shows the pulley, the cable and the handle, without the machine frame and the weight stack. The pulley may hang on a short holder. A seat, a bench or a pad that the body needs stays. So `Must see` never names the machine, the frame, the stack or a lifted weight. Write "the pulley" and "The cable is tight" instead. `Positions` may still say where the machine is, or that the weight is lifted off the stack, because that explains where he stands.

A saved pass stays valid while its files stay the same, also when the sheet uses older words for this. A sheet that is checked again follows these rules. When the brief needs the wrists and the sheet says only `not shown`, correct the sheet.

## Where a detail goes in `motion.json`

| The book says | Write |
|---|---|
| the hands turn during the movement | `"palms"` inside each pose |
| the pinky side goes up at the top | `"turn_out": 40` inside the `end` pose |
| how far a joint bends | the bone's degrees in each pose |
| how fast | `"timing"` |

The full list is in `../animations/_shared/motion-format.md`.

## Outputs

| File | Location | What it shows |
|---|---|---|
| `{slug}.md` | `stages/05-animations/output/` | the form sheet. `../animations/` reads it |
| `check.md` | `stages/05-animations/output/` | problems, and how far each animation is |

## Checkpoint

| After step | AI shows | Ben decides |
|---|---|---|
| 5 | nothing, unless the AI check of the brief has a question | the answer to that question |
| 6 | the previews of all 4 characters | if the pose is ready to film |

## Audit

| Check | Pass condition |
|---|---|
| Form sheet | `check_forms.py` shows no problem for it |
| Animation | `form-check.md` for this exercise in `../animations/` starts with `pass` |
