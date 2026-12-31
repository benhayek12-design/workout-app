"""One visit to the film room. The manager starts this program in the private folder of a job.

It runs room.py of the animations and writes room.json: {"result": ..., "lines": [...]}. The results are:
done, wrong (the movement has to change), missing (Blender or a body is not here) and broken (Blender stopped).
A pose is filmed from the motion.json of the writer, and that one may only be plain data. The writer never gets a body
file, and nothing here goes into the project. The manager does that later, when everything is good.
"""
import json
import os
import shutil
import sys
import threading
import traceback
from pathlib import Path


def leave(kind, lines):
    Path("room.tmp").write_text(json.dumps({"result": kind, "lines": lines}), encoding="utf-8")
    os.replace("room.tmp", "room.json")


def main():
    root, seconds = Path(sys.argv[1]).resolve(), float(sys.argv[2])
    if os.name == "nt":  # Windows then stops Blender together with this program
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import codex_worker
        codex_worker.contain()
    timer = threading.Timer(seconds, os._exit, (1,))
    timer.daemon = True
    timer.start()
    job = json.loads(Path("room-job.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(root / "animations/_tools"))
    import room
    slug, project = job["subject"], Path("project").resolve()
    with open("room.txt", "w", encoding="utf-8", buffering=1) as log:  # private. For the person who looks for the reason
        sys.stdout = log
        try:
            if job["step"] == "pose":
                room.previews(slug, room.records.bodies(), project / "animations/stages/03_animate/output" / slug)
                leave("done", ["The numbers of all four characters are inside their limits."])
            else:
                out = project / "animations/stages/04_render/output" / slug
                out.mkdir(parents=True, exist_ok=True)
                room.films(slug, job["characters"] or room.records.bodies(), out)
                if (out / "clear").is_dir():
                    shutil.move(out / "clear", "clear")
                leave("done", ["check_clip.py measured the finished videos: pass."])
        except room.Stopped as stop:
            print("\n".join(stop.lines))
            leave(stop.kind, stop.lines)
        except Exception:
            traceback.print_exc(file=log)
            leave("broken", ["The film room script stopped. The reason is in room.txt in its private folder"])


if __name__ == "__main__":
    main()
