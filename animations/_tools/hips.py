"""Pose correction for the sculpted running shorts on David and Hercules.

The shorts and thighs share a surface. Work from the rest mesh in pelvis
space, then mix the result into the evaluated mesh below the rib cage.
Distances are metres after stand() scales both statues to the same height.
"""
import bpy
import numpy as np


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def soft(x, width):
    """Smooth positive part, also used to ease into a pad."""
    return width * np.logaddexp(0, x / width)


def bend(points, turn, angle, radius):
    """One half of the shorts, with the lateral axis pointing outwards."""
    x, y, z = points.T
    front, down = -y, -z
    c, a = np.cos(angle / 2), np.sin(angle / 2)

    # Take up the slack in the flared hem around the thigh. Leave the
    # elastic and the bare leg alone. The front and back have different cuts.
    tension = ease((angle - .20) / 1.10)
    cuff = ease((down - .040) / .111) * (1 - ease((down - .171) / .045))
    front = front * (1 - .063 * tension * cuff)
    hem = ease((down - .057) / .064) * (1 - ease((down - .158) / .042))
    front -= .65 * tension * hem * (soft(front - .083, .010) - soft(-front - .095, .010))

    # In the plane halfway between trunk and thigh, their shafts turn by
    # opposite half angles. Keep the rows of cloth in order at the crease.
    # A sharp cutoff in this lower bound would flip the hem in a deep squat.
    slope = np.tanh(down / .075)
    factor = c - a * front * np.divide(slope, down, out=np.full_like(down, 1 / .075), where=abs(down) > 1e-7)
    minimum = .33 / np.sqrt(1 + (down / .25)**2)
    along = down * (minimum + soft(factor - minimum, 1 / 15))
    depth = a * down * slope + front * (c + (1 - c) / np.cosh(down / .075))
    forward = a * along + c * depth
    lower = c * along - a * depth

    # The remaining rotation spreads and turns the thighs. Fade it out
    # towards the waistband and share the centre seam between both legs.
    ca, sa = np.cos(angle), np.sin(angle)
    spread = turn @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    local = np.column_stack((np.abs(x) - radius, -forward, -lower))
    change = ease((down + .050) / .180)[:, None] * (local @ (spread - np.eye(3)).T)
    side = np.tanh(x / np.maximum(.012, .095 - .36 * down))
    return np.column_stack((x + side * change[:, 0], -forward + change[:, 1], -lower + change[:, 2]))


def contact(points, pads, center):
    """Compress the fabric against nearby horizontal seats and upright pads."""
    x, y, z = points.T
    for (cx, front, height), (width, depth, thick) in pads:
        if width < .20 or abs(center[0] - cx) > width / 2:
            continue
        if depth >= .20 and thick < .16:
            top = height + thick / 2
            if abs(center[1] - front) < depth / 2 and .05 < center[2] - top < .19:
                cover = ease((width / 2 + .048 - abs(x - cx)) / .048)
                cover *= ease((depth / 2 + .085 - abs(y - front)) / .085)
                z += cover * soft(top - z, .012)
        elif thick >= .18 and depth < .12:
            face = front - depth / 2
            if .045 < face - center[1] < .18 and abs(height - center[2]) < thick:
                # Start yielding before the lower edge. Fading inside the
                # pad lets the waistband poke through its bottom corner.
                cover = ease((thick / 2 + .085 - abs(z - height)) / .078)
                y -= cover * soft(y - face, .018)


