#!/usr/bin/env python3
"""The free rig: put bones in body.glb with Blender, from the joint list in _shared/joints/<body>.json.

    python _tools/rig_body.py muscle

Reads stages/01_character/output/<body>/body.glb. Writes rigged.glb beside it.
Skip this when the rig comes from Meshy or Mixamo. Save theirs as rigged.glb instead.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F403
from armpits import open_armpits  # noqa: E402
import bmesh  # noqa: E402

# bone: (parent, where it ends)
BONES = {
    "Hips": (None, "Spine"), "Spine": ("Hips", "Spine1"), "Spine1": ("Spine", "Spine2"),
    "Spine2": ("Spine1", "Neck"), "Neck": ("Spine2", "Head"), "Head": ("Neck", "HeadTop"),
}
for side in ("Left", "Right"):
    BONES |= {
        side + "Shoulder": ("Spine2", side + "Arm"), side + "Arm": (side + "Shoulder", side + "ForeArm"),
        side + "ForeArm": (side + "Arm", side + "Hand"), side + "Hand": (side + "ForeArm", side + "Fingers"),
        side + "Fingers": (side + "Hand", side + "FingersEnd"),
        side + "UpLeg": ("Hips", side + "Leg"), side + "Leg": (side + "UpLeg", side + "Foot"),
        side + "Foot": (side + "Leg", side + "ToeBase"), side + "ToeBase": (side + "Foot", side + "ToeEnd"),
    }


def hand_weights(mesh, joints, hand, side):
    """Give the fingers and the thumb their own points. Automatic weights are too rough for a hand."""
    flip = 1 if side == "Left" else -1
    at = lambda p: to_blender((p[0] * flip, p[1], p[2]))
    wrist = to_blender(joints[side + "Hand"])
    lines = []  # (start, end, bone)
    for k in (0, 1 / 3, 2 / 3, 1):  # four fingers, from the first to the little one
        f = [at(a).lerp(at(b), k) for a, b in zip(hand["index"], hand["pinky"])]
        if 0 < k < 1:  # the middle ones are longer
            f[3] = f[3] + (f[3] - f[2]) * 0.4
        lines.append((wrist, f[0], "Hand"))
        lines += [(f[i], f[i + 1], ("Fingers", "Fingers2", "Fingers3")[i]) for i in range(3)]
    t = [at(p) for p in hand["thumb"]]
    lines += [(wrist, t[0], "Hand"), (t[0], t[1], "Thumb"), (t[1], t[2], "Thumb2")]
    names = ("Hand", "Fingers", "Fingers2", "Fingers3", "Thumb", "Thumb2")
    out = (at(hand["index"][0]).lerp(at(hand["pinky"][0]), .5) - wrist).normalized()

    def nearest(p):
        best = None
        for a, b, n in lines:
            d = b - a
            k = min(max((p - a).dot(d) / d.length_squared, 0), 1)
            far = (p - a - d * k).length
            if best is None or far < best[0]:
                best = (far, n)
        return best

    mine = {}
    for v in mesh.data.vertices:
        if (v.co - wrist).dot(out) > 0.012 and (v.co - wrist).length < 0.25:
            far, n = nearest(v.co)
            if far < 0.035:
                mine[v.index] = {n: 1.0}
    near = {i: [] for i in mine}
    for e in mesh.data.edges:
        a, b = e.vertices
        if a in near and b in near:
            near[a].append(b)
            near[b].append(a)
    for _ in range(5):  # soften the borders so the skin bends instead of tearing
        new = {}
        for i, w in mine.items():
            if not near[i]:
                new[i] = w
                continue
            new[i] = {n: w.get(n, 0) / 2 + sum(mine[j].get(n, 0) for j in near[i]) / len(near[i]) / 2 for n in names}
        mine = new
    ids = list(mine)
    for g in mesh.vertex_groups:
        g.remove(ids)
    for i, w in mine.items():
        for n, x in w.items():
            if x > 0.01:
                mesh.vertex_groups[side + n].add([i], x, "REPLACE")


def select(active, *others):
    bpy.ops.object.select_all(action="DESELECT")
    for o in (active, *others):
        o.select_set(True)
    bpy.context.view_layer.objects.active = active


def keep_biggest_piece(mesh):
    """Loose bits and hidden inner shells stop the automatic weights."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    left, pieces = set(bm.verts), []
    while left:
        piece, todo = [], [left.pop()]
        while todo:
            v = todo.pop()
            piece.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o in left:
                    left.discard(o)
                    todo.append(o)
        pieces.append(piece)
    pieces.sort(key=len, reverse=True)
    bmesh.ops.delete(bm, geom=[v for p in pieces[1:] for v in p], context="VERTS")
    bm.to_mesh(mesh)
    bm.free()


