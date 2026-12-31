pass

# hammer-curl: form check

Write yes or no under each character. Look at the previews first.

| Check | muscle | david | female | gym_girl |
|---|---|---|---|---|
| Shows: At the start, the arms are straight and the palms face the legs. | yes | yes | yes | yes |
| Shows: Both dumbbells go up and come down together. | yes | yes | yes | yes |
| Shows: The palms face each other all the way up and all the way down. | yes | yes | yes | yes |
| Shows: The thumb side of each hand is the higher side while the elbows are bent. | yes | yes | yes | yes |
| Shows: The wrists stay straight. | yes | yes | yes | yes |
| Shows: The upper arms stay still at the sides. | yes | yes | yes | yes |
| Shows: At the top, the top end of each dumbbell is near the front of the shoulder. | yes | yes | yes | yes |
| Shows: The shoulders are back and down, not rounded forward. | yes | yes | yes | yes |
| Shows: The knees are a little bent, and the feet stay flat. | yes | yes | yes | yes |
| Does not show: The elbows move forward or out. | yes | yes | yes | yes |
| Does not show: The body swings, or leans back or forward. | yes | yes | yes | yes |
| Does not show: The shoulders go up toward the ears. | yes | yes | yes | yes |
| Does not show: The heels come off the floor. | yes | yes | yes | yes |
| Does not show: The palms turn up or down. | yes | yes | yes | yes |

Versions: muscle a4d42f319992, david 5e231b0fdb14, female bedfe5c6b7cb, gym_girl 5e962e3f607d

## Notes

Codex checked both views of the four large previews on 2026-12-29 after correcting the elbow skin and forearm twist. Codex checked Luna again after smoothing the transition to the wrist. Both weights rise together with the thumbs up. The upper arms stay close to the sides and the torso stays upright.

Codex checked both views of the four large previews on 2026-12-29 after adding the elbow point. The weights rise together with the thumbs leading. The upper arms stay by the sides. The point is easiest to see from the second angle.

Codex checked both views of all four new previews on 2026-12-29 after the marble correction. The dumbbells rise together with a neutral grip. The elbows stay at the sides, and the feet stay planted.

Checked 2026-12-28 from the four new previews, `motion.json` and measurements of the whole movement in Blender. An independent AI made the same table.

- The first check that day failed: the elbows moved 3.4 to 3.9 cm forward at the top. `LeftArm` was taken out of the end pose, and now they move 0 cm forward.
- Luna's and Athena's elbows move 0.6 cm in toward the body. The script holds their arms out a little at the start, so that the weights clear the legs.
- The top ends of the dumbbells are 2 to 3 cm lower than before, and still near the front of the shoulder. David's are the highest and the furthest from the shoulder.
- No weight goes into a body.
