# Workout app - the pipeline

The flow in one line: body, then cards and scoring, then the plan, then extras, then offline use.

| Stage | Job | Needs |
|---|---|---|
| [01_body-tab](stages/01_body-tab/CONTEXT.md) | set up the app and show the 3D body | nothing |
| [02_exercise-cards](stages/02_exercise-cards/CONTEXT.md) | show exercises for each muscle and add the Exercises tab | 01 |
| [03_scoring-and-storage](stages/03_scoring-and-storage/CONTEXT.md) | write the math, plan rules and saving | 01 |
| [04_plan-tab](stages/04_plan-tab/CONTEXT.md) | pick a plan, check off, turn red | 02 and 03 |
| [05_custom-plans](stages/05_custom-plans/CONTEXT.md) | edit plans, swap, build your own | 04 |
| [06_history-and-offline](stages/06_history-and-offline/CONTEXT.md) | past weeks, backup, offline use | 05 |

The [Body tab](https://benhayek12-design.github.io/workout-app/) is published from `main`. Stage 01 stays open for Ben’s iPhone review. The [character picker](stages/01_body-tab/references/character-picker.png) opens from the bottom-left person icon. The working build lists David, Hercules, Female and Gym Girl. Use the [latest review](stages/01_body-tab/output/check.md) and [character guide](stages/01_body-tab/characters.md) for follow-up work.

For every stage, [update and verify the iPhone review build](app/README.md#publish-an-iphone-review-build) before sending Ben the [review link](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/). It opens without sign-in. Avoid temporary workspace portals. Publishing to GitHub Pages still needs Ben’s explicit approval.

All six stages use [the four characters and shared muscle rules](_shared/characters.md). The [28 muscle IDs](_shared/data/muscles.json) stay the same across taps, exercise cards, scoring, plans, history and offline use.

Stages 02 and 03 can run at the same time with two different AIs. They touch different files.

Factory (stable): `_shared/`
Product: the code in `app/`, plus `output/check.md` in each stage.

This breaks one ICM rule on purpose. Normally each stage writes to its own `output/`. Here all stages build one app, so code goes to `app/` and `output/` holds only the check result.

A stage is complete when its `output/check.md` starts with `pass`.
