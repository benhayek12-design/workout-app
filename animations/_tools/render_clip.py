#!/usr/bin/env python3
"""Pose the rigged character, add the equipment and render. One camera angle, no rotation.

    python _tools/render_clip.py hammer-curl --preview     preview.png: 3 moments from 2 angles, fast
    python _tools/render_clip.py hammer-curl               the final looping MP4
    python _tools/render_clip.py hammer-curl --check       no picture. Says where equipment goes into the body
    python _tools/render_clip.py hammer-curl --large       the same preview, big enough to check hands and joints
    add --body female for one character, or --body all for every character in settings.json

Reads stages/03_animate/output/<exercise>/motion.json. How to write it: _shared/motion-format.md
Writes preview.png beside it (preview-<body>.png for the others), or stages/04_render/output/<exercise>/<body>.mp4 and <body>.webp
Keeps a see-through copy in stages/04_render/clear/, so color_clip.py can change the background without filming again.
Needs ffmpeg for the MP4. Look and size come from _shared/settings.json.
The final film stops when a check or Ben's approval is missing or old. Previews always work. The rules are in ../_tools/records.py.
"""
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from color_clip import CLEAR, color, ffmpeg  # noqa: E402
from common import *  # noqa: E402,F403
sys.path.append(str(REPO / "_tools"))
import records  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Quaternion  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402


# ---------- posing ----------

# Two open hands under one plate, in degrees. turn: the fingers point in. lift: the fingers are higher than the wrists.
PLATE = {"turn": 10, "lift": 8}


class Rig:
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
            spots.append(grip(self, side)[0] + to_handle)
        self.plate = (spots[0] + spots[1]) / 2
        if getattr(self, "raised", None):
            self.raised.follow(self)

    def forearm(self, side):
        return (self.stance[side + "ForeArm"] @ (self.rest_head[side + "Hand"] - self.rest_head[side + "ForeArm"])
                ).normalized()

    def palms(self, way):
        """Degrees to turn each forearm so the palms face in, front or back when the arms hang down."""
        if not isinstance(way, str):
            return {"Left": way, "Right": -way}
        out = {}
        for side, hand in self.hands.items():
            flip = 1 if side == "Left" else -1
            want = to_blender({"in": (0, 0, 1), "front": (flip, 0, 0), "back": (-flip, 0, 0)}[way])
            u, axis = self.forearm(side), hand["axis"]
            a, b = axis - u * axis.dot(u), want - u * want.dot(u)
            out[side] = math.degrees(math.atan2(a.cross(b).dot(u), a.dot(b)))
        return out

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
        added = {}
        turns = dict(turns)
        if getattr(self, "raised", None):
            turns.update(self.raised.turns(self, turns))
        for hand in self.hands.values():
            turns.update(hand["turns"])
        for side, degrees in (twist or {}).items():
            q = Quaternion(self.forearm(side), math.radians(degrees) / 2)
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
            gaps = [at - self.head(s + "Foot") for s, at in self.stand.items()]
            shift = (gaps[0] + gaps[1]) / 2
            for side, at in self.stand.items():  # low enough for both legs to reach the floor
                hip, knee, foot = (self.head(side + n) for n in ("UpLeg", "Leg", "Foot"))
                reach = ((knee - hip).length + (foot - knee).length) * 0.999
                flat = (hip + shift - at).to_2d().length
                shift.z = min(shift.z, at.z + math.sqrt(max(reach ** 2 - flat ** 2, 0)) - hip.z)
            move = move - self.base + shift
        elif plant == "hands":
            held = [grip(self, side)[0] for side in ("Left", "Right")]
            move = move - self.base + hands_at - (held[0] + held[1]) / 2
        self.added = added
        move = move + self.base
        if move.length:
            self.bones["Hips"].location = (self.rest["Hips"].inverted() @ move
                                           / self.arm.matrix_world.to_scale().x)
            bpy.context.view_layer.update()
        if plant == "feet":
            for side, at in self.stand.items():
                self.bend(side + "UpLeg", side + "Leg", self.head(side + "Foot"), at)
                self.added[side + "Foot"] = Quaternion()
                self.turn_bone(side + "Foot", self.added[side + "Leg"].inverted())
            bpy.context.view_layer.update()


    def reach(self, side, target):
        """Bend one arm so the hand lands on target. The elbow keeps the side it was posed on."""
        self.bend(side + "Arm", side + "ForeArm", grip(self, side)[0], target)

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


