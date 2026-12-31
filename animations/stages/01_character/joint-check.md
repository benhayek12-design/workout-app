# Joint check, December 29, 2026

Ben saw that the elbows fold in on each other in the Hammer curl, and asked to check the other joints too. Claude checked the skin on all four characters. No rig, pose or video was changed.

![Top row: the elbow now, at the top of the Hammer curl. Bottom row: a first test repair](joint-check.jpg)

"Goes through itself" is the part of the skin around the joint that crosses other skin. Only the left arm and leg were measured. The right side was looked at in the videos.

| Joint | Goes through itself | What you see |
|---|---|---|
| Elbow, all four curls, at the top | 5 to 11% | **Fix.** The crease cuts through to the outside of the arm. The forearm seems to sink into the upper arm |
| Hip, squat example, at the bottom | 3 to 5% | **Fix before leg exercises.** The skin is crushed (10 to 14%) and the shorts of David and Hercules stand out like flaps |
| Knee, squat example, at the bottom | 3 to 5% | **Fix before leg exercises.** Athena has dents in the knee |
| Wrist, overhead extension | 4 to 7% | Small sharp fold where the hand bends back. The wrists are clean in the curls and the lateral raise |
| Shoulder and armpit | 0 to 7% | Known small creases, worst in the overhead extension. See the [handoff](../03_animate/output/handoff.md) |

## Cause

The bones are right. In the Hammer curl the elbow point does not move at all from start to top. The skin is the problem: it follows one hinge, so the inside of the elbow turns all at once and passes through itself.

## What was tried on the elbow

| Try | Result |
|---|---|
| Bend 112 degrees instead of 125 | No help |
| Blender's "Preserve Volume", or smoothing alone | Almost no help |
| Two helper bones in the elbow, front and back. They turn half as far as the forearm. The front one moves 1.8 cm and the back one 0.6 cm away from the bend. Then light smoothing | Best. The elbow is rounder and the crease is shorter. **Not good enough yet:** a small dark pit stays in the crease, and Luna and Athena get ripples halfway up |

The helper bones must exist before `Rig(arm, joints)` is made in `render_clip.py`, as `raised.py` does it. Bones that are added later break the pose.

## The fix is done when

1. The crease ends before the outside of the elbow, on all four characters, both arms, at 0, 25, 50, 75 and 100% of the movement.
2. There are no pits, ripples or flaps, from the app's angle and from the second angle.
3. The curls, lateral raise and overhead extension still look right. The pose numbers in `motion.json` stay the same.

## Codex's elbow fix, checked by Claude on December 29, 2026

Maker: Codex. Checker: Claude Opus 5.6. Files: `_tools/elbows.py` and `_tools/render_clip.py`, not committed yet. The checker changed no code.

