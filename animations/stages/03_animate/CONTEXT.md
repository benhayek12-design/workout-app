# 03_animate - pose it and preview it

One job: turn an approved brief into one `motion.json` that works for every character. The film room makes everything else from it.

## Inputs
- Working (this run): `../02_brief/output/<exercise-id>.md`
- Working (this run): `notes/<exercise-id>.md`, when it exists
- Reference (every run): `../../_shared/motion-format.md`
- Reference (every run): `../../_shared/methods/hands-and-grip.md`
- Example: the closest `motion.json` in `examples/` (see the table below)

Do NOT load: other exercises' output, the scripts, or `motion-sources.md` unless the brief names Meshy or Mixamo.

| Start from | When the exercise is |
|---|---|
| `output/hammer-curl/` | standing, weights in the hands |
| `examples/barbell-curl/` | standing, a bar in the hands |
| `examples/reverse-curl/` | standing, two weights in front of the thighs |
| `examples/cross-body-hammer-curl/` | one arm at a time, or an arm across the body |
| `examples/lateral-raise/` | standing, the arms up to the shoulders |
| `examples/overhead-extension/` | sitting, or the arms above the head |
| `examples/barbell-squat/` | standing, bar on the body, knees bend. An old draft: the bar presses too deep into the back of Hercules and Athena |
| `examples/rope-pushdown/` | on a cable |
| `examples/dumbbell-bench-press/` | lying or on a bench |
| `examples/incline-curl/` | leaning back on a bench, or the hands turn during the movement |
| `examples/pull-up/` | hanging from a bar |

## Process
1. If the brief does not say `status: approved`, stop and say so. Then run `python -I _tools/moves.py <exercise-id>`. When it waits for a [body move](../01_character/moves/CONTEXT.md) or a skill of the film script, stop too.
2. Copy the closest `motion.json` to `output/<exercise-id>/`. Change it to match the brief. What has to fit each body, such as the bar in front of the thighs, is a [goal](../../_shared/motion-format.md#goals-one-text-for-four-bodies) and not an angle.
3. Run `python -I _tools/motion.py <exercise-id>`. It finds a wrong name, a missing part and an impossible angle in a second.
4. Run the film room: `python -B _tools/room.py <exercise-id>`, about 6 minutes. It measures every picture of all four characters first. A number over its limit stops it before it makes a picture, and `numbers.md` says which one. [What each number means](../../_shared/methods/numbers.md). While you try things, `python _tools/render_clip.py <exercise-id> --check` and `--preview` are faster, for one character.
5. Look at the large pictures and the moving previews yourself. `python -B _tools/sheets.py <exercise-id> --pose` puts the movement on one sheet for each character. Numbers do not see everything. Look for:
   - hands that do not close on the handle, or palms that face the wrong way
   - feet that sink or float
   - a back, knee or elbow position the brief does not allow
   - a body that floats over a bench or seat. Add `"rest": true` to the pad
   - hair that goes through a bench
   - dents in the chest or shoulders when the arms go overhead
6. If one character needs something else, try a goal first. What is left goes under `only`, with `why`. Do not make a second `motion.json`. Then run the film room again. It ends with the questions of `form-check.md`. The checker of the other company answers them, not you. When a picture changes, the answers of that character go back to `?`.
7. After five tries without a good result, stop. Tell Ben what fails and suggest another route from [motion-sources.md](../../_shared/motion-sources.md).
8. Write what you learned about this exercise in [its note](notes/CONTEXT.md).

## Fit it to four bodies

- Keep one movement for all four. The goals fit it to the arms, the legs and the width of each body.
- Look at the start, half way, the end, half way back and the start of the next loop. Look at the side that the camera does not see too.
- Watch for a wrist that snaps, feet that move, a weight in the thigh and a bounce that nobody asked for.
- On a bench the body stays on the pad. A cable pulls from one point. When the sides take turns, the loop shows both sides. Only where the form sheet says so.
- A new kind of exercise: pose one of its group first. Do the others when it has passed.

## Outputs
- from you: `motion.json` -> `output/<exercise-id>/`
- from the film room, for each character: a large picture `preview*.webp` and `moving-<body>.mp4`. For all: `numbers.md`, `form-check.md` and `made.json`, which says what made each picture -> the same folder

## Check
`numbers.md` says `pass`. The [other company's AI](../../../AGENTS.md#checks-and-approvals) does the [pose check](../../../exercise-cards/stages/04-check/ai-check.md) and answers each question of the form check. The manager writes its answers into `form-check.md`. Without a manager the checker's answers go there word for word, and `python -I _tools/check_form.py <exercise-id>` reads them. Refresh the tracker. Then Ben looks at all four characters in `progress.html`, under **Approvals**. In the live dashboard he saves his answers himself. In the saved report he copies them and pastes them in the chat. Each answer has a code for the exact picture. Save it from the main folder:

```
python -I _tools/approve.py pose <exercise-id> David=<code> Luna=<code> --no "Athena=<code>: his reason" --ben-said "his own words"
```

It writes `approved.md` and keeps the history. It refuses a code when the picture changed after Ben looked. If he answers without codes, ask him to refresh the page and copy again. He can approve one character or all four.

When he says no, his reason goes back to the writer. If the same fault shows in other exercises too, it is a [body move](../01_character/moves/CONTEXT.md), and that repair comes first. After any change to `motion.json`, a preview or the form sheet, the pose check is old: run the film room again, and get a new check.
