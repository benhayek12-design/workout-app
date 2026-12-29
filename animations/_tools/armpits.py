"""Open the armpits and give the shoulders better weights. rig_body.py calls this. Not run on its own.

The statues were carved with the upper arms against the chest. On the men they are one piece for 12 cm below the armpit.
Automatic weights then pull the side of the chest up with the arm, and the round shoulder muscle stays behind and caves in.
This cuts along the crease between arm and chest, closes both sides with new skin, and shares out the weights again:
the arm and the round shoulder muscle follow the arm, and the chest and back do not.
"""
import heapq

import numpy as np
from common import *  # noqa: F401,F403
import bmesh

DROP = 0.065   # the armpit is this far below the shoulder joint, in meters
SOFT = 45      # how many times the border between arm and body is softened. More is wider
TOP = 160      # the same, on top of the shoulder. There the skin folds when the arm goes up, so it needs more room
LEVEL = 12     # how many times that skin is leveled
ROWS = 6       # rows of new skin on each side of the cut


def hollow(bm):
    """For each point, how much the skin caves in there. The crease between arm and chest is the deepest line."""
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bm.normal_update()
    out = np.zeros(len(bm.verts))
    for v in bm.verts:
        near = [e.other_vert(v).co for e in v.link_edges]
        if near:
            middle = sum(near, Vector()) / len(near)
            out[v.index] = (middle - v.co).dot(v.normal) * len(near) / sum((p - v.co).length for p in near)
    edges = np.array([[v.index for v in e.verts] for e in bm.edges])
    for _ in range(3):
        out = soften(out[:, None], edges)[:, 0]
    return out


def soften(values, edges):
    """Each point becomes half itself and half the average of its neighbors."""
    total, count = np.zeros_like(values), np.bincount(edges.ravel(), minlength=len(values)).clip(1)
    np.add.at(total, edges[:, 0], values[edges[:, 1]])
    np.add.at(total, edges[:, 1], values[edges[:, 0]])
    return values / 2 + total / count[:, None] / 2


def loose_level(bm, sign, joint, elbow):
    """The highest level where the arm is loose from the body, and the middle of the gap there."""
    y = joint.z - 0.03
    while y > elbow.z:
        cut = {}
        for e in bm.edges:
            a, b = (v.co for v in e.verts)
            if (a.z < y) != (b.z < y):
                cut[e] = a.lerp(b, (y - a.z) / (b.z - a.z)).x * sign
        left, rings = set(cut), []
        while left:
            todo, ring = [left.pop()], []
            while todo:
                e = todo.pop()
                ring.append(cut[e])
                for o in {o for f in e.link_faces for o in f.edges} & left:
                    left.discard(o)
                    todo.append(o)
            rings.append(ring)
        middle = joint.lerp(elbow, (joint.z - y) / (joint.z - elbow.z)).x * sign
        for ring in rings:
            if len(ring) > 25 and min(ring) > 0.05 and min(ring) < middle < max(ring):
                body = [max(r) for r in rings if r is not ring and len(r) > 60 and max(r) < middle]
                if body:
                    return y, (min(ring) + max(body)) / 2
        y -= 0.006
    sys.exit("Fail: the arm is not loose from the body above the elbow. Move the arm out in the model first.")


def crease(bm, deep, sign, x, top):
    """The line of edges between arm and chest: from the front of the armpit, under the arm, to the back."""
    ends = []
    for way in (-1, 1):  # front, back
        near = [v for v in bm.verts if abs(v.co.z - top) < 0.006 and abs(v.co.x * sign - x) < 0.035
                and v.normal.y * way > 0]
        ends.append(max(near, key=lambda v: deep[v.index] - abs(v.co.x * sign - x) * 12))
    first, last = ends
    far, came, todo, n = {first: 0}, {}, [(0, 0, first)], 0
    while todo:
        d, _, v = heapq.heappop(todo)
        if v is last:
            break
        if d > far[v]:
            continue
        for e in v.link_edges:
            o = e.other_vert(v)
            off = o.co.x * sign - x
            if o.co.z > top + 0.006 or abs(off) > 0.04:
                continue
            new = d + e.calc_length() * (1 + (off / 0.02) ** 2) / (1 + 8 * max(0, deep[o.index]))
            if new < far.get(o, 9e9):
                n += 1
                far[o], came[o] = new, (v, e)
                heapq.heappush(todo, (new, n, o))
    path, edges = [last], []
    while path[-1] is not first:
        if path[-1] not in came:
            sys.exit("Fail: no crease found between the arm and the chest.")
        v, e = came[path[-1]]
        path.append(v)
        edges.append(e)
    return path[::-1], edges


