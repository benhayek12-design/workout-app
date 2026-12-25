# Workout app - the pipeline

The flow in one line: body, then cards and scoring, then the plan, then extras, then offline use.

| Stage | Job | Needs |
|---|---|---|
| [01_body-tab](stages/01_body-tab/CONTEXT.md) | set up the app and show the 3D body | nothing |
| [02_exercise-cards](stages/02_exercise-cards/CONTEXT.md) | show exercises for each muscle | 01 |
| [03_scoring-and-storage](stages/03_scoring-and-storage/CONTEXT.md) | write the math, plan rules and saving | 01 |
| [04_plan-tab](stages/04_plan-tab/CONTEXT.md) | pick a plan, check off, turn red | 02 and 03 |
| [05_custom-plans](stages/05_custom-plans/CONTEXT.md) | edit plans, swap, build your own | 04 |
| [06_history-and-offline](stages/06_history-and-offline/CONTEXT.md) | past weeks, backup, offline use | 05 |

Stage 01 is open. Continue [Muscle’s head and neck](stages/01_body-tab/characters.md) first. Muscle and David are both drafts. Female has not started.

Stages 02 and 03 can run at the same time with two different AIs. They touch different files.

Factory (stable): `_shared/`
Product: the code in `app/`, plus `output/check.md` in each stage.

This breaks one ICM rule on purpose. Normally each stage writes to its own `output/`. Here all stages build one app, so code goes to `app/` and `output/` holds only the check result.

A stage is complete when its `output/check.md` starts with `pass`.
