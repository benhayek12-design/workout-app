"""Films one exercise with one character. It puts the parts together and moves them.

    take = Take("hammer-curl", "david", settings, "large")
    take.show(12)         the body and the equipment are now where they belong in picture 12
    preview(take, place), moving(take, place), numbers(take) or final(take)

render_clip.py is the command for it. The bones are in body.py, the equipment in equipment.py, the marble, the light and
the camera in look.py, and the numbers in measure.py.
"""
import copy
import shutil
import sys
import tempfile
from pathlib import Path

from color_clip import CLEAR, color, ffmpeg
from common import *  # noqa: F403
from body import Rig, read_pose, stand
from equipment import add_equipment
from goals import goals_hold, reach_goals
from look import aim, marble, sharp, stage  # noqa: F401
from measure import LIMITS, Sheet, Touch, gap_above, overlap, points_now, write_page  # noqa: F401
from motion import Way, merge, moments, places, timing, whole
from mathutils import Quaternion

SIDES = (("Left", 1), ("Right", -1))


def turn_from(a, b):
    """The turn from a to b, the short way: its direction is the axis, and its length is the angle."""
    q = b @ a.inverted()
    return (-q if q.w < 0 else q).to_exponential_map()


TURNS = {"step": turn_from, "add": lambda q, v: Quaternion(v) @ q, "mix": lambda a, b, t: a.slerp(b, t)}  # how Way goes on with a turn


