"""Numbers about a movement.

The first part answers small questions while a character is put in place: does something go into the body, and does the
body lie on its bench? Sheet measures every picture of the finished video and writes numbers.md. What each number means,
and where its limit comes from: _shared/methods/numbers.md

Never call this file numbers.py. Python has a part with that name, and numpy would load ours by mistake.
"""
import re

import numpy as np
from common import *  # noqa: F403
from mathutils.bvhtree import BVHTree


def points_now(meshes, solids):
    graph = bpy.context.evaluated_depsgraph_get()
    found = []
    for o, step in [(m, 40) for m in meshes] + [(x, 4) for x in solids]:
        e = o.evaluated_get(graph)
        me = e.to_mesh()
        found += [e.matrix_world @ v.co for v in list(me.vertices)[::step]]
        e.to_mesh_clear()
    return found


def skin_now(meshes):
    """Where every point of the skin is right now, in the world."""
    graph, all_ = bpy.context.evaluated_depsgraph_get(), []
    for m in meshes:
        e = m.evaluated_get(graph)
        me = e.to_mesh()
        co = np.empty((len(me.vertices), 3), np.float32)
        me.vertices.foreach_get("co", co.ravel())
        e.to_mesh_clear()
        w = np.array(m.matrix_world)
        all_.append(co @ w[:3, :3].T + w[:3, 3])
    return np.concatenate(all_).astype(np.float32)


def inside(tree, p):
    """Is this point inside the body? From inside, the first surface that a line meets is seen from behind."""
    back = 0
    for way in ((0.3, 0.1, 0.95), (-0.9, 0.3, 0.3), (0.5, -0.8, 0.3)):
        way = Vector(way).normalized()
        hit, normal, _, _ = tree.ray_cast(p, way)
        back += hit is not None and normal.dot(way) > 0
    return back > 1


class Lines:
    """The lines between two neighboring faces of the skin. bend(p) says how sharp the skin turns at each one, in degrees."""

    def __init__(self, faces):
        self.three = np.array([(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)])
        ends, face = np.sort(np.concatenate([self.three[:, [0, 1]], self.three[:, [1, 2]], self.three[:, [2, 0]]]), 1), np.tile(np.arange(len(self.three)), 3)
        order = np.lexsort(ends.T)
        ends, face = ends[order], face[order]
        two = np.flatnonzero((ends[1:] == ends[:-1]).all(1))
        self.ends, self.one, self.other = ends[two], face[two], face[two + 1]

    def bend(self, p):
        a, b, c = (p[self.three[:, k]] for k in range(3))
        out = np.cross(b - a, c - a)
        out /= np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]
        return np.degrees(np.arccos(np.clip((out[self.one] * out[self.other]).sum(1), -1, 1)))


def shell(solids, graph=None):
    """The points of the equipment, and how far its surface is from each of them. A long bar has points only at its ends, so
    some along its middle are added. graph: with the rounded edges that the picture shows, which takes longer."""
    points, thick = [np.empty((0, 3), np.float32)], [np.empty(0)]
    for o in solids:
        seen = o.evaluated_get(graph) if graph else o
        mesh = seen.to_mesh() if graph else o.data
        v = np.empty((len(mesh.vertices), 3), np.float32)
        mesh.vertices.foreach_get("co", v.ravel())
        if graph:
            seen.to_mesh_clear()
        far = np.zeros(len(v))
        if o.get("long"):
            along = np.linspace(v[:, 2].min(), v[:, 2].max(), 81)
            v, far = np.concatenate([v, np.outer(along, (0, 0, 1))]), np.concatenate([far, np.full(81, o["long"])])
        w = np.array(o.matrix_world)
        points.append(v @ w[:3, :3].T + w[:3, 3])
        thick.append(far)
    return np.concatenate(points).astype(np.float32), np.concatenate(thick)


