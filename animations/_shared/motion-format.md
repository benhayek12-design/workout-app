# motion.json - how to write a movement

You write key moments, such as **start** and **end**, and what has to be true there. The script finds the rest for each body. It moves smoothly through the moments, comes back and repeats.

`python -I _tools/motion.py <exercise-id>` says if every name, number and part is written correctly.

This is a whole text, the Barbell curl. It fits all four bodies:

```json
{
  "camera": { "azimuth": 35, "height": 0.1 },
  "plant": "feet",
  "palms": "front",
  "timing": { "move": 48, "back": 96 },
  "equipment": [ { "type": "barbell" } ],
  "poses": {
    "always": { "LeftArm": [-14, 0, 0], "LeftHand": [0, 0, 0] },
    "start": { "goals": { "gap": [0.002, "LeftArm x"], "wrist": [0, "LeftHand turn"] } },
    "end": { "LeftForeArm": [-128, 0, 0] }
  }
}
```

In words: the bar starts 2 mm in front of the thighs, and the wrists are straight. At the end the elbows are bent by 128 degrees, and the upper arms stay where they are.

## Directions

Seen from the character: **x** points to his left, **y** points up, **z** points forward. Lengths are in meters. The floor is y = 0. Every character is made 1.71 m tall.

Each bone takes `[x, y, z]` in degrees. `[0, 0, 0]` is the standard stance: arms down, legs straight. A bone carries everything below it, so bending `Hips` moves the whole body.

| To do this | Write |
|---|---|
| bend the elbow, hand comes up in front | `"LeftForeArm": [-120, 0, 0]` |
| raise the arm to the front | `"LeftArm": [-90, 0, 0]` |
| raise the arm to the side | `"LeftArm": [0, 0, 80]` |
| turn the arm in, across the body | `"LeftArm turn": 50` |
| bend the hand back | `"LeftHand turn": 20` |
| lift the thigh to the front | `"LeftUpLeg": [-90, 0, 0]` |
| point the knee out | `"LeftUpLeg": [-90, 18, 0]` |
| bend the knee | `"LeftLeg": [90, 0, 0]` |
| lean the whole body forward | `"Hips": [30, 0, 0]` |
| lean the upper body only | `"Spine": [20, 0, 0]` |
| lie on the back | `"Hips": [-90, 0, 0]` with `"plant": "none"` |

- **One number of a bone:** `"LeftArm x": -20` leaves the others as they are.
- **`turn`** is the fourth number of an arm, a leg or a hand: around its own length, and for a hand around its handle.
- **Left is copied to right.** Add `Right…` when it differs. There y, z and turn have the other sign.

Bones: `Hips Spine Spine1 Spine2 Neck Head`, `Hair` for Luna only, then for each side `Shoulder Arm ForeArm Hand UpLeg Leg Foot ToeBase`.

## The key moments

```json
"poses": {
  "always": { "LeftArm": [-10, 0, 0] },
  "start": {},
  "half": { "at": 0.5, "stop": 5, "LeftForeArm": [-60, 0, 0] },
  "end": { "LeftForeArm": [-128, 0, 0] }
}
```

- `always` counts at every moment. A moment only says what is different there. A bone that is in neither goes back to rest.
- `start` and `end` have to be there. A moment between them gets a name of your own, and `at` says where: 0.5 is half way. Use one only when the form sheet needs it.
- `stop`: it stands still there for so many pictures, on both ways. So it counts twice. At the normal speed, 48 and 96, the video has room for a stop of 5 pictures. A longer stop needs Ben's yes to a longer video.

## Goals: one text for four bodies

The same angles do not fit four bodies. So say what has to be true, and which **one** number the script may change for it. `"gap": [0.01, "LeftArm x"]` means: the weight is 1 cm away from the body, and the script turns the upper arm until that is true.

| Goal | What it measures | Allowed | A number that fits |
|---|---|---|---|
| `gap` | from the outside of the weight to the body. With a weight in each hand: the left one | 0 to 0.3 m | `LeftArm x` |
| `space` | the same, but more is fine too. The number only changes on a body that needs it | 0 to 0.3 m | `LeftArm turn`, for an arm across the body |
| `wrist` | how far the hand bends toward its palm. 0 is straight | -90 to 90° | `LeftHand turn` |
| `hinge` | how far the upper arm is turned wrong for its elbow. 0 is right | -45 to 45° | `LeftArm turn` |
| `LeftForeArm level` or `upright` | up from level, or forward from upright. Also for `LeftArm`, `LeftUpLeg`, `LeftLeg` | -60 to 60° | `LeftForeArm x` |
| `seat` | how deep he sits in the pad. 0.02 looks right | 0 to 0.03 m | `move y` |
| `sole` | how high the foot is. 0 is on the floor | -0.05 to 1 m | `LeftUpLeg x` |
| `flat` | how much higher the toes are than the heel | -60 to 60° | `LeftLeg x` |
| `balance` | how far the body weight is in front of the middle of the feet | -0.2 to 0.2 m | `Hips x` or `LeftUpLeg x` |
| `shoulder` | how far the shoulders go up | -0.05 to 0.12 m | `LeftShoulder z` |

