#!/usr/bin/env python3
"""Pictures from a video on one sheet, for an AI that cannot play a video. Needs ffmpeg.

    python -B _tools/sheets.py hammer-curl               the finished videos, two loops, all four characters
    python -B _tools/sheets.py barbell-shrug --pose      the moving previews, one loop
    add --body david for one character

Each picture has its number and its time. The second loop shows the moments between those of the first loop, and the step
from the last picture to the first. The name of a sheet holds the code of the exact video. So a sheet of an older video
does not fit any more, and it gets deleted here. Sheets stay on this computer: anybody can make them again in seconds.
How fast it moves cannot be seen in pictures. check_clip.py measures that in the same video.
"""
import re
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] / "_tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_clip  # noqa: E402
import records  # noqa: E402

FONT = Path("C:/Windows/Fonts/arial.ttf")
SIZE = 380  # of one picture. Four in a row are as wide as an AI can see without losing detail


def place(kind, slug):
    return {"pose": records.POSES, "film": records.FILMS}[kind].parent / "sheets" / slug


def video(kind, slug, body):
    return records.moving(slug, body) if kind == "pose" else records.FILMS / slug / f"{body}.mp4"


def names(kind, slug, body):
    """The sheets that belong to the video of now. An empty list when there is no video."""
    code = records.version(video(kind, slug, body))
    return [place(kind, slug) / f"{body}-{code}-{n}.png" for n in range(1, 2 if kind == "pose" else 3)] if code else []


def moments(frames):
    """Which 12 pictures of each loop. The second dozen lies in between and shows the step over the end of the loop."""
    first = [round(i * frames / 12) for i in range(12)]
    second = [frames - 1, frames, *(frames + round((i + .5) * frames / 10) for i in range(10))]
    return first, second


def make(kind, slug, body):
    """The sheets of this video. They are made only when they are missing."""
    wanted = names(kind, slug, body)
    if not wanted:
        raise FileNotFoundError(f"There is no video of {body}")
    folder = wanted[0].parent
    folder.mkdir(parents=True, exist_ok=True)
    ours = re.compile(rf"{re.escape(body)}-[0-9a-f]{{12}}-\d+\.png")
    for old in folder.glob(f"{body}-*.png"):
        if old not in wanted and ours.fullmatch(old.name):  # a picture that somebody else put here stays
            old.unlink()
    clip = video(kind, slug, body)
    info = check_clip.facts(clip)
    label = ""
    if FONT.is_file():
        font = FONT.as_posix().replace(":", "\\:")
        label = (f",drawtext=fontfile='{font}':text='%{{n}}  %{{eif\\:trunc(t)\\:d}}.%{{eif\\:mod(trunc(t*100)\\,100)\\:d\\:2}} s':x=8:y=8:fontsize=20:fontcolor=black:"
                 "box=1:boxcolor=white@0.8:boxborderw=4")
    for sheet, numbers in zip(wanted, moments(len(info["times"]))):
        if sheet.is_file():
            continue
        chosen = "+".join(f"eq(n\\,{n})" for n in numbers)
        done = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-stream_loop", "1", "-i", str(clip), "-an", "-vf",
             f"scale={SIZE}:{SIZE}{label},select='{chosen}',tile=4x3", "-frames:v", "1", "-update", "1", str(sheet)],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode or not sheet.is_file():
            sheet.unlink(missing_ok=True)
            raise OSError(f"ffmpeg could not make {sheet.name}: {done.stderr.strip()[-300:]}")
    return wanted


def main():
    argv = sys.argv[1:]
    if not argv or argv[0].startswith("-"):
        sys.exit("Name one exercise, for example: hammer-curl")
    kind = "pose" if "--pose" in argv else "film"
    chosen = [argv[argv.index("--body") + 1]] if "--body" in argv else records.bodies()
    for body in chosen:
        try:
            for sheet in make(kind, argv[0], body):
                print(sheet.relative_to(records.ROOT).as_posix())
        except OSError as exc:
            sys.exit(str(exc))


if __name__ == "__main__":
    main()
