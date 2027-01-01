# The Hammer curl through the whole line

A script wrote this on 2027-01-01. [What this test is](CONTEXT.md).

Real AIs and the real film room did every step. The test stops where Ben would look, and it never writes an answer for him.

## From the brief to a checked pose

15 minutes. It stopped where Ben would look now. Checks that found a mistake: 0. The real bodies, videos and approvals are unchanged.

| Time | Who | Result | Tokens |
|---|---|---|---|
| 04:59 | Claude wrote | Wrote the movement text for the Hammer curl: one motion.json for all four characters, with no exception for a single character. Only the elbows bend, from 0 to 125 degrees. The upper arms have one setting for the whole movement, so the text itself does not move the elbows forward or out. Two goals f | 29,714 |
| 05:11 | the film room | The film room made the previews. | 0 |
| 05:13 | Codex checked | All 14 form questions for all four characters using the eight pictures. Checked the movement text, joint measurements, timing and equipment against the form sheet and approved brief. All 56 visual checks passed. Verified that each sheet matches its MP4 by file hash. No files changed. | 317,846 |

The movement text of today's run, and the one that Ben approved:

```json
{"camera": {"azimuth": 35, "height": 0.1}, "plant": "feet", "palms": "in", "timing": {"move": 48, "hold_end": 8, "back": 96, "hold_start": 6}, "equipment": [{"type": "dumbbell", "hand": "Left"}, {"type": "dumbbell", "hand": "Right"}], "poses": {"always": {"LeftArm": [0, 0, 10], "LeftHand": [0, 0, 0], "LeftUpLeg": [-8, 0, 0], "LeftLeg": [16, 0, 0]}, "start": {"LeftForeArm": [0, 0, 0], "goals": {"gap": [0.015, "LeftArm z"], "wrist": [0, "LeftHand turn"]}}, "end": {"LeftForeArm": [-125, 0, 0]}}}
```

```json
{"camera": {"azimuth": 35, "height": 0.1}, "plant": "feet", "palms": "in", "timing": {"move": 48, "back": 96}, "equipment": [{"type": "dumbbell", "hand": "Left"}, {"type": "dumbbell", "hand": "Right"}], "poses": {"start": {}, "end": {"LeftForeArm": [-125, 0, 0]}}}
```

## From the approved pose to four checked videos

20 minutes. It stopped where Ben would look now. Checks that found a mistake: 0. The real bodies, videos and approvals are unchanged.

| Time | Who | Result | Tokens |
|---|---|---|---|
| 04:57 | the film room | The film room made the videos. | 0 |
| 04:58 | Claude checked | Film step for muscle, david, female and gym_girl. I compared all 24 pictures on each character's two sheets (two loops) with the form sheet, the brief, motion.json and the previews. Every Must see point is there as far as this camera angle shows it: straight arms at the start, both dumbbells moving  | 231,915 |

| Character | How alike the new and the live video are, 1 is the same | Seconds, new and live | The numbers of the new one |
|---|---|---|---|
| David | 0.9980 | 6.54 and 6.54 | pass |
| Hercules | 0.9981 | 6.54 and 6.54 | pass |
| Luna | 0.9983 | 6.54 and 6.54 | pass |
| Athena | 0.9982 | 6.54 and 6.54 | pass |
