---
exercise: rope-pushdown
status: approved
approved_by: AI check
---
# Rope pushdown - brief

**Main muscle:** Triceps
**Equipment in the app:** cable (rope attachment, elbows fixed)
**The app's pictures:** `app/public/pictures/rope-pushdown-start.webp`, `app/public/pictures/rope-pushdown-end.webp`

**Steps the app teaches**
1. Face the cable. Hold the rope ends with your palms facing each other and your elbows against your sides. Start with your hands at chest height, higher than your elbows.
2. Push the rope down until your arms are straight, without snapping your elbows. Spread the ends apart and turn your palms to face behind you.
3. Let the rope come up slowly until your hands are back at chest height. Turn your palms to face each other again, and keep your elbows by your sides.

**Common mistake. Never show this:** Letting your elbows move away from your sides. Use less weight, and move only your forearms.

## Form from the books

### Positions
| Moment | Body and arms | Hands and wrists | Source |
|---|---|---|---|
| Start | Standing tall, facing a high cable with a rope on it. Feet about shoulder width apart, knees a little bent, shoulders back. The upper arms are tight against the sides. The elbows are bent so far that the rope is at chest height, with the hands higher than the elbows. The cable hangs almost straight down | Each hand holds the rope near one end. The palms face each other with the thumbs on top. Wrists straight | stoppani p. 442, nsca-technique p. 276 (version with a bar). The palms: https://us.humankinetics.com/blogs/excerpt/cable-push-down |
| Way down | Only the elbows straighten, until the arms are straight but not snapped into a lock. The upper arms stay tight against the sides, and the body stays upright and still | The ends of the rope move apart, and the palms turn. At the lowest point the ends are apart and the palms face back. Wrists straight | stoppani p. 442, nsca-technique p. 276 (version with a bar) |
| Way up | Slow, only the elbows bend, until the hands are back at chest height. The upper arms stay against the sides | The palms turn back until they face each other, wrists straight | stoppani p. 442, nsca-technique p. 276 (version with a bar) |
| Top | The same as the start. The rope is at chest height again, and the upper arms are still against the sides | The palms face each other with the thumbs on top, wrists straight | stoppani p. 442. The palms: https://us.humankinetics.com/blogs/excerpt/cable-push-down |

### Must see
- He stands tall, facing a high cable with a rope on it.
- The feet are about shoulder width apart, and the knees are a little bent.
- At the start, the rope is at chest height and the hands are higher than the elbows.
- At the start, the palms face each other.
- Only the elbows move. The upper arms stay tight against the sides.
- At the bottom, the arms are straight.
- At the bottom, the ends of the rope are apart and the palms face back.
- The wrists stay straight.

### Must not see
- The elbows move away from the sides.
- The body leans forward to push the weight down.
- The elbows snap into a lock.
- The shoulders roll forward.

## Start
- **Body:** he stands tall and faces the high cable. The shoulders are back.
- **Legs:** the feet are about shoulder width apart. The knees are a little bent.
- **Arms:** the upper arms are tight against his sides. The elbows are bent so far that the rope is at chest height. The hands are higher than the elbows.
- **Hands:** each hand holds the rope near one end. The palms face each other, with the thumbs on top. The wrists are straight.
- **Cable:** it hangs almost straight down to the rope.

## End
- **What moved:** only the elbows. They straightened until the arms are straight, but not snapped into a lock. The hands went from chest height down to where they are with straight arms.
- **Hands:** the ends of the rope are apart, and the palms face back. The wrists are straight.
- **When the hands turn:** on the way down, while the ends of the rope move apart. On the way up, the palms turn back until they face each other again.
- **What stays still:** the upper arms stay tight against his sides. The body stays upright, with the shoulders back. The feet and the knees do not move.
- **Way up:** slow, the same way back to the start, with the hands at chest height again.

## Angle
60 degrees, from the front and his left side. The camera never moves, and the whole body, the rope and the pulley stay in the picture.

- The bend of the left elbow and the outside of the left upper arm, with the triceps, are easy to see.
- The triceps is on the back of the arm, so a view from behind was the first choice. But from there his body would hide the right hand and the right end of the rope at the bottom. The clip must show that the ends are apart, so the camera is in front.

## Equipment in the scene
- **One high cable.** The pulley is in front of him and higher than his head, almost straight above his hands at the start. The exact height is our choice.
- **One rope** on the end of the cable, with one end for each hand.
- Nothing rests on the floor or on his body. The rope hangs from the cable, and he holds it.
- No bar, no bench and no weight stack. The app's pictures show no weight stack either.

## Motion from
Pose file. Nothing here needs Mixamo, Meshy or Blender.

**Pace**
- The effort comes first: two seconds down, a short hold, four seconds up, a short hold. So `"timing"` has `"move": 48, "back": 96`.
- The form sheet says only that the way up is slow. It gives no seconds and no stop. The times and the short holds are our choice, the same as in every clip.
- The tool plays the first half backwards for the second half. That fits here: the way up is the way down in reverse, and the palms turn back too.

**Tips for the poser. The numbers are first guesses and our choice, not from the books**
- Cable: `"type": "cable"`, `"hand": "Both"`, `"handle": "rope"`. Try the pulley (`from`) at a height of about 2.1 m.
- Elbows: try a bend of about 125 degrees at the start and about 5 degrees at the end. At the start, check that the hands are at chest height and higher than the elbows. On Hercules, straight arms put the hands at about 75 cm.
- Upper arms: give them one position for the whole movement, in `always`.
- Palms: `"in"` at the start and `"back"` at the end, inside the poses. Let them turn evenly on the way down. The form sheet gives no exact moment, so this is our choice.
- Wrists: use the goal `wrist` with 0 at both moments.
- Knees: a small bend, the same at every moment.

**Hard parts**
- **Hands close together, then apart.** At the start both hands hold one rope in front of the chest. At the bottom they are apart. The upper arm may turn a little around its own length for this, but the elbows must not leave the sides.
- **The rope at the bottom.** It must pass in front of the belly and the thighs, never through them. Also look at the moments in the middle. If it touches the body, change the place of the pulley first. Do not lift the elbows or lean the body.
- **The cable and the face.** The cable must stay in front of the face for the whole movement.
- **The palms.** Look at the forearms while they turn. The skin must not twist.

**Differences from the app's pictures. The form sheet wins**
- **Start picture:** he holds a short straight bar, not a rope. His forearms are almost level, so the hands are at about elbow height. In the clip they are higher, at chest height. His palms seem to face down. In the clip they face each other. His feet are closer together and his knees are almost straight. The cable comes down at a slant. In the clip it hangs almost straight down.
- **End picture:** he holds the short bar again, with the hands close together in front of the thighs. In the clip the ends of the rope are apart. The arms are almost straight and the palms face back, the same as in the clip. His feet are close together, his knees are almost straight and the cable comes down at a slant.
- **Both pictures:** no weight is on the floor. The view changes between the two pictures. In the clip it stays the same.
- **Steps:** the steps above come from the card. They agree with the form sheet.

**Ben's own details:** none for this exercise.