def modifier(m):
    """Blend only the hip region after skinning. Never write rest positions."""
    m.data.attributes.new("HipPosition", "FLOAT_VECTOR", "POINT")
    m.data.attributes.new("HipBlend", "FLOAT", "POINT")
    tree = bpy.data.node_groups.new("Hip skin", "GeometryNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    node, link = tree.nodes.new, tree.links.new
    put = node("GeometryNodeSetPosition")
    mix = node("ShaderNodeMix")
    mix.data_type = "VECTOR"
    link(node("NodeGroupInput").outputs[0], put.inputs["Geometry"])
    link(put.outputs[0], node("NodeGroupOutput").inputs[0])
    for name, kind, socket in (("HipPosition", "FLOAT_VECTOR", 5), ("HipBlend", "FLOAT", 0)):
        get = node("GeometryNodeInputNamedAttribute")
        get.data_type = kind
        get.inputs["Name"].default_value = name
        link(get.outputs[0], mix.inputs[socket])
    link(node("GeometryNodeInputPosition").outputs[0], mix.inputs[4])
    link(mix.outputs[1], put.inputs["Position"])
    m.modifiers.new("Hip skin", "NODES").node_group = tree


class Hips:
    def __init__(self, rig, meshes, equipment):
        self.rig, self.meshes = rig, meshes
        self.parts = None
        self.pads = []
        for item in equipment:
            if item["type"] == "box" and not any(item.get("turn", [])):
                x, y, z = item["center"]
                sx, sy, sz = item["size"]
                self.pads.append(((x, -z, y), (sx, sz, sy)))

    def prepare(self):
        rig = self.rig
        origin = np.array((rig.rest_head["LeftUpLeg"] + rig.rest_head["RightUpLeg"]) / 2)
        self.radius = rig.rest_head["LeftUpLeg"].x - origin[0]
        self.parts = []
        names = ("Hips", "Spine", "Spine1", "Spine2", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg")
        bones = {rig.bones[n].name for n in names if n in rig.bones}
        for m in self.meshes:
            world = np.array(m.matrix_world)
            co = np.empty((len(m.data.vertices), 3), np.float32)
            m.data.vertices.foreach_get("co", co.ravel())
            p = co @ world[:3, :3].T + world[:3, 3] - origin
            z = p[:, 2]
            # The back of a seated waistband touches the upright cushion.
            # Carry the blend past the top of that cushion on the back only.
            top = .176
            if any(depth < .12 and height >= .18 for _, (_, depth, height) in self.pads):
                top += .072 * ease((p[:, 1] - .010) / .048) * ease((.138 - abs(p[:, 0])) / .047)
            weights = ease((z + .285) / .072) * (1 - ease((z - top) / .067))
            groups = {g.index for g in m.vertex_groups if g.name in bones}
            for i in np.flatnonzero(weights):
                total = sum(g.weight for g in m.data.vertices[int(i)].groups if g.group in groups)
                weights[i] *= ease((total - .48) / .4)
            ids = np.flatnonzero(weights)
            if len(ids):
                modifier(m)
                self.parts.append((m, ids, p[ids], co, weights, np.linalg.inv(world)))

    def follow(self):
        rig = self.rig

        def rotation(name):
            return np.array(rig.turned(name) @ rig.stance[name].to_matrix())

        pelvis = rotation("Hips")
        mirror = np.diag([-1., 1., 1.])
        legs = [pelvis.T @ rotation("LeftUpLeg"), mirror @ pelvis.T @ rotation("RightUpLeg") @ mirror]
        angles = [np.arctan2(-r[2, 1], r[2, 2]) for r in legs]
        strength = ease((min(angles) + .018) / .151)
        # No new modifier, attributes or mesh updates on standing exercises.
        if self.parts is None:
            if not strength:
                return
            self.prepare()

        center = np.array((rig.head("LeftUpLeg") + rig.head("RightUpLeg")) / 2)
        for m, ids, p, co, weights, inv in self.parts:
            if strength:
                left = bend(p, legs[0], angles[0], self.radius)
                right = bend(p @ mirror, legs[1], angles[1], self.radius) @ mirror
                target = right + (left - right) * ease(.5 + p[:, :1] / .08)
                target = target @ pelvis.T + center
                contact(target, self.pads, center)
                co[ids] = target @ inv[:3, :3].T + inv[:3, 3]
                m.data.attributes["HipPosition"].data.foreach_set("vector", co.ravel())
            m.data.attributes["HipBlend"].data.foreach_set("value", (weights * strength).astype(np.float32))
            m.data.update()
        bpy.context.view_layer.update()

