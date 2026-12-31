# 01_character - give a character bones

One job: make `rigged.glb`, a copy of one character with no stone base and with bones that move it. Do this once per character, and again when its model changes.

A joint or skin that looks wrong in a movement is another job. It has its own page in [body moves](moves/CONTEXT.md).

## Inputs
- Working (this run): the character's name, one of `bodies` in `../../_shared/settings.json`
- Working (this run): the new model, if Ben made one
- Reference (every run): `../../_shared/characters-to-animate.md`
- Reference (free route only): `../../_shared/joints/muscle.json`

Do NOT load: the `mesh` files in `../_shared/body/`. The script reads them.

## Process
1. Pick one route. `<body>` is `muscle`, `david`, `female` or `gym_girl`.
   - **New Meshy model with bones.** Save the GLB as `output/<body>/rigged.glb`. Go to step 3.
   - **New model without bones.** Run `python _tools/import_model.py <body> <file.glb>`. Use Meshy's full model, not the low-poly one. It matches the detail and height of the other characters and removes the base. Go to step 2.
   - **The statue the app has now.** Run `python _tools/export_body.py <body>`. Go to step 2.
2. Write `_shared/joints/<body>.json`. Copy an existing list and move each joint to the middle of that limb, measured on this `body.glb`. A changed model needs a new list. Hip to knee to ankle must add up to about the same length on both legs, or the knees stay bent. List the `Right` joints too if the model leans. Add `"turn_head": -60` if its head is turned to its left by 60 degrees. Under `hand`, measure the left hand: four points along the first finger and the little finger (knuckle, two joints, tip), three along the thumb, and `thick`, half a finger's thickness. Without `hand`, the character cannot grip. Then run `python _tools/rig_body.py <body>`. It also cuts the upper arms loose from the chest and shares out the skin at the shoulders. `_tools/armpits.py` does that part.
3. Run `python -I _tools/check_rig.py <body>`.
4. Preview a hammer curl on this character: `python _tools/render_clip.py hammer-curl --body <body> --preview`. Look for dents at the armpits, elbows, hips and knees. If you see one, move that joint and rig again. Then preview `lateral-raise` too. With the arms up, the chest and sides must stay in place, and the skin on top of the shoulders must be smooth.
5. After Ben's yes, run `python -B ../_tools/backup.py`. It makes a new private copy of all bodies and compares every file. They are not in Git, so without it this computer has the only ones.

If the base height changed, set `CUT` in `export_body.py` just above the top of the base.

The model may stand in an A-pose or a T-pose, may lean, and may be any height. The scripts give every character the stance in `_shared/stance.json`, the same height and flat feet.

## Outputs
- `rigged.glb`, `check.md` -> `output/<body>/`
- a private copy of the bodies -> the place that Ben picked

## Check
`check_rig.py` writes `check.md`. Then Ben looks at the preview and says the body bends well.
