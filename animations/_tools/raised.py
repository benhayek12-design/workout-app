"""Raised arms: soft flesh around moving bones. Switched on with "raised": true in motion.json.

One arm bone turns the whole shoulder like a tube. In a real body the collar bone, the shoulder blade and the arm share
the way up, and the flesh between them gives. This script copies that in three steps:

1. The skin with the arms half open is the resting shape, because a statue has its arms against the chest.
2. A grid of small soft cubes fills each shoulder. The bones hold the cubes that they touch. All other cubes look for
   the shape in which they are stretched the least and keep their size. The skin rides on the cubes.
3. One smooth piece of skin closes the crease between the arm and the body. Another one lies over each fold that is left
   on top of the shoulder. The script finds these folds by itself.

"raised": "half" is for arms that stay at about the height of the shoulders. There the armpit keeps its small, tight corner:

- The skin that the arm of the statue hid gets new, and the border between the arm and the body stays where it was.
- Only a small piece of skin rounds the corner.
- The fine detail of the statue, such as the straps of a top, goes back onto the new skin.

Where this comes from, and what we tried before: _shared/methods/loose-arms.md
"""
import math
import sys
from bisect import bisect_right

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

from measure import SHARP, Lines, inside, skin_now

CELL = 0.014             # one cube, in meters. Every body is 1.71 m tall
OPEN, AHEAD = 50, 33     # the resting shape, in degrees: this far away from hanging down, and in front of straight sideways
BLADE, TILT = 0.36, 20   # the shoulder blade does this part of the way up after the first 30 degrees, and leans back
FULL = 0.76              # the upper arm turns about itself: nothing at the shoulder, everything at this part of its length
END = (0.74, 0.88)       # between these parts of the upper arm the soft skin hands over to elbows.py
SIZE = 1.0               # how much a cube wants to keep its size. Then it gets thin when it is pulled long
SHORT = 0.25             # flesh gets shorter this easily, because a working muscle does that by itself. At 1 it folds suddenly
STIFF, EASY = 4.0, 1.25  # what is pulled longer than this gets stiffer, so the flesh beside it has to help
ARMPIT, TOP = 1.9, 0.62  # how far the smooth skin goes from the crease, in parts of the thickness of the arm
SOLID = 0.5              # this part of it is all new. Then it slowly becomes the skin around it
LONGEST, SLIDES, SPREAD = 2.0, 200, 2  # skin that is pulled longer than this slides, and takes the skin beside it along
WIDE, FOLD, REACH = 40, 0.001, 0.07    # a hollow this deep that the statue does not have is a fold. This far around it the skin is new
CORNER = 0.8             # ARMPIT for arms that go no higher than the shoulders: a small, tight corner
HIDDEN, HEAL = 0.012, 0.03             # skin this close to the skin across from it was covered on the statue. It gets new, and this far around it
FINE, MOST = 12, 0.004   # the fine detail of the statue is what so many rounds of smoothing take away, and never more than this
HIGH = 115               # "half" is for upper arms that go no further up than this, in degrees from the trunk. Tested up to 112
TOPS = 2.1               # folds are looked for on top of the shoulder, this far from the joint, in parts of the thickness of the arm
STEP = 9                 # degrees that the arm moves between two looks at the cubes
ROUNDS, LAST = 10, 40    # how often the cubes look for their shape on the way, and at the end of it
MOMENTS = 8              # degrees between two moments of the movement. The pictures between them are mixed


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ramp(x, soft=.15):
    """Evenly from 0 to 1, with soft ends."""
    x = np.clip(x, 0, 1)
    ends = np.maximum(soft - x, 0) ** 2 - np.maximum(x - 1 + soft, 0) ** 2
    return (x - soft / 2 + ends / (2 * soft)) / (1 - soft)


def rotate(p, axis, angle):
    """Turn each row of p about this axis, each by its own angle."""
    c, s = np.cos(angle)[:, None], np.sin(angle)[:, None]
    return c * p + s * np.cross(axis, p) + (1 - c) * (p @ axis)[:, None] * axis


def join(m):
    """A GLB cuts the skin along the edges of its texture. Join it again, or it tears open when the arm goes up.
    The cut in the armpit stays open: there, the two sides follow different bones. So never use remove_doubles here."""
    old = m.data.attributes.get("custom_normal")  # the file's own light directions. They do not fit raised arms
    if old:
        m.data.attributes.remove(old)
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


# ---------- the soft cubes ----------

