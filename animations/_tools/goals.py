"""Goals: feet that stay on the floor, hands that stay on the bar, two palms under one weight.

Rig in body.py uses the class Goals. Each goal there turns bones that are posed already, until a hand or a foot is where it
belongs. Search, at the end, is for the goals of the movement text. It changes the numbers of the text until they are true.
An arm or a leg never gets longer. How professionals do it: _shared/methods/goals.md
"""
import math
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from common import short
from measure import WEIGHTS, gap_above, overlap, skin_now, tilt
from motion import AXES, LONG

# Two open hands under one plate, in degrees. turn: the fingers point in. lift: the fingers are higher than the wrists.
PLATE = {"turn": 10, "lift": 8}


class Goals:
    # ---------- feet ----------

    def over_the_feet(self):
        """How far the hips have to travel, so that both feet are where they stood."""
        gaps = [at - self.head(s + "Foot") for s, at in self.stand.items()]
        shift = (gaps[0] + gaps[1]) / 2
        for side, at in self.stand.items():  # low enough for both legs to reach the floor
            hip, knee, foot = (self.head(side + n) for n in ("UpLeg", "Leg", "Foot"))
            reach = ((knee - hip).length + (foot - knee).length) * 0.999
            flat = (hip + shift - at).to_2d().length
            shift.z = min(shift.z, at.z + math.sqrt(max(reach ** 2 - flat ** 2, 0)) - hip.z)
        return shift

    def feet_flat(self):
        """Bend each leg until the foot is on its place, flat on the floor."""
        for side, at in self.stand.items():
            self.bend(side + "UpLeg", side + "Leg", self.head(side + "Foot"), at)
            self.added[side + "Foot"] = Quaternion()
            self.turn_bone(side + "Foot", self.added[side + "Leg"].inverted())
        bpy.context.view_layer.update()

    # ---------- hands ----------

    def reach(self, side, target):
        """Bend one arm so the hand lands on target. The elbow keeps the side it was posed on."""
        self.bend(side + "Arm", side + "ForeArm", self.grip(side)[0], target)

    def bend(self, upper, lower, g, target):
        """Turn two bones so that point g, at the end of the lower one, lands on target."""
        s, e = self.head(upper), self.head(lower)
        a, b = (e - s).length, (g - e).length
        way = target - s
        far = min(max(way.length, abs(a - b) + .005), (a + b) * .9995)
        self.missing[upper] = abs(way.length - far)  # too far away, or closer than the folded arm can come
        way.normalize()
        out = (e - s) - way * (e - s).dot(way)
        out = out.normalized() if out.length > .001 else Vector((0, 0, -1))
        along = (a * a - b * b + far * far) / (2 * far)
        middle = s + way * along + out * math.sqrt(max(a * a - along * along, 0))
        q1 = (e - s).rotation_difference(middle - s)
        q2 = (q1 @ (g - e)).rotation_difference(s + way * far - middle)
        new_upper = q1 @ self.added[upper]
        new_lower = q2 @ q1 @ self.added[lower]
        before = self.added[short(self.bones[upper].parent.name)]
        self.turn_bone(upper, before.inverted() @ new_upper)
        self.turn_bone(lower, new_upper.inverted() @ new_lower)
        self.added[upper], self.added[lower] = new_upper, new_lower
        for b in self.bones[lower].children:
            below = short(b.name)
            if below in self.added:
                self.added[below] = Quaternion(q2 @ q1) @ self.added[below]
        bpy.context.view_layer.update()

    def line_up(self, side, way):
        """Turn the wrist so the hand's grip runs along a bar. Half of the twist goes to the forearm."""
        if side not in self.hands:
            return
        axis = self.turned(side + "Hand") @ self.hands[side]["axis"]
        way = way if axis.dot(way) > 0 else -way
        self.turn_hand(side, axis.rotation_difference(way))

    def turn_hand(self, side, q):
        """Turn a hand further by q. Half of the twist goes to the forearm."""
        q = -q if q.w < 0 else q  # the short way round
        u = (self.head(side + "Hand") - self.head(side + "ForeArm")).normalized()
        twist = 2 * math.atan2(Vector((q.x, q.y, q.z)).dot(u), q.w)
        fore, hand = side + "ForeArm", side + "Hand"
        new_fore = Quaternion(u, twist / 2) @ self.added[fore]
        new_hand = q @ self.added[hand]
        self.turn_bone(fore, self.added[side + "Arm"].inverted() @ new_fore)
        self.turn_bone(hand, new_fore.inverted() @ new_hand)
        self.added[fore], self.added[hand] = new_fore, new_hand
        bpy.context.view_layer.update()

    def hold_plate(self):
        """Both open hands push up under the top plate of one upright dumbbell. The palms face up, the fingers point
        back and the handle is between the hands. Only the forearms swing in to get there. The upper arms stay."""
        up, spots = Vector((0, 0, 1)), []
        turn, lift = math.radians(PLATE["turn"]), math.radians(PLATE["lift"])
        for side, sign in (("Left", 1), ("Right", -1)):
            h, arm, fore, hand = self.hands[side], side + "Arm", side + "ForeArm", side + "Hand"
            level = Vector((-sign * math.sin(turn), math.cos(turn), 0))
            across = Vector((-sign * math.cos(turn), -math.sin(turn), 0))
            ahead, palm = level * math.cos(lift) + up * math.sin(lift), up * math.cos(lift) - level * math.sin(lift)
            want = (Matrix((ahead, across, palm)).transposed()
                    @ Matrix((h["ahead"], h["axis"], h["palm"]))).to_quaternion()
            to_handle = across * (h["half"] + 0.015) - level * 0.03
            elbow, wrist = self.head(fore), self.head(hand)
            now = wrist - elbow
            x = (-to_handle.x - (want @ h["middle"]).x - elbow.x) / now.length
            x = max(-0.9, min(0.9, x))
            level_x = Vector((0, now.y, now.z)).normalized() * math.sqrt(1 - x * x)
            q = now.rotation_difference(level_x + Vector((x, 0, 0)))
            new_fore = q @ self.added[fore]
            self.turn_bone(fore, self.added[arm].inverted() @ new_fore)
            self.added[fore], self.added[hand] = new_fore, q @ self.added[hand]
            bpy.context.view_layer.update()
            self.turn_hand(side, want @ self.added[hand].inverted())
            spots.append(self.grip(side)[0] + to_handle)
        self.plate = (spots[0] + spots[1]) / 2


