#!/usr/bin/env python3
"""Put the background behind a filmed clip. Needs only ffmpeg, not Blender, and takes a few seconds.

    python -I _tools/color_clip.py hammer-curl                 one exercise, every character that is filmed
    python -I _tools/color_clip.py hammer-curl --body female   one character
    python -I _tools/color_clip.py all                         every exercise that is filmed, after a new color

Reads the see-through copy that render_clip.py keeps: stages/04_render/clear/<exercise>/<body>.mkv
Writes stages/04_render/output/<exercise>/<body>.mp4 and <body>.webp
The color is "background" in _shared/settings.json. One even color, so the app can fill the rest of the box
with the same one. Ben does not want a lighter spot in the middle.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAR = ROOT / "stages/04_render/clear"
OUTPUT = ROOT / "stages/04_render/output"


def ffmpeg(*a):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)


def color(exercise, body, settings, out=None):
    """The MP4, and the still picture that shows while it loads."""
    clear = CLEAR / exercise / f"{body}.mkv"
    out = Path(out or OUTPUT / exercise)
    out.mkdir(parents=True, exist_ok=True)
    size, back = settings["size"], settings["background"].replace("#", "0x")
    behind = ("-f", "lavfi", "-i", f"color={back}:s={size}x{size}:r={settings['fps']}")
    ffmpeg("-i", clear, *behind, "-filter_complex",
           "[1][0]overlay=shortest=1:format=gbrp,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-preset", "veryslow", "-crf", settings["crf"], "-an",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-movflags", "+faststart", out / f"{body}.mp4")
    ffmpeg("-i", clear, *behind, "-filter_complex", "[1][0]overlay=shortest=1:format=gbrp",
           "-frames:v", 1, "-quality", 82, out / f"{body}.webp")
    return out / f"{body}.mp4"


def main():
    argv = sys.argv[1:]
    if not argv or argv[0].startswith("-"):
        sys.exit("Name one exercise, or all.")
    settings = json.loads((ROOT / "_shared/settings.json").read_text(encoding="utf-8"))
    body = argv[argv.index("--body") + 1] if "--body" in argv else "all"
    found = [f for f in sorted(CLEAR.glob("*/*.mkv"))
             if argv[0] in ("all", f.parent.name) and body in ("all", f.stem)]
    if not found:
        sys.exit("No see-through copy of that on this computer. Film it first with render_clip.py.")
    for f in found:
        clip = color(f.parent.name, f.stem, settings)
        print(f"{clip.relative_to(ROOT).as_posix()}: {clip.stat().st_size / 1000:.0f} KB")


if __name__ == "__main__":
    main()