def split(bm, sign, path, edges, layer):
    """Cut along the crease and close both sides. Returns the points on the body side, the arm side and the line between."""
    spots, first, last = [v.co.copy() for v in path], path[0], path[-1]
    bmesh.ops.split_edges(bm, edges=edges)
    rim, chains = [v for v in bm.verts if v.is_boundary], ([], [])
    for spot in spots[1:-1]:
        two = [v for v in rim if (v.co - spot).length < 1e-6]
        if len(two) != 2:
            sys.exit("Fail: the cut between the arm and the chest is not clean.")
        two.sort(key=lambda v: sum(f.calc_center_median().x * sign for f in v.link_faces) / len(v.link_faces))
        for chain, pick in zip(chains, two):
            if chain:  # stay on the side of the point before
                pick = next((v for v in two if any(e.is_boundary and e.other_vert(v) is chain[-1]
                                                   for e in v.link_edges)), pick)
            chain.append(pick)
    count = len(chains[0])
    part = [(j + 1) / (count + 1) for j in range(count)]
    line = [bm.verts.new(spots[0].lerp(spots[-1], t) + Vector((0, 0, 0.012 * math.sin(math.pi * t)))) for t in part]
    sides = []
    for chain, puff in zip(chains, (0.010, -0.014)):  # the new skin is a little round
        rows = [chain]
        for r in range(1, ROWS):
            row = []
            for t, v, end in zip(part, chain, line):
                at = v.co.lerp(end.co, r / ROWS)
                at.x += sign * puff * math.sin(math.pi * t) * math.sin(math.pi * r / ROWS)
                row.append(bm.verts.new(at))
                for g, w in v[layer].items():
                    row[-1][layer][g] = w
            rows.append(row)
        rows.append(line)
        skin = []
        for p, q in zip(rows, rows[1:]):
            skin += [bm.faces.new((first, p[0], q[0])), bm.faces.new((p[-1], last, q[-1]))]
            skin += [bm.faces.new((p[j], p[j + 1], q[j + 1], q[j])) for j in range(count - 1)]
        for f in skin:
            f.smooth = True
        bmesh.ops.triangulate(bm, faces=skin)
        sides.append([v for row in rows[:-1] for v in row])
    for v, near in zip(line, chains[1]):
        for g, w in near[layer].items():
            v[layer][g] = w
    return sides[0], sides[1], line


