# Handoff: the first five poses

Written on December 29, 2026. Read [the pose guide](../CONTEXT.md) and [AGENTS.md](../../../AGENTS.md) first. This file adds what they do not say.

Ben has not approved any of these poses. Never write `approved.md` for him. Do not film before he approves.

## State

"Current" means: made from the `motion.json` that is in the folder now.

| Exercise | Previews | Form check | Independent pose check | Left to do |
|---|---|---|---|---|
| Cross-body hammer curl | current | pass | pass | Ben looks |
| Barbell curl | current | pass | pass | Ben looks |
| Reverse curl | current | pass | pass | Ben looks |
| Lateral raise | current | pass | pass | Ben looks |
| Overhead extension | current | pass | **fix** | two fixes, below |

**Overhead extension, what is wrong**
1. **Luna:** the skin at the left shoulder looks torn. From the second angle there is a jagged ridge on the shoulder blade, next to the bra strap. From the app's angle the armpit has thin folds with sharp tips.
2. **All four:** nothing joins the back pad to the seat. Add a post in `motion.json`.

**Small things that the checker accepted.** David has a thin fold and Luna has slightly lumpy skin under the armpit in the lateral raise, in the second angle only. Hercules and David have a sharp crease in the elbow and armpit at the top of the cross-body curl.

## What we learned

- **Shoulders.** The chest and sides were tied to the arm bones, so they moved with the arms. `_tools/armpits.py` cuts the arms loose and shares out the skin. `rig_body.py` calls it. All four characters were rigged again. The old rigs are on Ben's computer only, as `rigged-before-armpits.glb`.
- **Arms above the head.** Use `"raised": true`. `_tools/raised.py` adds helper bones. Do not use `remove_doubles` there: it glues the cut in the armpit shut and makes flaps. `join()` only joins points that follow the same bones.
- **One dumbbell in two hands.** Use `"hand": "Both"`. The open hands sit under the top plate. The angles are in `PLATE` in `render_clip.py`. Goblet squat needs the fingers around the rim, and that does not exist yet.
- **Straight wrists on a barbell.** The tool lines the wrists up with the bar, but they can still bend toward the palm. `"LeftHand"` in both poses fixes that: -15 for Hercules, -12 for David, and `[7, 0, 10]` for Luna and Athena.
- **Athena's and Luna's chest.** In the cross-body curl, a smaller turn across the body keeps the dumbbell off the chest: 42 degrees for Athena and 49 for Luna. `"clear": false` stops the tool from moving the arms out by itself.
- **Values under `only` are merged.** A character keeps the main `LeftHand` unless you set it to `[0, 0, 0]`.
- **`LOOK` lines can be wrong** when the gap is under 1 cm. Look at a `--large` picture before you change a pose.
- **After any change** to `motion.json`, a preview or the form sheet, the pose check is old. Make the previews again, then get a new check from an AI that did not make the pose.

## Next step

From `animations/`:

1. Fix the overhead extension, then run `python _tools/render_clip.py overhead-extension --body all --large`.
2. Run `python -I _tools/check_form.py overhead-extension`.
3. Get a new [pose check](../../../../exercise-cards/stages/04-check/ai-check.md).
4. Ben opens `progress.html` and presses **Review poses one by one**. His pasted answers are the approval.
5. Then pose the next ten. Read [these notes](../../02_brief/notes-for-posing.md) first.
