# Hair that hangs free

**The problem.** The statue froze Luna's ponytail in a swing to her left. With the arms up, her left forearm went 3 cm into it.

**What professionals do.** A ponytail gets its own bones, and its skin is tied to them. So it can hang and swing.

**What we do.** `_tools/hair.py` gives the ponytail one bone, `Hair`, when a pose names it. The places of the hair tie and the tip are in `_shared/joints/<body>.json`. The first 3 cm at the tie stay with the head. The next 6 cm take over softly.

- `"Hair": [0, 54, 0]` lets Luna's ponytail hang straight down behind her head.
- Write it in both poses with the same numbers. It does not swing by itself.

**Limits.** Only Luna has it. Athena's ponytail grows into her back, so it cannot turn. A ponytail does not give way on a bench yet. The script expects the character in one piece, as all four are.

**Sources**

- [Bones for hair, with a ponytail as example](https://soupday.github.io/cc_blender_tools/spring-bones.html), Character Creator tools for Blender
- [Why the head and the ponytail need their own skin shares](https://blenderartists.org/t/rigging-issues-please-help/626769), a talk between Blender users. Read as a search summary only
