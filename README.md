# Workout App

[Test the iPhone draft without sign-in](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/) · [Open the approved GitHub Pages release](https://benhayek12-design.github.io/workout-app/)

On **Body**, tap the [person icon at the bottom left](stages/01_body-tab/references/character-picker.png) and choose **David**, **Hercules**, **Skinny Strong Girl** or **Muscular Female**. A checkmark shows the current character. Drag to rotate the statue or tap one of 28 muscle groups to see its name and red highlight. In the draft, **Review** lets testers zoom, draw on the statue and save a marked PNG. The final app uses a full-body view without zoom.

All four characters share the same marble finish, lighting and muscle names. Only the selected model loads. The phone remembers your choice. **Stage 01 remains open for final character names and iPhone testing.** Exercise cards, workout logging and plans are still to come.

- [Characters and muscle groups used across all six stages](_shared/characters.md)
- [Review notes and comparisons](stages/01_body-tab/output/check.md)
- [Getting started](START-HERE.md) and [iPhone Home Screen instructions](app/README.md#add-it-to-the-iphone-home-screen)
- [Instructions for AI tools](AGENTS.md)
- [Original blueprint](blueprint.pdf) from December 23, 2026. [Changes since the blueprint](START-HERE.md#changed-since-the-blueprint) are tracked separately.

## Project guide

[Progress tracker](https://benhayek12-design.github.io/workout-app/progress.html#overview) · [Three ICMs](CONTEXT.md) · [Exercise cards](exercise-cards/CONTEXT.md) · [Animations](animations/CONTEXT.md)

The project covers 69 exercises and four characters. The working branch contains the content and animation workspaces. The published app follows `main`. Card approval, app integration and video approval are tracked separately.

## Credits

- Exercise data by [RepDB](https://repdb.co). [License](https://github.com/sergei-argutin/exercise-dataset/blob/main/LICENSE-DATA.md)
- Modern David uses Ben’s [Meshy](https://www.meshy.ai/) model. The high-resolution model was reduced and repaired for a single full-body view. The previous pose and 28 muscle mappings were adapted, and new shadows were baked. Keep the [Meshy CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution where applicable.
- Previous David, used for the pose and transferred muscle regions, was made from [a scan of Michelangelo's David](https://commons.wikimedia.org/wiki/File:David_%28Michelangelo%29.stl) by Scan the World, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changed: simplified, groin smoothed, sling and tree stump removed, left arm replaced by a mirrored right arm, muscle areas added, short split-hem trunks fitted to the pose.
- Muscle areas on the David body adapted from BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 Japan.
- Hercules uses the [Meshy](https://www.meshy.ai/) Classical Strength model supplied by Ben. The geometry was simplified and repaired, the 28 muscle regions were adapted to the new stance and the lighting was rebaked. Retain [Meshy CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution where applicable.
- The previous Hercules, used for the pose and regional map, uses the public domain [Lansdowne Hercules scan, KAS224](https://open.smk.dk/artwork/image/KAS224) from SMK, National Gallery of Denmark. The head and body contours were adapted for a new upright pose. The club and lion were removed. The limbs, shorts, base and 28 muscle areas were rebuilt for this design.
- Skinny Strong Girl uses Ben’s [Meshy](https://www.meshy.ai/) Athletic Grace model. It was simplified, repaired and relit with 28 regions adapted from the previous Female model. Keep [Meshy CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution where applicable.
- Muscular Female uses Ben’s [Meshy](https://www.meshy.ai/) Marble Champion model. The top was smoothed, the surface simplified and repaired, and the lighting rebaked. The 28 regions follow the new pose using the previous Gym Girl map. Keep [Meshy CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution where applicable.
- The previous Female and Gym Girl are Ben’s Marble Athlete models, created with [Meshy](https://www.meshy.ai/). Both have new facial and hair detail, marble shading and 28 mapped muscle areas. Gym Girl’s back, abs, top and shorts were reshaped. Meshy’s [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms apply to models generated under that license.