# ---------- the goals of a movement text ----------

class Search:
    """Finds the numbers of the text that make its goals true for this body. Each goal names the one number that may change.

    It tries a small step of each number once, and then goes straight for the goal. Each step teaches it more about how the
    body answers (Broyden, A class of methods for solving nonlinear simultaneous equations, 1965)."""

    SKIN = {"gap", "space", "seat", "sole", "balance"}  # these look at the skin. The others need only the bones, which is fast
    THROUGH = .04  # a weight that was deeper than this in the body, half way to the middle of a thigh, may come out on the wrong side
    FINE = {"gap": .0003, "space": .0003, "seat": .0003, "sole": .0003, "balance": .0005, "shoulder": .0003}  # good enough, in meters. Angles: 0.1 degrees

    def __init__(self, take):
        self.take, self.goals, self.parts = take, [], {}
        for n, (name, at, _) in enumerate(take.moments):
            for what, (wanted, number) in take.goals(name).items():
                bone, axis = number.split()
                home = name if {bone, number} & take.text[name].keys() else "always"
                spot, i = (take.text[home], number) if number in take.text[home] else (take.text[home][bone], AXES.index(axis))
                if spot is not take.text[home]:
                    spot.extend([0] * (i + 1 - len(spot)))
                self.goals.append((n, at, what, wanted, home, number, spot, i))

    def read(self):
        """The numbers that may change: degrees, and centimeters for a place."""
        return np.array([spot[i] * (100 if number.startswith("move") else 1) for *_, number, spot, i in self.goals], float)

    def write(self, x):
        for value, (*_, number, spot, i) in zip(x, self.goals):
            spot[i] = float(value) / (100 if number.startswith("move") else 1)
        self.take.read_text()

    def look(self):
        """What each goal measures now."""
        found, last = [], self.take.count - 1
        for n in dict.fromkeys(goal[0] for goal in self.goals):
            mine = [goal for goal in self.goals if goal[0] == n]
            if self.SKIN.intersection(goal[2] for goal in mine):
                self.take.show(mine[0][1] * last)
            else:
                self.take.bones(mine[0][1])
            for _, _, what, *_ in mine:  # "gap" asks gap(), and "LeftLeg upright" asks upright() about that leg
                bone, _, name = what.rpartition(" ")
                found.append(getattr(self, name)(bone or n))
        return np.array(found)

    def run(self):
        wanted = np.array([goal[3] for goal in self.goals])
        fine = np.array([self.FINE.get(goal[2], .1) for goal in self.goals])
        off = lambda: (self.look() - wanted) / fine
        x, now = self.read(), off()
        answer = np.empty((len(x), len(x)))
        for i in range(len(x)):  # how every goal answers when this number changes a little
            step = x.copy()
            step[i] += .5
            self.write(step)
            answer[:, i] = (off() - now) / .5
        for _ in range(25):
            if np.abs(now).max() <= 1:
                break
            step = -np.linalg.lstsq(answer, now, rcond=1e-6)[0]
            if np.abs(step).max() < 1e-6:  # these numbers do not change their goals
                break
            step *= min(1, 12 / np.abs(step).max())
            self.write(x + step)
            then = off()
            answer += np.outer(then - now - answer @ step, step) / (step @ step)
            if np.linalg.norm(then) < np.linalg.norm(now) * 1.5:
                x, now = x + step, then
        self.write(x)
        return x, now * fine + wanted, np.abs(now) > 1

    def through(self, first, x):
        """How deep a weight goes into the body on the straight way from the first guess to the answer, in meters."""
        near, deep = [i for i, goal in enumerate(self.goals) if goal[2] in ("gap", "space")], 0
        for part in np.linspace(0, 1, 5)[:-1] if near and (x != first).any() else ():
            self.write(first + (x - first) * part)
            deep = max(deep, -self.look()[near].min())
        self.write(x)
        return deep

    # ---------- what a goal can measure, on the left side ----------

    def gap(self, n):
        """How far the weight is from the body. When each hand has its own, it is the left one."""
        mine = [x for x in self.take.watch if x.parent.get("hand") != "Right"]
        return -overlap(self.take.meshes, mine or self.take.watch)[0]

    def space(self, n):
        """The same, but more than wanted is fine too. Then the number of the text stays as it is."""
        return min(self.gap(n), next(goal[3] for goal in self.goals if goal[0] == n and goal[2] == "space"))

    def skin(self, *bones):
        """The skin that belongs to these bones, where it is now."""
        if bones not in self.parts:
            own = [{g.index for g in m.vertex_groups if short(g.name) in bones} for m in self.take.meshes]
            self.parts[bones] = np.concatenate([[sum(g.weight for g in v.groups if g.group in mine) > .5 for v in m.data.vertices]
                                                for m, mine in zip(self.take.meshes, own)])
        return skin_now(self.take.meshes)[self.parts[bones]]

    def seat(self, n):
        """How deep the body presses into the pad that it sits on."""
        return -gap_above(self.take, next(x for x in self.take.solids if x.get("rest")))

    def sole(self, n):
        """How high the sole is above the floor."""
        return self.skin("LeftFoot", "LeftToeBase")[:, 2].min()

    def flat(self, n):
        """How many degrees the toes are higher than the heel. 0 stands flat."""
        return tilt(self.take.rig, "Left")

    def balance(self, n):
        """How far the weight of the body is in front of the middle of the feet."""
        y, at = self.skin("LeftFoot", "LeftToeBase")[:, 1], self.take.rig.head
        middle = sum(m * (at(a).y + (at(b).y - at(a).y) * c) for a, b, m, c in WEIGHTS) / sum(w[2] for w in WEIGHTS)
        return (y.min() + y.max()) / 2 - middle

    def shoulder(self, n):
        """How far the shoulder goes up, seen from the chest."""
        rig, chest = self.take.rig, self.take.rig.turned("Spine2")
        stood = rig.stance["LeftShoulder"] @ (rig.rest_head["LeftArm"] - rig.rest_head["LeftShoulder"])
        return (chest.inverted() @ (rig.head("LeftArm") - rig.head("LeftShoulder")) - stood).z

    def level(self, bone):
        """How many degrees an arm or a leg points up. 0 is level."""
        way = self.take.rig.head(LONG[bone]) - self.take.rig.head(bone)
        return math.degrees(math.atan2(way.z, way.to_2d().length))

    def upright(self, bone):
        """How many degrees the upper end of an arm or a leg leans forward, seen from the side. 0 is upright."""
        way = self.take.rig.head(LONG[bone]) - self.take.rig.head(bone)
        return math.degrees(math.atan2(-way.y, way.z) if way.z > 0 else math.atan2(way.y, -way.z))

    def wrist(self, n):
        """How many degrees the hand bends toward its palm. 0 is straight."""
        rig = self.take.rig
        across = (rig.turned("LeftHand") @ rig.hands["Left"]["axis"]).normalized()
        arm, hand = rig.head("LeftHand") - rig.head("LeftForeArm"), rig.head("LeftFingers") - rig.head("LeftHand")
        arm, hand = arm - across * arm.dot(across), hand - across * hand.dot(across)
        return math.degrees(math.atan2(hand.cross(arm).dot(across), arm.dot(hand)))

    def hinge(self, n):
        """How many degrees the upper arm still has to turn around its length, so that the elbow bends like a hinge."""
        rig, bent = self.take.rig, self.take.turns[n].get("LeftForeArm", Quaternion())
        along = (rig.head("LeftForeArm") - rig.head("LeftArm")).normalized()
        flat = lambda v: v - along * v.dot(along)
        now, want = flat(rig.head("LeftHand") - rig.head("LeftForeArm")), flat(rig.added["LeftArm"] @ bent @ rig.along("LeftForeArm"))
        return math.degrees(math.atan2(want.cross(now).dot(along), want.dot(now)))


