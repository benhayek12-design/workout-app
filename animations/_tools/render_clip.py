#!/usr/bin/env python3
"""Pose the rigged character, add the equipment and render. One camera angle, no rotation.

    python _tools/render_clip.py hammer-curl --preview     preview.png: 3 moments from 2 angles, fast
    python _tools/render_clip.py hammer-curl               the final looping MP4
    python _tools/render_clip.py hammer-curl --check       no picture. Says where equipment goes into the body
    python _tools/render_clip.py hammer-curl --large       the same preview, big enough to check hands and joints
    python _tools/render_clip.py hammer-curl --numbers     no picture. Measures every picture of the video and writes numbers.md
    python _tools/render_clip.py hammer-curl --moving      the large preview, and a small moving preview of the whole movement
    All four characters at once, with the numbers first: python -B _tools/room.py hammer-curl
    add --body female for one character, or --body all for every character in settings.json
    add --out some/folder for a test. Nothing in the project changes then
    add --from some/hammer-curl to use the motion.json there. The previews go there too. It may not name a file

Reads stages/03_animate/output/<exercise>/motion.json. How to write it: _shared/motion-format.md
Writes the previews beside it, or stages/04_render/output/<exercise>/<body>.mp4 and <body>.webp
Keeps a see-through copy in stages/04_render/clear/, so color_clip.py can change the background without filming again.
Needs ffmpeg for the MP4. Look and size come from _shared/settings.json.
The final film stops when a check or Ben's approval is missing or old. Previews always work. The rules are in ../_tools/records.py.

This is only the command. The work is in film.py, body.py, goals.py, equipment.py, look.py and measure.py. Before you change one: CONTEXT.md
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import REPO, ROOT, STAGES, args, option, read_json  # noqa: E402
sys.path.append(str(REPO / "_tools"))
import records  # noqa: E402
import film  # noqa: E402
import motion  # noqa: E402


def main():
    argv = args()
    if not argv or argv[0].startswith("-"):
        sys.exit("Name one exercise, for example: hammer-curl")
    exercise, settings = argv[0], read_json(ROOT / "_shared" / "settings.json")
    if not shutil.which("ffmpeg"):
        sys.exit("Install ffmpeg first. See setup/tools.md.")
    body = option(argv, "--body", settings["body"])
    bodies = settings["bodies"] if body == "all" else [body]
    lost = [b for b in bodies if not (STAGES / "01_character/output" / b / "rigged.glb").exists()]
    if lost:
        sys.exit(f"No rigged.glb for: {', '.join(lost)}. Do stage 01 for them, or name one body.")
    quality = next((q for q in ("check", "large", "preview", "numbers", "moving") if f"--{q}" in argv), "final")
    other = option(argv, "--from")
    if other:
        other = Path(other).resolve()
        if other.name != exercise or quality == "final":
            sys.exit("--from needs a folder with the name of the exercise, and it only makes previews")
        records.POSES = other.parent
    place = records.POSES / exercise
    wrong = motion.look(place / "motion.json", plain=bool(other))
    if wrong:
        sys.exit("motion.json is not correct. Nothing was filmed:\n  " + "\n  ".join(wrong))
    if quality == "final":
        stop = records.can_render(exercise, bodies)
        if stop:
            sys.exit("Stop. Nothing was filmed:\n  " + "\n  ".join(stop))
    out = option(argv, "--out")
    if out:
        out = Path(out).resolve()
        out.mkdir(parents=True, exist_ok=True)
    beside = lambda path: out / path.name if out else path
    take = lambda b, size: film.Take(exercise, b, settings, size, place)
    for b in bodies:
        now = take(b, "large" if quality == "moving" else quality)
        if quality == "numbers":
            sheet, page = film.numbers(now), beside(place / "numbers.md")
            with records.one_at_a_time():  # the other characters can be measured at the same time
                verdict = film.write_page(exercise, {b: sheet}, page, records.NAMES, settings["bodies"])
            if not out:
                records.save_made(exercise, b, measured=True)
            print(f"{b}: measured. numbers.md says {verdict}")
            for x in records.over_the_limit(page):
                if x.startswith(records.NAMES[b] + ":"):
                    print(f"  {x}")
        elif quality == "moving":
            film.preview(now, beside(records.preview(exercise, b, new=True)))
            film.sharp(now.scene, settings, "moving")
            film.moving(now, beside(records.moving(exercise, b)))
            if not out:
                records.save_made(exercise, b, filmed=True)
        elif quality == "final":
            film.final(now, out)
        elif quality == "check":
            now.look_over()
            now.tilts()
            print(f"{b}: checked, no picture made")
        else:
            film.preview(now, beside(records.preview(exercise, b)))


main()
