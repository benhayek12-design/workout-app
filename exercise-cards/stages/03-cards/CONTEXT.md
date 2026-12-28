# 03-cards: turn the notes into a card

One job: write one card for one exercise.

## Inputs

| Source | File | Part to load | Why |
|---|---|---|---|
| Notes | `stages/02-notes/output/{slug}.md` | all | the facts |
| Exercise list | `shared/exercises.csv` | one row | name, form, muscles, percentages |
| Card format | `shared/card-template.md` | all | the exact format |
| Writing rules | `shared/writing-rules.md` | all | limits and style |

Do not load: the books or the pages from stage 2. If a fact is missing, go back to stage 2.

## Process

1. Copy the format in `shared/card-template.md`.
2. Copy the name, equipment, form and muscles from the exercise list. Do not change them, even if a book disagrees. Stage 4 handles that.
3. Write the description, 3 steps and 1 mistake from the notes.
4. List the sources that you used.
5. Set `status: draft`. `tools/auto_approve.py` or Ben changes it to `approved`.
6. Run `python tools/check_cards.py`. Correct the problems it finds.
7. When the card is approved and Ben asks to send it, run `python tools/send_to_app.py {number}`. It puts the words in the app's data. It does not change any percentage.

## Outputs

| File | Location | Format |
|---|---|---|
| `{slug}.md` | `stages/03-cards/output/` | `shared/card-template.md` |

## Audit

| Check | Pass condition |
|---|---|
| Format, limits, muscles and copied text | the script shows no problem for this card |
| Steps match our form | a step for a different version of the exercise is not on the card |
