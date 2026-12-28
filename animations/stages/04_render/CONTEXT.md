# 04_render - make the final videos

One job: film the approved movement as a looping MP4, once per character.

## Inputs
- Working (this run): `../03_animate/output/<exercise-id>/motion.json`
- Reference (every run): `../../_shared/settings.json`

Do NOT load: the brief, or any motion rules. The movement is settled. If it looks wrong, go back to stage 03.

## Process
1. If `../03_animate/output/<exercise-id>/approved.md` is missing, stop and say so. Also stop if `form-check.md` in that folder does not start with `pass`, unless Ben says to film without the books. A form that changes later means filming all four characters again.
2. Confirm the independent [pose review](../../../exercise-cards/stages/04-check/ai-check.md) is current and `approved.md` names every character being rendered. Run `python _tools/render_clip.py <exercise-id> --body all`. Without a graphics card, allow about 10 minutes per character. To do one character, use `--body female`.
3. Run `python -I _tools/check_clip.py <exercise-id> --body all`.
4. If the check fails on size, raise `crf` in the settings by 2 and render again. Report any other failure.
5. Send Ben the MP4s.

## Outputs
- for each character: `<body>.mp4`, `<body>.webp` (the still shown while it loads), `check-<body>.md` -> `output/<exercise-id>/`

## Check
`check_clip.py` writes one `check-<body>.md` each: format, size, length and a clean loop. Then Ben watches them on his iPhone. When he says yes, write `approved.md` in the same folder with one line that names only the characters he approved: `approved: muscle david female gym_girl, <date>`.
