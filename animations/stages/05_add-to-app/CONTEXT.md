# 05_add-to-app - put the videos in the app

One job: copy approved clips into the app and keep the clip list right.

## Inputs
- Working (this run): `../04_render/output/<exercise-id>/approved.md`
- Reference (every run): `../../_shared/app-card.md`

Do NOT load: anything about posing or rendering.

## Process
1. Use `python -I _tools/add_to_app.py <exercise-id> --body all` for a fully approved set. For an individual approval use `--body <body-id>`. It refuses a video when the clip check, the [other AI's check](../../../AGENTS.md#checks-and-approvals) or Ben's approval is missing, or is about an older version.
2. First clip only: give [app-card.md](../../_shared/app-card.md) to whoever builds the app's stage 02, so the exercise card knows how to play it.
3. Test it in the app: the right exercise, all four characters, the loop, changing the character, the saved choice after a restart, and the pictures where a video is missing. What works offline belongs to App 06.
4. Commit on the app's working branch. Ben decides when it goes to `main`.

## Outputs
- `<exercise-id>.mp4`, `<exercise-id>.webp` -> `../app/public/clips/<body>/`
- `clips.json`, the list of clips the app has -> `../app/public/clips/`

## Check
`python -I _tools/status.py` shows the exercise in the app for each character, and `npm run build` passes in `../app/`.
