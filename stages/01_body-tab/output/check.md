fail: Confirm the "Turn your phone upright" message on the iPhone.

# App 01 handoff

Ben estimates 95% complete. The four characters are built. On December 28, 2026, Ben chose the final names: David, Hercules, Luna and Athena. Luna was Skinny Strong Girl and Athena was Muscular Female. The older notes below use those names. On the same day he tested the live app on his iPhone. Everything was good except sideways, where the character gets very small. He chose to make phones upright only, so a sideways phone now shows **Turn your phone upright**. Keep this stage open until he sees that message work on his iPhone.

| Current label | Saved ID |
|---|---|
| David | `david` |
| Hercules | `muscle` |
| Luna | `female` |
| Athena | `gym_girl` |

Use the [character guide](../characters.md) and [shared rules](../../../_shared/characters.md). Keep the bottom-left picker, saved selection, 28 muscle IDs, per-character viewing angles and selected muscle across tab changes. Verify smooth rotation, tap targets, material and saved selection with the phone upright on the target iPhones.

After App 01 passes, [App 02](../../02_exercise-cards/CONTEXT.md) and [App 03](../../03_scoring-and-storage/CONTEXT.md) can proceed independently. Use the [69-exercise catalog and handoff](../../../CONTEXT.md#exercise-catalog). The app data, card approvals and rendered clips each have their own progress.

The [full review history](review-history.md) preserves earlier designs, measurements and test results. The old “For the next stage” section there refers to a superseded two-character build.

## Skinny Strong Girl detail pass · December 26, 2026

Ben approved publishing the revised Athletic Grace model to [GitHub Pages](https://benhayek12-design.github.io/workout-app/) after testing. The [Muscular Female release](https://github.com/benhayek12-design/workout-app/commit/d2eb26609305e3b5dda5eb74b632a45178a998c6) and the [triceps correction](https://github.com/benhayek12-design/workout-app/commit/a6fbfb360b428a6f4899c6403c4175cac4bfde25) remain in place. Only the Skinny Strong Girl asset changes in the running app. Keep the saved `female` ID, viewer settings and muscle data.

[Full body comparison](../references/athletic-grace-hd-comparison.jpg) · [Face and clothing detail](../references/athletic-grace-hd-details.jpg) · [Twelve views](../references/athletic-grace-hd-rotation.jpg) · [28 selectable regions](../references/athletic-grace-hd-muscles.jpg)

The original master supplied the face, hair, neckline, waistband, folds and hems. The new surface uses 113,892 triangles, 56,942 distinct points and 61,082 vertices after splitting texture coordinates. The point count near the base fell from 14,135 to 3,219. Ambient and directional shadows were baked again. The closed surface passed index, winding and intersection checks. Every split preserves positions, normals, weights and group IDs. A 1,216 × 1,280 tangent-space normal map restores fine relief on supported devices. The revised mesh still works when the texture is unavailable. The compressed production asset increased from about 1.07 MB to 1.55 MB.

[Browser checks](https://github.com/benhayek12-design/workout-app/actions/runs/52039681098) compared the same view with and without the normal map, verified the detail changed the rendered pixels and passed all 28 visible tap checks. All 54 app tests passed. The build against main passed rotation, 2× to 3× recovery, saved selection and four portrait and landscape sizes.

Review the face, sports top, shorts, folds and hem definition at full-body size on an iPhone 12 Pro and an older supported phone. Check first load and smooth rotation in Safari. Keep Stage 01 open until Ben confirms the result.
