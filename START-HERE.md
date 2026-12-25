# Start here - how to use this folder (for Ben)

The plan is finished. Stage 01, the 3D Body tab, is built and online at https://benhayek12-design.github.io/workout-app/. The Muscle and Female statues still need work. Stages 02 to 06 are not started.

## Next: the Muscle and Female statues

Start a new chat, attach the photo of the statue you like, and paste this:

> Work from the branch `claude/amazing-darwin-zn55hn`, not from `main`. Read AGENTS.md, then follow `stages/01_body-tab/characters.md`. Start with the Muscle statue. Show me free scans to pick from, then stop. Do not put anything on `main` until I say so.

When you like Muscle, do the same for the Female statue.

## With an AI that can open folders (Claude Code, Codex, Gemini CLI, Cursor)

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
- **Body:** there will be three statues, and you pick one on the Body tab: David, a very muscular man, and a woman. David is done. The muscular one in the app now is only a placeholder. All three must be free to use. The rules are in `_shared/characters.md`.
- **Build order and folders:** use `CONTEXT.md` and `_shared/tech.md`. The blueprint's steps and folder map are older.

The four plans still have the same exercises and sets, and each one trains all 25 muscles.

## To change something later

Change the file in `_shared/` first, then ask the AI to update the app. For example, full red is `fullRedScore` in `_shared/data/settings.json`.
