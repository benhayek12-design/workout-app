"""Where Blender is, and how another script starts it without a window. Not run on its own.

After an update of Blender: change the place here, then run test_film.py and compare.py.
"""
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")


def missing():
    """What is not installed, or an empty text."""
    lost = [name for name, there in (("Blender 5.3", BLENDER.is_file()), ("ffmpeg", shutil.which("ffmpeg"))) if not there]
    return f"{' and '.join(lost)} {'is' if len(lost) == 1 else 'are'} missing. See animations/setup/tools.md" if lost else ""


def command(script, *words):
    """The command that runs this script inside Blender. A mistake in the script gives the exit code 1."""
    return [str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(HERE / script), "--", *map(str, words)]
