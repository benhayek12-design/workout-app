#!/usr/bin/env python3
"""Check a finished clip: size, length, format and a clean loop. Needs ffmpeg and ffprobe.

    python -I _tools/check_clip.py hammer-curl [--body female | --body all]

Writes stages/04_render/output/<exercise>/check-<body>.md. A person still has to watch the clip.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] / "_tools"))
import records  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) < 2:
        sys.exit("Name one exercise.")
    want = json.loads((ROOT / "_shared/settings.json").read_text(encoding="utf-8"))
    body = sys.argv[sys.argv.index("--body") + 1] if "--body" in sys.argv else want["body"]
    results = [check(b, want) for b in (want["bodies"] if body == "all" else [body])]
    sys.exit(0 if all(results) else 1)


def check(body, want):
    folder = ROOT / "stages/04_render/output" / sys.argv[1]
    clip = folder / f"{body}.mp4"
    if not clip.exists():
        print(f"Not found: {clip}")
        return False
    info = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(clip)],
        capture_output=True, text=True, check=True).stdout)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    seconds, kb = float(info["format"]["duration"]), clip.stat().st_size / 1000
    frames = int(video["nb_frames"])
    # How alike the last and first pictures are. 1 is identical, so the loop has no jump.
    score = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", str(clip), "-i", str(clip), "-filter_complex",
         f"[0]select=eq(n\\,0),setpts=0[a];[1]select=eq(n\\,{frames - 1}),setpts=0[b];[a][b]ssim",
         "-frames:v", "1", "-f", "null", "-"], capture_output=True, text=True).stderr
    seam = float(re.search(r"All:([\d.]+)", score)[1])
    problems = []
    if video["codec_name"] != "h264" or video["pix_fmt"] != "yuv420p":
        problems.append("not H.264 yuv420p, so an iPhone may not play it")
    if (video["width"], video["height"]) != (want["size"], want["size"]):
        problems.append(f"{video['width']} x {video['height']}, expected {want['size']} square")
    if len(info["streams"]) > 1:
        problems.append("it has a sound track")
    if seconds > want["max_seconds"]:
        problems.append(f"{seconds:.1f} s is over {want['max_seconds']} s")
    if kb > want["max_kb"]:
        problems.append(f"{kb:.0f} KB is over {want['max_kb']} KB")
    if seam < 0.95:
        problems.append(f"the loop jumps (match {seam:.2f}, needs 0.95)")
    if not clip.with_suffix(".webp").exists():
        problems.append("the still picture is missing")
    verdict = "fail: " + "; ".join(problems) if problems else "pass"
    text = f"{verdict}\n\n{body}: {seconds:.1f} s, {kb:.0f} KB, {frames} frames, loop match {seam:.3f}\n"
    text += f"version: {records.film_version(sys.argv[1], body)}\n"
    (folder / f"check-{body}.md").write_text(text, encoding="utf-8")
    print(text.strip())
    return not problems


main()