def wish(f):
    """f: how each cube is bent now. Returns the nearest shape it would like: only turned, and as big as before.
    And how much longer it is pulled."""
    u, s, v = np.linalg.svd(f)
    flip = np.sign(np.linalg.det(u) * np.linalg.det(v))
    u[:, :, 2] *= flip[:, None]
    s[:, 2] *= flip
    d = np.zeros_like(s)
    for _ in range(8):  # the nearest three lengths that keep the size of the cube
        q = np.maximum(s + d, .05)
        slope = np.stack([q[:, 1] * q[:, 2], q[:, 0] * q[:, 2], q[:, 0] * q[:, 1]], 1)
        d = ((slope * d).sum(1) - q.prod(1) + 1)[:, None] / (slope ** 2).sum(1)[:, None] * slope
    same_size = (u * np.maximum(s + d, .05)[:, None, :]) @ v
    as_long = (u * np.where(s < 1, s + (1 - s) * SHORT, 1)[:, None, :]) @ v
    return (as_long + SIZE * same_size) / (1 + SIZE), s[:, 0]


class Grid:
    """Soft cubes. rest: where their corners are at rest. cells: the eight corners of each cube. weight: how stiff it is."""

    def __init__(self, rest, cells, weight):
        self.rest, self.cells, self.weight, self.flat = rest, cells, weight, cells.ravel()
        c = rest[cells]
        self.arms = c - c.mean(1, keepdims=True)  # from the middle of a cube to its corners
        self.many = np.bincount(self.flat, minlength=len(rest))

    def gather(self, values):
        v = values.reshape(-1, 3)
        return np.stack([np.bincount(self.flat, v[:, k], len(self.rest)) for k in range(3)], 1)

    def shape(self, x):
        c = x[self.cells]
        return np.einsum("nki,nkj->nij", c - c.mean(1, keepdims=True), self.arms) / (self.arms[0, :, 0] ** 2).sum()

    def settle(self, x, free, rounds, tries=14):
        """Every cube says what it would like, and the free corners go to the middle of these wishes. Again and again."""
        free = free[:, None]
        for _ in range(rounds):
            want, long = wish(self.shape(x))
            w = (self.weight * (1 + STIFF * np.maximum(long - EASY, 0) ** 2))[:, None, None]
            diag = np.bincount(self.flat, np.repeat(w * 7 / 8, 8), len(self.rest))[:, None]

            def pull(p):
                c = p[self.cells]
                return self.gather((c - c.mean(1, keepdims=True)) * w)

            left = np.where(free, self.gather(np.einsum("nij,nkj->nki", want, self.arms) * w) - pull(x), 0)
            x = follow_down(x, left, diag, lambda p: np.where(free, pull(p), 0), tries)
        return x


def follow_down(x, left, diag, push, tries, enough=0):
    """Solve a large, even set of equations step by step (conjugate gradients)."""
    z = left / diag
    p, old = z.copy(), (left * z).sum()
    first = old
    for _ in range(tries):
        if old <= max(first * enough, 1e-14):
            break
        q = push(p)
        step = old / (p * q).sum()
        x, left = x + step * p, left - step * q
        z = left / diag
        new = (left * z).sum()
        p, old = z + new / old * p, new
    return x


# ---------- the smooth skin over the crease ----------

class Patch:
    """rest: the standing statue. line: the points of the crease. reach: how far the smooth skin goes, for each point.
    hold: points that stay where they are. The skin may have a corner there."""

    def __init__(self, rest, edges, line, reach, hold=None):
        a, b = np.concatenate([edges, edges[:, ::-1]]).T
        long = np.linalg.norm(rest[a] - rest[b], axis=1)
        far = np.full(len(rest), np.inf)
        far[line] = 0
        for _ in range(400):  # the shortest way over the skin to the crease. 1 is the edge of the smooth skin
            new = far.copy()
            np.minimum.at(new, b, far[a] + long * 2 / (reach[a] + reach[b]))
            if np.array_equal(new, far):
                break
            far = new
        inner, self.far = far < 1, far
        if hold is not None:
            inner &= ~hold
        self.free, self.part = np.flatnonzero(inner), 1 - ease((far[inner] - SOLID) / (1 - SOLID))
        next_ = inner.copy()
        next_[b[inner[a]]] = True     # their neighbors
        after = next_.copy()
        after[b[next_[a]]] = True     # and the neighbors of those
        self.use = np.flatnonzero(after)
        self.inner, n = inner[self.use][:, None], len(self.use)
        spot = np.full(len(rest), -1)
        spot[self.use] = np.arange(n)
        keep = next_[a]
        self.a, self.b, long = spot[a[keep]], spot[b[keep]], np.maximum(long[keep], .0015)
        total, many = np.bincount(self.a, long, n), np.bincount(self.a, minlength=n)
        self.w = 2 / total[self.a] / long * (total / np.maximum(many, 1))[self.a]
        self.sum = np.bincount(self.a, self.w, n)[:, None]
        self.loose = 1 if hold is None else ~hold[self.use][:, None]
        self.diag = np.maximum(np.bincount(self.b, self.w ** 2 * (1 if hold is None else self.loose[self.a, 0]), n)[:, None] + self.sum ** 2, 1e-9)

    def bend(self, x):
        """How much the skin bends at each point, and what that does to the points around it."""
        add = lambda to, of, y: np.stack([np.bincount(to, self.w * y[of, k], len(y)) for k in range(3)], 1) - self.sum * y
        return add(self.b, self.a, add(self.a, self.b, x) * self.loose)

    def smooth(self, x, part=1):
        """The skin that bends the least between the points around it."""
        y = x[self.use]
        y = follow_down(y, np.where(self.inner, -self.bend(y), 0), self.diag, lambda p: np.where(self.inner, self.bend(p), 0), 900, 1e-9)
        x = x.copy()
        x[self.free] += (part * self.part)[:, None] * (y[self.inner[:, 0]] - x[self.free])
        return x


