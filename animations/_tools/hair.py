"""Hair that hangs free, such as Luna's ponytail. The statue froze it in a swing to one side, where an arm may have to go.
A pose that names "Hair" turns it around its hair tie, like a bone. Professionals give a ponytail its own bones too.

It needs "Hair" (the tie) and "HairEnd" (the tip) in _shared/joints/<body>.json. Athena has none, because her ponytail
grows into her back.
"""
import sys

import bpy
import numpy as np

from common import short, to_blender

TIE, SOFT = 0.03, 0.06  # in meters. This close to the tie the hair belongs to the head. Then it slowly follows its bone


def add_bone(arm, meshes, joints):
    """Before Rig(...) is made. The hair is all skin that hangs together with the tip and does not pass the tie."""
    if "HairEnd" not in joints:
        sys.exit("This character has no hair that can turn. Take \"Hair\" out of its poses in motion.json.")
    bone = next(b for b in arm.data.bones if short(b.name) == "Head")
    head, its_name = arm.matrix_world @ bone.head_local, bone.name  # Blender makes new bones below, so bone is gone after that
    tie, tip = (head + to_blender([a - b for a, b in zip(joints[k], joints["Head"])]) for k in ("Hair", "HairEnd"))
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    new, into = arm.data.edit_bones.new("Hair"), arm.matrix_world.inverted()
    new.head, new.tail, new.parent = into @ tie, into @ tip, arm.data.edit_bones[its_name]
    bpy.ops.object.mode_set(mode="OBJECT")
    for m in meshes:
        if its_name not in m.vertex_groups:
            continue  # this piece has no head, so it has no hair
        spots = np.array([m.matrix_world @ v.co for v in m.data.vertices])
        _, same = np.unique(spots.round(5), axis=0, return_inverse=True)  # the texture cuts the skin. Two points on one spot are one
        same = same.ravel()
        a, b = same[np.array([e.vertices for e in m.data.edges])].T
        far = np.zeros(same.max() + 1)
        far[same] = np.linalg.norm(spots - np.array(tie), axis=1)
        hair = np.zeros(len(far), bool)
        hair[same[np.linalg.norm(spots - np.array(tip), axis=1).argmin()]] = True
        while True:
            more = hair.copy()
            more[b[hair[a]]] = more[a[hair[b]]] = True
            more &= far > TIE
            if np.array_equal(more, hair):
                break
            hair = more
        if hair.mean() > .15:
            sys.exit("The hair of this character grows into its body, so it cannot turn.")
        x = np.clip((far - TIE) / SOFT, 0, 1) * hair
        part, group = (x * x * (3 - 2 * x))[same], m.vertex_groups.new(name="Hair")
        for i in np.flatnonzero(part):
            for g in m.data.vertices[int(i)].groups:
                g.weight *= 1 - part[i]
            group.add([int(i)], float(part[i]), "REPLACE")
