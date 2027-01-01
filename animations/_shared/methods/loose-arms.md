# Loose arms

**The problem.** In a statue the chest, the sides and the arms are one surface. And when an arm goes above the head, one arm bone turns the whole shoulder like a tube.

**What professionals do.** In a real body the collar bone, the shoulder blade and the arm share the way up. With the arm up, the shoulder blade has turned up by about 39 degrees and leans back by about 21. Film studios fill the body with soft flesh. The bones hold it, and the computer looks for the shape in which it is stretched the least. A muscle that works gets shorter by itself. A turn of the arm about itself is spread along the whole upper arm.

**What we do.**

1. `_tools/armpits.py` cuts the arms loose from the body and shares out the skin at the shoulders. `rig_body.py` calls it. All four characters were rigged again with it. The rigs from before are only on Ben's computer, as `rigged-before-armpits.glb`.
2. `_tools/raised.py`, switched on with `"raised": true`, makes the shoulders soft:
   - The resting shape has the arms half open, because the arms of a statue lie on the chest.
   - Small soft cubes fill each shoulder. The arm bone, the shoulder blade and the ribs hold the cubes that they touch. The others look for the shape in which they are stretched the least, and they try to keep their size.
   - The turn of the arm grows evenly from the shoulder down to three quarters of the upper arm. So the skin twists less.
   - One smooth piece of skin closes the crease between the arm and the body. A thick arm gets a larger piece.
   - Skin that is pulled to more than twice its length slides, and takes the skin beside it along.
   - Then it looks for folds on top of the shoulder that the statue does not have: a hollow deeper than 1 mm, or an edge sharper than 60 degrees. A smooth piece of skin lies over each of them, 7 cm wide to each side. It looks a second time for sharp edges at the rim of the new skin.
   - The shape is worked out about every 8 degrees of the movement. Where the arm goes further between two of them, it takes extra steps on the way. The pictures in between are mixed.
3. The pose has to help: the upper arm turns about itself until the elbow bends like a hinge. See [how to write it](../motion-format.md#raised-arms).

**Arms up to the shoulders: `"raised": "half"`.** A Lateral raise stops at about the height of the shoulders. There the armpit of a real person is a small, tight corner, as [this photo](https://commons.wikimedia.org/wiki/File:Fitness_model_shoulder_exercise_weight_training_%2832004749823%29.jpg) shows. The large smooth piece of skin would wipe out the shoulder muscle and the straps of a top. So three things happen in its place:

1. The skin that the arm of the statue hid gets new. Nobody carved it, and the cut left scars there. The script finds it: it is closer than 1.2 cm to the skin across from it. It heals 3 cm around it too. The border between the arm and the body stays where it was.
2. Only a small piece of skin rounds the corner.
3. The fine detail of the statue comes back. The script smooths the statue, takes the difference as a height, and puts that onto the new skin. Only healed skin stays smooth.

The Lateral raise of Hercules, David, Luna and Athena, measured on January 1, 2027:

| | Limit | Without | With `"half"` |
|---|---|---|---|
| Skin through itself | 2% | **2.7**, **3.3**, 1.5, 0.2 | 0.0, 0.0, 0.0, 0.0 |
| Skin pulled longer | 2.5 times | **3.5**, **5.4**, **4.2**, **3.6** | 2.1, 2.1, 2.0, 2.0 |
| Sharp creases | 3 cm | not measured | 1.0, 2.1, 1.8, 0.6 |

The numbers are also good with the upper arms 112 degrees to the side, and 88 degrees to the front. Above 115 degrees the script stops and asks for `true`.

**What we learned.**

- Never use `remove_doubles` there. It glues the cut in the armpit shut and makes flaps. `join()` only joins points that follow the same bones.
- Flesh that does not want to get shorter folds suddenly on top of a moving shoulder, by more than 1 cm. `SHORT` lets it get shorter easily, and the jump is gone.
- The soft part has to reach the middle of the back. Otherwise the skin tears between the shoulder blades.
- The fold on top of the shoulder lies 3 to 8 cm beside the line where the arm ends and the body begins. So a smooth piece of skin along that line does not close it. The script has to look for the fold itself.
- A small piece of skin in the armpit is not enough alone. The scars of the old cut showed as a crack on David and a flap on Hercules. So the hidden skin has to heal first.
- The pictures between two shapes are mixed, and that mix has to slow down together with the arm. Before, the skin beside the elbow drifted away by 0.7 mm at the top and jumped back. No eye saw it, but the numbers did.
- Two things looked like torn skin, but were not: the light directions saved in the GLB (now removed), and the picture with fine detail on skin that is smooth now (`Level` fades it out).

**Limits.**

- The ribs move as one piece, so the back may bend only a little while the arms are up.
- The body is put on its bench before the shoulders get soft. Nobody has tested that on the back yet, as for a pullover. Look at "The body floats over its pad" in the numbers there.
- It takes 20 to 45 seconds more for each character, and about 3 minutes with `"half"`. Leave it out when the arms hang down, as in a curl.
- A press starts low and ends high. Its armpit would have to grow with the arm. That is not built yet.

**Sources**

- The bones: [Ludewig and others, 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC2657311), measured on real shoulders. A film rig with a [shoulder blade](https://www.sidefx.com/docs/houdini/character/kinefx/rig_components/scapula.html)
- The soft flesh: [Disney, 2011](https://disneyanimation.com/publications/efficient-elasticity-for-character-skinning-with-contact-and-collisions), [Kavan and Sorkine, 2012](https://users.cs.utah.edu/~ladislav/kavan12elasticity/kavan12elasticity.html)
- Muscles that shorten and keep their size: [Teran, Sifakis and others, 2005](https://pages.cs.wisc.edu/~sifakis/papers/muscles_tvcg_2005.pdf), 30 muscles of the arm and the shoulder
- The turn along the arm: [Epic, swing and twist](https://dev.epicgames.com/documentation/en-us/metahuman/authoring-swing-and-twist-in-maya), [Cascadeur, twist bones](https://cascadeur.com/help/rig/advanced_rigging/advanced_rigging_techniques/twist_bones)
- The smooth piece of skin: [Botsch and Kobbelt, 2004](https://graphics.rwth-aachen.de/media/papers/modeling1.pdf). Skin that slides: [Provot, 1995](https://graphicsinterface.org/wp-content/uploads/gi1995-17.pdf), made for cloth
- Smooth the skin after the bones bent it, and keep the detail of the statue: Delta Mush, in [Maya](https://help.autodesk.com/cloudhelp/ENU/MayaCRE-CharacterAnimation/files/GUID-139B703C-28E7-4787-8FD4-C2991BD6C990.htm) and [Cinema 4D](https://help.maxon.net/c4d/en-us/Content/html/ODELTAMUSHDEFORMER.html). Ours does it only where the statue has no fold
- What it should look like: [Proko, shoulder muscles](https://www.proko.com/course-lesson/inventing-the-shoulder-muscles/notes)

Of the papers by Teran, Botsch and Provot I read only the parts that we use.
