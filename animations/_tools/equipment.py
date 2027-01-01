"""Dumbbells, bars, cables, ropes, benches and machines, and how they follow the hands.

One type more: add it in add_equipment(), and write its fields in _shared/motion-format.md.
"""
import sys

from common import *  # noqa: F403


def material(name, color, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def bar(parts, mat, bevel=0.004):
    """parts: [(center along the bar, length, radius)]. The bar runs along local z."""
    root = bpy.data.objects.new("equipment", None)
    bpy.context.collection.objects.link(root)
    for at, length, radius in parts:
        bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=length, location=(0, 0, at), vertices=64)
        o = bpy.context.object
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments = min(bevel, radius / 3), 3
        o.data.shade_smooth()
        o.data.materials.append(mat)
        o["long"] = radius if length > 0.5 else 0.0  # measure.py adds points along its middle, this far under its surface
        o.parent = root
    return root


def add_equipment(items, rig):
    """Returns a function that puts everything in place for the current pose."""
    iron = material("iron", (0.045, 0.048, 0.052), 0.38, 0.6)
    pad = material("pad", (0.035, 0.037, 0.04), 0.55)
    moving, still = [], []
    for item in items:
        kind = item["type"]
        if kind == "dumbbell":
            r, both = item.get("plate", 0.05), item["hand"] == "Both"
            obj = bar([(0, 0.1, 0.015), (0.07, 0.04, r), (-0.07, 0.04, r)] if both
                      else [(0, 0.15, 0.015), (0.095, 0.05, r), (-0.095, 0.05, r)], iron)
            if both:  # upright, with the open palms under the top plate

                def place(obj=obj):
                    obj.location = rig.plate - Vector((0, 0, 0.05))
                moving.append((obj, place))
                continue
            axis = (rig.hands[item["hand"]]["axis"] if item["hand"] in rig.hands and "along" not in item
                    else to_blender(item.get("along", [0, 0, 1])).normalized())
            offset = to_blender(item.get("offset", [0, 0, 0]))

            def place(obj=obj, side=item["hand"], axis=axis, offset=offset):
                at, turned = rig.grip(side)
                obj.rotation_mode = "QUATERNION"
                obj.rotation_quaternion = (turned @ axis).to_track_quat("Z", "Y")
                obj.location = at + turned @ offset
        elif kind == "barbell":
            r = item.get("plate", 0.17)
            obj = bar([(0, 1.7, 0.013), (0.66, 0.05, r), (-0.66, 0.05, r), (0.715, 0.03, r * .7),
                       (-0.715, 0.03, r * .7)], iron)
            offset = to_blender(item.get("offset", [0, 0, 0]))

            def place(obj=obj, offset=offset, on=item.get("on")):
                obj.rotation_mode = "QUATERNION"
                if on:  # resting on the body: "Neck" for a back squat, "Hips" for a hip thrust
                    obj.location, turned = rig.carried(on, offset)
                    obj.rotation_quaternion = (turned @ Vector((1, 0, 0))).to_track_quat("Z", "Y")
                    return
                left, right = rig.grip("Left")[0], rig.grip("Right")[0]
                obj.rotation_quaternion = (left - right).to_track_quat("Z", "Y")
                obj.location = (left + right) / 2 + offset
        elif kind == "cable":  # a thin line from a fixed point to one hand, or to the middle of both
            start = to_blender(item["from"])
            bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=1, vertices=16)
            line = bpy.context.object
            line.data.materials.append(iron)
            obj = bpy.data.objects.new("equipment", None)
            bpy.context.collection.objects.link(obj)
            line.parent = obj
            line["cable"] = True

            ropes = []
            for _ in range(2 if item.get("handle") == "rope" else 0):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=1, vertices=24)
                bpy.context.object.data.materials.append(iron)
                bpy.context.object.data.shade_smooth()
                ropes.append(bpy.context.object)

            def place(obj=obj, start=start, hand=item.get("hand", "Both"), ropes=ropes):
                ends = [rig.grip(x)[0] for x in (("Left", "Right") if hand == "Both" else (hand,))]
                end = sum(ends, Vector()) / len(ends)
                if ropes:  # the rope splits just above the hands and runs down through each grip
                    split = end + (start - end).normalized() * 0.16
                    for rope, spot, side in zip(ropes, ends, ("Left", "Right")):
                        far = spot + (spot - split).normalized() * 0.06
                        rope.rotation_mode = "QUATERNION"
                        rope.rotation_quaternion = (far - split).to_track_quat("Z", "Y")
                        rope.location = (split + far) / 2
                        rope.scale = (1, 1, (far - split).length)
                    end = split
                obj.rotation_mode = "QUATERNION"
                obj.rotation_quaternion = (end - start).to_track_quat("Z", "Y")
                obj.location = (start + end) / 2
                obj.scale = (1, 1, (end - start).length)
        elif kind == "bar":  # a fixed bar across, for pull-ups or a cable handle that does not move
            obj = bar([(0, item.get("length", 1.3), 0.016)], iron)
            obj.rotation_euler = to_blender([1, 0, 0]).to_track_quat("Z", "Y").to_euler()
            obj.location = to_blender(item["center"])
            still.extend(obj.children)
            continue
        elif kind == "model":  # a machine as a GLB beside motion.json, already the right size and place
            _, found = load_model(Path(item["folder"]) / item["file"])
            for obj in found:
                obj.data.materials.clear()
                obj.data.materials.append(iron)
                still.append(obj)
            continue
        elif kind == "box":  # a bench, a step or a pad: size and center in app axes
            x, y, z = item["size"]
            bpy.ops.mesh.primitive_cube_add(size=1, location=to_blender(item["center"]))
            obj = bpy.context.object
            obj.scale = (x, z, y)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            b = obj.modifiers.new("Bevel", "BEVEL")
            b.width, b.segments = 0.015, 4
            obj.data.materials.append(pad)
            obj.rotation_euler = rotation(item.get("turn", [0, 0, 0])).to_euler()
            obj["rest"] = bool(item.get("rest"))
            still.append(obj)
            continue
        else:
            sys.exit(f"Unknown equipment '{kind}'. See _shared/motion-format.md, or add it in equipment.py.")
        obj["hand"] = item.get("hand", "Both")
        moving.append((obj, place))

    def update():
        for _, place in moving:
            place()
        bpy.context.view_layer.update()

    solids = still + [c for obj, _ in moving for c in obj.children]
    return update, solids
