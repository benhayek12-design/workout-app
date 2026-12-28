#!/usr/bin/env python3
"""Check that a character can be animated: points, bones and motions. Standard library only.

    python -I _tools/check_rig.py muscle            checks rigged.glb and writes check.md beside it
    python -I _tools/check_rig.py path/to/file.glb  only prints, for a download you want to look at
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEED = ["Hips", "Spine", "Neck", "Head"] + [s + b for s in ("Left", "Right") for b in
        ("Shoulder", "Arm", "ForeArm", "Hand", "UpLeg", "Leg", "Foot")]
MOST_FACES = 300_000  # Meshy asks for a smaller model above this


def main():
    if len(sys.argv) != 2:
        sys.exit("Name one body or one .glb file.")
    name = sys.argv[1]
    single = name.lower().endswith(".glb")
    path = Path(name) if single else ROOT / "stages/01_character/output" / name / "rigged.glb"
    if not path.exists():
        sys.exit(f"Not found: {path}")
    data = path.read_bytes()
    if data[:4] != b"glTF":
        sys.exit("Not a GLB file.")
    size = struct.unpack_from("<I", data, 12)[0]
    g = json.loads(data[20:20 + size])
    acc = g.get("accessors", [])
    parts = [p for m in g.get("meshes", []) for p in m["primitives"]]
    points = sum(acc[p["attributes"]["POSITION"]]["count"] for p in parts)
    faces = sum(acc[p["indices"]]["count"] for p in parts if "indices" in p) // 3
    joints = {j for s in g.get("skins", []) for j in s["joints"]}
    bones = [g["nodes"][j].get("name", "?").split(":")[-1].replace("mixamorig", "") for j in joints]
    motions = [a.get("name", "unnamed") for a in g.get("animations", [])]
    problems = []
    if not joints:
        problems.append("it has no bones")
    else:
        lost = [b for b in NEED if b not in bones]
        if lost:
            problems.append("these bones are missing or named differently: " + ", ".join(lost))
    if joints and not all("JOINTS_0" in p["attributes"] for p in parts):
        problems.append("part of the body is not attached to the bones")
    if faces > MOST_FACES:
        problems.append(f"it has {faces:,} triangles, above {MOST_FACES:,}")
    verdict = "fail: " + "; ".join(problems) if problems else "pass"
    facts = (f"{path.name}: {points:,} points, {faces:,} triangles, {len(bones)} bones, "
             f"motions: {', '.join(motions) or 'none'}, {len(data) / 1e6:.1f} MB")
    print(verdict)
    print(facts)
    if not single:
        (path.parent / "check.md").write_text(f"{verdict}\n\n{facts}\n", encoding="utf-8")
    sys.exit(1 if problems else 0)


main()
