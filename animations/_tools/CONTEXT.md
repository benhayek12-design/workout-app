# Film scripts - how to change them safely

One job: change a script without spoiling a picture that is good already.

| Script | Its one job |
|---|---|
| `room.py` | the film room: numbers, pictures and videos of all four characters with one command. The manager uses it too |
| `motion.py` | says what is wrong in a `motion.json`, before Blender starts. It knows the key moments and the way between them |
| `render_clip.py` | the command for one picture or video. It asks the rules first and then calls the others |
| `blender.py` | where Blender is, and how it starts |
| `film.py` | puts one exercise and one character together and moves them |
| `body.py` | the bones: the standard stance, hands that close, every turn |
| `goals.py` | feet that stay, hands that stay on the bar, and the [goals of a movement text](../_shared/methods/goals.md) |
| `equipment.py` | dumbbells, bars, cables, benches, machines |
| `look.py` | marble, light, floor and camera |
| `measure.py` | numbers about a picture |
| `elbows.py`, `hips.py`, `raised.py`, `armpits.py` | the skin of one [body move](../stages/01_character/moves/CONTEXT.md) |
| `hair.py` | a bone for [hair that hangs free](../_shared/methods/hanging-hair.md) |
| `rig_body.py`, `export_body.py`, `import_model.py`, `check_rig.py` | make and check a rig, in stage 01 |
| `sheets.py` | pictures from a video on one sheet, for an AI that cannot play it |
| `check_form.py`, `check_clip.py`, `color_clip.py`, `add_to_app.py` | the form questions, the finished video, a new background, the app. They need no Blender |
| `brief.py`, `status.py`, `moves.py`, `links.py` | lists and reports |
| `compare.py` | films the stored pictures again and compares them |

## Inputs
- Working (this run): the script of the job, and the fault that it has to end
- Reference (every run): `../_shared/methods/compare-pictures.md`

Do NOT load: the other scripts, unless yours calls them.

## Process
1. **Take the job.** Only one job at a time writes to a shared script, because two half-changed scripts spoil each other. See [the job card](../../_manager/job-card.md).
2. **Look it up first** when something looks wrong. Then change the cause, in one script.
3. **Try it beside the project.** `render_clip.py <exercise> --large --out <folder>` writes there and leaves the stored pictures alone.
4. **Compare.** `python -B _tools/compare.py` films the stored pictures again, in another folder, and says which ones changed. A change that you wanted: name it. A change that you did not want: bring the old look back. Nobody goes on before that.
5. **Test.** `python -B ../_tools/test_all.py animations/_tools` runs the tests of these scripts, about six minutes. A new kind of fault gets a new test: in `test_film.py` for the body, in `test_clip.py` for the finished video.
6. A body changed? Make [a new private copy](../../_tools/backup.py) with `python -B ../_tools/backup.py`.

## Outputs
- the changed script -> here
- what you learned about a method -> `../_shared/methods/`

## Check
The other company's AI reads the change and the comparison. A stored picture that Ben approved never changes without his new yes.

## Good to know
- Never name a script like a part of Python, such as `numbers.py`. Then numpy loads ours by mistake.
- A helper bone must be there before `Rig(...)` is made. A bone that comes later breaks the pose.
- Blender makes new bones when it goes into or out of edit mode. Read what you need from a bone before that. Afterwards the old one may give the name of another bone. In one test this left Luna's ponytail in its old swing, in about 1 of 20 runs.
- The graphics card adds a little noise, so two pictures of the same script are never fully equal. `compare.py` knows how much is normal.
- At most two Blender programs at a time.