def open_armpits(mesh, joints):
    """joints: {name: point}, in the same axes as the mesh."""
    names = [short(g.name) for g in mesh.vertex_groups]
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    layer = bm.verts.layers.deform.verify()
    deep, found = hollow(bm), {}
    for side, sign in (("Left", 1), ("Right", -1)):
        joint, elbow = joints[side + "Arm"], joints[side + "ForeArm"]
        low, x = loose_level(bm, sign, joint, elbow)
        top = joint.z - DROP
        found[side] = {"x": x, "top": top, "end": top, "points": ([], [], [])}
        if top - low > 0.008:
            path, edges = crease(bm, deep, sign, x, top)
            found[side]["end"] = min(path[0].co.z, path[-1].co.z)
            found[side]["points"] = split(bm, sign, path, edges, layer)
        print(f"{side} armpit: at {top:.2f} m. The arm was one piece with the chest down to {low:.2f} m")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()

    n = len(bm.verts)
    weights = np.zeros((n, len(names)))
    for v in bm.verts:
        for g, w in v[layer].items():
            weights[v.index, g] = w
    at = np.array([v.co[:] for v in bm.verts])
    edges = np.array([[v.index for v in e.verts] for e in bm.edges])
    near = [[] for _ in range(n)]
    for a, b in edges:
        near[a].append(b)
        near[b].append(a)
    for side, sign in (("Left", 1), ("Right", -1)):
        joint, elbow, f = joints[side + "Arm"], joints[side + "ForeArm"], found[side]
        trunk, inner, line = ([v.index for v in p] for p in f["points"])
        x, y = at[:, 0] * sign, at[:, 2]
        # Below the armpit: walk over the skin from the elbow. The cut keeps this off the chest.
        below, closed, arm = y < f["end"] - 0.003, np.zeros(n, bool), np.zeros(n, bool)
        closed[trunk + line] = True
        start = int(np.argmin(((at - np.array(elbow + Vector((sign * 0.03, 0, 0)))) ** 2).sum(1)))
        arm[start], todo = True, [start]
        while todo:
            for j in near[todo.pop()]:
                if not arm[j] and below[j] and not closed[j]:
                    arm[j] = True
                    todo.append(j)
        # Above it: everything outside a line from the armpit to the top of the shoulder.
        edge = f["x"] + (y - f["top"]) / (joint.z + 0.06 - f["top"]) * (joint.x * sign - 0.035 - f["x"])
        arm |= ~below & (x > edge) & ~closed & (y < joint.z + 0.12)
        arm[inner + line] = True

        zone = (np.abs(x - joint.x * sign) < 0.22) & (y > elbow.z - 0.25)
        mine = [i for i, name in enumerate(names) if name.startswith(side)
                and (name.endswith(("Arm", "Hand")) or "Finger" in name or "Thumb" in name)]
        share = arm.astype(float)[:, None]
        for _ in range(SOFT):
            share = soften(share, edges)
        wide = share
        for _ in range(TOP - SOFT):
            wide = soften(wide, edges)
        high = ((y - joint.z + 0.04) / 0.06).clip(0, 1)[:, None]  # from just below the joint to just above it
        share = share + (wide - share) * high
        # How the arm's part is shared between its own bones: as before, but only the upper arm near the shoulder.
        old, upper = weights[:, mine], np.eye(len(names))[names.index(side + "Arm")][mine]
        some = (old.sum(1) > 0.3) & (y < elbow.z + 0.09)
        limb = np.where(some[:, None], old / old.sum(1).clip(1e-6)[:, None], upper)
        # How the body's part is shared: as before. Where the arm had it all, take it from the skin beside it.
        rest = weights.copy()
        rest[:, mine] = 0
        good = (rest.sum(1) > 0.35) & ~arm
        rest = np.where(good[:, None], rest / rest.sum(1).clip(1e-6)[:, None], 0)
        known = good.astype(float)[:, None]
        for _ in range(120):
            total, count = np.zeros_like(rest), np.zeros_like(known)
            for a, b in ((0, 1), (1, 0)):
                np.add.at(total, edges[:, a], rest[edges[:, b]])
                np.add.at(count, edges[:, a], known[edges[:, b]])
            new = zone & ~good & (count[:, 0] > 0)
            rest[new], known[new] = total[new] / count[new], 1
        lost = zone & (rest.sum(1) < 0.5)
        rest[lost] = np.eye(len(names))[names.index(side + "Shoulder")]
        rest = rest / rest.sum(1).clip(1e-6)[:, None]
        used = np.nonzero(rest[zone].max(0) > 0)[0]  # without this, the skin between neck and arm folds into lumps
        even = rest[:, used]
        for _ in range(SOFT):
            even = soften(even, edges)
        round_ = ((0.2 - np.sqrt(((at - np.array(joint)) ** 2).sum(1))) / 0.06).clip(0, 1)[:, None]
        rest[:, used] += (even - rest[:, used]) * round_
        both = rest * (1 - share)
        both[:, mine] += limb * share
        weights = np.where(zone[:, None], both, weights)
        # Small bumps in the skin between neck and arm turn into sharp lumps when it folds, so level them first.
        fold = (share[:, 0] * (1 - share[:, 0]) * 6).clip(0, 1)[:, None] * high * (zone & ~below)[:, None]
        flat = at.copy()
        for _ in range(LEVEL):
            flat += (soften(flat, edges) - flat) * fold
        at = flat
    for v in bm.verts:
        v.co = at[v.index]
        v[layer].clear()
        for g in np.nonzero(weights[v.index] > 0.004)[0]:
            v[layer][int(g)] = float(weights[v.index, g])
    bm.to_mesh(mesh.data)
    bm.free()
    mesh.data.update()
