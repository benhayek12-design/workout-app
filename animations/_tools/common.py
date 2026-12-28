"""Shared helpers for the Blender scripts. Not run on its own."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent              # animations/
REPO = ROOT.parent              # workout-app/
STAGES = ROOT / "stages"
BODY_FILES = {"david": "mesh.js", "muscle": "mesh-muscle.js",
              "female": "mesh-female.js", "gym_girl": "mesh-gym-girl.js"}

# App axes: x = the character's left, y = up, z = front. Blender: x = left, z = up, -y = front.
A2B = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))


def args():
    """Arguments after `--` when Blender runs the script, or all of them in plain Python."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]


def option(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def rel(path):
    try:
        return Path(path).resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


def empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def to_blender(v):
    return A2B @ Vector(v)


def rotation(degrees):
    """[x, y, z] degrees about the app axes, as a Blender rotation matrix."""
    r = Euler([math.radians(d) for d in degrees], "XYZ").to_matrix()
    return A2B @ r @ A2B.inverted()


def short(name):
    """mixamorig:LeftArm -> LeftArm"""
    return name.split(":")[-1].replace("mixamorig", "")


def load_model(path):
    """Import a GLB or FBX. Returns (armature or None, [meshes])."""
    path = Path(path)
    before = set(bpy.data.objects)
    if path.suffix.lower() == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path))
    else:
        bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next((o for o in new if o.type == "ARMATURE"), None)
    meshes = [o for o in new if o.type == "MESH"]
    if arm:  # keep what the bones move. Drop loose parts, such as the ball Blender draws bones with
        for o in [o for o in meshes if not any(m.type == "ARMATURE" for m in o.modifiers)]:
            meshes.remove(o)
            o.hide_render = True
    return arm, meshes


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def remove_base(bm, cut):
    """Cut off everything below `cut`, keep the figure, close the soles and stand it on the floor."""
    import bmesh
    if cut is not None:
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, cut), plane_no=(0, 0, 1), clear_inner=True)
    # Keep the piece that holds the highest point. The base and loose bits go.
    top = max(bm.verts, key=lambda v: v.co.z)
    keep, todo = {top}, [top]
    while todo:
        for e in todo.pop().link_edges:
            for v in e.verts:
                if v not in keep:
                    keep.add(v)
                    todo.append(v)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context="VERTS")
    if cut is not None:  # close the soles
        left = {e for e in bm.edges if e.is_boundary}
        while left:
            rim, todo = set(), [left.pop()]
            while todo:
                e = todo.pop()
                rim.add(e)
                near = {x for v in e.verts for x in v.link_edges} & left
                left -= near
                todo += near
            spots = {v for e in rim for v in e.verts}
            middle = bm.verts.new(sum((v.co for v in spots), Vector()) / len(spots))
            for e in rim:
                bm.faces.new((*e.verts, middle))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    floor = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= floor
