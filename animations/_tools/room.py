#!/usr/bin/env python3
"""The film room: from a movement text to everything that the checker and Ben look at, for all four characters.

    python -B _tools/room.py barbell-shrug            numbers, large previews, moving previews and the empty form check
    python -B _tools/room.py barbell-shrug --film     the final videos of the approved poses, with their checks and sheets
    add --body david for one character

It measures first, all four at the same time. When a number is over its limit it stops, before it makes a picture.
Then it films two characters at a time. The previews take about 6 minutes, the final videos about 8.
The manager starts the same script for its workers, with --from or --out and a private folder.
It needs Blender, ffmpeg and the bodies, so it works only on Ben's computer. It writes no approval.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender  # noqa: E402
import check_clip  # noqa: E402
import check_form  # noqa: E402
import motion  # noqa: E402
records = check_form.records


class Stopped(Exception):
    """Something is missing or broke. kind: "wrong" for the movement text, "missing" for this computer, "broken" for a crash."""

    def __init__(self, kind, *lines):
        super().__init__("\n".join(lines))
        self.kind, self.lines = kind, list(lines)


def option(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def ready(chosen):
    lost = [records.NAMES[b] for b in chosen if not (records.RIGS / b / "rigged.glb").is_file()]
    if text := blender.missing():
        raise Stopped("missing", text)
    if lost:
        raise Stopped("missing", f"The body file is missing for {', '.join(lost)}")


def together(jobs, most):
    """Run these commands, at most so many at a time. The first one that breaks stops the work."""
    def run(job):
        done = subprocess.run(job, capture_output=True, text=True, encoding="utf-8", errors="replace")
        lines = [x for x in (done.stdout + done.stderr).splitlines() if x.strip()]
        return done.returncode, lines
    with ThreadPoolExecutor(most) as pool:
        for code, lines in pool.map(run, jobs):
            if missed := [x.removeprefix("Goal missed: ") for x in lines if x.startswith("Goal missed: ")]:  # not the script, but the text
                raise Stopped("wrong", *missed)
            if code:
                raise Stopped("broken", *(lines[-12:] or [f"Blender stopped with the code {code}"]))
            yield lines


def previews(slug, chosen, other=None):
    """other: a private folder with the motion.json of a worker. Everything is written there."""
    if other:
        records.POSES = Path(other).resolve().parent
    place = records.POSES / slug
    if wrong := motion.look(place / "motion.json", plain=bool(other)):
        raise Stopped("wrong", *wrong)
    ready(chosen)
    more = ["--from", place] if other else []
    if set(chosen) == set(records.bodies()):
        (place / "numbers.md").unlink(missing_ok=True)
    for _ in together([blender.command("render_clip.py", slug, "--body", b, "--numbers", *more) for b in chosen], 4):
        pass
    if wrong := [x for x in records.over_the_limit(place / "numbers.md") if x.partition(":")[0] in {records.NAMES[b] for b in chosen}]:
        raise Stopped("wrong", *wrong)
    print("The numbers are good. Now the pictures.", flush=True)
    for lines in together([blender.command("render_clip.py", slug, "--body", b, "--moving", *more) for b in chosen], 2):
        print("\n".join(x for x in lines if ".mp4" in x or ".webp" in x), flush=True)
    for b in chosen:  # the new preview takes the place of an old PNG
        name = records.preview(slug, b, new=True)
        name.with_suffix(".png").unlink(missing_ok=True)
    return check_form.fill(slug)


def films(slug, chosen, out=None):
    """The final videos. render_clip.py asks the rules again before it films, so a missing approval stops it there."""
    if stop := records.can_render(slug, chosen):
        raise Stopped("wrong", *stop)
    ready(chosen)
    more = ["--out", Path(out).resolve()] if out else []
    for lines in together([blender.command("render_clip.py", slug, "--body", b, *more) for b in chosen], 2):
        print("\n".join(x for x in lines if ".mp4" in x), flush=True)
    wrong = [f"{records.NAMES[b]}: {x}" for b in chosen for x in check_clip.check(slug, b, Path(out) if out else None)]
    if wrong:
        raise Stopped("wrong", *wrong)


def main():
    argv = sys.argv[1:]
    if not argv or argv[0].startswith("-"):
        sys.exit("Name one exercise, for example: barbell-shrug")
    body = option(argv, "--body", "all")
    chosen = records.bodies() if body == "all" else [body]
    try:
        if "--film" in argv:
            films(argv[0], chosen, option(argv, "--out"))
            print("The videos passed the script. Next: the check by the other company, with sheets.py")
        else:
            left = previews(argv[0], chosen, option(argv, "--from"))
            print(f"form-check.md has {len(left)} answers to give. The checker of the other company gives them.")
    except Stopped as stop:
        sys.exit(f"Stop ({stop.kind}):\n  " + "\n  ".join(stop.lines))


if __name__ == "__main__":
    main()
