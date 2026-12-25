# Start here - how to use this folder (for Ben)

Stage 01 is open. Muscle and David are working drafts. Female and stages 02 to 06 have not started. The [live app](https://benhayek12-design.github.io/workout-app/) follows `main`. Use the branch preview to review the latest work.

## Paste this into the next chat

> @GitHub Work only on `benhayek12-design/workout-app` branch `claude/amazing-darwin-zn55hn`. Read `AGENTS.md`, then `stages/01_body-tab/characters.md` and the latest review in `stages/01_body-tab/output/check.md`. Refine Muscle’s existing head and neck at 337°, 328° and 48°. Preserve the front view, body and David. Show matching before/after views and let me test the branch. Stop for my review. Neither statue is final. Leave `main` untouched.

The [head review](stages/01_body-tab/output/check.md) includes all three views. For new feedback, open **Body → Muscle → Review**, zoom, rotate and draw. Tap each marked angle and **Save** its PNG before reloading. Attach the saved views to the chat.

## After Stage 01 passes

1. Open this whole folder in the tool.
2. Say: **"Read AGENTS.md. Do stage 02, then stop."** Use the number of the next stage.
3. Test it on your iPhone. The online app updates each time work is merged into `main`.
4. If it works, say: **"Stage 02 passed. Write the check file."**
5. Move to the next stage. You can use a different AI each time, because everything it needs is in the folder.

## With a chat-only AI (no folder access)

Upload `AGENTS.md`, the stage's `CONTEXT.md`, every file listed under its Inputs, and a zip of `app/`. Ask for complete files back, then put them in `app/` yourself. A folder tool is much easier.

## Two AIs at the same time

Only stages 02 and 03 can overlap. Give each AI its own copy of the folder. When both pass, ask one AI to merge them into one `app/`.

## What is here

- `blueprint.pdf`: the full plan with drawings, for you to read. It is a copy from December 23, 2026, and some of it has changed. A note on page 1 says so, and the full list is below. The AIs use `_shared/`, which is up to date.
- `_shared/data/`: all 38 exercises and the four plans, ready to use.
- `app/public/pictures/`: all 73 exercise pictures.

## Changed since the blueprint

Where they differ, `_shared/` is right and `blueprint.pdf` is old.

- **Muscles:** 25, not 21. Forearms is now Inner forearms, Outer forearms and Upper forearms. Outer quads and Ankles and feet are new.
- **Exercises:** 38, not 31. New: farmer's walk, reverse wrist curl, cross-body hammer curl, reverse curl, hack squat, single-leg calf raise and heel-to-toe walk.
- **Leg exercises:** hack squat, single-leg calf raise and heel-to-toe walk count as leg exercises too.
- **Pictures:** 35 exercises have a start and an end picture. Neck hold, farmer's walk and heel-to-toe walk have one still.
- **Scoring example:** Forearms 1.2 is now Upper forearms 1.4 and Inner forearms 1.2. The scoring rule is the same.
- **Body** has two selectable marble statues with short split-hem trunks and a zoomable review tool. The [character rules](_shared/characters.md) cover both drafts and the planned female statue.
- **Build order and folders:** use `CONTEXT.md` and `_shared/tech.md`. The blueprint's steps and folder map are older.

The four plans still have the same exercises and sets, and each one trains all 25 muscles.

## To change something later

Change the file in `_shared/` first, then ask the AI to update the app. For example, full red is `fullRedScore` in `_shared/data/settings.json`.