# ---------- one shoulder ----------

class Shoulder:
    def __init__(self, body, side, skin):
        self.body, self.side, self.sign = body, side, 1 if side == "Left" else -1
        self.joint, elbow = (body.spots[side + n] for n in ("Arm", "ForeArm"))
        self.long = np.linalg.norm(elbow - self.joint)
        self.along = (elbow - self.joint) / self.long
        self.fill(skin)
        self.hold_corners(skin)
        self.carry_skin(skin)

    def around(self, p):
        """For each point: how far along the upper arm it is, how far from the bone, and how far from the joint."""
        t = (p - self.joint) @ self.along
        return t, np.linalg.norm(p - self.joint - np.outer(t, self.along), axis=1), np.linalg.norm(p - self.joint, axis=1)

    def fill(self, skin):
        """Cubes for everything inside the skin, from the middle of the chest to the elbow."""
        j, sign, tree = self.joint, self.sign, self.body.tree
        low = np.array([min(-.02 * sign, j[0] + sign * .30), j[1] - .22, j[2] - .32])
        high = np.array([max(-.02 * sign, j[0] + sign * .30), j[1] + .24, j[2] + .20])
        self.low, self.size = low, np.ceil((high - low) / CELL).astype(int)
        index = np.stack(np.meshgrid(*[np.arange(n) for n in self.size], indexing="ij"), -1).reshape(-1, 3)
        middle = low + (index + .5) * CELL
        t, off, _ = self.around(middle)
        solid = [k for k in np.flatnonzero((t < .95 * self.long) | (off > .12)) if inside(tree, Vector(middle[k].tolist()))]
        cube = np.zeros(self.size, bool)
        cube[tuple(index[solid].T)] = True
        inner = cube.copy()
        spot = np.floor((skin - low) / CELL).astype(int)
        self.fits = ((spot >= 0) & (spot < self.size)).all(1)
        cube[tuple(spot[self.fits].T)] = True  # the skin itself is always inside a cube. These are only half full
        cubes = np.argwhere(cube)
        corners = (cubes[:, None] + np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])).reshape(-1, 3)
        used = np.unique(corners, axis=0)
        self.ids = np.full(self.size + 1, -1)
        self.ids[tuple(used.T)] = np.arange(len(used))
        self.grid = Grid(low + used * CELL, self.ids[tuple(corners.T)].reshape(-1, 8), np.where(inner[tuple(cubes.T)], 1.0, .5))

    def hold_corners(self, skin):
        """Which corners the bones hold: the arm bone, the shoulder blade, and the ribs with everything far away."""
        body, rest, j, sign = self.body, self.grid.rest, self.joint, self.sign
        found = [body.tree.find_nearest(Vector(p.tolist())) for p in rest]
        deep = np.array([far * (1 if (Vector(p.tolist()) - hit).dot(normal) < 0 else -1) for p, (hit, normal, _, far) in zip(rest, found)])
        owner = np.array([body.corner[face] for _, _, face, _ in found])
        t, off, far = self.around(rest)
        x, z = rest[:, 0] * sign, rest[:, 2]
        middle = j[0] * sign
        self.turned = ramp(t / self.long / FULL)  # how much of the arm's turn about itself each corner makes
        self.arm = (off < .016) & (t > -.004) | (far < .022) | (body.share(self.side)[owner] > .5) & (t > .60 * self.long)
        blade = (np.abs(x - middle + .0625) < .0525) & (np.abs(z - j[2] + .0275) < .0725) & (rest[:, 1] > j[1])
        blade &= (deep > .006) & (deep < .024) & (x > middle - .115 + .45 * np.maximum(j[2] - .02 - z, 0))
        blade |= np.linalg.norm(rest - j - np.array([-sign * .012, .012, .028]), axis=1) < .017  # the roof of the shoulder
        ribs = (deep > .034) & (x < middle - .062) & (far > .085) & (z < j[2] + .03)
        ribs |= (x < .012) | (z < j[2] - .26) | (far > .27) | (body.share("Neck", "Head", "Hair")[owner] > .5)
        self.blade = blade & ~self.arm
        self.free = ~(self.arm | self.blade | ribs)

    def carry_skin(self, skin):
        """The skin that rides on the cubes, how much of it is new, and which corners carry each point."""
        t, _, far = self.around(skin)
        arm, x = self.body.share(self.side), skin[:, 0] * self.sign
        part = np.where(arm > .5, 1 - ease((t / self.long - END[0]) / (END[1] - END[0])), 1.0)
        part *= (x > 0) * ease((.31 - far) / .05) * (1 - ease((self.body.share("Neck", "Head", "Hair") - .3) / .5))
        part[~self.fits] = 0
        self.skin = np.flatnonzero(part > 0)
        self.part, self.points = part[self.skin], skin[self.skin]
        q = (self.points - self.low) / CELL
        base = np.rint(q).astype(int)
        d = q - base
        w = np.stack([.5 * (.5 - d) ** 2, .75 - d ** 2, .5 * (.5 + d) ** 2])  # a soft share for the 3 corners on each axis
        self.near, self.near_w = [], []
        for i, j, k in np.ndindex(3, 3, 3):
            at = base + np.array([i, j, k]) - 1
            good = ((at >= 0) & (at <= self.size)).all(1)
            id = np.full(len(q), -1)
            id[good] = self.ids[tuple(at[good].T)]
            self.near.append(id)
            self.near_w.append(w[i, :, 0] * w[j, :, 1] * w[k, :, 2] * (id >= 0))
        self.near_w /= np.sum(self.near_w, 0)
        spot = np.full(len(skin), -1)
        spot[self.skin] = np.arange(len(self.skin))
        ends = spot[self.body.edges]
        keep = (ends >= 0).all(1)
        self.a, self.b = ends[keep].T
        self.most = LONGEST * np.maximum(self.body.long[keep], .002)
        faces = spot[self.body.faces]
        self.faces = faces[(faces >= 0).all(1)]
        many = np.bincount(self.b, minlength=len(self.skin)) + np.bincount(self.a, minlength=len(self.skin))
        whole = np.bincount(self.body.edges.ravel(), minlength=len(skin))[self.skin]
        self.edge = (many < whole)[:, None]  # here the soft skin ends
        stands = self.body.stands[self.skin]
        self.lines = Lines(self.faces)
        self.was, self.flat = self.hollow(stands), self.lines.bend(stands) < SHARP[1]
        away = stands - np.array(self.body.rig.rest_head[self.side + "Arm"])
        self.top = (np.linalg.norm(away, axis=1) < TOPS * self.body.thick[self.side]) & (away[:, 2] > -.015)

    def carry(self, x):
        """Where the skin is when the corners are at x."""
        g = self.grid
        f = g.shape(x)
        bent = np.stack([np.bincount(g.flat, np.repeat(f[:, i, j], 8), len(x)) / g.many for i, j in np.ndindex(3, 3)], 1).reshape(-1, 3, 3)
        return sum(w[:, None] * (x[i] + np.einsum("nij,nj->ni", bent[i], self.points - g.rest[i])) for i, w in zip(self.near, self.near_w))

    def hollow(self, p):
        """How deep each point lies under the smooth skin around it."""
        n = len(p)
        add = lambda to, v: np.stack([np.bincount(to, v[:, k], n) for k in range(3)], 1)
        beside = np.maximum(np.bincount(self.a, minlength=n) + np.bincount(self.b, minlength=n), 1)[:, None]
        s = p
        for _ in range(WIDE):
            s = np.where(self.edge, p, .5 * s + .5 * (add(self.a, s[self.b]) + add(self.b, s[self.a])) / beside)
        x, y, z = (s[self.faces[:, k]] for k in range(3))
        flat = np.cross(y - x, z - x)
        out = sum(add(self.faces[:, k], flat) for k in range(3))
        out /= np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]
        return ((s - p) * out).sum(1)

    def close_folds(self, skins):
        """Where the skin folds together on top of the shoulder, one smooth piece of skin lies over the fold."""
        body, lines = self.body, self.lines
        for deepest in (FOLD, 1):  # the second time it looks only for sharp edges that are left at the rim of the new skin
            deep = np.where(self.top, [self.hollow(p) - np.maximum(self.was, 0) for p in skins], 0)
            sharp = np.where(self.top[lines.ends].any(1) & self.flat, [lines.bend(p) for p in skins], 0)
            fold = (deep > deepest).any(0)
            fold[lines.ends[(sharp > SHARP[0]).any(0)]] = True
            print(f"{self.side} shoulder: {fold.sum()} points in a fold, {deep.max() * 1000:.1f} mm deep, {sharp.max():.0f} degrees sharp")
            if not fold.any():
                break
            patch = Patch(body.stands, body.edges, self.skin[fold], np.full(len(body.stands), REACH))
            strong = np.maximum(ease(deep.max(1) / deepest - 1), ease((sharp.max(1) - SHARP[1]) / (SHARP[0] - SHARP[1])))
            body.level[patch.free] = np.maximum(body.level[patch.free], patch.part * strong.max() * (1 - body.seen[patch.free]))
            whole, out, only = body.rest.copy(), [], np.zeros(len(body.rest))
            only[patch.free] = ease(patch.part * 4)
            for p, k in zip(skins, strong):
                whole[self.skin] = p
                out.append(self.slide(body.renew(patch, whole, k)[self.skin], only[self.skin]))
            skins = np.array(out)
        return skins

    def slide(self, p, only=1):
        """Skin that is pulled too long slides together, and takes the skin around it along. So no spot has to give alone."""
        n, moved, part = len(p), np.zeros_like(p), (self.part * only)[:, None]
        add = lambda to, v: np.stack([np.bincount(to, v[:, k], n) for k in range(3)], 1)
        beside = np.maximum(np.bincount(self.a, minlength=n) + np.bincount(self.b, minlength=n), 1)[:, None]
        for _ in range(SLIDES):
            now = p + moved * part
            way = now[self.b] - now[self.a]
            long = np.linalg.norm(way, axis=1)
            tight = np.flatnonzero(long > self.most)
            a, b, pull = self.a[tight], self.b[tight], way[tight] * (.5 - .5 * self.most[tight] / long[tight])[:, None]
            many = np.bincount(a, minlength=n) + np.bincount(b, minlength=n)
            step = (add(a, pull) - add(b, pull)) / np.maximum(many, 1)[:, None]
            for _ in range(SPREAD):
                step = .5 * step + .5 * (add(self.a, step[self.b]) + add(self.b, step[self.a])) / beside
            moved += step
        return p + moved * part

    # ---------- the movement ----------

    def now(self, chest, base):
        """The arm as the chest sees it: its swing from the resting shape, its turn about itself, and where its joint is."""
        rig, first = self.body.rig, Vector(self.along.tolist())
        turn = chest.inverted() @ rig.turned(self.side + "Arm").to_quaternion() @ self.body.turns[self.side + "Arm"].inverted()
        swing = first.rotation_difference(turn @ first)
        t = swing.inverted() @ turn
        about = 2 * math.atan2(Vector((t.x, t.y, t.z)).dot(first), t.w)
        joint = chest.inverted() @ (rig.head(self.side + "Arm") - base) + Vector(self.body.spots["Spine2"].tolist())
        return swing, (about + math.pi) % (2 * math.pi) - math.pi, np.array(joint)

    def hold(self, swing, about, joint):
        """Put the corners that a bone holds where the bones are now."""
        rest, new = self.grid.rest - self.joint, self.grid.rest.copy()
        new[self.arm] = rotate(rest[self.arm], self.along, about * self.turned[self.arm]) @ np.array(swing.to_matrix()).T + joint
        up = lambda v: math.degrees(math.acos(max(-1, min(1, -v[2]))))  # 0 hangs down, 180 is straight up
        high, before = up(swing @ Vector(self.along.tolist())), up(self.along)
        rise = BLADE * (max(high - 30, 0) - max(before - 30, 0))
        blade = (Quaternion((0, 1, 0), -self.sign * math.radians(rise)) @ Quaternion((1, 0, 0), math.radians(TILT * (high - before) / 180)))
        new[self.blade] = rest[self.blade] @ np.array(blade.to_matrix()).T + joint
        return new

    def shapes(self, moments):
        """The skin at each moment. Every moment starts from the one before it, in small steps."""
        x, old, out = self.grid.rest, (Quaternion(), 0.0, self.joint), []
        for new in moments:
            far = math.degrees(max(old[0].rotation_difference(new[0]).angle, abs(new[1] - old[1])))
            steps = max(1, math.ceil(far / STEP))
            for n in range(1, steps + 1):
                k = n / steps
                held = self.hold(old[0].slerp(new[0], k), old[1] + (new[1] - old[1]) * k, old[2] + (new[2] - old[2]) * k)
                x = self.grid.settle(np.where(self.free[:, None], x, held), self.free, ROUNDS if n < steps else LAST)
            old = new
            whole = self.body.rest.copy()
            whole[self.skin] = self.carry(x)
            out.append(self.slide(self.body.renew(self.body.patches[self.side], whole)[self.skin]))
        return self.close_folds(np.array(out))


