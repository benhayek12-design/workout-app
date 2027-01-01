---
exercise: cable-curl
status: ready
---
# Cable curl - brief

**Main muscle:** Biceps
**Equipment in the app:** cable. Form on the card: straight bar, palms up
**The app's pictures:** `app/public/pictures/cable-curl-start.webp`, `app/public/pictures/cable-curl-end.webp`

**Steps the app teaches**
1. Face the low cable and hold the bar with your palms up, hands shoulder width apart. Step back until the weight lifts off the stack.
2. Curl the bar up toward your shoulders. Keep your elbows by your sides. Squeeze for a moment at the top.
3. Lower the bar slowly to your thighs until your arms are straight.

**Common mistake. Never show this:** Leaning back to pull the weight up. Use less weight, and keep your body still.

## Form from the books

### Positions
| Moment | Body and arms | Hands and wrists | Source |
|---|---|---|---|
| Start | Standing tall, facing a low cable with a straight bar on it, far enough back that the weight is lifted off the stack. Feet hip width apart, knees a little bent, shoulders back and down. The arms are straight, with the bar in front of the thighs | Both hands hold the bar, shoulder width apart. The palms face forward. Wrist position: `not shown` | stoppani p. 463 (closest source for the wrists) |
| Way up | The elbows bend and stay by the sides. The bar moves in a curve toward the shoulders. The body stays still | The hands do not turn on the bar. Wrist position: `not shown` | stoppani p. 463 (closest source for the wrists), nsca-essentials p. 352 (version with a barbell, for the elbows and the still body) |
| Top | The bar is near the shoulders and pauses there briefly. The elbows are still by the sides | The palms face the shoulders. Wrist position: `not shown` | stoppani p. 463 (closest source for the wrists), nsca-essentials p. 352 (version with a barbell, for the elbows) |
| Way down | Slow, back to the front of the thighs, until the arms are straight | The palms face forward again at the bottom. Wrist position: `not shown` | stoppani p. 463 (closest source for the wrists) |

### Must see
- The person stands tall, facing a low cable with a straight bar on it.
- At the start, the weight is lifted off the stack.
- The feet are hip width apart, and the knees are a little bent.
- The hands are shoulder width apart, with the palms forward at the start.
- At the start, the arms are straight and the bar is in front of the thighs.
- The elbows stay by the sides.
- At the top, the bar is near the shoulders and the palms face them.
- The bar pauses briefly at the top, near the shoulders.

### Must not see
- The body leans back or jerks to pull the weight up.
- The elbows move away from the sides.
- The arms stay bent at the bottom.
- The shoulders go up toward the ears.

### Ben's details
- There is no extra detail for this exercise in `form-details.md`.
- The pinky twist does not fit here. Both hands hold one straight bar, so they cannot turn.

## Start
- He stands tall and faces the low cable. He is far enough back that the weight is already lifted off the stack, so the cable is tight.
- The feet are flat on the floor, hip width apart. The knees are a little bent.
- The shoulders are back and down.
- The arms are straight and the elbows are by his sides. The bar is in front of the thighs.
- Both hands hold the bar, shoulder width apart. The palms face forward.
- The wrists are straight. This is our choice, because the books do not show the wrists.

## End
- Only the elbows bend. The bar has moved up in a curve, from the front of the thighs until it is near the shoulders.
- The elbows are still by his sides.
- The palms now face the shoulders. This comes from the bend of the elbows. The hands do not turn on the bar at any time.
- The wrists are still straight. This is our choice, as at the start.
- The body, the knees and the feet stay as they were. He does not lean back. The shoulders stay down.
- The bar pauses here briefly. Then it goes slowly back the same way, until the arms are straight and the bar is in front of the thighs again.

## Angle
35 degrees, from the front and a little from his left side.

- The biceps are on the front of the arm, and this angle shows them and the bend of the elbows.
- It is the fixed angle for all standing curls with two arms, so they are easy to compare.
- The camera does not move. The whole body, the bar, the cable and the pulley stay in the picture for the whole movement.

## Equipment in the scene
- **One low pulley**, close to the floor, straight in front of him and in line with the middle of his body.
- **One cable**, from the pulley to the middle of the bar. It is tight and straight at every moment, also at the start.
- **One short straight bar**, held in both hands. It has no weight plates. It never rests on the floor or on the thighs.
- **No machine frame and no weight stack.** This is our choice. The tight cable shows that the weight is lifted. A stack that stands still while the bar moves would be wrong.
- No bench and no other equipment.

## Motion from
A pose file, `motion.json`, with a start and an end.

**Pace**
- Up first: two seconds (`move`: 48). Then down: four seconds (`back`: 96).
- From the form sheet: the brief pause at the top and the slow way down.
- Our choice: the two and four seconds, the length of the pause at the top, and the short hold at the bottom.
- The way down is the same path as the way up. So the tool can play the first half backwards. No moment in between is needed.

**Tips for the pose**
- Begin with the Barbell curl example in `motion-format.md`. The arms do the same work: `palms` is `front`, the feet are planted, the upper arms stay where they are, and the elbows bend by about 128 degrees. Check on each body that the bar ends near the shoulders and does not go into the chest or the chin.
- That example has straight legs. Here the knees are a little bent, so add a small bend and keep the feet flat and the body upright.
- Use the goal `wrist` with 0 at the start and at the end, so that the wrists are straight.
- Straight arms reach the start position: on Hercules the hands hang at 75 cm, in front of the thighs.

**Hard parts**
- **The straight bar on the cable.** `motion-format.md` names only a rope as a handle for the `cable`. Find out first how the tool can show a plain straight bar. Do not use a rope, and do not show a barbell with plates.
- **The cable and the body.** The pulley must be far enough in front of him that the cable runs forward and down from the bar, and never through the legs or the feet. The books give no distance. Choose it in the pose.
- **The bar and the thighs.** At the start the bar is just in front of the thighs. Give the goal `gap` a first guess that keeps the bar in front of the body, so that it does not go through the legs.
- **The elbows.** They must not move forward or out to the sides when the bar comes near the shoulders.

**Differences from the app's pictures**
- **Start picture:** the elbows look a little bent, and the bar is a little in front of the thighs at hip height. In the clip the arms are straight. The knees look almost straight. In the clip they are a little bent. The weight stack is low, and the picture does not clearly show that it is lifted. In the clip the cable is tight from the start. The grip looks the same, with the palms forward.
- **End picture:** the bar is near the shoulders, as in the clip, and the palms face the shoulders. The elbows look a little away from the body. In the clip they stay by the sides. The knees look almost straight. In the clip they are a little bent. The stack is clearly lifted.
- **Both pictures:** they show the machine frame and the weight stack. The clip shows only the pulley, the cable and the bar.

**Differences from the app's steps**
- No disagreement. The steps say "palms up". With the arms hanging down, this same grip has the palms forward.
- The steps do not name the width of the feet or the bend of the knees. Both come from the form sheet.
