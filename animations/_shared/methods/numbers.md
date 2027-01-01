# Numbers for every picture

**The problem.** An AI that looks at pictures misses faults, and so does a tired person. Some faults show only for a moment, between two pictures that somebody looked at.

**What we do.** `render_clip.py <exercise> --numbers` puts the character into every picture of the video and measures. It takes about 15 seconds for one character, and about a minute with raised arms. It writes `numbers.md` beside the pose. A number over its limit goes back to the writer, before anybody has to look.

| Number | How it is measured | Where the limit comes from |
|---|---|---|
| A foot slides, 1 mm | the skin of the sole that touches the floor at the start | Hammer curl: 0 |
| A sole leaves the floor, 3 mm | the lowest skin of each foot | Hammer curl: 0.5 |
| The hands slide on the bar, 3 mm | the space between both hands | Barbell curl: 0 |
| The bar is not level, 1.5° | the line between both hands | Barbell curl: 0 |
| A hand does not get to its place, 5 mm | how far it is from the place that the text gives it, because the arm is too short | new on January 1, 2027. A test with hands out of reach: 353 |
| Equipment in the body, 4 mm | the points of the weights that are under the skin, and for a long bar its outside. A bar on the back may press in 3 cm | the same as in `--check` |
| An arm in the head or the hair, 4 mm | the points of the arm that are under the skin of the head | the Overhead extension of December 2026 had 30 on Luna |
| A hand or a forearm in the body, 5 mm | the same, for the trunk and the legs | Hammer curl: 0 |
| The body in the bench, 25 mm | the deepest skin in each cushion | Luna sits 21 mm deep, and it looks right |
| The body over its pad, 10 mm | the lowest skin of the back and the hips. For somebody who sits, of the thighs too | the script aims at 6 mm |
| Skin through itself, 2%. At the knee 5% | the share of the skin near a joint that goes through skin of the same joint, more than when he just stands | Luna's elbow in the approved Hammer curl: 1.5. Seated knees: 4.4. After the repair of the knees the limit there goes down to 2 |
| Sharp creases on a raised shoulder, 3 cm | the length of all lines on top of the shoulder where the skin turns more than 60 degrees, and less than 45 when he just stands. Only with raised arms | the first soft shoulders: 12 on Hercules, 16 on Luna, 17 on Athena. Codex sent these three back. David had 0, and he passed. Now: 0 on all four |
| Skin gets pulled longer, 2.5 times | the length of the lines in the skin, against standing. The worst 30 lines count, not one | Hammer curl: 1.9. The twisted shoulders that Ben sent back: 7.2 |
| A sudden jump, 3 mm | how much the speed of a point changes at one picture | Hammer curl: 2.3, at the fingers |
| The skin jumps over its bone, 1.5 mm | the same, seen from the bone below it | Hammer curl: 0.5. Barbell curl: 1.1, because the skin of the forearm turns with the palm. That swells up and down over five pictures, and 1.5 mm is half a dot of the video. The kick of the squat: 2.6 |
| The same, from one picture to the next, 0.8 mm | only the part of that jump which the pictures beside it do not share. A skin that swells up softly has almost none | less than a third of a dot of the video, which shows 2.8 mm of the body. The curls: 0.4 at most. An elbow correction that got 5% weaker at once: 1.1, and the row above did not notice it |
| An elbow or a knee bends to the wrong side, 3° | the direction of the forearm and the shin | Hammer curl: 0 |
| The end does not fit the start, 0.5 mm | the last picture against the first | Hammer curl: 0 |
| Space to the edge, at least 2% | every point, in the camera of the video | Hammer curl: 7 |
| The weight leaves the feet, 0 mm | the middle of the body weight against heel and toes, only for somebody who stands | Hammer curl: 0 |

The second table of the page has no limits. It says what the movement does: how far each joint bends, if a foot is tilted, where the weight is and how long each part takes. The checker compares it with the form sheet. With [goals](goals.md), it also says what each body needed for them.

**Limits.** It does not see the light, the marble, a wrong grip or a strange face. The slow numbers (equipment, arms, folds) look at every fourth picture. The share of skin that goes through itself counts whole pieces of skin, so it jumps by 0.1 to 0.2 by itself when an arm turns a tiny bit. A new limit needs a movement in `test_film.py` that is wrong on purpose.

**Sources**

- The weights of the body parts: D. A. Winter, *Biomechanics and Motor Control of Human Movement*, the table that most movement labs use
- [Lock the feet again after fitting](https://dev.epicgames.com/documentation/en-us/unreal-engine/fix-foot-sliding-with-ik-retargeter-in-unreal-engine), Epic Games: sliding feet are the first thing that people notice
