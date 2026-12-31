# motion.json - how to write a movement

You give two poses. The script moves smoothly from **start** to **end**, holds, comes back and repeats.

`python -I _tools/motion.py <exercise-id>` says if every name, number and part is written correctly.

## Directions

Seen from the character: **x** points to his left, **y** points up, **z** points forward. Lengths are in meters. The floor is y = 0. Every character is made 1.71 m tall.

Each bone takes `[x, y, z]` in degrees. `[0, 0, 0]` is the standard stance: arms down, legs straight. It is the same for every character, even one built in a T-pose. A bone carries everything below it, so bending `Hips` moves the whole body.

| To do this | Write |
|---|---|
| bend the elbow, hand comes up in front | `"LeftForeArm": [-120, 0, 0]` |
| raise the arm to the front | `"LeftArm": [-90, 0, 0]` |
| raise the arm to the side | `"LeftArm": [0, 0, 80]` |
| turn the arm in, across the body | `"LeftArm": [0, -40, 0]` |
| lift the thigh to the front | `"LeftUpLeg": [-90, 0, 0]` |
| point the knee out | `"LeftUpLeg": [-90, 18, 0]` |
| bend the knee | `"LeftLeg": [90, 0, 0]` |
| lean the whole body forward | `"Hips": [30, 0, 0]` |
| lean the upper body only | `"Spine": [20, 0, 0]` |
| lie on the back | `"Hips": [-90, 0, 0]` with `"plant": "none"` |

**Left is copied to right.** Write only `Left…` when both sides do the same. Add `Right…` when they differ.

**A bone left out goes back to rest.** Repeat a bone in both poses if it must stay bent.

Bones: `Hips Spine Spine1 Spine2 Neck Head`, `Hair` for Luna only, then for each side `Shoulder Arm ForeArm Hand UpLeg Leg Foot ToeBase`.

## Keep something still

| `plant` | What it does |
|---|---|
| `"feet"` (normal) | both feet stay flat. The hips drop by themselves in a squat. |
| `"hands"` | the hands stay at `"hands_at": [0, 2.2, 0]`. For pull-ups and dips. |
| `"none"` | nothing is held. Use `"move": [0, -0.33, 0]` inside a pose to move the hips. |

## Put the hands in an exact place

Add `"hands": [0.3, 1.3, 0.2]` to **both** poses. That is the left hand. The right is copied. The elbows bend to fit, on the side you posed them. This is easier than guessing elbow angles for presses, rows and machines.

## Hands and grip

The script closes the fingers and thumb round anything the character holds. Do not pose the fingers.

- `"palms"`: which way the palms face when the arms hang down. `"in"` for a hammer curl, `"front"` for a normal curl, `"back"` for a reverse curl, a bench press or a pull-up. Put it at the top, or inside a pose if the wrists turn during the movement.
- `"turn_out"`: more degrees past `palms`, inside one pose. With `"palms": "front"` it lifts the pinky side, as at the top of a dumbbell curl. Try 40 first. `--check` prints how many degrees higher the pinky side is. Aim for 10 to 25. It does nothing on a barbell, because both hands hold one bar.
- On a barbell or a fixed bar, the wrists line up with the bar by themselves. They can still bend toward the palm. Look at them from the side, and use `"LeftHand"` in both poses to make them straight.
- With dumbbells, the arms move out just enough to keep the weights off the legs. Set `"clear": false` to stop that.

## Arms above the head

Add `"raised": true` at the top when the upper arms go above the shoulders. It makes the shoulders soft, so they look like real ones ([how](methods/loose-arms.md)). Leave it out when the arms stay below that.

- When both hands hold one weight, the forearms point inward. An elbow is a hinge and cannot bend to the side, so the whole upper arm has to turn about itself. That is the middle number of `LeftArm`, about 20 to 35 with the arms straight up. Without it the skin twists.
- An arm that goes into Luna's ponytail: let the ponytail hang with `"Hair": [0, 54, 0]` in both of her poses ([how](methods/hanging-hair.md)).

## Equipment

| `type` | Fields |
|---|---|
| `dumbbell` | `hand`: `"Left"` or `"Right"`. It follows the grip. Use `palms` to turn it. `"Both"`: one short upright dumbbell. Both open hands push up under its top plate, as in an overhead extension. `plate`: plate radius. |
| `barbell` | in both hands. Or `on: "Neck"` for a back squat, `on: "Hips"` for a hip thrust, with `offset` from that bone. `grip: 0.42` puts the hands on it, that far from the middle. `plate`: plate radius. |
| `cable` | `from`: the pulley. `hand`: `"Left"`, `"Right"` or `"Both"`. `"handle": "rope"` adds a rope for both hands. |
| `bar` | a fixed bar. `center`, `length`. |
| `box` | a bench, seat, pad or step. `size`, `center`, `turn`. `"rest": true` on the pad he lies or sits on: the script lowers each character until the body touches it. |
| `model` | a machine you made. `file`: a GLB in the same folder, already the right size and in the right place. |

## One character needs a small change

Every character uses the same poses. If one needs a fix, add only the fix:

```json
"only": { "female": { "poses": { "end": { "LeftUpLeg": [-112, 18, 0] } } } }
```

## The rest

- `camera`: `azimuth` (0 front, 90 his left, 180 back) and `height` (0.1 is eye level, 0.4 looks down).
- `timing`: `move` (start to end), `hold_end`, `back` (end to start), `hold_start`, in frames. 24 frames are one second. Without `timing`, `move` is 26 and `back` is the same. Always set it: 48 for the effort and 96 for the lowering. That is `"move": 48, "back": 96` when the weight goes up first, as in a curl, and `"move": 96, "back": 48` when it goes down first, as in a squat. The video may be 7 seconds long. Only Ben allows more, for one exercise: `"longer": {"barbell-shrug": 7.5}` in `settings.json`.
- `file`: use a Meshy, Mixamo or Blender motion in place of `poses`. Add `"frames": [10, 58]` to keep one clean repetition, and `"loops": false` if the last picture is not the same as the first.
