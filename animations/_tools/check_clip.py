#!/usr/bin/env python3
"""Check a finished video: size, length, format, speed, stops and a clean loop. Needs ffmpeg and ffprobe.

    python -I _tools/check_clip.py hammer-curl [--body female | --body all]

It plays the MP4 twice and measures how much each picture differs from the one before. So it sees in the video itself how
long each part takes, and if a picture is missing. It compares that with the times in motion.json, and the whole video
with the moving preview that Ben approved.
Writes stages/04_render/output/<exercise>/check-<body>.md. The other company still looks at the sheets of sheets.py.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] / "_tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import motion  # noqa: E402
import records  # noqa: E402

NOISE = .02      # so much differs even when nothing moves, because a video saves each picture a little differently
LIKE = .98       # how much a video must look like its moving preview. 1 is the same picture. The same movement gives .99


def tool(*words):
    return subprocess.run(list(map(str, words)), capture_output=True, text=True, encoding="utf-8", errors="replace")


def facts(clip):
    """What is in the file, and the time of each picture."""
    done = tool("ffprobe", "-v", "error", "-show_streams", "-show_format", "-show_entries", "frame=pts_time", "-of", "json", clip)
    if done.returncode or not done.stdout.strip():
        return None
    info = json.loads(done.stdout)
    video = next((s for s in info.get("streams", []) if s["codec_type"] == "video"), None)
    return video and {"video": video, "streams": len(info["streams"]), "seconds": float(info["format"].get("duration", 0)),
                      "times": [float(f["pts_time"]) for f in info["frames"] if "pts_time" in f]}


def curve(clip):
    """How much each picture differs from the one before, over two loops. The first number belongs to picture 1."""
    text = tool("ffmpeg", "-v", "error", "-stream_loop", 1, "-i", clip, "-an", "-vf",
                "format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
                "-f", "null", "-").stdout
    return [float(x) for x in re.findall(r"YAVG=([\d.]+)", text)]


def speed(t, seen, frames):
    """(problems, what was measured). t: the times of motion.json. seen: curve() of the video."""
    where = motion.progress(t) * 2
    want = [abs(b - a) for a, b in zip(where, where[1:])]
    if frames != len(where) // 2:
        return [], ""  # the number of pictures is wrong already, so nothing can be compared
    if len(seen) != len(want):
        return [f"ffmpeg measured {len(seen)} steps in place of {len(want)}, so nobody knows its speed"], ""
    top, fast = max(seen), max(want)
    still = max(NOISE, .05 * top)
    seen[frames - 1] = 0  # from the last picture to the first. A video saves its first picture in another way. SSIM checks this step
    at = lambda i: f"picture {(i + 1) % frames}"
    problems = []
    if moves := [i for i, w in enumerate(want) if w == 0 and seen[i] > still]:
        problems.append(f"it moves at {at(moves[0])}, where it has to stand still")
    if stops := [i for i, w in enumerate(want) if w > .35 * fast and seen[i] < still]:
        problems.append(f"it stands still at {at(stops[0])}, in the middle of the movement")
    per = [s / w if w > .2 * fast else None for s, w in zip(seen, want)]  # as much change as the speed explains
    for i, now in enumerate(per):
        near = sorted(x for x in per[max(0, i - 3):i] + per[i + 1:i + 4] if x is not None)
        if now is not None and len(near) >= 3 and not problems and not near[len(near) // 2] * .5 < now < near[len(near) // 2] * 1.6:
            problems.append(f"the movement jumps at {at(i)}")
    parts, n = [], 0
    for i in range(frames):  # the parts of one loop, from the video and not from motion.json
        quiet = seen[i] <= still
        if parts and parts[-1][0] == quiet:
            parts[-1][1] += 1
        else:
            parts.append([quiet, 1])
    return problems, ", ".join(f"{'stands still' if quiet else 'moves'} {n / records.settings()['fps']:.2f} s" for quiet, n in parts)


def alike(clip, preview):
    """The picture of the video that looks least like the preview: (how alike, its number, how many pictures were compared)."""
    size = facts(preview)["video"]["width"]
    text = tool("ffmpeg", "-v", "error", "-i", clip, "-i", preview, "-filter_complex",
                f"[0]scale={size}:{size}[a];[a][1]ssim=stats_file=-", "-f", "null", "-").stdout
    found = [(float(x), n) for n, x in enumerate(re.findall(r"All:([\d.]+)", text))]
    return *min(found, default=(0, 0)), len(found)


def other_times(clip, preview):
    """Does each picture come at the same moment in both? ffmpeg repeats the last picture of a short video, so alike() cannot see it."""
    a, b = [(facts(path) or {}).get("times", []) for path in (clip, preview)]
    if len(a) != len(b):
        return f"it has {len(a)} pictures, and the moving preview has {len(b)}"
    late = next((n for n, (x, y) in enumerate(zip(a, b)) if abs((x - a[0]) - (y - b[0])) > .005), None)
    return "" if late is None else f"picture {late} comes at another moment than in the moving preview"


def still_problem(clip, still):
    """The picture that shows while the video loads is the first picture of the video."""
    here = facts(still) if still.is_file() else None
    if not here or here["video"]["codec_name"] != "webp" or len(here["times"]) > 1:
        return "the still picture is missing, or it is no WebP picture"
    size = [(info["video"]["width"], info["video"]["height"]) for info in (here, facts(clip))]
    if size[0] != size[1]:
        return "the still picture has another size than the video"
    text = tool("ffmpeg", "-v", "info", "-i", clip, "-i", still, "-filter_complex",
                "[0]select=eq(n\\,0),format=yuv420p[a];[1]format=yuv420p[b];[a][b]ssim", "-frames:v", "1", "-f", "null", "-").stderr
    found = re.search(r"All:([\d.]+)", text)
    much = float(found[1]) if found else 0
    return "" if much >= LIKE else f"the still picture is not the first picture of the video ({much:.2f}, needs {LIKE})"


def check(slug, body, folder=None):
    """Everything that is wrong with this video. It also writes check-<body>.md beside it. folder: a private one."""
    want = records.settings()
    folder = folder or records.FILMS / slug
    clip = folder / f"{body}.mp4"
    if not clip.is_file():
        print(f"Not found: {clip}")
        return [f"there is no video of {records.NAMES.get(body, body)}"]
    info = facts(clip)
    problems, lines = [], []
    if not info:
        problems.append("ffprobe cannot read it, so the file is broken")
    else:
        video, frames, kb = info["video"], len(info["times"]), clip.stat().st_size / 1000
        seen = curve(clip)
        # How alike the last and first pictures are. 1 is identical, so the loop has no jump.
        score = tool("ffmpeg", "-v", "info", "-i", clip, "-i", clip, "-filter_complex",
                     f"[0]select=eq(n\\,0),setpts=0[a];[1]select=eq(n\\,{frames - 1}),setpts=0[b];[a][b]ssim",
                     "-frames:v", "1", "-f", "null", "-").stderr
        seam = re.search(r"All:([\d.]+)", score)
        seam = float(seam[1]) if seam else 0
        if video["codec_name"] != "h264" or video["pix_fmt"] != "yuv420p":
            problems.append("not H.264 yuv420p, so an iPhone may not play it")
        if (video["width"], video["height"]) != (want["size"], want["size"]):
            problems.append(f"{video['width']} x {video['height']}, expected {want['size']} square")
        if info["streams"] > 1:
            problems.append("it has a sound track")
        if info["seconds"] > (most := motion.longest(slug)):
            problems.append(f"{info['seconds']:.1f} s is over {most} s")
        if kb > want["max_kb"]:
            problems.append(f"{kb:.0f} KB is over {want['max_kb']} KB")
        if seam < 0.95:
            problems.append(f"the loop jumps (match {seam:.2f}, needs 0.95)")
        steps = [b - a for a, b in zip(info["times"], info["times"][1:])]
        if late := [i for i, s in enumerate(steps) if abs(s - 1 / want["fps"]) > .002]:
            problems.append(f"picture {late[0] + 1} comes {steps[late[0]]:.3f} s after the one before, not {1 / want['fps']:.3f} s")
        lines.append(f"{body}: {info['seconds']:.1f} s, {kb:.0f} KB, {frames} frames, loop match {seam:.3f}")
        data, wrong = motion.read(records.POSES / slug / "motion.json")
        if wrong:
            problems.append("motion.json cannot be read, so the speed was not compared")
        elif "file" not in data:
            t = motion.timing(data, body)
            if frames != len(motion.places(t)):
                problems.append(f"it has {frames} pictures, and the movement has {len(motion.places(t))}. A part is missing or too much")
            more, story = speed(t, seen, frames)
            problems += more
            if story:
                lines.append(f"measured in the video, over two loops: {story}")
        preview = records.moving(slug, body)
        if preview.is_file():
            much, n, count = alike(clip, preview)
            lines.append(f"like the moving preview: {much:.2f} at the worst picture, number {n}")
            if late := other_times(clip, preview):
                problems.append(late)
            elif count != frames:
                problems.append(f"only {count} of {frames} pictures could be compared with the moving preview that Ben approved")
            elif much < LIKE:
                problems.append(f"picture {n} does not look like the moving preview that Ben approved ({much:.2f}, needs {LIKE})")
        if wrong := still_problem(clip, clip.with_suffix(".webp")):
            problems.append(wrong)
    verdict = "fail: " + "; ".join(problems) if problems else "pass"
    text = "\n".join([verdict, "", *lines, f"version: {records.version(clip, clip.with_suffix('.webp'))}"]) + "\n"
    (folder / f"check-{body}.md").write_text(text, encoding="utf-8", newline="\n")
    print(text.strip())
    return problems


def main():
    if len(sys.argv) < 2:
        sys.exit("Name one exercise.")
    body = sys.argv[sys.argv.index("--body") + 1] if "--body" in sys.argv else records.settings()["body"]
    results = [check(sys.argv[1], b) for b in (records.bodies() if body == "all" else [body])]
    sys.exit(1 if any(results) else 0)


if __name__ == "__main__":
    main()