def deepest(points, tree, thick=0, least=0.0, far=.08):
    """How deep the deepest of these points is under this closed skin, and under which face. Below zero is a gap, in meters.
    thick: how far the surface is from each point. Only what is deeper than least counts."""
    face = None
    for p, more in zip(points.tolist(), np.broadcast_to(thick, len(points)).tolist()):
        p = Vector(p)
        hit, normal, index, near = tree.find_nearest(p, far)
        if hit is None or near + more <= least:
            continue
        deep = near if (p - hit).dot(normal) < 0 and near < .08 and inside(tree, p) else -near
        if deep + more > least:
            least, face = deep + more, index
    return least, face


def overlap(meshes, solids):
    """How deep the equipment goes into the body and where, leaving out the hands. Below zero is a gap, in meters."""
    graph = bpy.context.evaluated_depsgraph_get()
    points, thick = shell(solids, graph)
    worst, where = -1.0, None
    for m in meshes:
        hand = {g.index for g in m.vertex_groups if any(p in g.name for p in ("Hand", "Finger", "Thumb", "ForeArm"))}
        skip = {v.index for v in m.data.vertices if sum(g.weight for g in v.groups if g.group in hand) > 0.2}
        e = m.evaluated_get(graph)
        me = e.to_mesh()
        spots = [e.matrix_world @ v.co for v in me.vertices]
        faces = [tuple(p.vertices) for p in me.polygons if not skip.intersection(p.vertices)]
        tree = BVHTree.FromPolygons(spots, faces)
        e.to_mesh_clear()
        worst, face = deepest(points, tree, thick, worst, 9.0)
        if face is not None:
            g = max(m.data.vertices[faces[face][0]].groups, key=lambda g: g.weight)
            where = short(m.vertex_groups[g.group].name)
    return worst, where


def gap_above(take, box):
    """How far the body is above the bench or the seat that carries it. Below zero it presses in. Of somebody who lies, the back
    and the hips count. Of somebody who sits, the thighs count too. Soft shorts flatten on a seat, so they do not count."""
    half, into = np.array(box.dimensions) / 2, np.array(box.matrix_world.inverted())
    spine = (take.rig.head("Neck") - take.rig.head("Hips")).normalized()
    sits = abs(spine.dot(box.matrix_world.to_3x3() @ Vector((0, 0, 1)))) > .5
    names = {"Hips", "Spine", "Spine1", "Spine2"} | ({"LeftUpLeg", "RightUpLeg"} if sits else set())
    mine = []
    for m in take.meshes:
        body = {g.index for g in m.vertex_groups if short(g.name) in names}
        mine += [sum(g.weight for g in v.groups if g.group in body) > .6 for v in m.data.vertices]
    soft = [x for m in take.meshes for x in m.modifiers if x.name == "Hip skin"]
    for x in soft:
        x.show_viewport = False
    p = skin_now(take.meshes)[mine] @ into[:3, :3].T + into[:3, 3]
    for x in soft:
        x.show_viewport = True
    over = (np.abs(p[:, :2]) < half[:2] * (.9, .98)).all(1)
    return float(p[over, 2].min() - half[2]) if over.any() else 9.0


def tilt(rig, side):
    """How many degrees the toes are higher than the heel. 0 stands flat."""
    up = rig.turned(side + "Foot") @ Vector((0, 0, 1))
    return math.degrees(math.atan2(up.y, up.z))


# ---------- every picture of the video ----------

ARM, HAND, LEG = ("Arm", "ForeArm"), ("Hand", "Fingers", "Fingers2", "Fingers3", "Thumb", "Thumb2"), ("UpLeg", "Leg")
TRUNK, HEAD, FOOT = ("Hips", "Spine", "Spine1", "Spine2", "Shoulder"), ("Head", "Neck", "Hair"), ("Foot", "ToeBase")
# How heavy each part of a body is, and where its middle lies. Winter, Biomechanics and Motor Control of Human Movement
WEIGHTS = [("Hips", "Neck", .497, .5), ("Neck", "Head", .081, 1.4)] + [
    (s + a, s + b, m, c) for s in ("Left", "Right") for a, b, m, c in (
        ("Arm", "ForeArm", .028, .436), ("ForeArm", "Hand", .016, .43), ("Hand", "Hand", .006, 0),
        ("UpLeg", "Leg", .10, .433), ("Leg", "Foot", .0465, .433), ("Foot", "ToeBase", .0145, .5))]