# ---------- the whole body ----------

class Raised:
    """Both shoulders. learn(take) works out the movement once, and follow(k) puts the skin where it is at k."""

    def __init__(self, rig, meshes, skin, half=False):
        self.rig, self.names, self.parts, self.half = rig, list(rig.bones), [], half
        stands, edges, faces, weights, first = [], [], [], [], 0
        for m in meshes:
            stands += [m.matrix_world @ v.co for v in m.data.vertices]
            edges += [[first + i for i in e.vertices] for e in m.data.edges]
            faces += [tuple(first + i for i in f.vertices) for f in m.data.polygons]
            groups = {g.index: self.names.index(n) for g in m.vertex_groups if (n := g.name.split(":")[-1].replace("mixamorig", "")) in self.names}
            table = np.zeros((len(m.data.vertices), len(self.names)))
            for v in m.data.vertices:
                for g in v.groups:
                    if g.group in groups:
                        table[v.index, groups[g.group]] = g.weight
            weights.append(table)
            self.parts.append((m, first, first + len(table), np.linalg.inv(np.array(m.matrix_world))))
            first += len(table)
        stands, self.edges, self.weights, self.corner = np.array(stands), np.array(edges), np.concatenate(weights), [f[0] for f in faces]
        self.stands, self.faces = stands, np.array([(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)])
        self.long = np.linalg.norm(stands[self.edges[:, 0]] - stands[self.edges[:, 1]], axis=1)
        # the arms half open
        out = {side: Quaternion((0, 0, 1), -sign * math.radians(AHEAD)) @ Vector((0, -sign, 0)) for side, sign in (("Left", 1), ("Right", -1))}
        rig.pose({side + "Arm": Quaternion(axis, math.radians(OPEN)) for side, axis in out.items()}, "none", Vector())
        skin.follow()
        self.rest = skin_now(meshes).astype(float)
        self.spots = {n: np.array(rig.head(n)) for n in self.names}
        self.turns = {n: rig.turned(n).to_quaternion() for n in self.names}
        self.level, self.patches, self.thick = np.zeros(first), {}, {}
        self.seen, self.fine = np.zeros(first), np.zeros(first)
        if half:
            self.look_at_detail()
            for side in out:
                self.heal(side)
        for side in out:
            self.patches[side] = self.patch(side, stands)
            self.level[self.patches[side].free] = self.patches[side].part * (1 - self.seen[self.patches[side].free])
        self.tree = BVHTree.FromPolygons(self.rest.tolist(), faces)
        self.sides = [Shoulder(self, side, self.rest) for side in out]
        self.learned = None
        for m, *_ in self.parts:
            m.data.attributes.new("Level", "FLOAT", "POINT")
            modifier(m)

    def share(self, *names):
        """How much each point of the skin belongs to these bones. A side means its whole arm."""
        mine = [i for i, n in enumerate(self.names) if n in names or n.startswith(names) and n.endswith(("Arm", "Hand", "Thumb", "Thumb2"))
                or n.startswith(names) and "Fingers" in n]
        return self.weights[:, mine].sum(1)

    def patch(self, side, stands):
        """The smooth skin of one shoulder: wide in the armpit, narrow on top, so the round shoulder muscle stays."""
        arm, joint, elbow = self.share(side), *(np.array(self.rig.rest_head[side + n]) for n in ("Arm", "ForeArm"))
        way, off = elbow - joint, stands - joint
        t = off @ way / (way @ way)
        thick = np.median(np.linalg.norm(off - t[:, None] * way, axis=1)[(arm > .9) & (np.abs(t - .5) < .12)])
        self.thick[side] = thick
        line = np.unique(self.edges[(arm[self.edges] - .5).prod(1) < 0])  # here the arm ends and the body begins
        line = line[np.linalg.norm(off[line], axis=1) < .3]
        pit = CORNER if self.half else ARMPIT
        patch = Patch(stands, self.edges, line, thick * (pit + (TOP - pit) * ease((off[:, 2] - .005) / .05)))
        self.rest = self.renew(patch, self.rest, 1 - ease((off[patch.free, 2] + .02) / .05))  # the armpit of the resting shape too
        print(f"{side} arm: {thick * 100:.1f} cm from the bone to the skin, {len(patch.free)} points of smooth skin")
        return patch

    def normals(self, p):
        x, y, z = (p[self.faces[:, k]] for k in range(3))
        flat = np.cross(y - x, z - x)
        out = np.stack([sum(np.bincount(self.faces[:, k], flat[:, c], len(p)) for k in range(3)) for c in range(3)], 1)
        return out / np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]

    def renew(self, patch, x, part=1):
        """The smooth skin, with the fine detail of the statue on it: the strap of a top, a collar bone, the edge of a muscle."""
        x = patch.smooth(x, part)
        if self.half:
            x[patch.free] += (part * patch.part * self.fine[patch.free])[:, None] * self.normals(x)[patch.free]
        return x

    def look_at_detail(self):
        """fine: how high each point of the statue lies over its softly smoothed skin."""
        a, b = np.concatenate([self.edges, self.edges[:, ::-1]]).T
        many, s = np.maximum(np.bincount(a, minlength=len(self.stands)), 1)[:, None], self.stands
        for _ in range(FINE):
            s = .5 * s + .5 * np.stack([np.bincount(a, s[b, k], len(s)) for k in range(3)], 1) / many
        self.fine = MOST * np.tanh(((self.stands - s) * self.normals(s)).sum(1) / MOST)
        self.seen = np.ones(len(s))

    def hidden(self, side):
        """The skin that nobody could see on the statue, because the arm lay on the chest. The cut left its scars there."""
        arm, faces = self.share(side) > .5, self.faces
        near = np.linalg.norm(self.stands - np.array(self.rig.rest_head[side + "Arm"]), axis=1) < .3
        normal, out = self.normals(self.stands), np.zeros(len(arm), bool)
        for mine in (arm, ~arm):
            tree = BVHTree.FromPolygons(self.stands.tolist(), faces[(~mine & near)[faces].all(1)].tolist())
            for n in np.flatnonzero(mine & near):
                p = Vector(self.stands[n].tolist())
                hit, way, _, far = tree.find_nearest(p)
                out[n] = (far < HIDDEN or (p - hit).dot(way) < 0 and far < .04) and way.dot(Vector(normal[n].tolist())) < -.3
        return out

    def heal(self, side):
        """New skin where the arm lay on the chest, on both sides, up to the corner between them. The corner stays."""
        arm, hidden = self.share(side) > .5, self.hidden(side)
        cross = arm[self.edges[:, 0]] != arm[self.edges[:, 1]]
        hold = np.zeros(len(arm), bool)
        hold[self.edges[cross]] = True
        corner = np.flatnonzero(hold & hidden)
        ends = self.edges[hold[self.edges].all(1)]
        a, b = np.concatenate([ends, ends[:, ::-1]]).T
        for _ in range(20):  # the line of the corner runs evenly from the front to the back
            s = np.stack([np.bincount(a, self.rest[b, k], len(arm)) for k in range(3)], 1) / np.maximum(np.bincount(a, minlength=len(arm)), 1)[:, None]
            self.rest[corner] = .5 * self.rest[corner] + .5 * s[corner]
        patch = Patch(self.stands, self.edges[~cross], np.flatnonzero(hidden), np.full(len(arm), HEAL), hold)
        self.seen = np.minimum(self.seen, ease((np.minimum(patch.far, 2) - .5) / .7))
        self.fine *= self.seen
        self.rest = patch.smooth(self.rest)
        print(f"{side} side: {hidden.sum()} points were covered, {len(patch.free)} got new, {len(corner)} in the corner")

    def chest(self):
        return self.rig.turned("Spine2").to_quaternion() @ self.turns["Spine2"].inverted(), self.rig.head("Spine2")

    def high(self, take):
        """How far the upper arms go up, in degrees from the trunk. 0 hangs down, and 90 is level with the shoulders."""
        most = 0
        for k in self.places(take, 17):
            take.bones(k)
            down = self.rig.head("Hips") - self.rig.head("Neck")
            most = max(most, *(math.degrees((self.rig.head(side + "ForeArm") - self.rig.head(side + "Arm")).angle(down)) for side in ("Left", "Right")))
        return most

    @staticmethod
    def places(take, count):
        """So many moments with the same space between them, and every key moment of the text."""
        return sorted({n / max(count - 1, 1) for n in range(count)} | {at for _, at, _ in take.moments})

    def learn(self, take):
        """The shape of both shoulders at a few moments of the movement."""
        high = self.high(take)
        if self.half and high > HIGH:
            sys.exit(f'{take.body}: the upper arms go up to {high:.0f} degrees. "raised": "half" is for {HIGH} at most. Write "raised": true')
        if not self.half and high < 90:
            print(f'LOOK: {take.body}, the upper arms only go up to {high:.0f} degrees. "raised": "half" keeps more of the armpit')
        def look(places):
            found = []
            for k in places:
                take.bones(k)
                found.append([side.now(*self.chest()) for side in self.sides])
            turns = np.unwrap([[about for _, about, _ in row] for row in found], axis=0)  # past half a circle it goes on, it does not jump back
            return [[(swing, turn, joint) for (swing, _, joint), turn in zip(way, turns[:, n])] for n, way in enumerate(zip(*found))]

        places = self.places(take, 17)
        ways = look(places)
        def far(a, b):
            """How far one arm has moved between two moments, in degrees. A centimeter at the joint counts like 6 degrees."""
            return math.degrees(max(a[0].rotation_difference(b[0]).angle, abs(a[1] - b[1]), np.linalg.norm(a[2] - b[2]) * 10))
        still = max(far(way[0], other) for way in ways for other in way) < .05
        # How far it would go in the whole movement, if it always was as fast as where it is fastest. A short high moment counts too
        fast = max(far(a, b) / (n - m) for way in ways for a, b, m, n in zip(way, way[1:], places, places[1:]))
        count = 1 if still else max(4, math.ceil(fast / MOMENTS) + 1)
        self.at = [n / max(count - 1, 1) for n in range(count)]
        if count > 1:  # the skin is learned at every key moment too, in place of an even moment that is very close to it
            keys = [at for _, at, _ in take.moments]
            self.at = sorted({k for k in self.at if all(abs(k - key) * (count - 1) > .3 for key in keys)} | {0, *keys, 1})
        self.learned = [side.shapes(way) for side, way in zip(self.sides, look(self.at))]
        for m, a, b, _ in self.parts:
            # The skin is smooth here now, so the picture with fine detail does not fit it any more. marble() fades it out.
            m.data.attributes["Level"].data.foreach_set("value", self.level[a:b].astype(np.float32))
        print(f"Raised arms: {len(self.at)} moments")

    def follow(self, k=None):
        """Put the soft shoulders into the skin. k: how far the movement is, from 0 to 1. None: nothing is raised."""
        skin, blend = np.zeros((len(self.rest), 3)), np.zeros(len(self.rest))
        if k is not None and self.learned:
            chest, base = self.chest()
            for side, shapes in zip(self.sides, self.learned):
                p = between(shapes, k, self.at) - self.spots["Spine2"]
                skin[side.skin], blend[side.skin] = p @ np.array(chest.to_matrix()).T + np.array(base), side.part
        for m, a, b, inv in self.parts:
            m.data.attributes["RaisedPosition"].data.foreach_set("vector", (skin[a:b] @ inv[:3, :3].T + inv[:3, 3]).astype(np.float32).ravel())
            m.data.attributes["RaisedBlend"].data.foreach_set("value", blend[a:b].astype(np.float32))
            m.data.update()
        bpy.context.view_layer.update()


