# Body moves - one page for each

One job: make one move, such as a deep hip bend, look right on all four bodies. Repaired once, it helps every exercise that needs it. An exercise is not posed before all its moves have passed.

[moves.json](moves.json) says which body passed which move, and which moves each of the 69 exercises needs. `python -I _tools/moves.py` prints it as a list.

| Move | Page |
|---|---|
| Bent elbow | [bent-elbow.md](bent-elbow.md) |
| Arm to the side | [arm-side.md](arm-side.md) |
| Arm above the head | [arm-overhead.md](arm-overhead.md) |
| Sitting | [sitting.md](sitting.md) |
| Deep hip bend | [deep-hip.md](deep-hip.md) |
| Deep knee bend | [deep-knee.md](deep-knee.md) |
| One hip bent, the other straight | [one-hip.md](one-hip.md) |
| Lying or leaning on a pad | [pad.md](pad.md) |
| Heels or toes up | [heel-toe.md](heel-toe.md) |
| Shoulders up | [shoulders-up.md](shoulders-up.md) |
| Arms across the chest | [arms-across.md](arms-across.md) |
| Back curls or turns | [back-curl.md](back-curl.md) |
| Leg out or back | [leg-out.md](leg-out.md) |
| Bent wrists | [bent-wrist.md](bent-wrist.md) |

## Inputs
- Working (this run): the page of the move, and the script that it names
- Reference (every run): the page in `../../../_shared/methods/` that it names

Do NOT load: `history.md`, the books, the other moves or the `mesh` files. A test squat is a test pose, never a form reference.

## Process
1. If no method page fits, look up how professionals solve it, and [write one](../../../_shared/methods/CONTEXT.md). Then repair.
2. Save pictures of the fault first, with the same light, camera and moments that you use afterwards. Look at the movement with the correction and without it, so you know if the bones or the skin are wrong. When the fault shows in one exercise only, look at its `motion.json` before you change a shared script.
3. Change one script. Only one job at a time may write to a shared script. A correction grows slowly with the bend, and it is zero when the body stands still.
4. Test all four bodies from the camera side and one check side, both arms or legs, at 0, 25, 50, 75 and 100%, on the way out and on the way back. Look at the pictures in between too. Compare with a photo of a real person.
5. **Numbers that count for every move.** The skin goes through itself no more than [the limit](../../../_shared/methods/numbers.md) says, or than the page of the move, when that one is lower. The repair moves the skin by at most 1.6 mm more from one picture to the next. The marble stays on the skin. A body part that does not move looks the same as before.
6. Test the earlier moves again: the Hammer curl for the elbow point, the inside of the elbow, the forearm and the marble. The Overhead extension for the seat and the raised arms. One standing exercise without a change. When a stored picture changes, explain each difference or bring the old look back.
7. Write what you tried on the page of the move, also what did not work.

## Outputs
- the script -> `../../../_tools/`
- the page of the move, `moves.json` and one picture with all four bodies -> here

## Check
The other company's AI checks the test page: all four bodies, before and now, with the numbers. Then Ben looks at the same picture. Only after his yes write `pass` in `moves.json`. If the fault comes back, write `fix`. Its exercises then wait again.
