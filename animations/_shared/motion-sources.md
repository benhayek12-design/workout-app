# Where the movement can come from

Use the first one that works.

| Source | Cost | Good for |
|---|---|---|
| **1. Pose file** (`motion.json`) | free | most exercises. You write a few key moments and what has to be true there. The script finds the rest. |
| **2. Mixamo** | free with an Adobe account | full-body moves with a natural rhythm, such as walking |
| **3. Meshy** | most motions need a paid plan | push-up, air squat, bicycle crunch, jumping jacks, kettlebell swing |
| **4. By hand in Blender** | free, but slow | what the first three cannot do |

## Use a Mixamo or Meshy motion

1. Upload `stages/01_character/output/<body>/body.glb` to Meshy. Mixamo needs an FBX, so export one from Blender first.
2. Add bones, pick the motion and download it with the body included. From Meshy choose GLB. From Mixamo choose FBX with skin.
3. Save it in `stages/03_animate/output/<exercise-id>/`.
4. Put its name in `motion.json` as `file`. Leave out `poses`. `"frames": [10, 58]` keeps one clean repetition. Add `"loops": false` when the last picture is not the same as the first. The other fields are in [motion-format.md](motion-format.md).

The marble, lights, angle and equipment still come from the script, so it matches the other clips.

A downloaded motion has one character inside it. Do these steps once for each character, name each file `<body>.glb`, and point to them with `only`: `"only": { "female": { "file": "female.glb" } }`.

## Facts checked on December 26, 2026. Check again before paying

- Meshy works best when the character stands in a T-pose or A-pose with a gap between the arms and the body. It asks for a smaller model above 300,000 triangles. The largest of the four has about 109,000. [Meshy rigging guide](https://docs.meshy.ai/en/webapp/guides/3d-model/rigging)
- Meshy lists 13 workout motions. None is clearly a bench, cable or machine exercise. [Meshy motion list](https://www.meshy.ai/animation-library/daily-actions)
- Mixamo is free, and its motions can be used in commercial projects. [Mixamo questions](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html)
- Do not share raw Mixamo character or motion files. A finished MP4 is fine. The `.gitignore` here keeps the raw files out of the public repo.
- If a clip uses a model or motion from a free Meshy account, credit Meshy. Add the line to [credits.md](../../_shared/credits.md).