def between(shapes, k, at):
    """A smooth way through the learned moments (Catmull-Rom, also when the moments are not evenly spaced). at: where they are, from 0 to 1.
    The arm stands still at the start and at the end, and goes the same way back. So it has no speed there."""
    if len(shapes) == 1:
        return shapes[0]
    k, last = min(max(k, 0), 1), len(at) - 1
    n = min(bisect_right(at, k), last) - 1
    wide = at[n + 1] - at[n]
    t = (k - at[n]) / wide
    b, c = shapes[n], shapes[n + 1]

    def speed(i):
        if i in (0, last):
            return 0
        before, after = at[i] - at[i - 1], at[i + 1] - at[i]
        return ((shapes[i] - shapes[i - 1]) * (after / before) + (shapes[i + 1] - shapes[i]) * (before / after)) * (wide / (before + after))
    one, two = speed(n), speed(n + 1)
    return b + one * t + (3 * (c - b) - 2 * one - two) * t ** 2 + (one + two - 2 * (c - b)) * t ** 3


def modifier(m):
    """Mix the soft shoulders into the finished skin."""
    m.data.attributes.new("RaisedPosition", "FLOAT_VECTOR", "POINT")
    m.data.attributes.new("RaisedBlend", "FLOAT", "POINT")
    tree = bpy.data.node_groups.new("Raised arms", "GeometryNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    node, link = tree.nodes.new, tree.links.new
    put, mix = node("GeometryNodeSetPosition"), node("ShaderNodeMix")
    mix.data_type = "VECTOR"
    link(node("NodeGroupInput").outputs[0], put.inputs["Geometry"])
    link(put.outputs[0], node("NodeGroupOutput").inputs[0])
    for name, kind, socket in (("RaisedPosition", "FLOAT_VECTOR", 5), ("RaisedBlend", "FLOAT", 0)):
        get = node("GeometryNodeInputNamedAttribute")
        get.data_type = kind
        get.inputs["Name"].default_value = name
        link(get.outputs[0], mix.inputs[socket])
    link(node("GeometryNodeInputPosition").outputs[0], mix.inputs[4])
    link(mix.outputs[1], put.inputs["Position"])
    m.modifiers.new("Raised arms", "NODES").node_group = tree
