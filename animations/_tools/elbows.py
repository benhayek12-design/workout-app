"""Pose-space elbow skin for the built-in rigs. No edits to bones, grips or GLBs.

Work from the rest mesh on every pose. Unbend the two shafts, carry the skin
around their bisector and spread the wrist roll down the forearm. A soft
lower bound on the distance from the fold keeps its two sides in order.
"""
import bpy
import numpy as np
from mathutils import Vector


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rotate(p, axis, angle):
    """Rotate rows of p by different angles around one unit axis."""
    a = np.array(axis)
    c, s = np.cos(angle)[:, None], np.sin(angle)[:, None]
    return c * p + s * np.cross(a, p) + (1 - c) * (p @ a)[:, None] * a


def modifier(m, weights):
    """Mix with the existing modifier stack only on the elbow and forearm."""
    data = m.data
    data.attributes.new("ElbowPosition", "FLOAT_VECTOR", "POINT")
    mask = data.attributes.new("ElbowBlend", "FLOAT", "POINT")
    mask.data.foreach_set("value", weights.astype(np.float32))
    tree = bpy.data.node_groups.new("Elbow skin", "GeometryNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    node, link = tree.nodes.new, tree.links.new
    put = node("GeometryNodeSetPosition")
    mix = node("ShaderNodeMix")
    mix.data_type = "VECTOR"
    link(node("NodeGroupInput").outputs[0], put.inputs["Geometry"])
    link(put.outputs[0], node("NodeGroupOutput").inputs[0])
    for name, kind, socket in (("ElbowPosition", "FLOAT_VECTOR", 5), ("ElbowBlend", "FLOAT", 0)):
        get = node("GeometryNodeInputNamedAttribute")
        get.data_type = kind
        get.inputs["Name"].default_value = name
        link(get.outputs[0], mix.inputs[socket])
    link(node("GeometryNodeInputPosition").outputs[0], mix.inputs[4])
    link(mix.outputs[1], put.inputs["Position"])
    m.modifiers.new("Elbow skin", "NODES").node_group = tree


class Bend:
    def __init__(self, rig, m, side, points, weights):
        self.side = side
        shoulder, elbow, wrist = (rig.rest_head[side + n] for n in ("Arm", "ForeArm", "Hand"))
        u, v = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
        mid = (u + v).normalized()
        # The overhead rig shares the arm weights between roll bones.
        arm = {rig.bones[side + n].name for n in ("Arm", "ForeArm")}
        if hasattr(rig, "raised"):
            arm.update(rig.raised.names(side))
            arm.update(rig.raised.low_names(side))
        groups = {g.index for g in m.vertex_groups if g.name in arm}
        delta = points - np.array(elbow)
        length = (wrist - elbow).length
        near = np.flatnonzero(np.linalg.norm(delta, axis=1) < max(.19, length + .012))
        self.ids = np.array([i for i in near if sum(g.weight for g in m.data.vertices[int(i)].groups
                                                   if g.group in groups) > .5], dtype=int)
        p = delta[self.ids]
        t = p @ np.array(mid)
        q = u.rotation_difference(v)
        self.rest = rotate(p, q.axis, q.angle * (.5 - ease(.5 + t / .12)))
        self.upper = mid.rotation_difference(u)
        self.lower = mid.rotation_difference(v)
        self.mid = mid
        # Distances in metres after stand() sets the common height of 1.71 m.
        # Fade to the original shoulder and wrist modifiers on either end.
        # Raised arms already have shoulder helpers. Keep their twist further
        # down the upper arm and match the forearm roll in raised.add_bones().
        if hasattr(rig, "raised"):
            blend = ease((t + .085) / .060)
            reach = .85 * length
        else:
            blend = ease((t + .113) / .047)
            reach = .115  # original straight-arm surface, only used near extension
        self.relaxed = blend * (1 - ease((t - .10) / .065))
        self.rest_roll = ease((t - .01) / reach)
        self.full = self.relaxed
        self.roll = self.rest_roll
        if not hasattr(rig, "raised"):
            # Continuous twist weights along the straightened forearm.
            # The wrist takes over in the last 7%. Integrate a trapezoid
            # to keep the middle linear and roll gently onto both ends.
            x = np.clip((self.rest @ np.array(mid)) / (.93 * length), 0, 1)
            ramp = .16
            ends = np.maximum(ramp - x, 0)**2 - np.maximum(x - (1 - ramp), 0)**2
            self.roll = (x - ramp / 2 + ends / (2 * ramp)) / (1 - ramp)
            self.full = blend * (1 - ease((x - .81) / .18))
        # Filter strong twists only between the elbow crease and wrist.
        self.shaft = ease((t - .035) / .036) * (1 - ease((t / length - .80) / .13))
        self.weights = weights
        weights[self.ids] = self.full
        self.neighbours(m, p, t, len(points), not hasattr(rig, "raised"))

    def neighbours(self, m, p, t, count, spread):
        # Texture seams may have two vertex indices at one spot. Share their
        # neighbours without welding the mesh or moving the UVs.
        _, pick, self.seams = np.unique(p, axis=0, return_index=True, return_inverse=True)
        self.pick = pick
        index = np.full(count, -1, dtype=int)
        index[self.ids] = self.seams
        edges = np.empty((len(m.data.edges), 2), np.int32)
        m.data.edges.foreach_get("vertices", edges.ravel())
        edges = index[edges]
        edges = edges[(edges >= 0).all(axis=1)]
        i, j = np.unique(np.vstack((edges, edges[:, ::-1])), axis=0).T
        length = np.linalg.norm(p[pick[i]] - p[pick[j]], axis=1)
        w = 1 / np.maximum(length, .001)
        self.i, self.j = i, j
        self.w = w / np.bincount(i, w)[i]
        self.smooth = (.45 * (1 - ease((abs(t[pick]) - .055) / .055)))[:, None]
        self.smooth[np.bincount(i, minlength=len(pick)) == 0] = 0
        self.shaft[pick[np.bincount(i, minlength=len(pick)) < 3]] = 0

        tri = np.empty((len(m.data.loop_triangles), 3), np.int32)
        m.data.loop_triangles.foreach_get("vertices", tri.ravel())
        tri = index[tri]
        tri = tri[(tri >= 0).all(axis=1)]
        self.creases(tri, p[pick])

        # At the handoff to the wrist, a triangle less than 1/80 as
        # high as its base can flip even on a small turn. Relax just
        # its middle vertex as the twist moves down the forearm.
        self.wrist = None
        if spread:
            fade = (t[pick] > .10) & (self.full[pick] > 0) & (self.full[pick] < 1)
            tri = tri[fade[tri].all(axis=1)]
            a, b, c = p[pick[tri]].transpose(1, 0, 2)
            area2 = np.linalg.norm(np.cross(b - a, c - a), axis=1)
            lengths2 = np.column_stack([np.sum(v * v, axis=1) for v in (b - a, c - b, a - c)])
            thin = area2 * 80 < lengths2.max(axis=1)
            if thin.any():
                middle = (lengths2[thin].argmax(axis=1) + 2) % 3
                self.wrist = np.zeros_like(self.smooth)
                self.wrist[tri[thin, middle]] = .85

    def creases(self, triangles, p):
        # Pair triangles on opposite sides of each edge, including UV seams.
        edges = np.concatenate([np.roll(triangles, k, axis=1) for k in range(3)])
        keys = np.sort(edges[:, :2], axis=1) @ np.array([len(p), 1])
        order = keys.argsort()
        pair, = np.where(np.diff(keys[order]) == 0)
        edges = edges[order]
        joints = np.column_stack((edges[pair], edges[pair + 1, 2]))
        a, b, c, d = p[joints].transpose(1, 0, 2)
        span = np.linalg.norm(b - a, axis=1)
        twice_area = np.minimum(np.linalg.norm(np.cross(b - a, c - a), axis=1),
                                np.linalg.norm(np.cross(b - a, d - a), axis=1))
        near = np.linalg.norm((a + b) * .5, axis=1) < .067
        self.pairs = joints[near & (span > .009) & (twice_area < .55 * span**2)]

    def flatten(self, coords, back, strength):
        # Long, narrow triangles can fold inward along their shared diagonal.
        # Correct only concave edges on the back. Leave convex tips alone.
        weight = strength * ease(back[self.pairs].min(axis=1) / .45)
        keep = weight > 0
        edges = self.pairs[keep]
        if not len(edges):
            return
        # Use the area-weighted normal of each pair as a common plane.
        # Move the diagonal and its opposite corners in opposite directions.
        # A small tolerance (~1 degree) keeps normal surface detail.
        for _ in range(8):
            a, b, c, d = coords[edges].transpose(1, 0, 2)
            axis = b - a
            axis /= np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-9)
            ac, ad = c - a, d - a
            n, m = np.cross(axis, ac), np.cross(ad, axis)
            h, k = (np.linalg.norm(v, axis=1) for v in (n, m))
            normal = n + m
            normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
            total = np.maximum(h + k, 1e-9)
            depth = np.maximum(0, (normal * ac).sum(axis=1) - .02 * h * k / total)
            offset = normal * (.6 * weight[keep] * depth)[:, None]
            ratio = (k / total)[:, None]
            np.add.at(coords, edges[:, 0], .5 * offset)
            np.add.at(coords, edges[:, 1], .5 * offset)
            np.add.at(coords, edges[:, 2], -ratio * offset)
            np.add.at(coords, edges[:, 3], (ratio - 1) * offset)

    def relax(self, coords, passes, mask=None):
        if mask is None:
            mask = self.smooth
        for _ in range(passes):
            mean = np.column_stack([np.bincount(self.i, self.w * col[self.j], minlength=len(coords)) for col in coords.T])
            coords += mask * (mean - coords)

    def olecranon(self, coords, s, h, y, c, a):
        """Drape the back of the elbow over the rounded end of the ulna."""
        # a is the sine of half the bend. Keep the relaxed statue intact
        # and bring in the correction gradually between 17 and 71 degrees.
        strength = ease((a - .15) / .43)
        if strength == 0:
            return

        # Measure the back radius in metres across a small patch at the
        # hinge. A weighted average avoids jumps as the bend plane turns.
        w = np.exp(-.5 * ((s / .016)**2 + (y / .014)**2)) * ease(-h / .022)
        r = np.clip(-(h @ w) / max(w.sum(), 1e-8), .026, .065)
        t, back, side = s[self.pick] / r, -h[self.pick] / r, y[self.pick] / r
        mask = strength * ease(back / .90) * (1 - ease((abs(t) - .38) / 1.25))

        # Work in units of r. The centre is fixed in forearm space, .39
        # above the hinge and .64 behind it. Rotate into the bend frame.
        x, z = .64 * a - .39 * c, -.64 * c - .39 * a
        # Let the skin travel with the tip, easing into the triceps and
        # the sides. Only the bone turns rigidly through the whole bend.
        turn = .27 * a * np.exp(-.5 * ((t / .71)**2 + (side / .76)**2))
        sn, cs = np.sin(turn), np.cos(turn)
        u, v = coords[:, 0] / r, coords[:, 1] / r
        p, q = u * cs - v * sn, u * sn + v * cs

        # A rounded cap facing out along (nx, -nz). Limit its width on
        # thick arms. Soft contact leaves the sculpted bump in place and
        # blends the edges without a hard ridge or a cut into the surface.
        width = np.clip(.017 / r, .29, .55)
        nx = .58 * a - .32 * c
        nz = np.sqrt(1 - nx**2)
        tangent = nz * (p - x) + nx * (q - z)
        gap = nz * (q - z) - nx * (p - x) + .51 - .5 * (tangent**2 / width + side**2 / .55)
        cap = .13 * np.logaddexp(0, gap / .13)
        change = np.column_stack((p - u + nx * cap, q - v - nz * cap)) * (mask * r)[:, None]
        # Smooth only the correction, then mask again to protect the fold.
        self.relax(change, 2)
        coords[:, :2] += change * ease(back / .42)[:, None]
        self.flatten(coords, back, strength)

    def follow(self, rig):
        side = self.side
        shoulder, elbow, wrist = (rig.head(side + n) for n in ("Arm", "ForeArm", "Hand"))
        u, v = (elbow - shoulder).normalized(), (wrist - elbow).normalized()
        swing = u.rotation_difference(v)
        upper, lower = (rig.added[side + n] @ rig.stance[side + n] for n in ("Arm", "ForeArm"))
        # Use the final bone rotations, including the grip and bar alignment.
        first = upper @ self.upper
        twist = (swing @ first).inverted() @ lower @ self.lower
        angle = 2 * np.arctan2(Vector((twist.x, twist.y, twist.z)).dot(self.mid), twist.w)
        angle = (angle + np.pi) % (2 * np.pi) - np.pi
        # Preserve the straight arm and ease into full-length twist as
        # the elbow bends. Interpolate angles to avoid losing volume.
        active = ease((np.sin(swing.angle / 2) - .15) / .34)
        roll = self.rest_roll + active * (self.roll - self.rest_roll)
        self.weights[self.ids] = self.relaxed + active * (self.full - self.relaxed)
        p = rotate(self.rest, self.mid, angle * roll)
        p = p @ np.array(first.to_matrix()).T
        mid = (u + v).normalized()
        normal = u.cross(v).normalized() if u.cross(v).length > 1e-6 else u.orthogonal().normalized()
        inside = normal.cross(mid)
        # s runs along the straightened arm. Positive h is the inside of the
        # bend. Far from the elbow the two sides rotate by +/- half the bend.
        s, h, y = np.array([u, normal.cross(u), normal]) @ p.T
        c, a = mid.dot(u), inside.dot(v)
        width = .044
        f = np.tanh(s / width)
        # Start with a smooth bend. On the inside, a rigid hinge would
        # give negative stretch and turn the skin inside out. A smooth maximum
        # keeps at least 12% of the longitudinal spacing across the crease.
        slope = np.divide(f, s, out=np.full_like(s, 1 / width), where=abs(s) > 1e-8)
        scale = c - a * h * slope
        along = s * (.12 + np.logaddexp(0, (scale - .12) * 12) / 12)
        depth = a * s * f + h * (c + (1 - c) / np.cosh(s / width))
        coords = np.column_stack((along, depth, y))[self.pick]
        self.relax(coords, 7)
        if self.wrist is not None and active > 0:
            self.relax(coords, 1, active * self.wrist)
        self.olecranon(coords, s, h, y, c, a)
        # Alternate smoothing and inflation for large turns (64-94 degrees)
        # to soften diagonal ripples without flattening the muscles.
        amount = active * ease((abs(angle) - 1.12) / .52)
        if amount > 0:
            mask = amount * self.shaft[self.pick, None]
            for _ in range(6):
                self.relax(coords, 1, .52 * mask)
                self.relax(coords, 1, -.32 * mask)
        return np.array(elbow) + coords[self.seams] @ np.array([mid, inside, normal])


class Elbows:
    def __init__(self, rig, meshes):
        self.rig, self.parts = rig, []
        for m in meshes:
            co = np.empty((len(m.data.vertices), 3), np.float32)
            m.data.vertices.foreach_get("co", co.ravel())
            world = np.array(m.matrix_world)
            points = co @ world[:3, :3].T + world[:3, 3]
            weights = np.zeros(len(co))
            bends = [Bend(rig, m, side, points, weights) for side in ("Left", "Right")]
            if weights.any():
                modifier(m, weights)
                self.parts.append((m, bends, co, np.linalg.inv(world), weights))

    def follow(self):
        for m, bends, co, inv, weights in self.parts:
            for bend in bends:
                co[bend.ids] = bend.follow(self.rig) @ inv[:3, :3].T + inv[:3, 3]
            m.data.attributes["ElbowBlend"].data.foreach_set("value", weights.astype(np.float32))
            m.data.attributes["ElbowPosition"].data.foreach_set("vector", co.ravel())
            m.data.update()
        bpy.context.view_layer.update()

