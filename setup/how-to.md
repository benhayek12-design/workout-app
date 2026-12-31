# How to use this folder (for Ben)

The page to start with is [START-HERE](../START-HERE.md). This one has the longer answers.

## Choose the work you want to do

- [Open the tracker](https://benhayek12-design.github.io/workout-app/progress.html#overview) to see the six app stages and the 69 exercises. For local progress, ask for “read-only status across all three ICMs”.
- For a screen or a feature, start with the [app stages](../CONTEXT.md#app-stages).
- For an exercise, start with [card research and review](../exercise-cards/AGENTS.md). For example, ask for “exercise 69” to prepare Straight-leg deadlift.
- For movement, start with the [animation guide](../animations/AGENTS.md). Another AI checks the brief. You review the four previews, then the videos. Each approval covers only what you reviewed.

## For each next stage

1. Open this whole folder in the tool.
2. Ask the tool to **read AGENTS.md, do stage 03 and stop**. Use the number of the next stage.
3. Test the branch on your iPhone. GitHub Pages updates when an approved change reaches `main`.
4. When it works, say that the stage passed and ask the tool to write the check file.
5. Move to the next stage. You can use a different AI each time, because everything it needs is in the folder.

## With a chat-only AI (no folder access)

Upload `AGENTS.md`, the stage's `CONTEXT.md`, every file listed under its Inputs, and a zip of `app/`. Ask for complete files back, then put them in `app/` yourself. A folder tool is much easier.

## Two AIs at the same time

Only stages 02 and 03 can overlap. Give each AI its own copy of the folder. When both pass, ask one AI to merge them into one `app/`.

## What is here

- `blueprint.pdf`: the full plan with drawings, for you to read. It is a copy from December 23, 2026, and some of it has changed. A note on page 1 says so, and the full list is in [the history](../HISTORY.md#changed-since-the-blueprint). The AIs use `_shared/`, which is up to date.
- `_shared/data/`: the current app data and four plans. [The catalog](../exercise-cards/shared/exercises.csv) and the app data both have all 69 exercises.
- `app/public/pictures/`: 134 exercise pictures.

## To change something later

Change the file in `_shared/` first, then ask the AI to update the app. For example, full red is `fullRedScore` in `_shared/data/settings.json`.
