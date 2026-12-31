# Handoff: the first five poses

Written on December 29, 2026. Updated on December 30, 2026. Whose turn it is stands in [Open work](../../../../START-HERE.md#open-work). Read [the pose guide](../CONTEXT.md) and [AGENTS.md](../../../AGENTS.md) first. This file adds what they do not say.

Ben has not approved any of these poses. Never write `approved.md` for him. Do not film before he approves.

## State

"Current" means: made from the `motion.json` that is in the folder now.

| Exercise | Previews | Form check | Independent pose check | Left to do |
|---|---|---|---|---|
| Cross-body hammer curl | current | pass | pass | Ben looks |
| Barbell curl | current | pass | pass | Ben looks |
| Reverse curl | current | pass | pass | Ben looks |
| Lateral raise | current | pass | pass | Ben looks |
| Overhead extension | current | pass | pass | Ben looks |

**Small things that the checker accepted.** David has a thin fold and Luna has slightly lumpy skin under the armpit in the lateral raise, in the second angle only. Hercules and David have a sharp crease in the elbow and armpit at the top of the cross-body curl, and a crease at the shoulder in the overhead extension. The overhead form sheet says that the wrists are still bent back at the lowest point. In the pose they are almost straight there, because the forearms are level and the dumbbell hangs upright.

**After the first check** Codex rebuilt how the elbows and the hips bend, so all large previews are new. Every pose check in the table belongs to the new pictures. The [joint check](../../01_character/joint-check.md) has the whole story.

## What we learned

- **Elbows.** `_tools/elbows.py` rounds the elbow, adds the bone point and spreads the turn of the forearm. It works for all four characters.
- **Hips.** `_tools/hips.py` works for David and Hercules when the pose uses the leg bones. Seated is good. A deep squat is not good yet. With one leg in front and one behind, as in a lunge, it switches itself off.
- **Check the whole body part from every side,** and next to a photo of a real person. The numbers missed the elbow point, and later the step in the belly.

- **Shoulders.** The chest and sides were tied to the arm bones, so they moved with the arms. `_tools/armpits.py` cuts the arms loose and shares out the skin. `rig_body.py` calls it. All four characters were rigged again. The old rigs are on Ben's computer only, as `rigged-before-armpits.glb`.
- **Arms above the head.** Use `"raised": true`. `_tools/raised.py` adds helper bones. Do not use `remove_doubles` there: it glues the cut in the armpit shut and makes flaps. `join()` only joins points that follow the same bones. Two more things looked like torn skin but were not: the light directions saved in the GLB (now removed), and Luna's detail picture on skin that was made level (now faded out by the `Level` values).
- **One dumbbell in two hands.** Use `"hand": "Both"`. The open hands sit under the top plate. The angles are in `PLATE` in `render_clip.py`. Goblet squat needs the fingers around the rim, and that does not exist yet.
- **Straight wrists on a barbell.** The tool lines the wrists up with the bar, but they can still bend toward the palm. `"LeftHand"` in both poses fixes that: -15 for Hercules, -12 for David, and `[7, 0, 10]` for Luna and Athena.
- **Athena's and Luna's chest.** In the cross-body curl, a smaller turn across the body keeps the dumbbell off the chest: 42 degrees for Athena and 49 for Luna. `"clear": false` stops the tool from moving the arms out by itself.
- **Values under `only` are merged.** A character keeps the main `LeftHand` unless you set it to `[0, 0, 0]`.
- **`LOOK` lines can be wrong** when the gap is under 1 cm. Look at a `--large` picture before you change a pose.
- **After any change** to `motion.json`, a preview or the form sheet, the pose check is old. Make the previews again, then get a new check from an AI that did not make the pose.

## Next step

1. Ben opens `progress.html` and presses **Review poses one by one**. His pasted answers are the approval. Save them with `_tools/approve.py`, as [the pose guide](../CONTEXT.md) says. If they have no codes, ask him to refresh the page and copy again.
2. If he says no to a pose, change it and run `python _tools/render_clip.py {exercise-id} --body all --large` from `animations/`. Then run `python -I _tools/check_form.py {exercise-id}` and get a new [pose check](../../../../exercise-cards/stages/04-check/ai-check.md).
3. If he says yes, write `approved.md` as [the pose guide](../CONTEXT.md) says. Then go to [04_render](../../04_render/CONTEXT.md).
4. Then pose the next ten. Read [these notes](../../02_brief/notes-for-posing.md) first.
