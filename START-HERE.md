# Start here - how to use this folder (for Ben)

The plan is finished. No code is written yet, except the 3D body.

## With an AI that can open folders (Claude Code, Codex, Gemini CLI, Cursor)

1. Open this whole folder in the tool.
2. Say: **"Read AGENTS.md. Do stage 01, then stop."**
3. Test it on your iPhone.
4. If it works, say: **"Stage 01 passed. Write the check file."**
5. Move to the next stage. You can use a different AI each time, because everything it needs is in the folder.

## With a chat-only AI (no folder access)

Upload `AGENTS.md`, the stage's `CONTEXT.md`, every file listed under its Inputs, and a zip of `app/`. Ask for complete files back, then put them in `app/` yourself. A folder tool is much easier.

## Two AIs at the same time

Only stages 02 and 03 can overlap. Give each AI its own copy of the folder. When both pass, ask one AI to merge them into one `app/`.

## What is here

- `blueprint.pdf`: the full plan with drawings, for you to read. It is a copy from December 23, 2026. The AIs use `_shared/`, which holds the same plan in smaller files.
- `_shared/data/`: all 31 exercises and the four plans, ready to use.
- `app/public/pictures/`: all 61 exercise pictures.

## To change something later

Change the file in `_shared/` first, then ask the AI to update the app. For example, full red is `fullRedScore` in `_shared/data/settings.json`.
