# Shape the skin for the bend

**The problem.** The skin follows the bones with fixed shares. In a deep bend it pinches and loses its volume. The other common way keeps the volume but bulges.

**What professionals do.** They let the bones do the rough work and then correct the skin for the pose. The correction depends on the bend, and it is zero when the joint is straight.

1. Start with the deepest bend. Correct it until it looks like a photo of a real person.
2. Then look at the moments in between, and correct only what is still wrong there.
3. Let the correction grow slowly with the bend. A correction that switches on at once gives a kick in the film.
4. Clothes get their own correction, so that the parts follow the body: the waistband follows the pelvis, the hem follows the thigh.
5. Give a joint its real shape: the elbow has the end of the ulna as its point, the knee has a kneecap that follows the bend.

**Where we use it.** `elbows.py` (the bone point), `hips.py` (the shorts of David and Hercules).

**What we learned.**

- Work on the finished skin in the space of one bone, not with more smoothing. Smoothing alone never removed a fold.
- Helper bones must exist before `Rig(arm, joints)` is made in the film script, as `raised.py` does it. Bones that are added later break the pose.
- The marble pattern has to follow the rest position of the skin (`MarbleRest`). Otherwise the veins crawl over the arm.
- Long, narrow triangles beside a correction make thin slits. Let the correction end over a wider area.
- Look at the whole body part from every side, and next to a photo of a real person. The numbers missed the elbow point, and later the step in the belly.

**Sources**

- Autodesk: [corrective shapes for a pose, extreme poses first](https://help.autodesk.com/cloudhelp/ENU/MayaCRE-CharacterAnimation/files/GUID-00699C13-8CA1-450C-937D-57C7B3DFD8C6.htm), and [an extra object under the skin for an elbow that juts out](https://download.autodesk.com/us/maya/2009help/files/Smooth_skinning_Influence_objects.htm)
- Blender Studio: [clothing shapes for a pose](https://studio.blender.org/training/realistic-human-research/chapter/clothing-shapes-rotation), and [adjusting a bent elbow](https://studio.blender.org/blog/rig-with-shape-keys-like-never-before/)
- Why the simple ways lose volume or bulge: [Kavan and others, 2007](https://www.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.pdf)
- The kneecap: [a bone that follows the knee](https://www.sidefx.com/docs/houdini/character/kinefx/rig_components/jointrotatecorrective.html)
- The elbow of a real person: [Olecranon](https://en.wikipedia.org/wiki/Olecranon), [Elbow](https://en.wikipedia.org/wiki/Elbow), [Proko, arm bones for artists](https://www.proko.com/course-lesson/how-to-draw-arm-bones-anatomy-for-artists)

Some of these were read as search summaries only. [The history](../../stages/01_character/moves/history.md#sources) says which.