def goals_hold(take):
    """Look at every goal once more, when the body is on its pad, the arms are off it and the shoulders are soft."""
    search = Search(take)
    for (n, _, what, wanted, *_), now in zip(search.goals, search.look() if search.goals else ()):
        if abs(now - wanted) > (.003 if what in Search.FINE else 1):
            sys.exit(f"Goal missed: {take.body} had {what} {wanted:g} at the {take.moments[n][0]}, but a later step of the script moved it to {now:.3g}")


def reach_goals(take):
    """Make every goal of the text true for this body, or say which one it cannot reach."""
    search = Search(take)
    if not search.goals:
        return
    missed, first = [], search.read()
    answer, *found = search.run()
    for (n, _, what, wanted, home, number, *_), x, now, lost in zip(search.goals, answer, *found):
        size, unit = (1000, "mm") if what in Search.FINE else (1, "degrees")
        goal, got = f"{what} {wanted * size:.1f} {unit} at the {take.moments[n][0]}", f"{round(now * size, 1) + 0:.1f}{' or more' if what == 'space' else ''} with {number} {x:.1f}"
        take.reached[f"Goal: {goal}"] = got
        print(f"{take.body}: {goal}. Found: {got}, in {home}")
        missed += [f"Goal missed: {take.body} cannot reach {goal}. It stays at {got}. Look at the stance and the equipment first"] if lost else []
    if missed:
        sys.exit("\n".join(missed))
    deep = search.through(first, answer)
    if deep > search.THROUGH:
        sys.exit(f"Goal unclear: on the way from the first guess to the answer, the weight goes {deep * 100:.1f} cm through {take.body}. It may be on the "
                 "wrong side now. Write a first guess that keeps the weight outside of the body, on the side where it belongs")
