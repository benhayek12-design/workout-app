# 04_render - make the final videos

One job: film the approved movement as a looping MP4, once per character.

## Inputs
- Working (this run): `../03_animate/output/<exercise-id>/motion.json`
- Reference (every run): `../../_shared/settings.json`

Do NOT load: the brief, or any motion rules. The movement is settled. If it looks wrong, go back to stage 03.

## Process
1. The script stops by itself when the brief, the form check, the pose check or Ben's approval of a character is missing or old. Do what it says. Never work around it. A form that changes later means filming all four characters again.
2. Run the film room: `python -B _tools/room.py <exercise-id> --film`, about 8 minutes for all four. For one character add `--body female`. It also keeps a see-through copy of each clip in `clear/`, about 23 MB. It stays on this computer and never goes into the repo.
3. The film room runs `check_clip.py` at the end. That one plays the finished MP4 twice and measures its size, length and speed, a missing picture, a stop in the loop, and if it is still the movement that Ben approved.
4. If the check fails on size, raise `crf` in the settings by 2 and film again. Report any other failure.
5. The [other company's AI](../../../AGENTS.md#checks-and-approvals) does the `film` step of the [AI check](../../../exercise-cards/stages/04-check/ai-check.md). `python -B _tools/sheets.py <exercise-id>` makes its sheets: pictures of the finished MP4 over two loops, not of the previews. It looks for body parts that go through each other, equipment that slides, marble that flickers, a joint that jumps, and a double stop or a jump where the loop starts again. For each fault it names the character and the picture.
6. From the main folder, run `python -I _tools/approve.py film <exercise-id> --show`. Send Ben the MP4s, and keep these codes with your message.

## Change the background later

The color is added after filming, so a new one does not need Blender or new filming.

1. Set `background` in `../../_shared/settings.json`. Use one even color. Ben does not want a lighter spot in the middle.
2. Run `python -I _tools/color_clip.py all`, or name one exercise. It needs the copies in `clear/`. Film a clip again if its copy is missing.
3. Set the same color for `.motion.clip` in `app/src/components/ExerciseCard.css`, so the box beside the video matches.
4. A new color makes new videos. Do steps 3 to 6 above again. They need the script, the other AI and Ben's yes before they go to the app.

## Outputs
- for each character: `<body>.mp4`, `<body>.webp` (the still shown while it loads), `check-<body>.md` -> `output/<exercise-id>/`

## Check
`check_clip.py` writes one `check-<body>.md` each, and it says `pass`. Then Ben watches them on his iPhone. When he says yes, save it for the versions that you sent him: `python -I _tools/approve.py film <exercise-id> David=<code> --ben-said "his own words"`.
