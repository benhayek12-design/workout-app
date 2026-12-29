"""Raised arms. One arm bone turns the whole shoulder like a tube, so an arm that goes straight up looks broken.
This adds small helper bones between the shoulder and the arm. The skin then turns in steps, and the twist of the
arm is spread from the shoulder to the elbow."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector

STEPS, ROLLS = 4, 3
START = 0.3          # how much of the twist the shoulder takes itself. The upper arm takes the rest
CAP = (0.05, 0.08)   # the helper bones begin this far above the joint, and are full this much lower (parts of the arm)
WEB = (0.02, 0.15)   # the same, for the skin of the armpit
SMOOTH, FADE = 25, 0.35  # how much the shoulder is smoothed, and how far down the arm
CREASE, REACH = 20, 5    # how much the armpit is leveled, and how many points past it


def ease(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def names(side):
    return [f"{side}ArmStep{i}" for i in range(1, STEPS + 1)] + [f"{side}ArmRoll{i}" for i in range(1, ROLLS)]


def low_names(side):
    return [f"{side}ForeArmRoll{i}" for i in range(2)]


def join(m):
    """A GLB cuts the skin along the edges of its texture. Join it again, or the smoothing pulls it apart.
    The cut in the armpit stays open: there, the two sides follow different bones."""
    bm = bmesh.new()
    bm.from_mesh(m.data)
    layer = bm.verts.layers.deform.verify()
    seen, same = {}, {}
    for v in bm.verts:
        w = dict(v[layer].items())
        for o, u in seen.setdefault(tuple(round(c, 5) for c in v.co), []):
            if sum(abs(w.get(k, 0) - u.get(k, 0)) for k in w.keys() | u.keys()) < 0.1:
                same[v] = o
                break
        else:
            seen[tuple(round(c, 5) for c in v.co)].append((v, w))
    bmesh.ops.weld_verts(bm, targetmap=same)
    bm.to_mesh(m.data)
    bm.free()


def add_bones(arm, meshes, short):
    real = {short(b.name): b.name for b in arm.data.bones}
    spots = {}
    for side in ("Left", "Right"):
        a, b = (arm.matrix_world @ arm.data.bones[real[side + n]].head_local for n in ("Arm", "ForeArm"))
        c = arm.matrix_world @ arm.data.bones[real[side + "Hand"]].head_local
        spots[side] = (a, b - a, b, c - b)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for side in spots:
        old = arm.data.edit_bones[real[side + "Arm"]]
        for n in names(side):
            new = arm.data.edit_bones.new(n)
            new.head, new.tail, new.roll, new.parent = old.head, old.tail, old.roll, old.parent
        old = arm.data.edit_bones[real[side + "ForeArm"]]
        for n in low_names(side):
            new = arm.data.edit_bones.new(n)
            new.head, new.tail, new.roll, new.parent = old.head, old.tail, old.roll, old.parent
    bpy.ops.object.mode_set(mode="OBJECT")
    for m in meshes:
        old = m.data.attributes.get("custom_normal")  # the file's own light directions. They do not fit raised arms
        if old:
            m.data.attributes.remove(old)
        join(m)
        crease = m.vertex_groups.new(name="Crease")
        web, level = np.zeros(len(m.data.vertices)), np.zeros(len(m.data.vertices))
        soft = m.vertex_groups.new(name="SoftShoulder")
        for side, (joint, way, elbow, low) in spots.items():
            group = m.vertex_groups.get(real[side + "Arm"])
            if not group:
                continue
            fore = m.vertex_groups[real[side + "ForeArm"]]
            rolls = [m.vertex_groups.new(name=n) for n in low_names(side)]
            for v in m.data.vertices:
                w = next((g.weight for g in v.groups if g.group == fore.index), 0)
                if w > 0:
                    x = ease(((m.matrix_world @ v.co - elbow).dot(low) / low.length_squared - 0.05) / 0.85) * 2
                    parts = [max(1 - abs(x - k), 0) * w for k in range(3)]
                    for group_, part in zip((*rolls, fore), parts):
                        group_.add([v.index], part, "REPLACE")
            new = [m.vertex_groups.new(name=n) for n in names(side)]
            long = way.length
            below = {g.index for g in m.vertex_groups if any(x in g.name for x in ("ForeArm", "Hand", "Finger", "Thumb"))}
            for v in m.data.vertices:
                held = {g.group: g.weight for g in v.groups if g.weight > 0 and g.group not in below}
                w = held.get(group.index, 0)
                if w <= 0:
                    continue
                total = sum(held.values())
                d = (m.matrix_world @ v.co - joint).dot(way) / long
                s = w / total * ease((d + CAP[0]) / CAP[1])
                x = s * STEPS
                level[v.index] = min(20 * w / total * (1 - w / total), 1)
                web[v.index] = min(6 * s * (1 - s), 1) * (1 - ease((d / long - 0.4) / 0.15))
                rest = max(1 - x, 0)
                share = {}
                for k in range(1, STEPS + 1):
                    share[k] = max(1 - abs(x - k), 0)
                full = share.pop(STEPS)
                # In the armpit the skin does not swing round in steps. It stretches straight from the chest to the arm.
                off = m.matrix_world @ v.co - joint - way * d / long
                inner = -off.x * (1 if side == "Left" else -1)
                chord = ease((d / long - WEB[0]) / WEB[1]) * ease((inner + 0.01) / 0.03)
                rest += (1 - s - rest) * chord
                full += (s - full) * chord
                share = {k: part * (1 - chord) for k, part in share.items()}
                soft.add([v.index], ease(s * 3) * (1 - ease((d / long - FADE) / 0.3)) * (1 - chord), "REPLACE")
                roll = ease((d / long - 0.1) / 0.8) * ROLLS
                other = total - w
                if other <= 1e-6:  # this point belongs to the arm only, so the rest goes to the first step
                    share[1] += rest
                    rest = 0
                for g in held:
                    if g != group.index:
                        m.vertex_groups[g].add([v.index], held[g] / other * rest * total if other > 1e-6 else 0, "REPLACE")
                for k in range(1, STEPS):
                    if share[k] > 0:
                        new[k - 1].add([v.index], share[k] * total, "REPLACE")
                rolls = [max(1 - abs(roll - k), 0) * full * total for k in range(ROLLS + 1)]
                for k in range(ROLLS):
                    if rolls[k] > 0:
                        new[STEPS - 1 + k].add([v.index], rolls[k], "REPLACE")
                group.add([v.index], rolls[ROLLS], "REPLACE")
        mod = m.modifiers.new("soft", "CORRECTIVE_SMOOTH")
        mod.iterations, mod.vertex_group, mod.smooth_type, mod.factor = SMOOTH, soft.name, "LENGTH_WEIGHTED", 0.5
        mod.rest_source = "ORCO"
        a, b = np.array([e.vertices for e in m.data.edges]).T
        for _ in range(REACH):
            wide = web.copy()
            np.maximum.at(wide, a, web[b] * 0.93)
            np.maximum.at(wide, b, web[a] * 0.93)
            web = wide
            wide = level.copy()
            np.maximum.at(wide, a, level[b] * 0.93)
            np.maximum.at(wide, b, level[a] * 0.93)
            level = wide
        # The skin is level here now, so the picture with fine detail does not fit it any more. marble() fades it out.
        m.data.attributes.new("Level", "FLOAT", "POINT").data.foreach_set("value", np.maximum(level, web).astype(np.float32))
        for i in np.flatnonzero(web > 0.02):
            crease.add([int(i)], float(web[i]), "REPLACE")
        mod = m.modifiers.new("flat", "SMOOTH")
        mod.iterations, mod.vertex_group, mod.factor = CREASE, crease.name, 0.5


def turns(rig, given):
    """The turns of the helper bones, from the turn of the whole arm."""
    out = {}
    for side, sign in (("Left", 1), ("Right", -1)):
        q = given.get(side + "Arm", Quaternion()).normalized()
        u = (rig.stance[side + "Arm"] @ (rig.rest_head[side + "ForeArm"] - rig.rest_head[side + "Arm"])).normalized()
        swing = u.rotation_difference(q @ u)
        t = swing.inverted() @ q
        twist = math.degrees(2 * math.atan2(Vector((t.x, t.y, t.z)).dot(u), t.w)) * sign
        while twist > 90:
            twist -= 360
        while twist <= -270:
            twist += 360
        twist = math.radians(twist * sign)
        root = swing @ Quaternion(u, twist * START)
        axis, angle = root.to_axis_angle()
        if axis.dot(Vector((-1, -sign, 0)).normalized()) < 0 and angle > 1.5:  # forward and out, never behind the back
            axis, angle = -axis, 2 * math.pi - angle
        for k in range(1, STEPS + 1):
            out[f"{side}ArmStep{k}"] = Quaternion(axis, angle * k / STEPS)
        for k in range(1, ROLLS):
            out[f"{side}ArmRoll{k}"] = swing @ Quaternion(u, twist * (START + (1 - START) * k / ROLLS))
    return out


def follow(rig):
    """After the hands are placed: the forearm's twist starts at the elbow with nothing and is full at the wrist."""
    for side in ("Left", "Right"):
        q = rig.added[side + "Arm"].inverted() @ rig.added[side + "ForeArm"]
        u = rig.forearm(side)
        swing = u.rotation_difference(q @ u)
        t = swing.inverted() @ q
        twist = 2 * math.atan2(Vector((t.x, t.y, t.z)).dot(u), t.w)
        twist = (twist + math.pi) % (2 * math.pi) - math.pi
        for k, n in enumerate(low_names(side)):
            rig.turn_bone(n, swing @ Quaternion(u, twist * k / 2))
    bpy.context.view_layer.update()