JOINTS = {"elbow": ("ForeArm", .10), "armpit": ("Arm", .13), "knee": ("Leg", .13), "hip": ("UpLeg", .16)}
SHARP = (60, 45)  # a crease is a line where the skin turns more than this, in degrees, and less than this when he just stands

# (key, what must not happen, unit, limit, more is worse). numbers.md in _shared/methods says where each limit comes from.
# A change here needs the other company's check, like any other script.
LIMITS = [
    ("feet", "A foot slides on the floor", "mm", 1, True),
    ("lift", "A sole leaves the floor or sinks in", "mm", 3, True),
    ("slip", "The hands slide on the bar", "mm", 3, True),
    ("tilt", "The bar is not level", "°", 1.5, True),
    ("reach", "A hand does not get to its place", "mm", 5, True),
    ("equipment", "Equipment goes into the body", "mm", 4, True),
    ("hair", "An arm goes into the head or the hair", "mm", 4, True),
    ("arm", "A hand or a forearm goes into the body", "mm", 5, True),
    ("bench", "The body goes into the bench", "mm", 25, True),
    ("pad", "The body floats over its pad", "mm", 10, True),
    ("fold", "Skin goes through itself at an elbow, an armpit or a hip", "%", 2, True),
    ("knee", "Skin goes through itself at a knee", "%", 5, True),  # 2 after the repair of the knees
    ("crease", "Sharp creases on top of a raised shoulder", "cm", 3, True),
    ("stretch", "Skin gets pulled longer", "times", 2.5, True),
    ("jump", "A sudden jump from one picture to the next", "mm", 3, True),
    ("kick", "The skin jumps over its bone", "mm", 1.5, True),
    ("snap", "The same, from one picture to the next", "mm", 0.8, True),
    ("back", "An elbow or a knee bends to the wrong side", "°", 3, True),
    ("loop", "The end does not fit the start", "mm", 0.5, True),
    ("edge", "Space to the edge of the picture", "%", 2, False),
    ("balance", "The weight leaves the feet", "mm", 0, True),
]


