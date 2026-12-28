# Characters and muscles across all six stages

The Body tab lists **David**, **Hercules**, **Skinny Strong Girl** and **Muscular Female**. Preserve each pose, outfit and muscle map, along with the shared marble finish and lighting. All four remain drafts pending the Stage 01 iPhone check. See the [release and review notes](../stages/01_body-tab/output/check.md) and [character guide](../stages/01_body-tab/characters.md).

| Character | Picker label and `BodyId` | File | Status |
|---|---|---|---|
| Modern David | David, `david` | `mesh.js` | Phone test build. Preserve the tilted waist, turned head and round platform. |
| Classical Strength | Hercules, `muscle` | `mesh-muscle.js` | Phone test build. Keep the headband, stance, carved shorts and round platform. |
| Athletic Grace | Skinny Strong Girl, `female` | `mesh-female.js` | Phone test build. Keep her high ponytail, relaxed hands and the baked detail on her hair, top and shorts. |
| Marble Champion | Muscular Female, `gym_girl` | `mesh-gym-girl.js` | Phone test build. Keep the smooth top, raised piping, offset ponytail and fitted shorts. |

The [person icon on Body](../stages/01_body-tab/references/character-picker.png) opens the character list. Draw the choices from `BODIES` in [bodyChoice.ts](../app/src/lib/bodyChoice.ts). David is the default. Use the saved choice on every screen that draws a body. The choice stays on the device. Keep Hercules’ existing ID `muscle` for saved choices, model loading and viewing angles.

## Shared muscle data

Use [muscles.json](data/muscles.json) for all 28 names, IDs and viewing angles. [The contract](contract.ts) defines `MuscleId` and `BodyId`. Join exercises, highlights, scores and history by muscle ID. Each mesh can order its groups differently from the JSON list. Use `faceAngle[body]` in radians when turning a statue. Switching statues keeps the selected muscle and scores.

Keep the following groups distinct throughout the app.

| Label | Muscle ID | Exercises that target it as their main muscle |
|---|---|---|
| Inner forearms | `forearm_flexors` | Wrist curl, Farmer's walk |
| Outer forearms | `forearm_extensors` | Reverse wrist curl |
| Upper forearms | `brachioradialis` | Reverse curl |
| Brachialis | `brachialis` | Hammer curl, Cross-body hammer curl. It is the strip on the outer upper arm between biceps and triceps |
| Serratus anterior | `serratus_anterior` | None. It is the finger-shaped area on the side of the ribs, below the chest and in front of the lats. Push-up works it most, at 50% |
| Hip flexors | `hip_flexors` | None. Hanging leg raise works it most, at 75% |
| Outer quads | `outer_quads` | None. It copies Quads and shows the Quads exercises |
| Ankles and feet | `ankles_feet` | Heel-to-toe walk |

The [project catalog](../CONTEXT.md#exercise-catalog) covers 69 exercises. The app currently has 132 pictures and four ready-made plans. Each plan covers all 28 groups in both modes. Exercise data determines each muscle’s contribution. The statue controls only how that contribution is displayed.

Each statue has its own red regions. Hands, kneecaps, the base and the middle of the shorts stay neutral. Hip flexors is a slanted area on the front outer side of each hip. Outer hips and glutes can be selected on the sides and back of the shorts. On David and Hercules, the oblique highlights follow the waist below the ribs. Keep the finger-shaped areas on the ribs in Serratus anterior. Tapping uses the visible surface and the same group weights as the red overlay. Use the shared viewer for exercise cards, plan previews, weekly totals and history.

## Rules for all four

- **Free to use.** The scan must be public domain, CC0, CC BY or CC BY-SA. Not NC (non-commercial), ND (no changes), personal use only, or unclear. Check the license on the scan's own page.
- **Real carved stone.** It must look like a statue, not clay. Keep the sharp edges, hair, face and muscle lines of the scan. No smooth or plain face.
- **No props.** Keep the stone base. Remove clubs, animal skins, drapery and supports. David and Hercules wear short carved athletic trunks with a gathered waistband and split hems, inspired by Muay Thai shorts.
- **Standing straight.** Not leaning. Both arms hang down and away from the body, so every muscle can be seen and tapped.
- **Not sexual.** Keep the groin smooth and the female athletes’ chests covered.
- **Same 28 muscles** from `data/muscles.json`. The red follows the carved muscle lines.

## David

Modern David is the supplied Meshy figure on a flat round plinth, with a turned head, straight arms and a tilted waist. Preserve his stance, the raised heel and carved shorts. The plinth, hands, kneecaps and centre of the shorts stay neutral. Both feet select Ankles and feet. Keep the saved `david` ID and the shared marble lighting. All 28 regions are on the same mesh used in motion and at rest.

## Hercules

Hercules is the supplied Meshy Classical Strength model. Preserve the upright stance, distinctive headband, relaxed hands and the open gaps between arms and torso. Keep the 28 regions aligned to the new surface, including the thin area for Brachialis. Both feet select Ankles and feet. Keep the base and the trim on the shorts neutral. The [old SMK cast](https://open.smk.dk/artwork/image/KAS224) informed the previous pose and muscle regions.

## Skinny Strong Girl and Muscular Female

Skinny Strong Girl uses the supplied Athletic Grace model with a high ponytail, a scoop back, fitted shorts and a round platform. Keep the saved `female` ID and the 28 regions fitted to her stance. Muscular Female uses Marble Champion with a long ponytail, a racerback and a smooth top. Keep `gym_girl` for saved choices. Keep the hair neutral on the back. Both models use their own muscle maps and angles. See [credits](credits.md) before publishing.
