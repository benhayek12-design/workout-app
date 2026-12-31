# 03_animate - pose it and preview it

One job: turn an approved brief into one `motion.json` that works for every character.

## Inputs
- Working (this run): `../02_brief/output/<exercise-id>.md`
- Reference (every run): `../../_shared/motion-format.md`
- Example: the closest `motion.json` in `examples/` (see the table below)

Do NOT load: other exercises' output, the scripts, or `motion-sources.md` unless the brief names Meshy or Mixamo.

| Start from | When the exercise is |
|---|---|
| `output/hammer-curl/` | standing, weights in the hands |
| `examples/barbell-squat/` | standing, bar on the body, knees bend |
| `examples/rope-pushdown/` | on a cable |
| `examples/dumbbell-bench-press/` | lying or on a bench |
| `examples/incline-curl/` | leaning back on a bench, or the hands turn during the movement |
| `examples/pull-up/` | hanging from a bar |

## Process
1. If the brief does not say `status: approved`, stop and say so.
2. Copy the closest `motion.json` to `output/<exercise-id>/`. Change it to match the brief.
3. Run `python _tools/render_clip.py <exercise-id> --body all --check`. It takes seconds and makes no picture. Each `LOOK` line names a character and the body part the equipment goes into. Fix those first. `hands at the end` says which side of the hand is higher. Then run it with `--preview`.
4. Get it right on the main character first. Open `preview.png`. Use `--large` in place of `--preview` to check hands and joints. It shows the start, middle and end from two angles. Fix what you see and run it again. Look for:
   - hands that do not close on the handle, or palms that face the wrong way
   - feet that sink or float
   - a back, knee or elbow position the brief does not allow
   - a body that floats over a bench or seat. Add `"rest": true` to the pad
   - hair that goes through a bench
   - dents in the chest or shoulders when the arms go overhead
5. Run it again with `--body all`. Open each `preview-<body>.png`. If one character needs a small change, add it under `only`. Do not make a second `motion.json`.
6. Run `python -I _tools/check_form.py <exercise-id>`. It lists what the brief says the clip must and must not show. Look at the `--large` previews and write `yes` or `no` for each character. Fix each `no`, then run it again until it says `pass`. When a picture changes, the answers of that character go back to `?`.
7. After five tries without a good result, stop. Tell Ben what fails and suggest another route from [motion-sources.md](../../_shared/motion-sources.md).

## Outputs
- `motion.json`, `preview.png`, one `preview-<body>.png` for each other character, `form-check.md` -> `output/<exercise-id>/`

## Check
`check_form.py` says `pass`. The [other company's AI](../../../AGENTS.md#checks-and-approvals) does the [pose check](../../../exercise-cards/stages/04-check/ai-check.md). Refresh the tracker. Then Ben looks at all four previews in `progress.html`, under **Approvals**. In the live dashboard he saves his answers himself. In the saved report he copies them and pastes them in the chat. Each answer has a code for the exact picture. Save it from the main folder:

```
python -I _tools/approve.py pose <exercise-id> David=<code> Luna=<code> --no "Athena=<code>: his reason" --ben-said "his own words"
```

It writes `approved.md` and keeps the history. It refuses a code when the picture changed after Ben looked. If he answers without codes, ask him to refresh the page and copy again. He can approve one character or all four.
