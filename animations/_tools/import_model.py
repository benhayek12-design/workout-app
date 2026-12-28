#!/usr/bin/env python3
"""Turn a new Meshy model into body.glb: same detail and height as the other characters, with no base.

    python _tools/import_model.py david path/to/model.glb

Use the full model, not Meshy's low-poly file. The original is only read, never changed.
Writes stages/01_character/output/<body>/body.glb
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F403
import bmesh  # noqa: E402

TRIANGLES = 112_000  # the app's four statues have 111,930 to 113,892, with their bases
TALL = 1.81          # and stand this high, with their bases


def find_base(points):
    """The top of a round base: the width drops suddenly just above it. Returns None if there is no base."""
    step = 0.0025
    wide = {}
    for p in points:
        if p.z < 0.25:
            k = int(p.z / step)
            wide[k] = max(wide.get(k, 0), abs(p.x), abs(p.y))
    drops = [(wide[k] - wide.get(k + 2, wide[k]), k) for k in wide if k + 2 in wide]
    drop, k = max(drops)
    return (k + 2) * step if drop > 0.04 else None


def main():
    argv = args()
    if len(argv) != 2 or argv[0] not in BODY_FILES:
        sys.exit("Give a body and a file. Bodies: " + ", ".join(BODY_FILES))
    body, path = argv
    empty_scene()
    _, meshes = load_model(path)
    obj = max(meshes, key=lambda m: len(m.data.polygons))
    before = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix()
    obj.data.materials.clear()
    z = [v.co.z for v in obj.data.vertices]
    size = TALL / (max(z) - min(z))
    obj.data.transform(Matrix.Scale(size, 4) @ Matrix.Translation((0, 0, -min(z))))
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.00001)
    bm.to_mesh(obj.data)
    bm.free()
    bpy.context.view_layer.objects.active = obj
    if before > TRIANGLES:
        m = obj.modifiers.new("Reduce", "DECIMATE")
        m.ratio = TRIANGLES / before
        bpy.ops.object.modifier_apply(modifier=m.name)
    whole = sum(len(p.vertices) - 2 for p in obj.data.polygons)

    cut = find_base([v.co for v in obj.data.vertices])
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    remove_base(bm, cut)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.shade_smooth()
    out = STAGES / "01_character" / "output" / body / "body.glb"
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", use_selection=False)
    high = max(v.co.z for v in obj.data.vertices)
    print(f"{before:,} triangles reduced to {whole:,}. "
          + (f"Base cut at {cut:.4f} m. " if cut else "No base found. ")
          + f"{rel(out)}: {len(obj.data.polygons):,} triangles, {high:.2f} m tall")


main()
