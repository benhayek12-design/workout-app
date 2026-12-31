#!/usr/bin/env python3
"""Did a changed script change a picture? Films the stored previews again, in another folder, and compares them dot by dot.

    python -B _tools/compare.py                              every stored preview, about 8 minutes
    python -B _tools/compare.py hammer-curl lateral-raise    only these exercises
    python -B _tools/compare.py --body female                only this character
    python -B _tools/compare.py --out some/folder            keep the new pictures and the comparisons there
    python -B _tools/compare.py --made some/folder           do not film. Compare the pictures that are in this folder
    python -B _tools/compare.py --save                       write down that the pictures are still the same with today's scripts

It never changes a stored picture. Where one is different, it makes a picture with before, now and the difference side by side.
An exercise with a moving preview goes through the film room again. Then its numbers have to be the same too, because they
come from every picture of the movement.
Needs Blender and ffmpeg. Runs two Blender programs at a time.
"""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT.parent / "_tools"))
import blender  # noqa: E402
import records  # noqa: E402

WEAK, SEEN, STRONG = 4, 16, 32   # a step of up to 4 of 255 is the noise of the graphics card. Nobody sees a step of 16
MANY, FEW = 100, 10              # so many values may be over WEAK, and so many over SEEN. No value may be over STRONG


def option(argv, name):
    return argv[argv.index(name) + 1] if name in argv else None


def dots(picture):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(picture), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          capture_output=True, check=True).stdout


def difference(before, now):
    """How many values changed a little, how many clearly, and the largest step."""
    a, b = dots(before), dots(now)
    if len(a) != len(b):
        return {"little": len(a), "clear": len(a), "largest": 255, "same": False}
    steps, block = [], 1 << 14
    for i in range(0, len(a), block):
        x, y = a[i:i + block], b[i:i + block]
        if x != y:
            steps += [abs(p - q) for p, q in zip(x, y) if p != q]
    little, clear, largest = sum(s > WEAK for s in steps), sum(s > SEEN for s in steps), max(steps, default=0)
    return {"little": little, "clear": clear, "largest": largest, "same": little <= MANY and clear <= FEW and largest <= STRONG}


def numbers(page, body):
    """The column of this character in numbers.md."""
    column = records.bodies().index(body) - len(records.bodies())
    rows = [[c.strip() for c in line.strip().strip("|").split(" | ")] for line in records.read(page).splitlines() if line.startswith("| ")]
    return {row[0]: [float(x) for x in re.findall(r"-?\d+\.?\d*", row[column])] for row in rows if len(row) > len(records.bodies())}


def other_numbers(before, now, body):
    """The rows of numbers.md that are not the same any more. A tenth more or less is noise."""
    a, b = numbers(before, body), numbers(now, body)
    return [k for k in a.keys() | b.keys() if len(a.get(k, [])) != len(b.get(k, []))
            or any(abs(x - y) > max(.15, .03 * abs(x)) for x, y in zip(a.get(k, []), b.get(k, [])))]


def side_by_side(before, now, place):
    """Before, now, and what is different. The difference is made eight times stronger."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(before), "-i", str(now), "-filter_complex",
                    "[0]format=gbrp,split[a][x];[1]format=gbrp,split[b][y];"
                    "[x][y]blend=all_mode=difference,lutrgb=r=val*8:g=val*8:b=val*8[d];[a][b][d]vstack=inputs=3",
                    "-frames:v", "1", str(place)], check=True)


def film(exercise, body, out, how):
    """Runs the film script the way a person does. Returns what went wrong, or an empty text."""
    done = subprocess.run(blender.command("render_clip.py", exercise, "--body", body, how, "--out", out),
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return "" if done.returncode == 0 else "\n".join((done.stdout + done.stderr).strip().splitlines()[-6:])


def main():
    argv = sys.argv[1:]
    named = [x for i, x in enumerate(argv) if not x.startswith("--") and (not i or argv[i - 1] not in ("--body", "--out", "--made"))]
    body, made = option(argv, "--body"), option(argv, "--made")
    stored = [(p.name, b) for p in sorted(records.POSES.iterdir()) if p.is_dir() and (not named or p.name in named)
              for b in records.bodies() if body in (None, b) and records.preview(p.name, b).is_file()]
    lost = set(named) - {ex for ex, _ in stored}
    if lost or not stored:
        sys.exit(f"No stored preview of: {', '.join(sorted(lost)) or 'this'}")
    if not made and blender.missing():
        sys.exit("Blender 5.3 is not on this computer, so nothing can be compared.")
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(made or option(argv, "--out") or tmp).resolve()

        def one(pair):
            exercise, body = pair
            room, before = records.moving(*pair).is_file(), records.preview(*pair)
            folder = out / exercise / (body if room else "")  # two characters at the same time would write to one numbers.md
            wrong = "" if made else film(exercise, body, folder, "--moving" if room else "--large")
            if room and not made and not wrong:
                wrong = film(exercise, body, folder, "--numbers")
            now = folder / before.name
            if wrong or not now.is_file():
                return pair, None, wrong or "there is no new picture"
            d = difference(before, now)
            if room and (other := other_numbers(records.POSES / exercise / "numbers.md", folder / "numbers.md", body)):
                d |= {"same": False, "numbers": other}
            return pair, d | {"place": now, "room": room}, ""

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(one, stored))
        bad = 0
        for (exercise, body), d, wrong in results:
            name = f"{exercise}, {records.NAMES.get(body, body)}"
            if d is None:
                bad += 1
                print(f"NOT MADE   {name}: {wrong}")
                continue
            what = f"{d['little']} values are a little different, {d['clear']} clearly, the largest step is {d['largest']} of 255"
            print(f"{'same   ' if d['same'] else 'CHANGED'}    {name}: {what}")
            for row in d.get("numbers", []):
                print(f"           another number: {row}")
            if not d["same"]:
                bad += 1
                before = records.preview(exercise, body)
                if out != Path(tmp).resolve():
                    side_by_side(before, d["place"], d["place"].with_name(f"changed-{body}.png"))
            elif "--save" in argv:
                records.save_made(exercise, body, filmed=True, measured=d["room"])
        if bad and out == Path(tmp).resolve():
            print("Run it again with --out <folder> to see the pictures side by side.")
    print(f"{len(results) - bad} of {len(results)} pictures are the same.")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
