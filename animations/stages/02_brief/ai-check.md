# The AI check of a brief

One job: the AI of the other company decides if a brief is good enough to pose. Ben chose this on December 28, 2026, so that he does not have to read each brief.

**The main rule:** Codex checks what Claude wrote, and Claude checks what Codex wrote. See [checks and approvals](../../../AGENTS.md#checks-and-approvals).

## Read

- the brief: `output/<exercise-id>.md`
- the form sheet: `../../../exercise-cards/stages/05-animations/output/<exercise-id>.md`
- the card: `../../../exercise-cards/stages/03-cards/output/<exercise-id>.md`
- the two app pictures named in the brief. Look at them
- Ben's details for this exercise: `../../../exercise-cards/shared/form-details.md`
- `../../_shared/look.md` and `../../_shared/motion-format.md`

## The checklist

Answer each point with yes or no. Each no is a `fix`.

| # | Question |
|---|---|
| 1 | **Start.** Does it match the first position in the form sheet: feet, knees, hips, back, arms? |
| 2 | **End.** Does it match the position at the other end of the movement, and say how far it goes? |
| 3 | **Hands.** Do Start and End both say which way the palms face and how the wrists are? If the hands turn, does it say when? |
| 4 | **Nothing wrong shown.** Is the common mistake absent, and each `Must not see`? |
| 5 | **Nothing invented.** Is each body position in Start and End also in the form sheet or on the card? Tips for the poser, and comparisons with another clip, belong in `Motion from`. |
| 6 | **Ben's details.** Is each one from `form-details.md` in the brief? |
| 7 | **Equipment.** Is it the same as in the app? Does it say how many, where it is, and what it rests on? If a barbell rests on the floor, does it give the plate size? |
| 8 | **Angle.** Does it follow the angle rules below? |
| 9 | **Pace.** Does it go in the right direction first? Two seconds for the effort, four for the lowering. |
| 10 | **App pictures.** Does it say something about each picture, even "no important difference"? Look at the height of the weight, the bend of the knees, where the palms face, and if the weight is on the floor. Does it say where the app's steps are different? The form sheet wins. |
| 11 | **Look.** One fixed angle, the whole body in the picture, no gym room, no text, and no background color in the brief? |
| 12 | **Can it be posed?** Is each hard part named? Can straight arms reach the height in the brief? The tool plays the first half backwards for the second half: does the brief say so if the way down is different from the way up? If the weight can go through the legs in the middle, does the brief warn about it? Do the [body moves](../01_character/moves/moves.json) of this exercise fit the brief? |

For point 12, these heights help. On Hercules (`muscle`): the hands hang at 75 cm with straight arms, the knee is at 51 cm, and the middle of the shin is at 29 cm.

## Pace and wrists

These two rules belong to points 3, 5 and 9. The form sheet follows [the same rules](../../../exercise-cards/stages/05-animations/CONTEXT.md#rules-for-slow-stops-wrists-and-cables).

1. **Slow, and short stops.** They may stand on the form sheet, and they may be missing. Both are right. The brief always uses the pace of point 9, with a short hold at each end. That is not invented, also when the form sheet does not name it.
2. **Wrists that no book shows.** The form sheet then says "Wrists straight. Our choice, because no book shows them". The brief may use that: straight wrists in Start and End are then not invented. When the form sheet says only `not shown`, the answer to point 5 is no. The form sheet is corrected first, and then the brief.

## Angle rules

0 is the front, 90 is his left side, 180 is the back.

The working muscle is the main muscle on the card.

- It is on the front or the side of the body: 15 to 75.
- It is on the back of the body, such as the traps, lats, buttocks or hamstrings: 105 to 165. Use the front when the body or the equipment would hide the movement from behind.
- With a barbell, stay away from 80 to 100. From the exact side, one plate hides the body.
- Exercises of the same family use the same angle, so they are easy to compare. All deadlifts: 120. Barbell squat and Front squat: 50. Standing curls with two arms: 35. A new family: look at the approved briefs first.

## Choices that Ben already made

Use these again. Do not ask him.

- The clip follows the books and the card, not the app's pictures.
- No rack, no helpers and no straps, unless the form needs them.
- **Cable exercises, all with `cable` as equipment in `exercises.csv`:** the clip shows the pulley, the cable and the handle, without the machine frame and the weight stack. The pulley may hang on a short holder. A seat, a bench or a pad that the body needs stays. The tight cable shows that the weight is lifted. So for points 5, 7 and 10, a brief without the frame and the stack is right, also when the form sheet, the card or the app's pictures name them. A brief that shows them is a `fix`. Ben chose this on January 1, 2027.
- When the arms take turns, the clip shows one arm, the left one.
- Sitting or standing: do what the card says.
- When the working muscle is on the back, film from behind if you can still see the movement.

## Save the result

Run this from `exercise-cards/`:

```
python tools/record_review.py barbell-row brief --writer claude --reviewer codex --reviewer-model {model} --checked "All 12 points, against the form sheet, the card and 2 pictures"
python tools/record_review.py barbell-row brief ... --fix "Point 3: End does not say how the wrists are."
python tools/record_review.py barbell-row brief ... --ask "A question that only Ben can answer?"
```

| Write | When |
|---|---|
| no `--fix` and no `--ask` | all 12 answers are yes |
| `--fix` | an answer is no, and the form sheet, the card or a rule here says what is right |
| `--ask` | the rules here do not settle it, and the clip would look different with each answer |

Do not change the brief. The writer fixes it, and then it is checked again. After three rounds with the same problem, use `--ask`.

## What a pass does

`exercise-cards/tools/auto_approve.py` then writes `status: approved` and `approved_by: AI check`. It does this only when:

1. the script `check_briefs.py` finds no problem. It also looks for Ben's details,
2. the AI check of the form sheet says pass,
3. this check says pass.

If the brief or the form sheet changes later, the approval goes away until it passes again. Never write `approved` by hand, unless Ben says it. The script never changes a brief that Ben approved himself. If somebody edits it later, it needs this check before it can be posed or filmed.

**This is only for briefs.** Ben still approves each pose and each video himself.
