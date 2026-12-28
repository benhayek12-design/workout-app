#!/usr/bin/env python3
"""Turn one of the app's statues into a GLB that Meshy, Mixamo or Blender can open. Removes the stone base.

    python _tools/export_body.py muscle
    blender -b --factory-startup --python-exit-code 1 --python _tools/export_body.py -- muscle

Reads ../_shared/body/<mesh file>. Writes stages/01_character/output/<body>/body.glb
The first form needs `pip install bpy`. The statue file is only read, never changed.
"""
import base64
import re
import sys
import tempfile
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F403
import bmesh  # noqa: E402

# Height of the cut that takes the base off, in meters: just above the top of the base.
CUT = {"david": 0.0975, "muscle": 0.0965, "female": 0.0905, "gym_girl": 0.0575}


def field(text, key, kind):
    m = re.search(rf'"{key}"\s*:\s*"([^"]*)"', text)
    a = array(kind)
    a.frombytes(base64.b64decode(m[1]))
    return a


def detail_material(mesh, data):
    kind = {b"\x89P": ".png", b"\xff\xd8": ".jpg"}.get(data[:2], ".webp")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"detail{kind}"
        path.write_bytes(data)
        image = bpy.data.images.load(str(path))
        image.colorspace_settings.name = "Non-Color"
        image.pack()
    m = bpy.data.materials.new("detail")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links
    tex, bump = n.new("ShaderNodeTexImage"), n.new("ShaderNodeNormalMap")
    tex.image = image
    link.new(tex.outputs["Color"], bump.inputs["Color"])
    link.new(bump.outputs["Normal"], n["Principled BSDF"].inputs["Normal"])
    mesh.materials.append(m)


def main():
    argv = args()
    if not argv or argv[0] not in BODY_FILES:
        sys.exit("Name one body: " + ", ".join(BODY_FILES))
    body = argv[0]
    if body == "david" and "--force" not in argv:
        sys.exit("The app's David leans with his head turned. The clips use the straight David that Ben made, already in "
                 "output/david/. To bring in a new one, use import_model.py. To use the leaning one, add --force.")
    text = (REPO / "_shared" / "body" / BODY_FILES[body]).read_text(encoding="utf-8")
    wide = re.search(r'"?indexBits"?\s*:\s*32', text)
    p, f = field(text, "p", "h"), field(text, "f", "I" if wide else "H")
    points = [to_blender((p[i] / 1e4, p[i + 1] / 1e4, p[i + 2] / 1e4)) for i in range(0, len(p), 3)]
    faces = [tuple(f[i:i + 3]) for i in range(0, len(f), 3)]

    empty_scene()
    mesh = bpy.data.meshes.new(body)
    mesh.from_pydata(points, [], faces)
    # Skinny Strong Girl keeps her fine face, hair and clothing detail in a picture (a normal map).
    picture = re.search(r'"?normalMap"?\s*:\s*"([^"]*)"', text)
    if picture:
        uv = field(text, "normalUV", "H")
        layer = mesh.uv_layers.new(name="UVMap")
        for loop in mesh.loops:
            i = loop.vertex_index * 2
            layer.uv[loop.index].vector = (uv[i] / 65535, 1 - uv[i + 1] / 65535)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.00001)  # join points split along picture edges
    remove_base(bm, CUT[body])
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    obj = bpy.data.objects.new(body, mesh)
    bpy.context.collection.objects.link(obj)

    out = STAGES / "01_character" / "output" / body / "body.glb"
    out.parent.mkdir(parents=True, exist_ok=True)
    if picture:
        detail_material(mesh, base64.b64decode(picture[1].split(",")[-1]))
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB")
    height = max(v.co.z for v in mesh.vertices)
    print(f"{rel(out)}: {len(mesh.vertices)} points, {len(mesh.polygons)} triangles, "
          f"{height:.2f} m tall, {open_edges} open edges, {out.stat().st_size / 1e6:.1f} MB")


main()
