#!/usr/bin/env python3
"""Put the background behind a filmed clip. Needs only ffmpeg, not Blender, and takes a few seconds.

    python -I _tools/color_clip.py hammer-curl                 one exercise, every character that is filmed
    python -I _tools/color_clip.py hammer-curl --body female   one character
    python -I _tools/color_clip.py all                         every exercise that is filmed, after a new color

Reads the see-through copy that render_clip.py keeps: stages/04_render/clear/<exercise>/<body>.mkv
Writes stages/04_render/output/<exercise>/<body>.mp4 and <body>.webp
The color is "background" in _shared/settings.json. One even color, so the app can fill the rest of the box
with the same one. Ben does not want a lighter spot in the middle.
The shadow on the floor fades out toward the left and right side, so it does not stop suddenly on a light color.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAR = ROOT / "stages/04_render/clear"
OUTPUT = ROOT / "stages/04_render/output"
# Only the shadow is pure black and see-through. The character and the equipment stay as they are.
SHADOW = ("format=gbrap,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='alpha(X,Y)*if(lt(r(X,Y)+g(X,Y)+b(X,Y),12)*lt(alpha(X,Y),250),"
          "st(0,min(1,min(X,W-1-X)/(W*0.3)));ld(0)*ld(0)*(3-2*ld(0)),1)'")


def ffmpeg(*a):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)


def repeats(frames):
    """For each frame: is it the same picture as the one before? A hold repeats a picture on purpose."""
    codes = [line.split(",")[-1].strip() for line in frames.splitlines() if line and line[0] != "#"]
    return [a == b for a, b in zip(codes, codes[1:])]


def color(exercise, body, settings, out=None, clear=None):
    """The MP4, and the still picture that shows while it loads. out and clear: other places, for a test."""
    clear = clear or CLEAR / exercise / f"{body}.mkv"
    out = Path(out or OUTPUT / exercise)
    out.mkdir(parents=True, exist_ok=True)
    size, back = settings["size"], settings["background"].replace("#", "0x")
    fps = settings["fps"]
    behind = ("-f", "lavfi", "-i", f"color={back}:s={size}x{size}:r={fps}")
    # The copy stores its times in whole milliseconds. Count the frames instead, or every third one shows twice.
    order = f"settb=1/{fps},setpts=N"
    ffmpeg("-i", clear, *behind, "-filter_complex",
           f"[0]{order},{SHADOW}[a];[1][a]overlay=shortest=1:format=gbrp,split[made][x];"
           "[x]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[clip]",
           "-map", "[clip]", "-c:v", "libx264", "-preset", "veryslow", "-crf", settings["crf"], "-an",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-movflags", "+faststart", out / f"{body}.mp4",
           "-map", "[made]", "-f", "framemd5", out / f"{body}.frames")
    made = repeats((out / f"{body}.frames").read_text())
    (out / f"{body}.frames").unlink()
    if made != repeats(subprocess.run(["ffmpeg", "-v", "error", "-i", str(clear), "-fps_mode", "passthrough", "-f", "framemd5", "-"],
                                      capture_output=True, text=True, check=True).stdout):
        sys.exit(f"{exercise}, {body}: the clip does not show each filmed frame once and in order. Do not use it.")
    ffmpeg("-i", clear, *behind, "-filter_complex", f"[0]{SHADOW}[a];[1][a]overlay=shortest=1:format=gbrp",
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
