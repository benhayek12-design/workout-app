# Joint check: the hips

One job: the open report about the hips and shorts of David and Hercules. When their repair is done, the result goes to [Deep hip bend](moves/deep-hip.md), and this report goes to the history.

This page was the check of all joints of December 29, 2026. The other parts have moved:

| Looking for | Now in |
|---|---|
| What counts for one body move, such as the elbow or the knee | [the page of that move](moves/CONTEXT.md) |
| The reports about the elbows, the forearms and the first check of all joints | [the history](moves/history.md) |

## Hips and shorts, checked by Claude on December 30, 2026

Maker: Codex. Checker: Claude Opus 5.6. Files: `_tools/hips.py` and the six lines in `_tools/render_clip.py` that call it, in commit `4551969`. The checker used its own tests and changed no code, rig, pose, preview or video.

**Result: seated passes for both. The squat needs a fix for both.**

| | David | Hercules |
|---|---|---|
| Seated, overhead extension | pass | pass, one small soft spot |
| Squat example | **fix 4 and 5** | **fix 4 and 5** |

![Real people, David and Hercules, before and now. Top: seated. Middle and bottom: the bottom of the squat, from the side and the front](hips-check.jpg)

### Seated: what is good

- **The stiff point is gone,** from the app's angle and from every other side.
- The waistband stays on the pelvis. Before, it slid down over the buttocks.
- The hems lie on the thighs, as on the real man in shorts. The buttocks rest on the seat. Before, they sank 2.6 to 3.2 cm into it.
- **Soft spot, not a reason to stop:** the lower back corner of Hercules' buttocks is a little square. The outline turns 40° within 3 cm there. It was 24° before, and it is 29° on David. You see it best from the side without the bench. Likely cause: `contact()` keeps pressing with the back pad for up to 8.5 cm below the pad. Try to end that pressure closer to the pad.

### Fix 4: a step in the belly at the bottom of the squat

New. David and Hercules, both sides, from about 65% and worst at 100%, from the app's angle, the front and the side. The upper belly hangs over the lower belly like a shelf. On a real man the belly is one smooth line from the chest to the shorts.

- **How big:** between 18 and 22 cm above the hip joint, the front of the belly jumps 4.3 cm on David and 4.8 cm on Hercules. Before the fix it was 0.8 cm on both.
- **Cause, tested:** the lower limit `minimum` in `bend()` also works above the hip crease. In a deep bend it pushes the lower belly back and up. The upper belly does not move, and the change happens within 7 cm.
- **Try:** let that limit fade out above the crease. Claude tried it in memory only. The step was gone, and the belly looked like the one of the real man. But where the belly lies on the thighs, the skin crossed again: 76 to 135 places at 75 and 100%. So that contact needs its own small push.