- **How exact:** to 0.3 mm or 0.1 degrees, and `balance` to 0.5 mm. At the very end the script measures every goal again. More than 3 mm or 1 degree off stops it.
- The number needs a first guess, in the same moment or in `always`. From `always` it counts for the whole movement. One number serves one goal.
- **The first guess of a `gap` keeps the weight outside of the body, on the side where it belongs.** A bar that starts in the middle of the legs could come out behind them.
- **“Goal missed”:** this body cannot get there. Look at the stance and the equipment first. An arm or a leg never gets longer. **“Goal unclear”:** the weight went through the body on the way. Write a better first guess.
- `numbers.md` says what each body needed.

**One character needs something else?** Try a goal first. What is left goes under `only`, with the reason as a sentence:

```json
"only": { "female": { "why": "Her ponytail hangs behind her head", "poses": { "always": { "LeftShoulder z": 36 } } } }
```

## Keep something still

| `plant` | What it does |
|---|---|
| `"feet"` (normal) | both feet stay flat. The hips drop by themselves in a squat. |
| `"hands"` | the hands stay at `"hands_at": [0, 2.2, 0]`. For pull-ups and dips. |
| `"none"` | nothing is held. Use `"move": [0, -0.33, 0]` inside a pose to move the hips. |

`"hands": [0.3, 1.3, 0.2]` in **every** pose puts the left hand exactly there. The elbows bend to fit, on the side you posed them. This is easier than elbow angles for presses, rows and machines. Where an arm is too short, `numbers.md` says how far the hand is from its place.

## Hands and grip

The script closes the fingers and thumb round anything the character holds. Do not pose the fingers.

- `"palms"`: where the palms face when the arms hang down. `"in"` for a hammer curl, `"front"` for a normal curl, `"back"` for a reverse curl, a bench press or a pull-up. Put it at the top, or inside a pose if the wrists turn during the movement.
- `"turn_out"`: more degrees past `palms`, inside one pose. With `"front"` it lifts the pinky side, as at the top of a dumbbell curl. Try 40. `--check` prints how much higher the pinky side is. Aim for 10 to 25. It does nothing on a barbell.
- On one bar the wrists line up with it by themselves. The goal `wrist` makes them straight, seen from the side.
- With dumbbells, the arms move out just enough to keep weights and hands off the body. `"clear": false` stops that.

## Raised arms

One arm bone turns the shoulder like a tube. `raised`, at the top of the text, makes the shoulders soft, like real ones ([how](methods/loose-arms.md)).

| The upper arms | Write |
|---|---|
| hang down, as in a curl | nothing |
| go up to about the height of the shoulders, as in a Lateral raise. 115 degrees from the trunk is the most | `"raised": "half"` |
| go higher, as in an Overhead extension | `"raised": true` |

- Both hands on one weight: an elbow is a hinge and cannot bend to the side, so the upper arm has to turn. The goal `hinge` finds how far. Without it the skin twists.
- An arm in Luna's ponytail: let it hang with `"Hair y": 54` ([how](methods/hanging-hair.md)).

## Equipment

| `type` | Fields |
|---|---|
| `dumbbell` | `hand`: `"Left"` or `"Right"`. It follows the grip. Use `palms` to turn it. `"Both"`: one upright dumbbell. Both open hands push up under its top plate, as in an overhead extension. `plate`: plate radius. |
| `barbell` | in both hands. Or `on: "Neck"` for a back squat, `on: "Hips"` for a hip thrust, with `offset` from that bone. `grip: 0.42` puts the hands on it, that far from the middle. `plate`: plate radius. |
| `cable` | `from`: the pulley. `hand`: `"Left"`, `"Right"` or `"Both"`. `"handle": "rope"` adds a rope for both hands. |
| `bar` | a fixed bar. `center`, `length`. |
| `box` | a bench, seat, pad or step. `size`, `center`, `turn`. `"rest": true` on the pad that carries him: the script lowers each character until the body touches it. With goals, add the goal `seat`. |
| `model` | a machine you made. `file`: a GLB in the same folder, already the right size and in the right place. |

## The rest

- `camera`: `azimuth` (0 front, 90 his left, 180 back) and `height` (0.1 is eye level, 0.4 looks down).
- `timing`, in pictures, 24 for one second: `move` (start to end), `hold_end`, `back` (end to start), `hold_start`. Always set it: 48 for the effort and 96 for the lowering. So a curl has `"move": 48, "back": 96`, and a squat, which goes down first, `"move": 96, "back": 48`. The video may be 7 seconds long. Only Ben allows more, for one exercise: `"longer": {"barbell-shrug": 7.5}` in `settings.json`.
- A movement from Meshy, Mixamo or Blender: see [motion sources](motion-sources.md).