**Result: the fold is gone, but the elbow has no bone point.** Ben saw that after this check. See [below](#the-elbow-has-no-bone-point). Codex added the point after that. See [the newest check](#the-new-elbow-point-checked-by-claude-on-december-29-2026). The first check found sliding marble. Codex corrected it, and Claude checked it again.

![Top row: before. Bottom row: with Codex's fix](elbow-check.jpg)

| Check | Result |
|---|---|
| Skin that goes through itself: 6 exercises, 4 characters, both arms, 5 moments | pass, 0% in all 240 tests. It was 5 to 11% at the top of the curls |
| Crease ends before the outside of the elbow, no pits, ripples or flaps | pass |
| No jump of the skin from frame to frame | pass. The biggest sudden change is 1.6 mm |
| Elbow joints, `motion.json` and the rigs | unchanged |
| Lateral raise and overhead extension | look right |
| The marble pattern stays on the skin | failed at first. **Pass** after the correction: 0.03 to 0.05 cm on all four characters in the Hammer curl, Barbell curl and Overhead extension. The elbow shape stayed the same |

**What was wrong.** `marble()` used the Generated position, so that the veins do not slide. The new "Elbow skin" modifier moved that position too. Around the elbow the pattern slid 1.3 to 1.9 cm in half a curl or less. In a video the veins would crawl over the arms.

**The correction.** `marble()` now saves the rest position of each skin point in the attribute `MarbleRest`, and both noise textures read it. All 24 previews were made again. Claude's pose check passed for the four curls and the lateral raise. The four curls are now `fix`, because of the elbow point.

## The elbow has no bone point

Ben, December 29, 2026: "there elbows look like they dont have a point like this image and all humans do". Claude looked at the bent elbow of all four characters from five sides. **Ben is right. Claude's check missed it.**

![The left elbow now, at the top of the Hammer curl. From the left: outer side, back and outer side, back, inner side, the app's angle](elbow-point-now.jpg)

**Why.** In a real arm the point of the elbow is the end of a forearm bone, the ulna. It moves with the forearm. Nothing in the 3D setup stands for it:

- The arm has an upper arm bone, a forearm bone and one hinge between them. No bone or marker sits at the elbow point.
- `_tools/elbows.py` turns the skin on the outside half with each side, in an even curve. It even says "Round the point of the elbow". So the end looks like a bent hose.
- David and Hercules have a small elbow bump in the statue. You see it when the arm is straight. The bend smooths it away. Luna and Athena have almost no bump.
- It was not there before Codex's fix either.

![Now, and a rough test with an elbow point. From the left: David, Hercules, Luna, Athena, each from the outer side and from the back](elbow-point-test.jpg)

**What the test did.** Only the skin on the outside of the elbow changed. The inside kept Codex's rule. `r` is the distance from the joint to the skin at the back.

1. The skin at the back follows the forearm fully, from about 0.33 r above the joint and down. That is where the end of the ulna sits.
2. The skin above it stretches in a straight line to the upper arm, over about 1.35 r.
3. A small bump of 0.10 r, about 0.4 r wide, sits in the middle of the back. It grows as the arm bends.
4. The smoothing is weaker there.

The middle of the movement already looks right. **The top is not good enough yet:** sharp ridges beside the point, and a small nick on David.

How much the outline turns within 3 cm at its sharpest place, left arm. This is a guide. The look decides.

| | Now, 50% | Now, 100% | Test, 50% | Test, 100% |
|---|---|---|---|---|
| David | 25° | 35° | 24° | 41° |
| Hercules | 22° | 22° | 44° | 51° |
| Luna | 17° | 37° | 31° | 56° |
| Athena | 20° | 31° | 35° | 52° |

**It is done when**

1. Every bent elbow shows a bone point under the skin, on all four characters, both arms, at 50, 75 and 100% of the four curls. Look from the outer side, the back, the inner side and the app's angle.
2. The point is rounded like a real one. No spike, ridge, nick or flap.
3. The bump of David and Hercules stays when the arm bends. A straight arm looks the same as now.
4. The earlier results still hold: 0% of the skin goes through itself, no jump between frames over 1.6 mm, and the marble stays on the skin. `motion.json` and the rigs stay the same.
5. The lateral raise and the overhead extension still look right. All 24 previews are new, and the form checks pass.

## The new elbow point, checked by Claude on December 29, 2026

Maker: Codex. Checker: Claude Opus 5.6. File: `_tools/elbows.py`, not committed yet. The checker used its own tests and changed no code, rig, pose, preview or video.

**Update, later the same day:** Codex made fixes 1 and 2, and [both passed](#fixes-1-and-2-checked-again-by-claude-on-december-29-2026). Fix 3, the shorts, [passed for the seated position](#hips-and-shorts-checked-by-claude-on-december-30-2026) on December 30, 2026. The squat is still open. The text below is the first check.

**Result: the elbow point is right. Three other things need a fix before the exercises pass.** Only the lateral raise passed then.

![Top row: real elbows. Then all four characters, left arm, Hammer curl: before and now, at 90 degrees and at the top](elbow-real-compare.jpg)

The bent elbows look like human elbows now. They have a clear, blunt corner with a short flat part above it, like the real ones. The point moves with the forearm. The four characters still look different: Hercules is broad, Luna is narrow.

| | David | Hercules | Luna | Athena |
|---|---|---|---|---|
| Hammer curl | pass | pass | **fix 1** | pass, small uneven spot |
| Cross-body hammer curl | pass | pass | **fix 1** | pass |
| Barbell curl | **fix 2**, the strongest | **fix 2** | **fix 1 and 2** | **fix 2**, light |
| Reverse curl | pass | pass | **fix 1** | pass, small uneven spot |
| Lateral raise | pass | pass | pass | pass |
| Overhead extension | **fix 3** | **fix 3** | **fix 1** | **fix 1** |

![The three faults: waves on the forearm, small slits beside the elbow point, and the shorts](elbow-fixes.jpg)

### Fix 1: a small slit beside the elbow point

New. The version before the elbow point does not have it. It is about 1.6 cm long and very thin. You do not see it from the app's angle or in the previews. You see it up close.

| Who | Arm | Where | Exercise and moment |
|---|---|---|---|
| Luna | left | outer side and back. In the resting statue, x 0.7, y 2.5 and z 1.0 cm from the joint | all four curls at 35 to 50%, overhead extension at 75 to 100% |
| Athena | right | inner side and back. In the resting statue, x -3.3, y 2.0 and z 0.6 cm from the joint | overhead extension at 75 to 100% |

On Athena's right arm the point is also a little uneven at 50 to 75% of the Hammer curl, Barbell curl and Reverse curl.

- **How sharp the dent is:** Luna's Hammer curl at 50% went from 27° to 37°. Her overhead extension at 75% went from 28° to 42°. Athena's overhead extension at 100% went from 38° to 50°. David and Hercules stay at 30° or less.
- **Likely cause:** the skin of Luna and Athena has long, narrow triangles there. `olecranon()` moves one side of a triangle with the tip and leaves the other side behind. Its two smoothing passes are too few for that.
- **Try:** smooth the correction (`change`) more, or let it end over a wider area. Keep the tip and the inside of the elbow as they are.

### Fix 2: the forearm skin twists like a wet towel

Barbell curl, both arms, from about 50% and worst at 100%. You see waves on the forearm, also from the app's angle and in the preview of David. The new point did not cause it. It came with the first version of `elbows.py`. **Claude's first check missed it.**

- **Turn of the forearm skin at the top:** David 125°, Hercules 117°, Athena 100°, Luna 99°. In the Hammer curl it is 47 to 61°, and that looks fine.
- **Extra waves on David's left forearm:** 1.6 mm before `elbows.py`, 6.3 mm now. Hercules went from 0.9 to 4.2 mm.
- **Likely cause:** `self.roll` packs the whole turn into the first 11.5 cm below the elbow (`reach = .115`). The turn also grows from 58° to 125° while the arm bends. A real forearm keeps its turn during a barbell curl.
- **How professionals do it:** they spread the turn over the whole forearm with twist joints: none at the elbow, a third, two thirds, and all of it at the wrist ([Polycount](https://polycount.com/discussion/comment/1687102), [Cascadeur](https://cascadeur.com/help/rig/advanced_rigging/advanced_rigging_techniques/twist_bones)).
- **Try:** spread the turn evenly from the elbow to the wrist, and take the part that grows with the bend into the upper arm. `elbows.py` already uses a longer stretch for raised arms, and the overhead extension has no waves. The inside of the elbow must stay free of the old fold.

### Fix 3: the shorts, a separate fault

Overhead extension, David and Hercules, the whole movement, from the app's angle. One leg of the shorts stands up like a stiff point. The form check says `pass` because it only asks about the exercise. The fault is still there. See [hips and shorts](#still-open-hips-and-shorts).

### The numbers

| Check | Result |
|---|---|
| Skin that goes through itself at the elbow: 6 exercises, 4 characters, both arms, 5 moments, and the cross-body curl mirrored | pass, 0%. A few tiny crossings sit 12 to 18 cm higher, toward the armpit: 0.1% or less in the curls, 0.3% or less in the overhead extension. The version before has the same ones |
| Biggest sudden change from frame to frame | pass, 1.56 mm (lateral raise, Hercules). The limit is 1.6 mm |
| Marble stays on the skin: Hammer curl, Barbell curl, overhead extension, left arm | pass, 0.04 to 0.05 cm in the middle. The worst tenth is 0.09 to 0.21 cm |
| Straight arm | the same as before, 0.0 mm difference |
| Joint positions, all frames, against the committed renderer | the same in all 24 cases |
| `motion.json`, rigs, GLB files, previews and videos | the same before and after this check |

How much the outline turns within 3 cm at its sharpest place, Hammer curl, left arm:

| | Before, 50% | Before, 100% | Now, 50% | Now, 100% |
|---|---|---|---|---|
| David | 25° | 35° | 32° | 44° |
| Hercules | 21° | 22° | 41° | 47° |
| Luna | 18° | 37° | 35° | 44° |
| Athena | 27° | 30° | 34° | 46° |

### The previews and the form checks

Claude opened all 24 previews from both angles. Technique, hands, wrists, weights, proportions, light and shadows look right. The answers of the six form checks agree with the pictures and the briefs, and they belong to the current previews. Known small creases at the shoulder and armpit are still there. Luna has small dark marks on the left upper arm in the overhead extension.

### Sources

- The point of the elbow is the end of the ulna. It moves with the forearm. In a straight arm it lines up with the two side bones, and in a bent arm they form a triangle: [Olecranon](https://en.wikipedia.org/wiki/Olecranon), [Elbow](https://en.wikipedia.org/wiki/Elbow) and [Proko, arm bones for artists](https://www.proko.com/course-lesson/how-to-draw-arm-bones-anatomy-for-artists).
- Riggers give the elbow its own shape when it bends. Autodesk shows an extra object under the skin for [an elbow that juts out](https://download.autodesk.com/us/maya/2009help/files/Smooth_skinning_Influence_objects.htm), and [corrective shapes for a pose](https://help.autodesk.com/cloudhelp/ENU/MayaCRE-CharacterAnimation/files/GUID-00699C13-8CA1-450C-937D-57C7B3DFD8C6.htm). Codex's method is of the second kind.
- Photos in the comparison, cut out, from Wikimedia Commons: [man](https://commons.wikimedia.org/wiki/File:Elbow2.jpg) by אנדר-ויק, CC BY-SA 3.0; [muscular man](https://commons.wikimedia.org/wiki/File:Elbow_by_David_Shankbone.jpg) by David Shankbone, CC BY-SA 3.0; [woman](https://commons.wikimedia.org/wiki/File:TRX_exercise_Bicep_curl.jpg) by PTPioneer, CC BY 2.0; [woman from the tip](https://commons.wikimedia.org/wiki/File:Elbow_on_gray_background.jpg) by Genusfotografen (Tommas Gunnarsson) / Wikimedia Sverige, CC BY-SA 4.0.
- Not read in full: the two twist pages (search summary only). Not opened: Anatomy for Sculptors, because Norton blocked it. No study with exact numbers for how much the skin stretches over the elbow point was found.

### It is done when

1. No slit or dent beside the elbow point on Luna and Athena, both arms, in all the bent-arm exercises, seen up close from the outer side, the back and the inner side.
2. The forearms stay smooth in the barbell curl, on all four characters, at 50, 75 and 100%, also from the app's angle.
3. The elbow point and all the numbers above stay as good as now.
4. New previews and form checks. Then Claude checks again.

## Fixes 1 and 2, checked again by Claude on December 29, 2026

Maker: Codex. Checker: Claude Opus 5.6. File: `_tools/elbows.py`, not committed yet. The checker used its own tests again and changed no code, rig, pose, preview or video.

**Result: both fixes pass.** The four curls and the lateral raise pass for all four characters. In the overhead extension the elbows and forearms pass, but the shorts of David and Hercules still need a fix.

![Before and now: the slits beside the elbow point on Luna and Athena, and the forearms in the barbell curl](elbow-fixes-done.jpg)

| | David | Hercules | Luna | Athena |
|---|---|---|---|---|
| Hammer curl | pass | pass | pass | pass |
| Cross-body hammer curl | pass | pass | pass | pass |
| Barbell curl | pass, soft bumps left | pass | pass | pass |
| Reverse curl | pass | pass | pass | pass |
| Lateral raise | pass | pass | pass | pass |
| Overhead extension | **fix 3**, shorts | **fix 3**, shorts | pass | pass |

"Before" is the version of the first check.

| Check | Before | Now |
|---|---|---|
| Sharpest dent beside the elbow point, Luna left, Hammer curl | 37° | 22° |
| The same, Luna left, overhead extension | 42°, 32 mm long | 33°, 5 mm long. It cannot be seen up close |
| The same, Athena right, overhead extension | 50°, 86 mm long | 26°, 17 mm long, already there at the start |
| Extra waves at the top of the barbell curl, upper half of the forearm | David 6.3 mm, Hercules 4.2, Athena 1.7 to 2.2, Luna 1.5 to 2.0 | David 2.6 mm, Hercules 1.0 to 1.1, Athena 0.4 to 0.7, Luna 0.2 to 0.4 |
| The same, lower half | David 1.2 to 1.5 mm, the others 0.7 or less | David 3.0 to 3.5 mm, the others 1.0 or less |
| Skin that goes through itself, from the elbow to 1 cm above the wrist | a few tiny places | the same places, none new. 0% at the elbow |
| Biggest sudden change from frame to frame | 1.56 mm | 1.56 mm. The limit is 1.6 mm |
| Marble stays on the skin near the left elbow: Hammer curl, Barbell curl, overhead extension | 0.04 to 0.05 cm in the middle | the same. The worst tenth is 0.09 to 0.27 cm |
| Forearm thickness at the top of the barbell curl | | within 3 mm of before |
| Straight arm | | the same, 0.1 mm or less |
| Joint positions, all frames, against the committed renderer | | the same in all 24 cases |

- **The elbow point is still there,** with the same rounded shape. The inside of the elbow does not fold in.
- **What is left on David:** part of the turn moved down toward the wrist, so his outline has soft, shallow bumps at the top of the barbell curl. You see them up close. In the preview they do not disturb.
- **A small jolt, too small to see:** in the barbell curl the forearm changes shape by up to 0.8 mm in one frame, near the middle of the lift. That is less than one dot in the video.
- **Small dark and light marks on the forearms** of Hercules and Luna are part of the statues. They are there at the start too, and in the version before.
- **Previews and form checks:** Claude opened all 24 new previews from both angles. The six form checks belong to them, and the answers fit the pictures and the briefs. The rigs, motion files and videos did not change.
- **Not checked:** the marble on the right arm, because the test only works on the left. And no moving video, because nothing was filmed. Look at David's forearm again when the barbell curl is filmed.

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