class Sheet:
    """Goes through the whole video once. Then found holds each number with its place, and facts what a form check needs."""

    def __init__(self, take, view, wide):
        """view and wide: where the camera is, and how wide it sees."""
        self.take, self.rig, self.view, self.wide = take, take.rig, np.array(view), wide
        self.shots = sorted(set(take.order))
        self.when = {i: n for n, i in enumerate(self.shots)}
        self.video = [self.when[i] for i in take.order]
        self.found, self.facts = {}, {}
        self.read_bodies()
        self.run()
        self.finish()

    # ---------- getting ready ----------

    def read_bodies(self):
        """Which bone each point of the skin belongs to. All meshes of a character count as one."""
        own, head, faces, edges, first = [], [], [], [], 0
        for m in self.take.meshes:
            bones = {g.index: short(g.name) for g in m.vertex_groups if short(g.name) in self.rig.bones}
            for v in m.data.vertices:
                best = max(((g.weight, bones[g.group]) for g in v.groups if g.group in bones), default=(0, "none"))
                own.append(best[1])
                head.append(sum(g.weight for g in v.groups if bones.get(g.group) in HEAD) > .01)
            faces += [tuple(first + i for i in p.vertices) for p in m.data.polygons]
            pairs = np.empty((len(m.data.edges), 2), np.int32)
            m.data.edges.foreach_get("vertices", pairs.ravel())
            edges.append(pairs + first)
            first += len(m.data.vertices)
        self.own, self.head, self.faces, self.edges = np.array(own), np.array(head), faces, np.concatenate(edges)
        self.corner = np.array([f[:3] for f in faces])
        self.face_own = self.own[self.corner[:, 0]]
        free = ~self.part("ForeArm", *HAND)[self.corner].any(1)
        self.free, self.free_own = [f for f, k in zip(faces, free) if k], self.face_own[free]
        self.other = {key: np.isin(self.face_own, [s + n for s in ("Left", "Right", "") for n in names])
                      for key, names in (("hair", HEAD), ("arm", TRUNK + LEG))}

    def part(self, *names, side=""):
        sides = (side,) if side else ("Left", "Right", "")
        return np.isin(self.own, [s + n for s in sides for n in names])

    def note(self, key, value, picture=None, where=""):
        """Keep the worst value and the picture where it is."""
        worse = next(more for k, _, _, _, more in LIMITS if k == key)
        old = self.found.get(key)
        if old is None or (value > old[0] if worse else value < old[0]):
            self.found[key] = (float(value), picture, where)

    # ---------- one picture after the other ----------

    def run(self):
        take, rig = self.take, self.rig
        self.at_start()
        self.path = np.empty((len(self.shots), len(self.own), 3), np.float32)
        self.on_bone = np.empty_like(self.path)  # the same points, seen from the bone that carries them
        parts = {name: np.flatnonzero(self.own == name) for name in set(self.own) & set(rig.bones)}
        self.bones = []
        slow = {0, len(self.shots) - 1} | set(range(0, len(self.shots), 4))  # the slow numbers: every fourth picture
        for n, i in enumerate(self.shots):
            take.show(i)
            now = self.path[n] = skin_now(take.meshes)
            self.bones.append({k: rig.head(k).copy() for k in rig.bones})
            for name, ids in parts.items():
                self.on_bone[n][ids] = (now[ids] - np.array(self.bones[n][name])) @ np.array(rig.turned(name))
            self.angles(n)
            self.handles(n)
            self.pads(n, now)
            self.frame(n, now)
            if n in slow:
                self.equipment(n, now)
                self.arms(n, now)
                self.folds(n, BVHTree.FromPolygons(now.tolist(), self.faces))
                self.creases(n, now)

    def at_start(self):
        """What has to stay the same: the soles on the floor, and the length and the folds of the skin when he just stands."""
        rig = self.rig
        if not self.take.source:
            rig.pose({}, "none", Vector())
            self.take.skin.follow()
            if self.take.hips:
                self.take.hips.follow()
            if self.take.raised:
                self.take.raised.follow()
        now = skin_now(self.take.meshes)
        middle = now[self.corner].mean(1)
        self.near = {(joint, side): np.linalg.norm(middle - np.array(rig.head(side + bone)), axis=1) < reach
                     for joint, (bone, reach) in JOINTS.items() for side in ("Left", "Right")}
        self.before = self.crossed(BVHTree.FromPolygons(now.tolist(), self.faces))
        long = np.linalg.norm(now[self.edges[:, 0]] - now[self.edges[:, 1]], axis=1)
        self.edges, self.long = self.edges[long > .002], long[long > .002]
        self.lines, self.tops = Lines(self.faces), {}
        flat = (self.lines.bend(now) < SHARP[1]) & ~self.head[self.lines.ends].any(1)
        for side in ("Left", "Right") if self.take.raised else ():
            away = now[self.lines.ends[:, 0]] - np.array(rig.head(side + "Arm"))
            self.tops[side] = flat & (np.linalg.norm(away, axis=1) < .16) & (away[:, 2] > -.02)
        self.take.show(self.shots[0])
        now = skin_now(self.take.meshes)
        self.soles, self.in_the_air = {}, {}
        stands = self.take.motion.get("plant", "feet") == "feet"
        for side in ("Left", "Right"):
            foot = np.flatnonzero(self.part(*FOOT, side=side))
            low = now[foot, 2].min()
            if stands or low < .02:  # without feet that stand, such as on a pull-up bar, a foot may be in the air
                self.soles[side] = (foot, foot[now[foot, 2] < low + .006])
            else:
                self.in_the_air[side] = foot
        self.hands_apart, self.values = None, []

    def angles(self, n):
        """How far each joint is bent, in degrees. 0 is straight."""
        at = lambda k: self.bones[n][k]
        turn = lambda k, v: self.rig.turned(k) @ Vector(v)
        out = {}
        for side in ("Left", "Right"):
            upper, lower = at(side + "ForeArm") - at(side + "Arm"), at(side + "Hand") - at(side + "ForeArm")
            thigh, shin = at(side + "Leg") - at(side + "UpLeg"), at(side + "Foot") - at(side + "Leg")
            spine = at("Neck") - at("Hips")
            out["elbow", side] = math.degrees(upper.angle(lower))
            out["knee", side] = math.degrees(thigh.angle(shin))
            out["arm", side] = math.degrees(upper.angle(-spine))
            out["hip", side] = math.degrees(thigh.angle(-spine))
            out["foot", side] = 0 if self.take.source else tilt(self.rig, side)
            # The forearm may only go to the front of the upper arm, and the shin only behind the thigh.
            for joint, bone, way, low in (("elbow", "Arm", (0, -1, 0), lower), ("knee", "UpLeg", (0, 1, 0), shin)):
                wrong = -math.degrees(math.asin(max(-1, min(1, low.normalized().dot(turn(side + bone, way))))))
                self.note("back", max(wrong, 0), n, f"{side.lower()} {joint}")
        spine = at("Neck") - at("Hips")
        out["lean", ""] = math.degrees(math.atan2(-spine.y, spine.z))
        self.values.append(out)

    def handles(self, n):
        """A hand that has a place gets there. Two hands on one bar keep their distance, and the bar stays level."""
        take, rig = self.take, self.rig
        for side in ("Left", "Right"):
            if side + "Arm" in rig.missing:
                self.note("reach", rig.missing[side + "Arm"] * 1000, n, side.lower())
        both = [x for x in take.items if x["type"] in ("barbell", "bar") and (not x.get("on") or x.get("grip"))]
        if not both or not {"Left", "Right"} <= set(rig.hands):
            return
        left, right = rig.grip("Left")[0], rig.grip("Right")[0]
        way = left - right
        self.hands_apart = self.hands_apart or way.length
        self.note("slip", abs(way.length - self.hands_apart) * 1000, n)
        self.note("tilt", math.degrees(abs(math.asin(max(-1, min(1, way.normalized().z))))), n)

    def pads(self, n, now):
        """How deep the body goes into a bench, and how far it floats over the pad that carries it."""
        body = ~self.part(*HAND, "ForeArm")
        for o in self.take.solids:
            if "rest" not in o.keys():  # only boxes have it
                continue
            half = np.array(o.dimensions) / 2
            into = np.array(o.matrix_world.inverted())
            p = now[body] @ into[:3, :3].T + into[:3, 3]
            inside_ = (half - np.abs(p)).min(1)
            self.note("bench", max(inside_.max(), 0) * 1000, n)
            if o.get("rest"):
                self.note("pad", max(gap_above(self.take, o), 0) * 1000, n)

    def frame(self, n, now):
        """The space between the body and the edge of the picture, in the camera of the video."""
        p = np.concatenate([now[::7], shell(self.take.solids)[0]]) @ self.view[:3, :3].T + self.view[:3, 3]
        x = p[:, :2] / -p[:, 2:3] * self.wide
        self.note("edge", (.5 - np.abs(x).max()) * 100, n)

    def equipment(self, n, now):
        """Everything that moves with the hands, against the whole body without the hands that hold it."""
        if not self.take.watch:
            return
        tree = BVHTree.FromPolygons(now.tolist(), self.free)
        points, thick = shell(self.take.watch)
        deep, face = deepest(points, tree, thick)
        limit = 26 if any(x.get("on") for x in self.take.items) else 0  # a bar on the back presses in up to 3 cm
        self.note("equipment", max(deep * 1000 - limit, 0), n, plain(self.free_own[face]) if deep else "")

    def arms(self, n, now):
        """Hands and arms against the head and its hair, and against the trunk and the legs."""
        for key, mine in (("hair", ARM + HAND), ("arm", ("ForeArm",) + HAND)):
            keep, tree = self.other[key], None
            skin = now[self.corner[keep][:, 0]]
            low, high = skin.min(0) - .005, skin.max(0) + .005
            self.note(key, 0, n)
            for side in ("Left", "Right"):
                mask = self.part(*mine, side=side)
                if key == "hair":  # the top of the upper arm grows out of the shoulder, close to the neck
                    joint = np.array(self.bones[n][side + "Arm"])
                    mask &= np.linalg.norm(now - joint, axis=1) > .12
                p = now[mask]
                p = p[((p > low) & (p < high)).all(1)]
                if len(p):
                    tree = tree or BVHTree.FromPolygons(now.tolist(), [f for f, k in zip(self.faces, keep) if k])
                    deep, face = deepest(p[::2], tree)
                    if deep:
                        part = self.face_own[np.flatnonzero(keep)[face]]
                        self.note(key, deep * 1000, n, f"{side.lower()} {'arm' if key == 'hair' else 'hand or forearm'} in the {plain(part)}")

    def crossed(self, tree):
        """The part of the skin near each joint that goes through other skin of the same joint. Neighbours do not count."""
        pairs = np.array(tree.overlap(tree))
        pairs = pairs[pairs[:, 0] < pairs[:, 1]] if len(pairs) else np.empty((0, 2), int)
        if len(pairs):
            touch = (self.corner[pairs[:, 0]][:, :, None] == self.corner[pairs[:, 1]][:, None, :]).any((1, 2))
            pairs = pairs[~touch]
        return {k: len(np.unique(pairs[near[pairs].all(1)])) / max(near.sum(), 1) for k, near in self.near.items()}

    def folds(self, n, tree):
        """How much more skin goes through itself at a joint than when he just stands."""
        for (joint, side), part in self.crossed(tree).items():
            self.note("knee" if joint == "knee" else "fold", max(part - self.before[joint, side], 0) * 100, n, f"{side.lower()} {joint}")

    def creases(self, n, now):
        """How long the sharp creases on top of each raised shoulder are together."""
        sharp = self.lines.bend(now) > SHARP[0] if self.tops else None
        for side, top in self.tops.items():
            a, b = now[self.lines.ends[top & sharp]].transpose(1, 0, 2)
            self.note("crease", np.linalg.norm(a - b, axis=1).sum() * 100, n, f"{side.lower()} shoulder")

    # ---------- the whole video ----------

    def finish(self):
        path, video = self.path, self.video
        for side, (foot, sole) in self.soles.items():
            slide = np.linalg.norm((path[:, sole, :2] - path[0][sole, :2]).mean(1), axis=1) * 1000
            self.note("feet", slide.max(), int(slide.argmax()), side.lower())
            low = np.abs(path[:, foot, 2].min(1)) * 1000
            self.note("lift", low.max(), int(low.argmax()), side.lower())
        for side, foot in self.in_the_air.items():  # no limit, but the checker sees it
            self.facts[f"Foot above the floor, {side.lower()}, cm"] = [path[n][foot, 2].min() * 100 for n in (0, self.half(), self.last())]
        for n in range(0, len(self.shots), max(1, len(self.shots) // 16)):
            pull = np.linalg.norm(path[n][self.edges[:, 0]] - path[n][self.edges[:, 1]], axis=1) / self.long
            k = int(np.argsort(pull)[-max(len(pull) // 5000, 2)])  # not the single worst line, but the worst 30
            self.note("stretch", pull[k], n, plain(self.own[self.edges[k, 0]]))
        for t in range(len(video)):
            a, b, c = video[t - 1], video[t], video[(t + 1) % len(video)]
            if a == b == c:
                continue
            for key, p in (("jump", path), ("kick", self.on_bone)):  # how much the speed changes at this picture
                change = np.linalg.norm(p[c] - 2 * p[b] + p[a], axis=1) * 1000
                k = int(np.argsort(change)[-30])
                self.note(key, change[k], b, plain(self.own[k]))
            # the part of it that the pictures beside it do not share. A skin that swells up softly has almost none
            before, after, p = video[t - 2], video[(t + 2) % len(video)], self.on_bone
            change = np.linalg.norm(p[before] - 4 * p[a] + 6 * p[b] - 4 * p[c] + p[after], axis=1) * 1000 / 3
            k = int(np.argsort(change)[-30])
            self.note("snap", change[k], b, plain(self.own[k]))
        self.note("loop", np.linalg.norm(path[video[-1]] - path[video[0]], axis=1).max() * 1000)
        self.weight()
        self.tell()

    def weight(self):
        """Is the middle of the body weight over the feet? Only for somebody who stands."""
        if len(self.soles) < 2 or self.take.motion.get("plant", "feet") != "feet":
            return
        feet = np.concatenate([self.path[0][foot, 1] for foot, _ in self.soles.values()])
        front, back = feet.min(), feet.max()  # -y is the front
        off = []
        for n, at in enumerate(self.bones):
            y = sum(m * (at[a].y + (at[b].y - at[a].y) * c) for a, b, m, c in WEIGHTS) / sum(w[2] for w in WEIGHTS)
            self.note("balance", max(front - y, y - back, 0) * 1000, n)
            off.append((front + back) / 2 - y)
        self.facts["Body weight in front of the middle of the feet, cm"] = [off[0] * 100, off[self.half()] * 100, off[self.last()] * 100]

    def last(self):
        return self.when[self.take.count - 1]

    def half(self):
        return self.when[self.take.count // 2]

    def tell(self):
        """What a person or an AI compares with the form sheet."""
        three = [0, self.half(), self.last()]
        for (joint, side), _ in self.values[0].items():
            row = [self.values[n][joint, side] for n in three]
            name = {"elbow": "Elbow bend", "knee": "Knee bend", "arm": "Upper arm away from the trunk", "hip": "Hip bend", "foot": "Foot tilted, toes up",
                    "lean": "Trunk leans forward"}[joint]
            self.facts[f"{name}{', ' + side.lower() if side else ''}, degrees"] = row
        for o in self.take.watch[:1]:
            spots = []
            for i in (0, self.take.count // 2, self.take.count - 1):
                self.take.show(i)
                spots.append(o.matrix_world.translation.copy())
            self.facts["Weight above the floor, cm"] = [p.z * 100 for p in spots]
            self.facts["Weight in front of the ankles, cm"] = [
                ((self.bones[0]["LeftFoot"].y + self.bones[0]["RightFoot"].y) / 2 - p.y) * 100 for p in spots]
        if not self.take.source:
            t, fps = self.take.time, self.take.settings["fps"]
            self.facts["Seconds: start to end, stop, back, stop"] = [t[k] / fps for k in ("move", "hold_end", "back", "hold_start")]


    # ---------- the page ----------

    def cells(self):
        """{row: text} for this character, and what is over its limit."""
        out, bad = {}, []
        for key, what, unit, limit, worse in LIMITS:
            if key not in self.found:
                out[row(what, unit, limit, worse)] = "-"
                continue
            value, n, where = self.found[key]
            text = f"{value:.1f}"
            if value > limit if worse else value < limit:
                when = f" at {self.video.index(n) / self.take.settings['fps']:.1f} s" if n is not None else ""
                text = f"**{text}**{', ' + where if where else ''}{when}"
                bad.append(f"{what}: {value:.1f} {unit}{', ' + where if where else ''}{when}")
            out[row(what, unit, limit, worse)] = text
        return out, bad

    def story(self):
        """{row: "start, middle, end"}. Left and right share a row when they do the same."""
        out = {}
        for name, values in self.facts.items():
            text, other = ", ".join(f"{round(float(v))}" if "Seconds" not in name else f"{v:.2g}" for v in values), name.replace(", left,", ", right,")
            if other != name and all(abs(a - b) < .5 for a, b in zip(values, self.facts[other])):
                out[name.replace(", left,", ",")] = text
            elif name.replace(", right,", ",") not in out:
                out[name] = text
        return out | self.take.reached


class Touch(Sheet):
    """Only one question about the picture that is shown now: does a weight, a hand or a forearm go into the body?"""

    def __init__(self, take):
        self.take, self.rig = take, take.rig
        self.read_bodies()

    def inside(self):
        self.found, now = {}, skin_now(self.take.meshes)
        self.bones = [{k: self.rig.head(k).copy() for k in self.rig.bones}]
        self.equipment(0, now)
        self.arms(0, now)
        return self.found["equipment"][0] > 0 or self.found["arm"][0] > 3  # a hand may press in a little


def row(what, unit, limit, worse):
    return f"{what} | {'' if worse else 'at least '}{limit} {unit}"


def write_page(exercise, sheets, place, names, bodies):
    """numbers.md for this exercise. sheets: {character: Sheet}. A character that was not measured now keeps its column."""
    old = {}
    if place.is_file():
        for line in place.read_text(encoding="utf-8").splitlines():
            cell = [c.strip() for c in line.strip().strip("|").split(" | ")]
            if line.startswith("| ") and cell[0] and len(cell) in (len(bodies) + 1, len(bodies) + 2):  # the head of a table has no name
                old[" | ".join(cell[:-len(bodies)])] = dict(zip(bodies, cell[-len(bodies):]))
    first, second = {row(*x[1:]): {} for x in LIMITS}, {}
    for body in bodies:
        if body in sheets:
            limits, story = sheets[body].cells()[0], sheets[body].story()
        else:
            limits, story = ({k: v.get(body, "?") for k, v in old.items() if (k in first) == want} for want in (True, False))
        for table, values in ((first, limits), (second, story)):
            for name, text in values.items():
                table.setdefault(name, {})[body] = text
    second = {k: v for k, v in second.items() if k and set(v.values()) != {"?"}}
    wrong = sum("**" in t for v in first.values() for t in v.values())
    lost = [names[b] for b in bodies if all(v.get(b, "?") == "?" for v in first.values())]
    verdict = f"fail: {wrong} over the limit" if wrong else f"fail: not measured yet: {', '.join(lost)}" if lost else "pass"
    table = lambda rows, head, width: head + "|" + "---|" * width + "\n" + "".join(
        f"| {k} | {' | '.join(v.get(b, '?') for b in bodies)} |\n" for k, v in rows.items())
    head = " | ".join(names[b] for b in bodies)
    place.write_text(
        f"{verdict}\n\n# {exercise}: numbers\n\nA script measured every picture of the video. Numbers do not see everything, so look at the pictures too. "
        f"[What each number means](../../../../_shared/methods/numbers.md).\n\n## What must not happen\n\n"
        + table(first, f"| | Limit | {head} |\n", len(bodies) + 2)
        + "\n## What the movement does\n\nAt the start, in the middle and at the end. Compare it with the form sheet.\n\n"
        + table(second, f"| | {head} |\n", len(bodies) + 1), encoding="utf-8", newline="\n")
    return verdict


def plain(name):
    """LeftForeArm -> left forearm"""
    words = {"UpLeg": "thigh", "Leg": "lower leg", "ForeArm": "forearm", "Arm": "upper arm", "ToeBase": "toes", "Hips": "hips",
             "Spine": "belly", "Spine1": "belly", "Spine2": "chest"}
    side, part = re.match(r"(Left|Right|)(.*)", name or "").groups()
    return f"{side.lower()} {words.get(part, part.lower())}".strip()