class Take:
    """One exercise with one character, ready to be filmed. show(i) puts everything in the place of picture i."""

    def __init__(self, exercise, body, settings, quality, folder=None):
        self.exercise, self.body, self.settings, self.quality = exercise, body, settings, quality
        self.folder = Path(folder or STAGES / "03_animate" / "output" / exercise)
        motion = read_json(self.folder / "motion.json")
        self.motion = motion = merge(motion, motion.get("only", {}).get(body, {}))
        self.items = motion.get("equipment", [])
        empty_scene()
        self.scene = stage(settings, quality)
        self.source = motion.get("file")  # a GLB or FBX from Meshy, Mixamo or Blender, saved beside motion.json
        self.arm, self.meshes = load_model(self.folder / self.source if self.source else
                                           STAGES / "01_character" / "output" / body / "rigged.glb")
        if not self.arm or not self.meshes:
            sys.exit("The model needs one character with bones.")
        self.build()
        if self.source:
            self.read_file()
        else:
            self.read_poses()
        self.put, self.solids = add_equipment([{"folder": str(self.folder)} | x for x in self.items], self.rig)
        self.watch = [x for x in self.solids if x.parent and "cable" not in x]  # what must not go into the body
        self.reached = {}  # the goals of the text, and what this body needed for them. It goes into numbers.md
        if not self.source:
            reach_goals(self)
            self.lie_on_the_pad()
            if self.clear_the_body():
                reach_goals(self)
            if self.raised:
                self.raised.learn(self)
            goals_hold(self)

    def build(self):
        """The body with its marble, its bones and hands that close on what they hold."""
        if not self.source:
            stand(self.arm, self.meshes)
        joints = ROOT / "_shared/joints" / f"{self.body}.json"
        joints = read_json(joints) if joints.exists() else {}
        soft = self.motion.get("raised") and not self.source  # arms that go up
        if soft:
            import raised
        for m in self.meshes:
            if soft:
                raised.join(m)
        if any(name.startswith("Hair") for pose in self.motion.get("poses", {}).values() for name in pose):
            import hair
            hair.add_bone(self.arm, self.meshes, joints)
        for m in self.meshes:
            look = marble(m)
            m.data.materials.clear()
            m.data.materials.append(look)
            m.data.shade_smooth()
        self.rig = rig = Rig(self.arm, joints)
        if not self.source:
            rig.stand_on_floor(self.meshes)
            from elbows import Elbows
            self.skin = Elbows(rig, self.meshes)
        self.raised = raised.Raised(rig, self.meshes, self.skin, self.motion["raised"] == "half") if soft else None
        holding, self.under_plate = set(), False
        for x in self.items:
            if x["type"] == "dumbbell" and x["hand"] == "Both":
                self.under_plate = True
            elif x["type"] == "dumbbell" or (x["type"] == "cable" and x.get("hand", "Both") != "Both"):
                holding.add(x["hand"])
            elif x["type"] in ("cable", "bar") or (x["type"] == "barbell" and (not x.get("on") or x.get("grip"))):
                holding |= {"Left", "Right"}
        if not self.source:
            rig.close_hands(joints, ("Left", "Right") if self.under_plate else sorted(holding), flat_hand=self.under_plate)

    def read_file(self):
        """The movement comes from a file, which sets every bone."""
        for b in self.arm.pose.bones:
            b.matrix_basis = Matrix()
        first, last = map(int, self.arm.animation_data.action.frame_range)
        first, last = self.motion.get("frames", [first, last])
        self.hips = None
        self.count = count = round((last - first) / self.scene.render.fps * self.settings["fps"]) + 1
        self.where = [first + (last - first) * i / (count - 1) for i in range(count)]
        self.order = list(range(count - 1)) if self.motion.get("loops", True) else list(range(count))

    def read_poses(self):
        """The movement goes from the pose "start" to the pose "end" and back, through every moment between them."""
        motion, rig = self.motion, self.rig
        t = timing(motion)  # there, hold, back, hold. The same pictures are used again
        self.count = t["move"] + 1
        self.text = {"always": {}} | copy.deepcopy(motion["poses"])  # a goal changes numbers in it
        self.moments, self.way = moments(motion), Way(moments(motion))
        self.away = [0.0] * len(self.moments)  # how far the arms move out so the weights clear the legs
        self.hands_at = to_blender(motion.get("hands_at", [0, 0, 0]))
        self.read_text()
        self.names = {name for turns in self.turns for name in turns}
        self.hips = None
        if self.body in ("david", "muscle") and self.names.intersection({"LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"}):
            from hips import Hips
            self.hips = Hips(rig, self.meshes, self.items)
        self.held = next((x for x in self.items if x.get("on") and x.get("grip")), None)
        self.across = any(x["type"] in ("barbell", "bar") for x in self.items)
        self.time = t
        self.order = [round(t["move"] * k, 4) for k in places(t)]

    def read_text(self):
        """From the numbers of the text to the turns of the bones, for each key moment. What a pose does not say comes from "always"."""
        rig, motion, always = self.rig, self.motion, self.text["always"]
        self.turns = [read_pose(whole(always, self.text[name]), rig) for name, *_ in self.moments]
        poses = [always | self.text[name] for name, *_ in self.moments]
        self.moves = [to_blender(pose.get("move", [0, 0, 0])) for pose in poses]
        self.hands = [to_blender(pose["hands"]) for pose in poses if "hands" in pose]
        self.twists = [rig.palms(pose.get("palms", motion.get("palms", 0))) for pose in poses]
        for twist, pose in zip(self.twists, poses):  # past "front", the little finger side goes up
            more = pose.get("turn_out", motion.get("turn_out", 0))
            for side in twist:
                twist[side] += -more if side == "Left" else more

    def goals(self, name):
        """What has to be true at this key moment."""
        return self.text["always"].get("goals", {}) | self.text[name].get("goals", {})

    def show(self, i):
        if self.source:
            self.scene.frame_set(int(self.where[i]), subframe=self.where[i] % 1)
        else:
            self.pose(i / (self.count - 1))
        self.put()

    def pose(self, k):
        """k: 0 is the start and 1 is the end. First the bones, then the skin."""
        self.bones(k)
        self.skin.follow()
        if self.hips:
            self.hips.follow()
        if self.raised:
            self.raised.follow(k)

    def bones(self, k):
        rig, way = self.rig, self.way
        turns = {n: way([turns.get(n, Quaternion()) for turns in self.turns], k, **TURNS) for n in self.names}
        for side, sign in SIDES:
            turns[side + "Arm"] = rotation([0, 0, sign * way(self.away, k)]).to_quaternion() @ turns.get(side + "Arm", Quaternion())
        twist = {side: way([twist.get(side, 0) for twist in self.twists], k) for side in self.twists[0]}
        rig.pose(turns, self.motion.get("plant", "feet"), way(self.moves, k), self.hands_at, twist)
        wanted = {}  # where each hand has to be
        for side, sign in SIDES:
            if self.held:  # hands go to a bar that rests on the body
                at = to_blender(self.held.get("offset", [0, 0, 0])) + Vector((sign * self.held["grip"], 0, 0))
                wanted[side] = rig.carried(self.held["on"], at)[0]
            elif self.hands:
                p = way(self.hands, k)
                wanted[side] = Vector((sign * p.x, p.y, p.z))
            if side in wanted:
                rig.reach(side, wanted[side])
        if self.under_plate:
            rig.hold_plate()
        if self.across and rig.hands:
            spots = {s: rig.grip(s)[0] for s in ("Left", "Right")}
            way = (rig.carried(self.held["on"], Vector())[1] @ Vector((1, 0, 0)) if self.held else
                   (spots["Left"] - spots["Right"]).normalized())
            for _ in range(4):  # turning the wrist moves the grip, so place it again
                for side, spot in spots.items():
                    rig.line_up(side, way)
                    rig.reach(side, spot)
            wanted = spots | wanted
        for side, at in wanted.items():  # measured at the very end, and from the place that the text asked for
            rig.missing[side + "Arm"] = (rig.grip(side)[0] - at).length

    def lie_on_the_pad(self):
        """Every body has a different thickness, so lower or raise it until it lies on the pad. The goal "seat" does this too."""
        seat = next((x for x in self.solids if x.get("rest")), None)
        if any("seat" in pose.get("goals", {}) for pose in self.text.values()):
            return
        for n, (_, at, _) in enumerate(self.moments) if seat else ():
            self.show(at * (self.count - 1))
            gap = gap_above(self, seat)
            if gap < 1:
                up = seat.matrix_world.to_3x3() @ Vector((0, 0, 1))
                self.moves[n] = self.moves[n] - up.normalized() * (gap + 0.006)

    def clear_the_body(self):
        """Move the arms out just enough to keep the dumbbells and the hands off the body, also on the way. Did they move?
        Where a goal keeps the distance already, nothing may touch, and that is enough."""
        if not any(x["type"] == "dumbbell" and x["hand"] != "Both" for x in self.items) or not self.motion.get("clear", True):
            return False
        touch, last = Touch(self), self.count - 1

        def clear(k, moments, room=None):
            while True:
                self.show(k * last)
                if (room is None or overlap(self.meshes, self.watch)[0] < -room) and not touch.inside():
                    return True
                if max(self.away[n] for n in moments) >= 30:
                    print(f"LOOK: {self.body}, moving the arms out does not keep the weights off the body at {k:.0%} of the way")
                    return False
                for n in moments:
                    self.away[n] += 1.5

        steps = [(at, [n], None if {"gap", "space"} & self.goals(name).keys() else .006) for n, (name, at, _) in enumerate(self.moments)]
        for n, ((_, a, _), (_, b, _)) in enumerate(zip(self.moments, self.moments[1:])):
            steps += [(a + (b - a) * part, [n, n + 1]) for part in (.2, .4, .6, .8)]
        if not all(clear(*step) for step in steps):
            self.away = [0.0] * len(self.moments)  # then it is a fault of the movement, and the arms stay as they are written
            return False
        print(f"{self.body}: arms moved out " + ", ".join(f"{out:.1f} degrees at the {name}" for (name, *_), out in zip(self.moments, self.away))
              + ", to keep the weights off the body")
        return any(self.away)

    def look_over(self):
        """Five moments: every point that the camera has to see, and a line for equipment that goes into the body."""
        seen, last = [], self.count - 1
        for i in sorted({0, self.count // 4, self.count // 2, 3 * self.count // 4, last}):
            self.show(i)
            seen += points_now(self.meshes, self.solids)
            if self.watch:
                deep, part = overlap(self.meshes, self.watch)
                on_body = any(x.get("on") for x in self.items)  # a bar on the back presses in a little
                if deep > (0.03 if on_body else 0.004):
                    print(f"LOOK: {self.body}, equipment goes {deep * 100:.1f} cm into the {part} at {i / last:.0%}")
        return seen

    def tilts(self):
        """The grip runs from the little finger to the first finger. Which side is higher, at the start and at the end?"""
        rig = self.rig
        for word, i in (("start", 0), ("end", self.count - 1)) if not self.source and rig.hands else ():
            self.show(i)
            tilt = {side: math.degrees(math.asin(max(-1, min(1, -(rig.turned(side + "Hand") @ h["axis"])
                                                             .normalized().z)))) for side, h in rig.hands.items()}
            print(f"{self.body}: hands at the {word}: " + ", ".join(
                f"{side.lower()} {'pinky' if t > 0 else 'thumb'} side {abs(t):.0f} degrees higher"
                if abs(t) >= 3 else f"{side.lower()} level" for side, t in tilt.items()))

    def camera(self):
        return {"azimuth": 35, "height": 0.12} | self.motion.get("camera", {})


def shoot(take, place):
    take.scene.render.filepath = str(place)
    bpy.ops.render.render(write_still=True)


def preview(take, out):
    """One picture with start, middle and end. Top row: the angle of the app. Bottom row: from another side."""
    view, scene, settings, seen = take.camera(), take.scene, take.settings, take.look_over()
    back, size = settings["background"].replace("#", "0x"), scene.render.resolution_x
    other = take.motion.get("check_angle", (view["azimuth"] + 90) % 360)
    with tempfile.TemporaryDirectory() as tmp:
        tmp, n = Path(tmp), 0
        for angle in (view["azimuth"], other):
            aim(scene, angle, view["height"], seen)
            for i in (0, take.count // 2, take.count - 1):
                take.show(i)
                shoot(take, tmp / f"{n:03}.png")
                n += 1
        ffmpeg("-i", tmp / "%03d.png", "-f", "lavfi", "-i", f"color={back}:s={size}x{size}", "-filter_complex",
               "[1][0]overlay=shortest=1,tile=3x2", "-frames:v", 1, *(["-quality", 90] if Path(out).suffix == ".webp" else []), out)
    print(f"{rel(out)}: start, middle, end. Top row is the app's angle, bottom row is {other} degrees.")


def pictures(take, folder):
    """Every picture of the video, in order. A picture that the video shows more often is filmed once."""
    shots = {i: f"r{n:03}.png" for n, i in enumerate(sorted(set(take.order)))}
    for i, name in shots.items():
        take.show(i)
        shoot(take, folder / name)
    for n, i in enumerate(take.order):
        shutil.copy(folder / shots[i], folder / f"{n:03}.png")


def moving(take, out):
    """A small video of the whole movement, fast to make. Ben says yes to this one before the real film."""
    view, settings, size = take.camera(), take.settings, take.scene.render.resolution_x
    aim(take.scene, view["azimuth"], view["height"], take.look_over())
    back = settings["background"].replace("#", "0x")
    with tempfile.TemporaryDirectory() as tmp:
        pictures(take, Path(tmp))
        ffmpeg("-framerate", settings["fps"], "-i", Path(tmp) / "%03d.png", "-f", "lavfi", "-i",
               f"color={back}:s={size}x{size}:r={settings['fps']}", "-filter_complex",
               "[1][0]overlay=shortest=1:format=gbrp,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
               "-c:v", "libx264", "-preset", "slow", "-crf", 24, "-an", "-colorspace", "bt709", "-color_primaries", "bt709",
               "-color_trc", "bt709", "-movflags", "+faststart", out)
    print(f"{rel(out)}: {len(take.order) / settings['fps']:.1f} s, {Path(out).stat().st_size / 1000:.0f} KB")


def numbers(take):
    """Measures every picture. The camera is the one of the video, so the space to the edge is right too."""
    view = take.camera()
    aim(take.scene, view["azimuth"], view["height"], take.look_over())
    cam = take.scene.camera
    return Sheet(take, cam.matrix_world.inverted(), cam.data.lens / cam.data.sensor_width)


def final(take, out=None):
    """The looping MP4. Each picture is filmed once, also when the video shows it more often.
    out: another folder, for a test. It then holds the see-through copy too."""
    view, scene, settings = take.camera(), take.scene, take.settings
    aim(scene, view["azimuth"], view["height"], take.look_over())
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        pictures(take, tmp)
        clear = (Path(out) / "clear" if out else CLEAR) / take.exercise / f"{take.body}.mkv"
        clear.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg("-framerate", settings["fps"], "-i", tmp / "%03d.png", "-c:v", "ffv1", "-level", 3, clear)
    clip = color(take.exercise, take.body, settings, out, clear)
    print(f"{rel(clip)}: {len(take.order) / settings['fps']:.1f} s, {clip.stat().st_size / 1000:.0f} KB")
