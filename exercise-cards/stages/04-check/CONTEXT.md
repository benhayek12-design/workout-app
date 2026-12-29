# 04-check: find errors and questions

One job: check all the cards, and give Ben a short list of decisions.

## Inputs

| Source | File | Part to load | Why |
|---|---|---|---|
| Cards | `stages/03-cards/output/` | the script reads them | to find errors |
| Notes | `stages/02-notes/output/` | the script reads them | to collect the differences |

## Process

1. Run `python tools/check_cards.py`.
2. Correct each problem in `stages/04-check/output/check.md`. Then run the script again.
3. Ask the [other company's AI](../../../AGENTS.md#checks-and-approvals) to do `stages/04-check/ai-check.md` for each new or changed file. Correct each `fix`, then have it checked again.
4. Show Ben the Exercises tab in `../progress.html`. It has the cards, the muscle questions and the questions from the AI check. He decides, or he asks the trainer.
5. The boss chat closes each question with the answer that most sources give. The rule is in `shared/writing-rules.md`, under "When the sources disagree". It changes `shared/exercises.csv`, writes `  - Ben decided (2026-12-28): go by most sources. ...` under the question, and tells Ben each change. Ask Ben only when the sources do not settle it. If he decides something else, write `  - Ben decided (date): ...`.
6. Run the script again. It lists the cards that still have the old numbers. Correct them.

The script applies the [automatic approval rules](../../AGENTS.md) and makes all 4 output files again each time. For status only, run `python -B tools/status.py` from `exercise-cards/`. Do not write decisions in them.

## Outputs

| File | Location | What it shows |
|---|---|---|
| `progress.html` | the app's main folder | all of this in the Exercises tab |
| `{slug}.{step}.json` | `stages/04-check/reviews/` | the newest result of each AI check |
| `{slug}.{step}.jsonl` | `stages/04-check/review-history/` | the results before that |
| `earlier-records.json` | `stages/04-check/` | the checks and approvals from before December 29, 2026. Do not change it |
| `check.md` | `stages/04-check/output/` | `pass` or `fail`, and each problem |
| `questions.md` | `stages/04-check/output/` | where the books and our list disagree |
| `progress.md` | `stages/04-check/output/` | the state of all 69 exercises |
| `numbers.md` | `stages/04-check/output/` | percentages that are different in the app |

## Checkpoint

| After step | AI shows | Ben decides |
|---|---|---|
| 5 | each change to the list | if he wants a different answer |
| 6 | cards that were approved automatically | if he wants to change one |

## Audit

| Check | Pass condition |
|---|---|
| AI check | every notes file and card in the batch has a `pass`, or an `ask` that Ben can answer |
| Cards | the first line of `check.md` is `pass` |

A passing check applies to submitted cards. Count approvals and missing work separately. Continue approved cards to [form sheets](../05-animations/CONTEXT.md).
