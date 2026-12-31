"""Films one exercise with one character. It puts the parts together and moves them.

    take = Take("hammer-curl", "david", settings, "large")
    take.show(12)         the body and the equipment are now where they belong in picture 12
    preview(take, place), moving(take, place), numbers(take) or final(take)

render_clip.py is the command for it. The bones are in body.py, the equipment in equipment.py, the marble, the light and
the camera in look.py, and the numbers in measure.py.
"""
import shutil
import sys
import tempfile
from pathlib import Path

from color_clip import CLEAR, color, ffmpeg
from common import *  # noqa: F403
from body import Rig, read_pose, stand
from equipment import add_equipment
from look import aim, marble, sharp, stage  # noqa: F401
from measure import LIMITS, Sheet, gap_above, overlap, points_now, write_page  # noqa: F401
from motion import places, timing
from mathutils import Quaternion

SIDES = (("Left", 1), ("Right", -1))


def merge(base, change):
    """change wins. Used for the small fixes one character needs."""
    out = dict(base)
    for k, v in change.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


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
        if not self.source:
            self.lie_on_the_pad()
            self.clear_the_legs()
            if self.raised:
                self.raised.learn(self)

    def build(self):
        """The body with its marble, its bones and hands that close on what they hold."""
        if not self.source:
            stand(self.arm, self.meshes)
        joints = ROOT / "_shared/joints" / f"{self.body}.json"
        joints = read_json(joints) if joints.exists() else {}
        soft = self.motion.get("raised") and not self.source  # arms that go above the shoulders
        if soft:
            import raised
        for m in self.meshes:
            if soft:
                raised.join(m)
        if any("Hair" in pose for pose in self.motion.get("poses", {}).values()):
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
        self.raised = raised.Raised(rig, self.meshes, self.skin) if soft else None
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
        """The movement goes from the pose "start" to the pose "end" and back."""
        motion, rig, ends = self.motion, self.rig, [self.motion["poses"][k] for k in ("start", "end")]
        t = timing(motion)  # there, hold, back, hold. The same pictures are used again
        self.count = count = t["move"] + 1
        self.a, self.b = (read_pose(pose, rig) for pose in ends)
        self.names = set(self.a) | set(self.b)
        self.hips = None
        if self.body in ("david", "muscle") and self.names.intersection({"LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"}):
            from hips import Hips
            self.hips = Hips(rig, self.meshes, self.items)
        self.moves = [to_blender(pose.get("move", [0, 0, 0])) for pose in ends]
        self.hands = [to_blender(pose["hands"]) for pose in ends if "hands" in pose]
        if len(self.hands) == 1:
            sys.exit("Give 'hands' in both poses, or in neither.")
        self.held = next((x for x in self.items if x.get("on") and x.get("grip")), None)
        self.hands_at = to_blender(motion.get("hands_at", [0, 0, 0]))
        self.twists = [rig.palms(pose.get("palms", motion.get("palms", 0))) for pose in ends]
        for twist, pose in zip(self.twists, ends):  # past "front", the little finger side goes up
            more = pose.get("turn_out", motion.get("turn_out", 0))
            for side in twist:
                twist[side] += -more if side == "Left" else more
        self.across = any(x["type"] in ("barbell", "bar") for x in self.items)
        self.away = [0.0, 0.0]  # how far the arms move out so the weights clear the legs
        self.time = t
        self.order = [round(t["move"] * k, 4) for k in places(t)]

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
        """The movement begins and stops softly."""
        rig, a, b = self.rig, self.a, self.b
        k = k * k * (3 - 2 * k)
        turns = {n: a.get(n, Quaternion()).slerp(b.get(n, Quaternion()), k) for n in self.names}
        for side, sign in SIDES:
            out = rotation([0, 0, sign * (self.away[0] + (self.away[1] - self.away[0]) * k)]).to_quaternion()
            turns[side + "Arm"] = out @ turns.get(side + "Arm", Quaternion())
        first, last = self.twists
        twist = {n: first.get(n, 0) + (last.get(n, 0) - first.get(n, 0)) * k for n in first}
        rig.pose(turns, self.motion.get("plant", "feet"), self.moves[0].lerp(self.moves[1], k), self.hands_at, twist)
        for side, sign in SIDES:
            if self.held:  # hands go to a bar that rests on the body
                at = to_blender(self.held.get("offset", [0, 0, 0])) + Vector((sign * self.held["grip"], 0, 0))
                rig.reach(side, rig.carried(self.held["on"], at)[0])
            elif self.hands:
                p = self.hands[0].lerp(self.hands[1], k)
                rig.reach(side, Vector((sign * p.x, p.y, p.z)))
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

    def lie_on_the_pad(self):
        """Every body has a different thickness, so lower or raise it until it lies on the pad."""
        seat = next((x for x in self.solids if x.get("rest")), None)
        for end, i in ((0, 0), (1, self.count - 1)) if seat else ():
            self.show(i)
            gap = gap_above(self.meshes, seat)
            if gap < 1:
                up = seat.matrix_world.to_3x3() @ Vector((0, 0, 1))
                self.moves[end] = self.moves[end] - up.normalized() * (gap + 0.006)

    def clear_the_legs(self):
        """Move the arms out just enough to keep the dumbbells off the body."""
        if not any(x["type"] == "dumbbell" and x["hand"] != "Both" for x in self.items) or not self.motion.get("clear", True):
            return
        for end, i in ((0, 0), (1, self.count - 1)):
            while self.away[end] < 30:
                self.show(i)
                if overlap(self.meshes, self.watch)[0] < -0.006:
                    break
                self.away[end] += 1.5
        print(f"{self.body}: arms moved out {self.away[0]:.0f} degrees at the start and {self.away[1]:.0f} at the end, "
              "to keep the weights off the body")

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
