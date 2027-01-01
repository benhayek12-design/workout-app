"""The bones of one character: the standard stance, hands that close, and every turn of a bone.

Goals in goals.py keep the feet and the hands in place. The skin has its own scripts: elbows.py, hips.py and raised.py.
"""
import sys

from common import *  # noqa: F403
from goals import PLATE, Goals
from mathutils import Quaternion
from motion import LONG


class Rig(Goals):
    def __init__(self, arm, joints=None):
        self.arm = arm
        self.bones = {short(b.name): b for b in arm.pose.bones}
        self.order = [b for b in arm.data.bones if b.parent is None]
        for b in self.order:
            self.order.extend(b.children)
        world = arm.matrix_world.to_3x3().normalized()
        self.rest = {short(b.name): world @ b.matrix_local.to_3x3().normalized() for b in arm.data.bones}
        self.rest_head = {short(b.name): arm.matrix_world @ b.head_local for b in arm.data.bones}
        self.stance = self.straighten(joints or {})
        self.hands = {}
        self.base = Vector()
        self.pose({}, "none", Vector())

    def stand_on_floor(self, meshes):
        """Levels each sole, puts both feet on the floor and the hips over the middle."""
        soles, up = {}, Vector((0, 0, 1))
        for side in ("Left", "Right"):
            foot, toe = side + "Foot", side + "ToeBase"
            points = []
            for m in meshes:
                groups = {g.index for g in m.vertex_groups if short(g.name) in (foot, toe)}
                points += [m.matrix_world @ v.co - self.rest_head[foot] for v in m.data.vertices
                           if sum(g.weight for g in v.groups if g.group in groups) > 0.8]
            if not points or toe not in self.bones:
                continue
            ball = self.rest_head[toe] - self.rest_head[foot]
            for _ in range(8):
                turn = self.stance[foot]
                ahead = turn @ ball
                ahead.z = 0
                long = ahead.length
                ahead.normalize()
                across = ahead.cross(up)
                now = [turn @ p for p in points]
                back = [p for p in now if p.dot(ahead) < .1 * long]
                pad = [p for p in now if .65 * long < p.dot(ahead) < 1.05 * long]
                if len(back) < 10 or len(pad) < 10:
                    break  # this rig ties the heel to the shin: leave the foot as it was built
                heel = min(back, key=lambda p: p.z)
                middle = sum(p.dot(across) for p in pad) / len(pad)
                one = min((p for p in pad if p.dot(across) < middle), key=lambda p: p.z)
                two = min((p for p in pad if p.dot(across) >= middle), key=lambda p: p.z)
                flat = (one - heel).cross(two - heel).normalized()
                if flat.z < 0:
                    flat.negate()
                self.stance[foot] = flat.rotation_difference(up) @ turn
            soles[side] = -min((self.stance[foot] @ p).z for p in points)
        self.pose({}, "none", Vector())
        hips = self.head("Hips")
        ankle = {s: self.head(s + "Foot") for s in ("Left", "Right")}
        # Each ankle stands as high above the floor as its own sole is deep.
        self.stand = {s: Vector((p.x - hips.x, p.y, soles.get(s, p.z))) for s, p in ankle.items()}
        self.base = Vector((-hips.x, 0, min(self.stand[s].z - ankle[s].z for s in ankle)))
        self.pose({}, "none", Vector())

    def straighten(self, joints):
        """Every character starts from the standard stance, even one built in a T-pose or leaning on one leg.
        Returns, for each bone, the turn from how it was built to how it stands in _shared/stance.json."""
        want = {k: to_blender(v) for k, v in read_json(ROOT / "_shared/stance.json").items() if k != "about"}
        for k in [k for k in want if k.startswith("Left")]:
            x, y, z = want[k]
            want["Right" + k[4:]] = Vector((-x, y, z))
        have, left = self.rest_head, Vector((1, 0, 0))

        def frame(side, up):
            x = side.normalized()
            y = up.cross(x).normalized()
            return Matrix((x, y, x.cross(y))).transposed()

        hips = (have["LeftUpLeg"] - have["RightUpLeg"]).normalized()
        chest = (have["LeftArm"] - have["RightArm"]).normalized()
        body = [n for n in ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head") if n in have]
        limbs = {"Shoulder": "Arm", "Arm": "ForeArm", "ForeArm": "Hand", "UpLeg": "Leg", "Leg": "Foot",
                 "Foot": "ToeBase"}
        stance = {}
        for b in self.order:
            name = short(b.name)
            side = next((s for s in ("Left", "Right") if name.startswith(s)), "")
            after = side + limbs.get(name[len(side):], "")
            if name in body[:-1]:
                after = body[body.index(name) + 1]
                part = min(body.index(name) / max(body.index("Neck") - 1, 1), 1)
                turn = (frame(left, want[after] - want[name])
                        @ frame(hips.lerp(chest, part), have[after] - have[name]).inverted()).to_quaternion()
            elif name == "Head":
                turn = rotation([0, joints.get("turn_head", 0), 0]).to_quaternion()
            elif side and after in have and after != side:
                turn = (have[after] - have[name]).rotation_difference(want[after] - want[name])
            elif name.endswith("ToeBase") and "LeftToeEnd" in joints:  # flat toes, even if the heel was up
                ends = [joints.get(side + p) or [-joints["Left" + p][0], *joints["Left" + p][1:]]
                        for p in ("ToeBase", "ToeEnd")]
                turn = (to_blender(ends[1]) - to_blender(ends[0])).rotation_difference(
                    want[side + "ToeEnd"] - want[name])
            else:  # hands, fingers and anything extra follow the bone above
                turn = stance[short(b.parent.name)] if b.parent else Quaternion()
            stance[name] = turn
        return stance

    def head(self, name):
        return self.arm.matrix_world @ self.bones[name].head

    # ---------- hands ----------

    def close_hands(self, joints, sides, radius=0.015, flat_hand=False):
        """Work out, once per character, how each hand closes on a handle of this radius.
        flat_hand keeps the hand open instead, to push against a plate."""
        self.hands = {}
        data = joints.get("hand") if joints else None
        for side in sides if data and "LeftThumb2" in self.bones else ():
            flip = 1 if side == "Left" else -1
            at = lambda p: to_blender((p[0] * flip, p[1], p[2]))
            head = lambda n: self.rest_head[side + n]
            knuckle = head("Fingers")
            across = (at(data["index"][0]) - at(data["pinky"][0])).normalized()  # little finger to first finger
            ahead = knuckle - head("Hand")
            ahead = (ahead - across * ahead.dot(across)).normalized()
            palm = across.cross(ahead)
            tip = at([(a + b) / 2 for a, b in zip(data["index"][3], data["pinky"][3])]) - at(
                [(a + b) / 2 for a, b in zip(data["index"][0], data["pinky"][0])])
            if tip.dot(palm) < 0:
                palm.negate()
            thick = data["thick"]
            if flat_hand:
                self.hands[side] = self.open_hand(side, data, at, ahead, across, palm, knuckle, tip)
                continue
            # The handle lies against the palm, just under the knuckles.
            middle = knuckle + palm * (radius + thick * 1.25) - ahead * 0.004
            flat = lambda v: Vector((v.dot(ahead), v.dot(palm)))
            ends = [head("Fingers2"), head("Fingers3"), knuckle + tip]
            here, before, around = flat(knuckle - middle), knuckle, []
            circle = radius + thick
            for end in ends:  # each part of the finger lies along the handle's surface
                bone = flat(end - before)
                gap = max(here.length, circle)
                inward = math.atan2(-here.y, -here.x)
                new = inward - math.asin(min(circle / gap, 1))
                around.append(new - math.atan2(bone.y, bone.x))
                here = here + Vector((math.cos(new), math.sin(new))) * bone.length
                before = end
            axis = ahead.cross(palm)  # turning about this goes from ahead towards the palm side
            turns, last = {}, 0
            for name, angle in zip(("Fingers", "Fingers2", "Fingers3"), around):
                angle = (angle + math.pi) % (2 * math.pi) - math.pi
                turns[name] = Quaternion(axis, angle - last)
                last = angle
            # The thumb comes round the other side and rests on the first two fingers.
            base, joint, end = head("Thumb"), head("Thumb2"), at(data["thumb"][2])
            goal = middle + across * 0.020 + palm * (radius + thick * 2.9) + ahead * 0.004
            a, b = (joint - base).length, (end - joint).length
            way = goal - base
            far = min(max(way.length, abs(a - b) + .003), (a + b) * .99)
            way.normalize()
            out = palm + across * 0.5
            out = (out - way * out.dot(way)).normalized()
            along = (a * a - b * b + far * far) / (2 * far)
            bend = base + way * along + out * math.sqrt(max(a * a - along * along, 0))
            q1 = (joint - base).rotation_difference(bend - base)
            q2 = (q1 @ (end - joint)).rotation_difference(base + way * far - bend)
            turns["Thumb"], turns["Thumb2"] = q1, q1.inverted() @ q2 @ q1
            s = self.stance[side + "Hand"]
            self.hands[side] = {"turns": {side + n: s @ q @ s.inverted() for n, q in turns.items()},
                                "middle": s @ (middle - head("Hand")), "axis": s @ across}

    def open_hand(self, side, data, at, ahead, across, palm, knuckle, tip):
        """The fingers and thumb lie flat. The fingers bend back a little, because the palm is tilted under the plate."""
        head = lambda n: self.rest_head[side + n]
        axis, turns, before, last = ahead.cross(palm), {}, knuckle, 0
        for name, end in zip(("Fingers", "Fingers2", "Fingers3"), (head("Fingers2"), head("Fingers3"), knuckle + tip)):
            bone = end - before
            angle = -math.radians(PLATE["lift"]) - math.atan2(bone.dot(palm), bone.dot(ahead))
            turns[name] = Quaternion(axis, angle - last)
            before, last = end, angle
        base, joint, end = head("Thumb"), head("Thumb2"), at(data["thumb"][2])
        way = (ahead * 0.8 + across * 0.6 - palm * 0.35).normalized()  # a little down, so the tip stays under the plate
        q1 = (joint - base).rotation_difference(way)
        q2 = (q1 @ (end - joint)).rotation_difference(way)
        turns["Thumb"], turns["Thumb2"] = q1, q1.inverted() @ q2 @ q1
        s = self.stance[side + "Hand"]
        wide = (at(data["index"][0]) - at(data["pinky"][0])).length
        return {"turns": {side + n: s @ q @ s.inverted() for n, q in turns.items()},
                "middle": s @ (knuckle + palm * data["thick"] * 1.25 - head("Hand")), "axis": s @ across,
                "ahead": s @ ahead, "palm": s @ palm, "half": wide / 2 + data["thick"]}

    def along(self, name):
        """Which way an arm or a leg points in the standard stance, from this joint to the next one."""
        return (self.stance[name] @ (self.rest_head[LONG[name]] - self.rest_head[name])).normalized()

    def palms(self, way):
        """Degrees to turn each forearm so the palms face in, front or back when the arms hang down."""
        if not isinstance(way, str):
            return {"Left": way, "Right": -way}
        out = {}
        for side, hand in self.hands.items():
            flip = 1 if side == "Left" else -1
            want = to_blender({"in": (0, 0, 1), "front": (flip, 0, 0), "back": (-flip, 0, 0)}[way])
            u, axis = self.along(side + "ForeArm"), hand["axis"]
            a, b = axis - u * axis.dot(u), want - u * want.dot(u)
            out[side] = math.degrees(math.atan2(a.cross(b).dot(u), a.dot(b)))
        return out

    def carried(self, on, offset):
        """A point that rides on a bone, and how that bone has turned."""
        turned = self.turned(on)
        return self.head(on) + turned @ offset, turned

    def grip(self, side):
        """Where the bar sits in a hand, and how the hand has turned."""
        hand = self.bones[side + "Hand"]
        if side in self.hands:
            turned = self.turned(side + "Hand")
            return self.head(side + "Hand") + turned @ self.hands[side]["middle"], turned
        if side + "Fingers" in self.bones:
            at = self.arm.matrix_world @ hand.tail
        else:  # Meshy and Mixamo rigs: the palm is just past the wrist
            at = self.head(side + "Hand") + (self.head(side + "Hand") - self.head(side + "ForeArm")).normalized() * 0.08
        return at, self.turned(side + "Hand")

    # ---------- turning bones ----------

    def turn_bone(self, name, turn):
        """turn: how far this bone turns from the standard stance, as seen from its parent."""
        rest, bone = self.rest[name], self.bones[name]
        parent = self.stance[short(bone.parent.name)] if bone.parent else Quaternion()
        local = (parent.inverted() @ turn @ self.stance[name]).to_matrix()
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = (rest.inverted() @ local @ rest).to_quaternion()

    def turned(self, name):
        """How far a bone has turned from the standard stance, in the world."""
        now = self.arm.matrix_world.to_3x3().normalized() @ self.bones[name].matrix.to_3x3().normalized()
        return now @ (self.stance[name].to_matrix() @ self.rest[name]).inverted()

    def pose(self, turns, plant, move, hands_at=None, twist=None):
        """turns: {bone: Quaternion about the world axes}. move: how far the hips travel.
        plant='feet' keeps both feet flat and still. plant='hands' keeps the hands at hands_at."""
        added, self.missing = {}, {}  # missing: for each arm and leg that has to get to a place, the meters that it is too short
        turns = dict(turns)
        for hand in self.hands.values():
            turns.update(hand["turns"])
        for side, degrees in (twist or {}).items():
            q = Quaternion(self.along(side + "ForeArm"), math.radians(degrees) / 2)
            turns[side + "ForeArm"] = turns.get(side + "ForeArm", Quaternion()) @ q
            turns[side + "Hand"] = q @ turns.get(side + "Hand", Quaternion())
        for b in self.order:
            name = short(b.name)
            before = added[short(b.parent.name)] if b.parent else Quaternion()
            turn = turns.get(name, Quaternion())
            if plant == "feet" and name in ("LeftFoot", "RightFoot"):
                turn = before.inverted()
            added[name] = before @ turn
            self.turn_bone(name, turn)
            self.bones[name].location = (0, 0, 0)
        bpy.context.view_layer.update()
        if plant == "feet":
            move = move - self.base + self.over_the_feet()
        elif plant == "hands":
            held = [self.grip(side)[0] for side in ("Left", "Right")]
            move = move - self.base + hands_at - (held[0] + held[1]) / 2
        self.added = added
        move = move + self.base
        if move.length:
            self.bones["Hips"].location = (self.rest["Hips"].inverted() @ move
                                           / self.arm.matrix_world.to_scale().x)
            bpy.context.view_layer.update()
        if plant == "feet":
            self.feet_flat()


def read_pose(bones, rig):
    """{bone: how far it turns}. A fourth number comes first: it turns an arm or a leg around its own length, and a hand around
    the handle that it holds, which bends the wrist."""
    unknown = [n for n in bones if n not in rig.bones and not n.endswith("Fingers")]
    if unknown:
        sys.exit(f"motion.json names bones this rig does not have: {unknown}. It has: {sorted(rig.bones)}")
    turns = {}
    for name, (x, y, z, *own) in bones.items():
        turns[name] = rotation([x, y, z]).to_quaternion()
        if own:
            holds = rig.hands.get(name.removesuffix("Hand"))
            if name not in LONG and not holds:
                sys.exit(f"{name} holds nothing, so it cannot turn around a handle. Use its first three numbers.")
            turns[name] = turns[name] @ Quaternion(rig.along(name) if name in LONG else holds["axis"], math.radians(own[0]))
    return turns


def stand(arm, meshes):
    """Make every character as tall as Muscle, with the feet on the floor."""
    top = arm
    while top.parent:
        top = top.parent
    tall = 1.71
    for _ in range(2):
        bpy.context.view_layer.update()
        z = [(m.matrix_world @ v.co).z for m in meshes for v in m.data.vertices]
        size = tall / (max(z) - min(z))
        top.matrix_world = Matrix.Scale(size, 4) @ Matrix.Translation((0, 0, -min(z))) @ top.matrix_world
    bpy.context.view_layer.update()
