"""Goals: feet that stay on the floor, hands that stay on the bar, two palms under one weight.

Rig in body.py uses these. Each one turns bones that are posed already, until a hand or a foot is where it belongs.
An arm or a leg never gets longer. How professionals do it: _shared/methods/goals.md
"""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

from common import short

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
        if getattr(self, "raised", None):
            self.raised.follow(self)