def read_pose(pose, rig):
    turns = {}
    for name, deg in pose.items():
        if name in ("move", "hands", "palms", "turn_out"):  # not bones
            continue
        turns[name] = rotation(deg).to_quaternion()
    for name in [n for n in turns if n.startswith("Left")]:
        other = "Right" + name[4:]
        if other not in turns:
            x, y, z = pose[name]
            turns[other] = rotation([x, -y, -z]).to_quaternion()
    unknown = [n for n in turns if n not in rig.bones and not n.endswith("Fingers")]
    if unknown:
        sys.exit(f"motion.json names bones this rig does not have: {unknown}. It has: {sorted(rig.bones)}")
    return turns


# ---------- equipment ----------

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
        o["long"] = length > 0.5
        o.parent = root
    return root


def carried(rig, on, offset):
    """A point that rides on a bone, and how that bone has turned."""
    turned = rig.turned(on)
    return rig.head(on) + turned @ offset, turned


def grip(rig, side):
    """Where the bar sits in a hand, and how the hand has turned."""
    hand = rig.bones[side + "Hand"]
    if side in rig.hands:
        turned = rig.turned(side + "Hand")
        return rig.head(side + "Hand") + turned @ rig.hands[side]["middle"], turned
    if side + "Fingers" in rig.bones:
        at = rig.arm.matrix_world @ hand.tail
    else:  # Meshy and Mixamo rigs: the palm is just past the wrist
        at = rig.head(side + "Hand") + (rig.head(side + "Hand") - rig.head(side + "ForeArm")).normalized() * 0.08
    return at, rig.turned(side + "Hand")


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
                at, turned = grip(rig, side)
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
                    obj.location, turned = carried(rig, on, offset)
                    obj.rotation_quaternion = (turned @ Vector((1, 0, 0))).to_track_quat("Z", "Y")
                    return
                left, right = grip(rig, "Left")[0], grip(rig, "Right")[0]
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
                ends = [grip(rig, x)[0] for x in (("Left", "Right") if hand == "Both" else (hand,))]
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
            sys.exit(f"Unknown equipment '{kind}'. See _shared/motion-format.md, or add it in render_clip.py.")
        moving.append((obj, place))

    def update():
        for _, place in moving:
            place()
        bpy.context.view_layer.update()

    solids = still + [c for obj, _ in moving for c in obj.children]
    return update, solids


# ---------- look ----------

def detail_picture(mesh):
    """The normal map that came with the model, if there is one. It holds fine detail."""
    for m in mesh.data.materials:
        for node in m.node_tree.nodes if m and m.node_tree else []:
            if node.type == "NORMAL_MAP" and node.inputs["Color"].links:
                source = node.inputs["Color"].links[0].from_node
                while source.type != "TEX_IMAGE" and source.inputs and source.inputs[0].links:
                    source = source.inputs[0].links[0].from_node
                if source.type == "TEX_IMAGE" and source.image:
                    return source.image
    return None


