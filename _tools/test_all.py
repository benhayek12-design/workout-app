"""Run every test of the project at the same time. It changes no file and calls no AI.

    python -B _tools/test_all.py            all of them, about a minute
    python -B _tools/test_all.py records    only the ones with this word in their name

A new test file named test_*.py in one of these folders is found by itself.
The tests of the app itself (npm test) run on GitHub, because this computer has no Node.js.
"""
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDERS = ("_tools", "exercise-cards/tools", "animations/_tools", "_manager")
CHECKS = ("_tools/check_data.py", "_tools/links.py", "exercise-cards/tools/check_briefs.py",
          "exercise-cards/tools/check_forms.py --look", "animations/_tools/moves.py", "exercise-cards/tools/status.py")
SECONDS = 900


def one(path):
    began = time.monotonic()
    try:
        script, *words = path.split()
        done = subprocess.run([sys.executable, "-B", str(ROOT / script), *words], cwd=ROOT, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=SECONDS)
        code, text = done.returncode, (done.stdout + done.stderr).strip()
    except subprocess.TimeoutExpired:
        code, text = 1, f"No end after {SECONDS} seconds"
    return path, code, text, time.monotonic() - began


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    found = [p.relative_to(ROOT).as_posix() for folder in FOLDERS for p in sorted((ROOT / folder).glob("test_*.py"))
             if p.name != Path(__file__).name]
    names = [name for name in (*found, *CHECKS) if not sys.argv[1:] or any(word in name for word in sys.argv[1:])]
    if not names:
        sys.exit("No test has this name.")
    with ThreadPoolExecutor(len(names)) as pool:
        results = list(pool.map(one, names))
    wrong = [result for result in results if result[1]]
    for path, code, text, seconds in results:
        print(f"{'pass' if not code else 'FAIL'}  {seconds:4.0f} s  {path}")
    for path, _, text, _ in wrong:
        print(f"\n===== {path}\n" + "\n".join(text.splitlines()[-40:]))
    print(f"\n{len(results) - len(wrong)} of {len(results)} pass.")
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main())
