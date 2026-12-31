# Workout app - the pipeline

## How the three ICMs work together

| Workspace | Owns | Hands off |
|---|---|---|
| [App](AGENTS.md) | The six stages below, `_shared/` and `app/` | Four characters and the app data used by the other two workspaces |
| [Exercise cards](exercise-cards/CONTEXT.md) | Index → notes → cards → independent checks → form sheets | Approved text for App 02 when Ben requests it, and a checked form sheet for Animation 02 |
| [Animations](animations/CONTEXT.md) | Rigs → briefs → poses → renders → installation | Checked and approved clips for App 02 and the offline rules for App 06 |

[The manager](_manager/AGENTS.md) sits above the three. It gives out jobs, lets the other company's AI check them and keeps the short reports. It has no stages of its own and never approves for Ben.

Use the full stage name. Cards 02 means research notes. Animation 02 means a movement brief. App 02 means the exercise interface. Research and animation preparation can continue next to the app work.

## Exercise catalog

[exercises.csv](exercise-cards/shared/exercises.csv) defines the 69 exercises in scope. Match its `slug` to the exercise `id` in [app data](_shared/data/exercises.json), the [animation batches](animations/_shared/batches.json) and each exercise’s output files. Keep the CSV numbers stable. Use the [character IDs](_shared/contract.ts) for the four variations.

Exercise 69 is Straight-leg deadlift (`straight-leg-deadlift`), distinct from the two Romanian deadlifts. It belongs to the standing batch. The app data covers all 69 exercises, with text and pictures. Use the read-only status command below for any difference. Do not invent tips, pictures, source IDs or approvals to fill a gap.

1. **Content.** Complete [Cards 04](exercise-cards/stages/04-check/CONTEXT.md) for the exercise. Use [Cards 05](exercise-cards/stages/05-animations/CONTEXT.md) for its form sheet and independent review.
2. **App data.** Check the slug in `_shared/data/`. For a new entry, reconcile the CSV with the [contract](_shared/contract.ts), percentages, attribution, pictures and approved tips. Ben decides which percentages enter the app. The card export updates existing entries only and requires his request. Keep copies in `app/src/` synchronized and run the app data and copy checks.
3. **Animation.** With the form sheet and app entry ready, refresh the brief. The [other company's AI](AGENTS.md#checks-and-approvals) checks the [brief](animations/stages/02_brief/ai-check.md), the poses and the videos. Ben reviews the previews and videos separately. Install approved character clips using [Animation 05](animations/stages/05_add-to-app/CONTEXT.md).
4. **Interface.** App 02 can use pictures while clips are pending. Follow [playback and fallback rules](animations/_shared/app-card.md). App 06 handles offline use. Verify all 69 IDs before closing App 02.

## Progress and reports

From the root, run `python -B exercise-cards/tools/status.py` for a read-only summary. It compares the three workspaces with the saved tracker. For the tests run `python -B _tools/test_records.py`, `python -B _tools/test_backup.py`, `python -B exercise-cards/tools/test_tracker.py`, `python -B exercise-cards/tools/test_briefs.py` and `python -B _manager/test_dashboard.py`. For batch detail run `python -I _tools/status.py` from `animations/`.

- The [dashboard](progress.html) has two versions: live on this computer, and the saved report. [How they differ](_manager/AGENTS.md#the-dashboard). It shows 9 steps for each exercise, from the pages in the books to the app.
- [make_tracker.py](exercise-cards/tools/make_tracker.py) collects the data for both and saves the report in [tracker.json](exercise-cards/tracker.json) and `progress.html`. The markup of the exercise pages comes from [tracker-template.html](exercise-cards/tools/tracker-template.html). All scripts and the other pages are in `progress.html`, outside the two `exercises:` marks. The part between the marks is generated, so never edit it by hand.
- From `exercise-cards/`, `python tools/make_tracker.py` refreshes both tracker files. `check_cards.py` also changes automatic approvals and rewrites reports. `check_forms.py` rewrites the form report and tracker. Use those commands for updates only. Keep source files, reviews and their reports together in Git.
- [GitHub Pages](https://benhayek12-design.github.io/workout-app/progress.html#overview) serves `app/public/progress.html` on `main`. It can fetch newer reports from the working branch. A working-branch push can update the visible counts. Publishing a new HTML release needs Ben’s separate approval.
- A card or form validation pass describes the files checked. Track coverage separately. A visual pose approval alone cannot establish form accuracy. Only the app uses the six stage records as release checkpoints.

## App stages

| Stage | Job | Needs |
|---|---|---|
| [01_body-tab](stages/01_body-tab/CONTEXT.md) | set up the app and show the 3D body | nothing |
| [02_exercise-cards](stages/02_exercise-cards/CONTEXT.md) | show exercises for each muscle and add the Exercises tab | 01 |
| [03_scoring-and-storage](stages/03_scoring-and-storage/CONTEXT.md) | write the math, plan rules and saving | 01 |
| [04_plan-tab](stages/04_plan-tab/CONTEXT.md) | pick a plan, check off, turn red | 02 and 03 |
| [05_custom-plans](stages/05_custom-plans/CONTEXT.md) | edit plans, swap, build your own | 04 |
| [06_history-and-offline](stages/06_history-and-offline/CONTEXT.md) | past weeks, backup, offline use | 05 |

The [Body tab](https://benhayek12-design.github.io/workout-app/) is published from `main`. Stage 01 passed on December 28, 2026. See [where we are now](START-HERE.md#where-we-are-now). The [character picker](stages/01_body-tab/references/character-picker.png) opens from the bottom-left person icon. It lists David, Hercules, Luna and Athena. Use the [latest review](stages/01_body-tab/output/check.md) and [character guide](stages/01_body-tab/characters.md) for follow-up work.

For every app stage, [update and verify the iPhone review build](app/README.md#publish-an-iphone-review-build) before sending Ben the [review link](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/). It opens without sign-in. Avoid temporary workspace portals. Publishing to GitHub Pages still needs Ben’s explicit approval.

All six stages use [the four characters and shared muscle rules](_shared/characters.md). The [28 muscle IDs](_shared/data/muscles.json) stay the same across taps, exercise cards, scoring, plans, history and offline use.

Stages 02 and 03 can run at the same time with two different AIs. They touch different files.

Factory (stable): `_shared/`
Product: the code in `app/`, plus `output/check.md` in each stage.

This breaks one ICM rule on purpose. Normally each stage writes to its own `output/`. Here all stages build one app, so code goes to `app/` and `output/` holds the check result and its review history.

An app stage is complete when its `output/check.md` starts with `pass`.
