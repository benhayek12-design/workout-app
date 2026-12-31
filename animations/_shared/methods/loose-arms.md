# Loose arms

**The problem.** In a statue the chest, the sides and the arms are one surface. The skin of the chest was tied to the arm bones, so it moved with the arms.

**What we do.**

1. `_tools/armpits.py` cuts the arms loose from the body and shares out the skin at the shoulders. `rig_body.py` calls it. All four characters were rigged again with it. The rigs from before are only on Ben's computer, as `rigged-before-armpits.glb`.
2. When the arms go above the head, one arm bone turns the shoulder into a tube. `_tools/raised.py` adds small helper bones, switched on with `"raised": true`.

**What we learned.**

- Do not use `remove_doubles` there. It glues the cut in the armpit shut and makes flaps. `join()` only joins points that follow the same bones.
- Two more things looked like torn skin, but were not: the light directions saved in the GLB (now removed), and Luna's detail picture on skin that was made level (now faded out by the `Level` values).

**Limits.** The skin of the raised upper arm still looks twisted. See [arm above the head](../../stages/01_character/moves/arm-overhead.md).