def marble(mesh):
    """Keep both noise patterns fixed to the undeformed skin, even through Geometry Nodes."""
    import numpy as np

    detail = detail_picture(mesh)
    data = mesh.data
    co = np.empty((len(data.vertices), 3), dtype=np.float32)
    data.vertices.foreach_get("co", co.ravel())
    # Match Generated's per-axis bounds once. The elbow modifier can move
    # Generated coordinates, but carries these point values through unchanged.
    co -= co.min(axis=0)
    co /= np.maximum(co.max(axis=0), 1e-8)
    rest = data.attributes.new("MarbleRest", "FLOAT_VECTOR", "POINT")
    rest.data.foreach_set("vector", co.ravel())

    m = bpy.data.materials.new("marble")
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    where = n.new("ShaderNodeAttribute")
    where.attribute_name = rest.name
    cloud = n.new("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 5, 6
    vein = n.new("ShaderNodeTexNoise")
    vein.inputs["Scale"].default_value, vein.inputs["Detail"].default_value = 3.2, 12
    vein.inputs["Distortion"].default_value = 1.6
    thin = n.new("ShaderNodeValToRGB")
    thin.color_ramp.elements[0].position, thin.color_ramp.elements[0].color = 0.485, (0, 0, 0, 1)
    thin.color_ramp.elements[1].position, thin.color_ramp.elements[1].color = 0.515, (0, 0, 0, 1)
    thin.color_ramp.elements.new(0.5).color = (1, 1, 1, 1)
    stone = n.new("ShaderNodeValToRGB")
    stone.color_ramp.elements[0].position, stone.color_ramp.elements[0].color = 0.3, (0.60, 0.595, 0.58, 1)
    stone.color_ramp.elements[1].position, stone.color_ramp.elements[1].color = 0.7, (0.74, 0.735, 0.72, 1)
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    weak = n.new("ShaderNodeMath")
    weak.operation, weak.inputs[1].default_value = "MULTIPLY", 0.28
    for t in (cloud, vein):
        link.new(where.outputs["Vector"], t.inputs["Vector"])
    link.new(cloud.outputs[0], stone.inputs["Fac"])
    link.new(vein.outputs[0], thin.inputs["Fac"])
    link.new(thin.outputs["Color"], weak.inputs[0])
    link.new(weak.outputs[0], mix.inputs["Factor"])
    link.new(stone.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (0.36, 0.36, 0.37, 1)
    link.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.48
    if detail:
        tex, bump = n.new("ShaderNodeTexImage"), n.new("ShaderNodeNormalMap")
        tex.image = detail
        link.new(tex.outputs["Color"], bump.inputs["Color"])
        link.new(bump.outputs["Normal"], b.inputs["Normal"])
        level, less = n.new("ShaderNodeAttribute"), n.new("ShaderNodeMath")  # raised.py sets it. Without it, full detail
        level.attribute_name, less.operation, less.inputs[0].default_value = "Level", "SUBTRACT", 1
        link.new(level.outputs["Fac"], less.inputs[1])
        link.new(less.outputs[0], bump.inputs["Strength"])
    return m


def light(name, at, aim, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size, data.color = power, size, color
    o = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


def stage(settings, preview):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 12 if preview else settings["samples"]
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    s.render.use_persistent_data = True
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:  # use the graphics card if there is one
        for kind in ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"):
            try:
                prefs.preferences.compute_device_type = kind
                prefs.preferences.get_devices()
            except TypeError:
                continue
            if any(d.type == kind for d in prefs.preferences.devices):
                for d in prefs.preferences.devices:
                    d.use = True
                s.cycles.device = "GPU"
                break
    s.view_settings.view_transform = "Standard"
    size = {False: settings["size"], True: 400, "large": 900, "check": 400}[preview]
    s.render.resolution_x = s.render.resolution_y = size
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.world = bpy.data.worlds.new("World")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.80, 0.88, 1.0, 1), 0.34
    bpy.ops.mesh.primitive_plane_add(size=30)
    bpy.context.object.is_shadow_catcher = True
    s.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    s.camera.data.lens = 85
    bpy.context.collection.objects.link(s.camera)
    return s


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


def points_now(meshes, solids):
    graph = bpy.context.evaluated_depsgraph_get()
    found = []
    for o, step in [(m, 40) for m in meshes] + [(x, 4) for x in solids]:
        e = o.evaluated_get(graph)
        me = e.to_mesh()
        found += [e.matrix_world @ v.co for v in list(me.vertices)[::step]]
        e.to_mesh_clear()
    return found


def inside(tree, p):
    """Is this point inside the body? From inside, the first surface that a line meets is seen from behind."""
    back = 0
    for way in ((0.3, 0.1, 0.95), (-0.9, 0.3, 0.3), (0.5, -0.8, 0.3)):
        way = Vector(way).normalized()
        hit, normal, _, _ = tree.ray_cast(p, way)
        back += hit is not None and normal.dot(way) > 0
    return back > 1


def overlap(meshes, solids):
    """How deep the equipment goes into the body and where, leaving out the hands. Below zero is a gap, in meters."""
    graph = bpy.context.evaluated_depsgraph_get()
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
        for o in solids:
            s = o.evaluated_get(graph)
            sm = s.to_mesh()
            points = [v.co for v in sm.vertices]
            if o.get("long"):  # a long bar has points only at its ends, so add some along it
                z = [p.z for p in points]
                points = [Vector((0, 0, min(z) + (max(z) - min(z)) * i / 80)) for i in range(81)]
            for p in points:
                p = s.matrix_world @ p
                hit, normal, face, far = tree.find_nearest(p)
                if hit is None:
                    continue
                deep = far if (p - hit).dot(normal) < 0 and far < 0.08 and inside(tree, p) else -far
                if deep > worst:
                    worst = deep
                    g = max(m.data.vertices[faces[face][0]].groups, key=lambda g: g.weight)
                    where = short(m.vertex_groups[g.group].name)
            s.to_mesh_clear()
    return worst, where


def gap_above(meshes, box):
    """How far the back or hips are above a bench or seat. Hair, arms and legs do not count."""
    graph = bpy.context.evaluated_depsgraph_get()
    half, into, low = box.dimensions / 2, box.matrix_world.inverted(), 9.0
    for m in meshes:
        body = {g.index for g in m.vertex_groups if short(g.name) in ("Hips", "Spine", "Spine1", "Spine2")}
        mine = [v.index for v in m.data.vertices if sum(g.weight for g in v.groups if g.group in body) > 0.6]
        e = m.evaluated_get(graph)
        me = e.to_mesh()
        for i in mine:
            p = into @ (e.matrix_world @ me.vertices[i].co)
            if abs(p.x) < half.x * .9 and abs(p.y) < half.y * .98:
                low = min(low, p.z - half.z)
        e.to_mesh_clear()
    return low


def aim(scene, azimuth, height, points):
    """Frame every point. azimuth 0 = front, 90 = his left side, 180 = back."""
    cam = scene.camera
    low = Vector([min(p[i] for p in points) for i in range(3)])
    high = Vector([max(p[i] for p in points) for i in range(3)])
    middle = (low + high) / 2
    a = math.radians(azimuth)
    way = Vector((math.sin(a), -math.cos(a), height)).normalized()
    cam.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
    far = 6.0
    for _ in range(12):
        cam.location = middle + way * far
        bpy.context.view_layer.update()
        seen = [world_to_camera_view(scene, cam, p) for p in points]
        x = [v.x for v in seen]
        y = [v.y for v in seen]
        view = cam.matrix_world.to_3x3()
        width = 36 / 85 * far
        middle += view @ Vector(((max(x) + min(x)) / 2 - .5, (max(y) + min(y)) / 2 - .5, 0)) * width
        far *= max(max(x) - min(x), max(y) - min(y)) / 0.86
    # lights follow the camera, so every clip is lit the same way
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    side = Vector((math.cos(a), math.sin(a), 0))
    front = Vector((math.sin(a), -math.cos(a), 0))
    up = Vector((0, 0, 1))
    light("key", middle + front * 2.2 - side * 2.4 + up * 2.6, middle, 95, 1.5, (1, .95, .88))
    light("fill", middle + front * 2.4 + side * 2.8 + up * .6, middle, 22, 2.5, (.84, .91, 1))
    light("rim", middle - front * 2.4 + side * 1.4 + up * 2.2, middle, 45, 1.2, (1, 1, 1))


def merge(base, change):
    """change wins. Used for the small fixes one character needs."""
    out = dict(base)
    for k, v in change.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def main():
    argv = args()
    if not argv or argv[0].startswith("-"):
        sys.exit("Name one exercise, for example: hammer-curl")
    settings = read_json(ROOT / "_shared" / "settings.json")
    if not shutil.which("ffmpeg"):
        sys.exit("Install ffmpeg first. See setup/tools.md.")
    body = option(argv, "--body", settings["body"])
    bodies = settings["bodies"] if body == "all" else [body]
    lost = [b for b in bodies if not (STAGES / "01_character/output" / b / "rigged.glb").exists()]
    if lost:
        sys.exit(f"No rigged.glb for: {', '.join(lost)}. Do stage 01 for them, or name one body.")
    if not {"--preview", "--large", "--check"} & set(argv):  # the final film
        stop = records.can_render(argv[0], bodies)
        if stop:
            sys.exit("Stop. Nothing was filmed:\n  " + "\n  ".join(stop))
    for b in bodies:
        film(argv[0], b, settings, next((k for k in ("check", "large") if f"--{k}" in argv), "--preview" in argv))


def film(exercise, body, settings, preview):
    folder = STAGES / "03_animate" / "output" / exercise
    motion = read_json(folder / "motion.json")
    motion = merge(motion, motion.get("only", {}).get(body, {}))
    empty_scene()
    scene = stage(settings, preview)
    source = motion.get("file")  # a GLB or FBX from Meshy, Mixamo or Blender, saved beside motion.json
    arm, meshes = load_model(folder / source if source else
                             STAGES / "01_character" / "output" / body / "rigged.glb")
    if not arm or not meshes:
        sys.exit("The model needs one character with bones.")
    if not source:
        stand(arm, meshes)
    fps = settings["fps"]

    joints = ROOT / "_shared/joints" / f"{body}.json"
    joints = read_json(joints) if joints.exists() else {}
    if motion.get("raised"):
        import raised
        raised.add_bones(arm, meshes, short)
    for m in meshes:
        look = marble(m)
        m.data.materials.clear()
        m.data.materials.append(look)
        m.data.shade_smooth()
    rig = Rig(arm, joints)
    if motion.get("raised"):
        rig.raised = raised
        for side in ("Left", "Right"):
            for n in raised.names(side):
                rig.stance[n] = rig.stance[side + "Arm"]
            for n in raised.low_names(side):
                rig.stance[n] = rig.stance[side + "ForeArm"]
    if not source:
        rig.stand_on_floor(meshes)
        from elbows import Elbows
        skin = Elbows(rig, meshes)
    items = motion.get("equipment", [])
    holding, under_plate = set(), False
    for x in items:
        if x["type"] == "dumbbell" and x["hand"] == "Both":
            under_plate = True
        elif x["type"] == "dumbbell" or (x["type"] == "cable" and x.get("hand", "Both") != "Both"):
            holding.add(x["hand"])
        elif x["type"] in ("cable", "bar") or (x["type"] == "barbell" and (not x.get("on") or x.get("grip"))):
            holding |= {"Left", "Right"}
    if not source:
        rig.close_hands(joints, ("Left", "Right") if under_plate else sorted(holding), flat_hand=under_plate)
    if source:
        for b in arm.pose.bones:  # the file's own motion sets every bone
            b.matrix_basis = Matrix()
        first, last = map(int, arm.animation_data.action.frame_range)
        first, last = motion.get("frames", [first, last])
        count = round((last - first) / scene.render.fps * fps) + 1
        where = [first + (last - first) * i / (count - 1) for i in range(count)]

        def go(i):
            scene.frame_set(int(where[i]), subframe=where[i] % 1)
            put()
        order = list(range(count - 1)) if motion.get("loops", True) else list(range(count))
    else:
        t = {"move": 26, "hold_end": 6, "hold_start": 6} | motion.get("timing", {})
        count = t["move"] + 1
        a, b = (read_pose(motion["poses"][k], rig) for k in ("start", "end"))
        names = set(a) | set(b)
        hips = None
        if body in ("david", "muscle") and names.intersection({"LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"}):
            from hips import Hips
            hips = Hips(rig, meshes, items)
        moves = [to_blender(motion["poses"][k].get("move", [0, 0, 0])) for k in ("start", "end")]
        hands = [to_blender(motion["poses"][k]["hands"]) for k in ("start", "end")
                 if "hands" in motion["poses"][k]]
        if len(hands) == 1:
            sys.exit("Give 'hands' in both poses, or in neither.")
        held = next((x for x in motion.get("equipment", []) if x.get("on") and x.get("grip")), None)
        hands_at = to_blender(motion.get("hands_at", [0, 0, 0]))

        twists = [rig.palms(motion["poses"][k].get("palms", motion.get("palms", 0))) for k in ("start", "end")]
        for twist, k in zip(twists, ("start", "end")):  # past "front", the little finger side goes up
            more = motion["poses"][k].get("turn_out", motion.get("turn_out", 0))
            for side in twist:
                twist[side] += -more if side == "Left" else more
        across = any(x["type"] in ("barbell", "bar") for x in items)
        away = [0.0, 0.0]  # how far the arms move out so the weights clear the legs

        def go(i):
            k = i / (count - 1)
            k = k * k * (3 - 2 * k)
            turns = {n: a.get(n, Quaternion()).slerp(b.get(n, Quaternion()), k) for n in names}
            for side, sign in (("Left", 1), ("Right", -1)):
                out = rotation([0, 0, sign * (away[0] + (away[1] - away[0]) * k)]).to_quaternion()
                turns[side + "Arm"] = out @ turns.get(side + "Arm", Quaternion())
            twist = {n: twists[0].get(n, 0) + (twists[1].get(n, 0) - twists[0].get(n, 0)) * k for n in twists[0]}
            rig.pose(turns, motion.get("plant", "feet"), moves[0].lerp(moves[1], k), hands_at, twist)
            for side, sign in (("Left", 1), ("Right", -1)):
                if held:  # hands go to a bar that rests on the body
                    at = to_blender(held.get("offset", [0, 0, 0])) + Vector((sign * held["grip"], 0, 0))
                    rig.reach(side, carried(rig, held["on"], at)[0])
                elif hands:
                    p = hands[0].lerp(hands[1], k)
                    rig.reach(side, Vector((sign * p.x, p.y, p.z)))
            if under_plate:
                rig.hold_plate()
            if across and rig.hands:
                spots = {s: grip(rig, s)[0] for s in ("Left", "Right")}
                way = (carried(rig, held["on"], Vector())[1] @ Vector((1, 0, 0)) if held else
                       (spots["Left"] - spots["Right"]).normalized())
                for _ in range(4):  # turning the wrist moves the grip, so place it again
                    for side, spot in spots.items():
                        rig.line_up(side, way)
                        rig.reach(side, spot)
            skin.follow()
            if hips:
                hips.follow()
            put()
        # there, hold, back, hold. "back" can be slower than "move". The same length reuses the same pictures.
        back = t.get("back", t["move"])
        order = (list(range(count)) + [count - 1] * t["hold_end"]
                 + [round(t["move"] * (1 - i / back), 4) for i in range(1, back + 1)] + [0] * t["hold_start"])
    put, solids = add_equipment([{"folder": str(folder)} | x for x in items], rig)
    seat = next((x for x in solids if x.get("rest")), None)
    if seat and not source:  # every body has a different thickness, so lower or raise it until it lies on the pad
        for end, i in ((0, 0), (1, count - 1)):
            go(i)
            gap = gap_above(meshes, seat)
            if gap < 1:
                up = seat.matrix_world.to_3x3() @ Vector((0, 0, 1))
                moves[end] = moves[end] - up.normalized() * (gap + 0.006)
    watch = [x for x in solids if x.parent and "cable" not in x]  # what must not go into the body
    if not source and any(x["type"] == "dumbbell" and x["hand"] != "Both" for x in items) and motion.get("clear", True):
        for end, i in ((0, 0), (1, count - 1)):
            while away[end] < 30:
                go(i)
                if overlap(meshes, watch)[0] < -0.006:
                    break
                away[end] += 1.5
        print(f"{body}: arms moved out {away[0]:.0f} degrees at the start and {away[1]:.0f} at the end, "
              "to keep the weights off the body")

    seen = []
    for i in sorted({0, count // 4, count // 2, 3 * count // 4, count - 1}):
        go(i)
        seen += points_now(meshes, solids)
        if watch:
            deep, part = overlap(meshes, watch)
            on_body = any(x.get("on") for x in items)  # a bar on the back presses in a little
            if deep > (0.03 if on_body else 0.004):
                print(f"LOOK: {body}, equipment goes {deep * 100:.1f} cm into the {part} at {i / (count - 1):.0%}")
    if preview == "check":
        if not source and rig.hands:  # the grip runs from the little finger to the first finger
            for word, i in (("start", 0), ("end", count - 1)):
                go(i)
                tilt = {side: math.degrees(math.asin(max(-1, min(1, -(rig.turned(side + "Hand") @ h["axis"])
                                                                 .normalized().z)))) for side, h in rig.hands.items()}
                print(f"{body}: hands at the {word}: " + ", ".join(
                    f"{side.lower()} {'pinky' if t > 0 else 'thumb'} side {abs(t):.0f} degrees higher"
                    if abs(t) >= 3 else f"{side.lower()} level" for side, t in tilt.items()))
        print(f"{body}: checked, no picture made")
        return
    view = {"azimuth": 35, "height": 0.12} | motion.get("camera", {})

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        def shoot(name):
            scene.render.filepath = str(tmp / name)
            bpy.ops.render.render(write_still=True)

        if preview:
            back, size = settings["background"].replace("#", "0x"), scene.render.resolution_x
            other = motion.get("check_angle", (view["azimuth"] + 90) % 360)
            n = 0
            for angle in (view["azimuth"], other):
                aim(scene, angle, view["height"], seen)
                for i in (0, count // 2, count - 1):
                    go(i)
                    shoot(f"{n:03}.png")
                    n += 1
            out = folder / ("preview.png" if body == settings["body"] else f"preview-{body}.png")
            ffmpeg("-i", tmp / "%03d.png", "-f", "lavfi", "-i", f"color={back}:s={size}x{size}", "-filter_complex",
                   "[1][0]overlay=shortest=1,tile=3x2", "-frames:v", 1, out)
            print(f"{rel(out)}: start, middle, end. Top row is the app's angle, bottom row is {other} degrees.")
            return

        aim(scene, view["azimuth"], view["height"], seen)
        shots = {i: f"r{n:03}.png" for n, i in enumerate(sorted(set(order)))}
        for i, name in shots.items():
            go(i)
            shoot(name)
        for n, i in enumerate(order):
            shutil.copy(tmp / shots[i], tmp / f"{n:03}.png")
        clear = CLEAR / exercise / f"{body}.mkv"
        clear.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg("-framerate", fps, "-i", tmp / "%03d.png", "-c:v", "ffv1", "-level", 3, clear)
        clip = color(exercise, body, settings)
        print(f"{rel(clip)}: {len(order) / fps:.1f} s, {clip.stat().st_size / 1000:.0f} KB")


main()
