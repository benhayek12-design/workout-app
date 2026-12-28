# Setup - do this once per computer

1. **Python 3.13.** Check with `python --version`.
2. **Blender for Python:** `pip install bpy`. It is free. If it does not install, install [Blender](https://www.blender.org/download/) and start each Blender script this way:
   `blender -b --factory-startup --python-exit-code 1 --python _tools/render_clip.py -- hammer-curl --preview`
3. **ffmpeg**, which makes the MP4. Windows: `winget install ffmpeg`. Mac: `brew install ffmpeg`.

Three scripts need Blender: `export_body.py`, `rig_body.py` and `render_clip.py`. The rest need only Python.

A graphics card makes stage 04 much faster. The script uses one if it finds it.

## On Ben's Windows computer

Installed on December 28, 2026 with `winget`: Blender 5.3.1 and ffmpeg 9.1. `pip install bpy` does not work there, because it needs Python 3.13 and the computer has 3.14. Blender brings its own Python, so start each Blender script this way in PowerShell, from `animations/`:

```
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 --python _tools/render_clip.py -- hammer-curl --body all --check
```

- Everything after the `--` that stands alone goes to the script. Use it in place of each `python _tools/...` command for the three scripts above.
- If a script says "Install ffmpeg first", open a new terminal or restart the app, so that it finds ffmpeg.
- For one character, `--check` takes about 10 seconds and `--large` about 45 seconds. Run at most two `--large` jobs at the same time.

## Test it

From `animations/`:

```
python _tools/export_body.py muscle
python _tools/rig_body.py muscle
python -I _tools/check_rig.py muscle
python _tools/render_clip.py hammer-curl --preview
```

The last one makes `stages/03_animate/output/hammer-curl/preview.png`. It should show Hercules curling two dumbbells. In the scripts he is `muscle`.

Warnings about Draco, MeshOptimizer, CUEW or HIPEW are normal.

## Add two lines to the app's AGENTS.md

In the table "Route by what just happened":

```
| asked for exercise animations or clips | [animations](animations/AGENTS.md) | the stage's Check |
| asked for exercise cards, form tips or the textbooks | [exercise-cards](exercise-cards/AGENTS.md) | the stage's Check |
```
