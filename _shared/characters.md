# Characters and muscles across all six stages

The Body tab lists **David**, **Hercules**, **Female** and **Gym Girl**. Preserve each pose, outfit and muscle map, along with the shared marble finish and lighting. All four remain drafts pending the Stage 01 iPhone check. See the [release and review notes](../stages/01_body-tab/output/check.md) and [character guide](../stages/01_body-tab/characters.md).

| Character | Picker label and `BodyId` | File | Status |
|---|---|---|---|
| Michelangelo’s David | David, `david` | `mesh.js` | Published draft. Preserve his original stance and tilted waist. |
| Lansdowne Hercules, concept 2 | Hercules, `muscle` | `mesh-muscle.js` | Published draft. Keep the revised eyes, centered chin, balanced jawline and smooth transition to the neck. |
| Marble Athlete with a bun | Female, `female` | `mesh-female.js` | Published draft. V-back top and gathered shorts. |
| Marble Athlete with a ponytail | Gym Girl, `gym_girl` | `mesh-gym-girl.js` | Published draft. Defined abs, scoop back and fitted shorts. |

The [person icon on Body](../stages/01_body-tab/references/character-picker.png) opens the character list. Draw the choices from `BODIES` in [bodyChoice.ts](../app/src/lib/bodyChoice.ts). David is the default. Use the saved choice on every screen that draws a body. The choice stays on the device. Keep Hercules’ existing ID `muscle` for saved choices, model loading and viewing angles.

## Shared muscle data

Use [muscles.json](data/muscles.json) for all 28 names, IDs and viewing angles. [The contract](contract.ts) defines `MuscleId` and `BodyId`. Join exercises, highlights, scores and history by muscle ID. Each mesh can order its groups differently from the JSON list. Use `faceAngle[body]` in radians when turning a statue. Switching statues keeps the selected muscle and scores.

Keep the following groups distinct throughout the app.

| Label | Muscle ID | Exercises that target it as their main muscle |
|---|---|---|
| Inner forearms | `forearm_flexors` | Wrist curl, Farmer's walk |
| Outer forearms | `forearm_extensors` | Reverse wrist curl |
| Upper forearms | `brachioradialis` | Hammer curl, Cross-body hammer curl, Reverse curl |
| Brachialis | `brachialis` | None. It is the strip on the outer upper arm between biceps and triceps. Hammer curls work it most, at 90% |
| Serratus anterior | `serratus_anterior` | None. It is the finger-shaped area on the side of the ribs, below the chest and in front of the lats. Push-up works it most, at 50% |
| Hip flexors | `hip_flexors` | None. Hanging leg raise works it most, at 90% |
| Outer quads | `outer_quads` | None. It copies Quads and shows the Quads exercises |
| Ankles and feet | `ankles_feet` | Heel-to-toe walk |

There are 68 exercises, 132 pictures and four ready-made plans. Each plan covers all 28 groups in both modes. Exercise data determines each muscle’s contribution. The statue controls only how that contribution is displayed.

Each statue has its own red regions. Hands, kneecaps, the base and the middle of the shorts stay neutral. Hip flexors is a slanted area on the front outer side of each hip. Outer hips and glutes can be selected on the sides and back of the shorts. On David and Hercules, the oblique highlights follow the waist below the ribs. Keep the finger-shaped areas on the ribs in Serratus anterior. Tapping uses the visible surface and the same group weights as the red overlay. Use the shared viewer for exercise cards, plan previews, weekly totals and history.

## Rules for all four

- **Free to use.** The scan must be public domain, CC0, CC BY or CC BY-SA. Not NC (non-commercial), ND (no changes), personal use only, or unclear. Check the license on the scan's own page.
- **Real carved stone.** It must look like a statue, not clay. Keep the sharp edges, hair, face and muscle lines of the scan. No smooth or plain face.
- **No props.** Keep the stone base. Remove clubs, animal skins, drapery and supports. David and Hercules wear short carved athletic trunks with a gathered waistband and split hems, inspired by Muay Thai shorts.
- **Standing straight.** Not leaning. Both arms hang down and away from the body, so every muscle can be seen and tapped.
- **Not sexual.** Keep the groin smooth and the female athletes’ chests covered.
- **Same 28 muscles** from `data/muscles.json`. The red follows the carved muscle lines.

## David

Michelangelo's whole statue on its rock base. The sling and tree stump are gone, and his left arm is a mirrored copy of the right one, because Ben wanted both arms straight. The shorts follow the tilt of David’s hips and leave room for his hand. Keep his original stance. Keep the highlights aligned with his shoulder and hip angles. Preserve the separate fingers, the shading at the waistband and hems, and the small rock under his left heel. Keep the arch clear and the rock neutral.

## Hercules

Ben chose option 2, the no-props Lansdowne Hercules concept on black. The app background stays grey. The existing model uses [SMK’s public domain cast scan KAS224](https://open.smk.dk/artwork/image/KAS224) with a reconstructed upright pose. Preserve the relaxed hands, more defined muscles than David and front proportions. Aim for a natural, alert face with a neutral expression and crisp carved curls. Check the reconstructed profile through a full turn after any head edit.

## Female and Gym Girl

Ben supplied both Marble Athlete GLBs. Female has a bun, a V-back top and gathered shorts. Gym Girl has a high ponytail, narrow straps, a low scoop back and a raised waistband and hems. Use their own muscle maps and angles. The optional hair relief can fail to load without affecting the marble shader or the muscle picker. See [credits](credits.md) before publishing.
