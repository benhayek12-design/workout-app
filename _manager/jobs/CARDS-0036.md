# CARDS-0036 · Incline dumbbell curl: form sheet

The manager writes this card. Never edit it by hand. **Claude** is next: open.

1. **Goal.** Make the form sheet for this exercise: Incline dumbbell curl.
2. **Read** only this, about 6,820 tokens:
   - [exercise-cards/shared/exercises.csv](../../exercise-cards/shared/exercises.csv)
   - [exercise-cards/shared/form-details.md](../../exercise-cards/shared/form-details.md)
   - [exercise-cards/shared/form-sheet-template.md](../../exercise-cards/shared/form-sheet-template.md)
   - [exercise-cards/stages/02-notes/output/incline-curl.md](../../exercise-cards/stages/02-notes/output/incline-curl.md)
   - [exercise-cards/stages/03-cards/output/incline-curl.md](../../exercise-cards/stages/03-cards/output/incline-curl.md)
   - [exercise-cards/stages/04-check/ai-check.md](../../exercise-cards/stages/04-check/ai-check.md)
   - [exercise-cards/stages/05-animations/CONTEXT.md](../../exercise-cards/stages/05-animations/CONTEXT.md)
   Open these only when you need them:
   - [_tools/records.py](../../_tools/records.py)
   - [exercise-cards/tools/check_forms.py](../../exercise-cards/tools/check_forms.py)
   - [exercise-cards/tools/common.py](../../exercise-cards/tools/common.py)
   - [exercise-cards/shared/books.csv](../../exercise-cards/shared/books.csv)
3. **You may change** only this:
   - `exercise-cards/stages/05-animations/output/incline-curl.md`, which is new
4. **Waits for:** nothing.
5. **What comes out:** the files of point 3.
6. **How it is checked:** Codex reads the files and answers point by point.
7. **Who checks:** Codex. Claude makes it. Nobody swaps.
8. **If it fails:** the card comes back with the faults. After three rounds it stops, and Ben hears it. See [the rescue page](../rescue.md).
9. **Done when:** Everything in the stage guide is true, and the other company found no mistake.
10. **What comes next:** the next free job in the list.

**Stop and ask when:** You need a missing source or an answer from Ben.

## Take it, and hand it in

From the main folder:

```
python -B _manager/manager.py take CARDS-0036 --ai claude
python -B _manager/manager.py hand-in CARDS-0036 --model "your model" --result done --did "what changed" --tested "what you tested" --unsure "what you are not sure about"
```

For a question that only Ben can answer use `--result ask --question "the question"`. If you cannot go on, use `give-back` with `--why`. Never approve anything, and never push.