def main():
    argv = args()
    if not argv or argv[0] not in BODY_FILES:
        sys.exit("Name one body: " + ", ".join(BODY_FILES))
    body = argv[0]
    info = read_json(ROOT / "_shared" / "joints" / f"{body}.json")
    if "hand" in info:  # measured fingers and thumb, so the hand can close on a handle
        for side in ("Left", "Right"):
            BONES.update({side + "Fingers": (side + "Hand", side + "Fingers2"),
                          side + "Fingers2": (side + "Fingers", side + "Fingers3"),
                          side + "Fingers3": (side + "Fingers2", side + "FingersEnd"),
                          side + "Thumb": (side + "Hand", side + "Thumb2"),
                          side + "Thumb2": (side + "Thumb", side + "ThumbEnd")})
    folder = STAGES / "01_character" / "output" / body
    joints = {k: v for k, v in info.items() if isinstance(v, list)}
    for k in [k for k in joints if k.startswith("Left")]:
        x, y, z = joints[k]
        joints.setdefault("Right" + k[4:], [-x, y, z])

    empty_scene()
    _, meshes = load_model(folder / "body.glb")
    mesh = meshes[0]
    arm = bpy.data.objects.new("Rig", bpy.data.armatures.new("Rig"))
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (parent, end) in BONES.items():
        b = arm.data.edit_bones.new(name)
        b.head, b.tail = to_blender(joints[name]), to_blender(joints[end])
        if parent:
            b.parent = arm.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")

    # The carved surface is too fine for Blender's automatic weights.
    # Weight a smooth copy first, then pass the weights to the real surface.
    # One bad triangle in the copy can stop the weights, so try a few sizes.
    for size in (0.008, 0.010, 0.006, 0.012):
        copy = mesh.copy()
        copy.data = mesh.data.copy()
        bpy.context.collection.objects.link(copy)
        select(copy)
        m = copy.modifiers.new("Remesh", "REMESH")
        m.mode, m.voxel_size = "VOXEL", size
        bpy.ops.object.modifier_apply(modifier=m.name)
        keep_biggest_piece(copy.data)
        select(arm, copy)
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        if all(v.groups for v in copy.data.vertices):
            break
        bpy.data.objects.remove(copy)
    else:
        sys.exit("Fail: Blender could not attach the body to the bones. Check that every joint in the list "
                 "is inside the body, or use the Meshy rig. rigged.glb was not written.")

    for g in copy.vertex_groups:
        mesh.vertex_groups.new(name=g.name)
    select(mesh)
    t = mesh.modifiers.new("Weights", "DATA_TRANSFER")
    t.object = copy
    t.use_vert_data, t.data_types_verts = True, {"VGROUP_WEIGHTS"}
    t.vert_mapping = "POLYINTERP_NEAREST"
    bpy.ops.object.modifier_apply(modifier=t.name)
    bpy.data.objects.remove(copy)
    for side in ("Left", "Right"):  # everything below the ankle follows the foot, so the heel stays down
        ankle = to_blender(joints[side + "Foot"])
        down = (ankle - to_blender(joints[side + "Leg"])).normalized()
        leg, foot = mesh.vertex_groups[side + "Leg"], mesh.vertex_groups[side + "Foot"]
        for v in mesh.data.vertices:
            w = next((g.weight for g in v.groups if g.group == leg.index), 0)
            k = min(max(((v.co - ankle).dot(down) + 0.045) / 0.075, 0), 1)
            if w and k:
                leg.add([v.index], w * (1 - k), "REPLACE")
                foot.add([v.index], w * k, "ADD")
    if "hand" in info:
        for side in ("Left", "Right"):
            hand_weights(mesh, joints, info["hand"], side)
    open_armpits(mesh, {k: to_blender(v) for k, v in joints.items() if len(v) == 3 and k.startswith(("Left", "Right"))})
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    mesh.parent = arm
    mesh.modifiers.new("Armature", "ARMATURE").object = arm
    loose = sum(1 for v in mesh.data.vertices if sum(g.weight for g in v.groups) < 0.5)

    if loose:
        sys.exit(f"Fail: {loose} points follow no bone. Check that every joint in the list is inside the body, "
                 "or use the Meshy rig. rigged.glb was not written.")
    out = folder / "rigged.glb"
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB")
    print(f"{rel(out)}: {len(BONES)} bones, every point follows a bone")


main()
