# Arm above the head

**Needs a repair on all four bodies.** Ben said no on December 31, 2026: "skin looks twisted and back shots reveal the arm that looks mangles".

| | |
|---|---|
| Script | `_tools/raised.py`, switched on with `"raised": true` |
| Method | [Loose arms](../../../_shared/methods/loose-arms.md) |
| Test movement | Overhead extension, from the app's angle and from behind |

## It is good when

1. The upper arm looks like one round arm from the shoulder to the elbow, from every side. The skin does not turn like a wet towel.
2. From behind, the back of the upper arm runs smoothly into the shoulder and the shoulder blade. No step, hole, notch or flap in the armpit.
3. The shoulder keeps its size. It does not get thin like a tube.
4. The numbers in [the list for every move](CONTEXT.md#process) are true.
5. The Hammer curl, the other curls and the Lateral raise look the same as before.
6. It looks like a photo of a real person with the arms up, from behind and from the side.

## Known before

The checker had accepted a crease at the shoulder on Hercules and David, and small dark marks on Luna's left upper arm. Luna's left forearm goes about 3 cm into her ponytail at the lowest point.

## Tried already

| Try | Result |
|---|---|
| One arm bone for the whole way up | The shoulder turns into a tube |
| Small helper bones between the shoulder and the arm (`raised.py`) | The shoulder bends better, but the skin of the upper arm still looks twisted. This is what Ben saw |
| `remove_doubles` to close the armpit | Never do this. It glues the cut in the armpit shut and makes flaps. `join()` only joins points that follow the same bones |
