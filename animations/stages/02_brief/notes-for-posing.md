# Notes for posing the next ten briefs

Written on December 28, 2026. Read the brief first. These notes add what the briefs do not say, or say only in part.

**Order.** Goes down first: `"timing": {"move": 96, "back": 48}`. Goes up first: `"move": 48, "back": 96`.

| Exercise | What to watch |
|---|---|
| Dumbbell shrug, Barbell shrug | Only `LeftShoulder` and `RightShoulder` move. The dumbbell version is filmed from behind (150), the barbell version from the front (25). |
| Goblet squat | Both hands hold one dumbbell. `render_clip.py` could not do that when this was written. Overhead extension needs the same thing. Here the palms are up under the edge of the top plate, and the fingers go around the rim. |
| Barbell squat | Start from `../03_animate/examples/barbell-squat/`. |
| Front squat | `"on": "Neck"` puts the bar on the upper back. Here it must sit on the front of the shoulders, so it needs another bone or offset. |
| Romanian deadlift | The tool moves the arms out to keep dumbbells off the legs. That is wrong here: they stay in front of the legs. |
| Barbell Romanian deadlift | Straight arms come first. On Hercules the bar then hangs about 7 cm above the middle of the thighs, so the pose check can answer "no" on that `Must see` line. |
| Straight-leg deadlift | The bar reaches the middle of the shins only when the upper body is about level with the floor, or a little lower. |
| Dumbbell deadlift | The dumbbells stay beside the legs. In rough tests they went about 1 cm into the legs, 25 to 40% of the way up. |
| Barbell deadlift | Use `"plate": 0.225`. In a rough test the bar went 3.6 cm into the legs at 38% of the way. `--check` did not see it, because it looks only at 0, 25, 50, 75 and 100%. The tool probably needs a middle pose and more places to check. |

The rough tests used Hercules only. The camera angles in the briefs of the shrugs and squats are not tested yet.
