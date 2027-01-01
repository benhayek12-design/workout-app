# Goals: hands and feet that stay where they belong

**The problem.** The same angles do not fit four bodies. A longer arm puts the bar into the thigh, and a shorter leg lets the foot slide. So each text had a list of hand-made angles for each character, and nobody could see why.

**What professionals do.** They say where a hand, a foot or the bar has to be, and the computer finds the angles.

1. Mark what stays still and what follows a path: the feet, the seat, the hands on one rigid bar.
2. Find the bend of the elbow or the knee from the place of the hand or the foot and the lengths of that body. Keep the bend direction the same in every picture.
3. When a goal is too far away, look at the stance and the equipment first. Never stretch an arm or a leg.
4. After fitting to a new body, lock the feet again. Measure the contact on the skin, not on the bone.
5. The path of the weight comes from the form sheet. A stop comes only where the brief has one. Between the stops the speed changes smoothly, and at the end of the loop it fits the start.

**What we do.** A movement text has [goals](../motion-format.md#goals-one-text-for-four-bodies). Each one names the single number that the script may change. `goals.py` puts the body in place, measures the goal, changes the number a little and looks again. Each look teaches it how this body answers, so it needs 3 to 9 looks, up to 10 seconds. Then it checks that the weights and the hands stay off the body on the way too. When a goal is out of reach, it stops and says which one. It also stops when the weight had to go through the body to get there, because then it could be on the wrong side. At the very end, after the body is on its pad, the arms are off the body and the shoulders are soft, it measures every goal once more.

**The way between the key moments** is a smooth curve. Each number has its own speed limit, so a hand that goes up evenly never swings to the wrong side first. A bone that turns about several axes at once can go a little past in one direction. In 600 random movements that was less than half a degree when the bone turned up to 30 degrees between two moments, and less than 3 degrees when it turned up to 60. Put another moment between them when it turns further. Between two moments the numbers of `numbers.md` still have to be right.

**What it brought, on January 1, 2027.** Every picture was measured, before and after. The four numbers are Hercules, David, Luna and Athena:

| Exercise | Numbers by hand | Skin through itself, limit 2% | Skin pulled longer, limit 2.5 times |
|---|---|---|---|
| Barbell curl | 60 → 11 | 0.67, 1.36, 1.40, 0.19 → 0.69, 1.39, 1.50, 0.23 | 1.96, 1.69, 1.70, 1.69 → 1.93, 1.70, 1.70, 1.72 |
| Reverse curl | 33 → 11 | 0.72, 1.29, **2.05**, 1.05 → 0.61, 0.97, 1.72, 1.15 | 1.95, 1.91, 1.88, 1.89 → 1.93, 1.85, 1.83, 1.89 |
| Cross-body hammer curl | 84 → 10 | 0.36, 1.49, 1.45, 0.46 → 0.31, 1.46, 1.40, 0.27 | 2.10, 2.36, 2.18, 1.77 → 2.06, 2.20, 2.15, 1.72 |
| Overhead extension | 150 → 39 | at the knee, limit 5%: 4.38, 4.93, 3.51, 3.79 → 4.08, 4.80, 3.54, 3.79 | 2.50, 2.41, 2.39, 2.35 → 2.47, 2.39, 2.39, 2.35 |

- **The bar was inside the thighs.** In the old Barbell curl it went in by 0, **8**, **6** and **11** mm at the start, and the limit is 4. Nobody knew, because the script measured from the middle of the bar. Now it stays 2 mm in front of them on every body.
- **Two feet were in the air** in the old Overhead extension, by 1.8 and 1.4 mm. Now all of them stand on the floor.
- **No other number is worse.** The share of skin that goes through itself jumps by 0.1 to 0.2 by itself: the same text with another first guess gave Luna 1.88 and then 1.72. In the four texts with goals, no change for the worse is larger than 0.1. The Hammer curl kept its text, and the new scripts gave Luna 1.59 in place of 1.45, which is inside that noise. All others stay the same to 0.05.
- What is left under `only`: Athena's fuller chest in the Cross-body hammer curl, and two ponytails in the Overhead extension. Each has its reason in the text.
- The Hammer curl and the Lateral raise need no goal. One text fits all four already. The Lateral raise had a problem of the skin, and no goal repairs that. [`"raised": "half"`](loose-arms.md) does.
- These four texts are in the [examples](../../stages/03_animate/CONTEXT.md). A pose that waits for Ben keeps its old text, because he looks at exactly these pictures. When one is made again, start from its example.

**Limits.** A goal looks at its own moment, not at the way there. The numbers check the way. It looks at the left side, and the right side copies it. It cannot know if a position looks natural, so somebody still looks at the pictures.

**Sources**

- [Lock the feet again after fitting](https://dev.epicgames.com/documentation/en-us/unreal-engine/fix-foot-sliding-with-ik-retargeter-in-unreal-engine), Epic Games
- [Contacts need the skin of each body](https://arxiv.org/pdf/2109.07431)
- [A smooth speed curve from movement research](https://pmc.ncbi.nlm.nih.gov/articles/PMC6565116)
- The search: C. G. Broyden, *A class of methods for solving nonlinear simultaneous equations*, 1965
- The curve for turning bones: K. Shoemake, *Animating rotation with quaternion curves*, 1985
- No swing past a moment: F. N. Fritsch and R. E. Carlson, *Monotone piecewise cubic interpolation*, 1980