![The bottom of the squat now, and Claude's test without the limit above the crease](hips-test.jpg)

### Fix 5: a kick at the start of the squat

New. David and Hercules, pictures 3 to 5 of 27, the belly above the waistband and the hips. The whole correction switches on in the first 8° of the bend. The skin changes its speed by up to 5.5 mm (David) and 6.5 mm (Hercules) from one picture to the next. The limit that the elbows met is 1.6 mm.

- **Cause:** `strength` in `follow()` goes from 0 to 1 between -1° and 7.6°.
- **Try:** spread it over a larger bend. With 62°, the kick fell to 3.3 and 4.1 mm. That is better, and still too much. The seated exercise has no kick, because the legs do not move.

### The numbers

"Before" is the same version with the hip fix switched off.

| Check | David before | David now | Hercules before | Hercules now |
|---|---|---|---|---|
| Seated: skin that goes through itself | 61 places | 0 | 60 places | 0 |
| Squat, 100%: the same | 1,583 places, 3.4% | 0 | 1,010 places, 2.8% | 0 |
| Squat, all 27 pictures: the same | up to 2,261 | 0, but 1 place in picture 4 | up to 1,571 | 0 |
| Squat, 100%: skin squeezed to less than half | 8.4% | 10.5% | 9.0% | 14.7% |
| Squat, 100%: skin stretched to more than double | 1.8% | 3.0% | 2.5% | 5.7% |
| Size of the whole body, seated, against standing | -2.3% | -3.2% | -2.4% | -2.8% |
| Size of the whole body, squat 100%, against standing | -4.0% | -3.4% | -5.0% | -3.9% |
| Seated: deepest point in the seat | 2.6 cm | 0 | 3.2 cm | 0 |
| Seated: deepest point in the back pad | 1.0 cm | 0 | 0.8 cm | 0 |

- **Codex reported no crossings in the squat and seated.** That is right, apart from one tiny place on David in picture 4 of the squat. Codex tested 21 positions, so it can fall between them.
- **The fix does not shrink the body.** In the squat more skin is squeezed and stretched than before, most of it in the crease and near the step.

### Nothing else changed

- Without its six new lines, `render_clip.py` is the exact file that passed on December 29, 2026. `elbows.py`, the rigs, the GLB files and every `motion.json` are the same too.
- The joints are the same in all 24 cases, in every picture. The hip fix is only active for David and Hercules in the overhead extension. There the arms, hands and head do not move by even 0.001 mm.
- The previews of the five standing exercises, and of Luna and Athena, are the same files. The Hammer curl poses are still approved.

### The two new previews

Claude opened both at full size, from both angles. Posture, hands, dumbbell, proportions, light, bench and shadows look right and fit the brief. The form check fits these pictures. The small creases at the shoulder and armpit are the known ones.

### Existing problems and limits, not from this fix

- **Knees:** in the squat the back of the knee still folds sharply on both. That was there before.
- **Lunges:** the fix uses the leg that bends less. In a test with one leg going back, it was off at the middle, although the front hip was clearly bent. Exercises with one leg in front need this before they are posed.
- **Lying and incline benches:** the contact with a turned pad is not handled. The incline curl example looked right with the hips. In the flat bench press example the fix is off, because the hips are straight there.

### Sources

- Autodesk names the groin as one of the places where skin breaks when a joint bends. Its method is a corrective shape for each pose, with the extreme poses first and the ones in between after that: [Create pose space deformations](https://help.autodesk.com/cloudhelp/ENU/MayaCRE-CharacterAnimation/files/GUID-00699C13-8CA1-450C-937D-57C7B3DFD8C6.htm). Codex's method is of this kind.
- Blender Studio gives clothing its own shapes for a pose, so that the parts follow the body: [clothing shapes](https://studio.blender.org/training/realistic-human-research/chapter/clothing-shapes-rotation). Both pages were read as search summaries only.
- No professional source for shorts on a bench was found.
- Photos, cut out, from Wikimedia Commons: [seated man in shorts](https://commons.wikimedia.org/wiki/File:Flickr_-_The_U.S._Army_-_NCO_continues_to_inspire.jpg) by The U.S. Army, public domain; [man in a squat](https://commons.wikimedia.org/wiki/File:Fitman.jpg) by Binyamin Mellish, CC0, made brighter here. A third photo, not shown, was used for the side view: [Josh's Squat](https://commons.wikimedia.org/wiki/File:Josh%27s_Squat.jpg) by Mission Essentials, LLC, CC BY-SA 4.0. There was no free photo from the side of a man in shorts on a bench.

### The squat is done when

1. The belly is one smooth line from the chest to the waistband at 65, 75 and 100%, on both characters, from the side, the front and the app's angle.
2. No sudden change of more than 1.6 mm from the fix, over all pictures.
3. No skin goes through itself, also where the belly lies on the thighs.
4. The seated overhead extension stays as good as now.

## Still open: hips and shorts

![The shorts of David and Hercules in the overhead extension, before the fix](shorts-check.jpg)

**Seated is solved. The squat is open: [fix 4](#fix-4-a-step-in-the-belly-at-the-bottom-of-the-squat) and [fix 5](#fix-5-a-kick-at-the-start-of-the-squat).** The picture shows the old fault. No exercise uses the squat yet. It has to pass before squats, lunges and other leg exercises are posed.
