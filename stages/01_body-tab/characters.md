# Character work · Stage 01

The [Body tab](https://benhayek12-design.github.io/workout-app/) has four statues. Use the names David, Hercules, Female and Gym Girl. Keep the [bottom-left character picker](references/character-picker.png) and start from these four published drafts. Work on `claude/amazing-darwin-zn55hn` and wait for fresh approval before publishing further changes.

## Inputs

- Start with the **first entry only** in [output/check.md](output/check.md) and its comparison images. Older checks are history.
- Design and rights — [characters](../../_shared/characters.md), [design](../../_shared/design.md), [credits](../../_shared/credits.md).
- For implementation — `../../_shared/contract.ts`, `../../_shared/data/muscles.json`, `../../_shared/body/BodyViewer.js`, `../../_shared/body/BodyViewer.d.ts`.
- For the character picker — `../../app/src/features/explore/BodyTab.tsx`, `../../app/src/features/explore/BodyTab.css` and `../../app/src/lib/bodyChoice.ts`.
- For review controls if needed — `../../app/src/features/explore/StatueReview.tsx`, `../../app/src/features/explore/ReviewPad.tsx`, `../../app/src/features/explore/review.ts`.

Read and write the large mesh files by script only. Never paste their contents into chat.

## Preserve the current statues

- Use each statue’s existing mesh. All four share the marble material, lighting, 28 muscle IDs and red scale. Their weight maps and viewing angles follow their individual poses.
- Keep taps and highlights aligned. The viewer interpolates primary and secondary group weights on the visible triangle. Only a tap outside the silhouette gets near-miss assistance. Check the three forearm regions separately, plus Outer quads, Ankles and feet, Brachialis, Hip flexors and Serratus anterior. Keep the middle of the shorts neutral. Hip flexors sits on the front outer side of each hip. Outer hips and glutes are selectable on the sides and back.
- Edit the source in `_shared/body/` first and copy the changed files exactly to `app/src/body/`. Preserve credits and unrelated details. Run the checks below, show matched views and stop for review.

## When refining Hercules’ head

1. Use the existing `mesh-muscle.js`. Ben chose concept 2, SMK KAS224 without club or lion. Scan selection is complete. The sides and hidden areas were reconstructed.
2. Check the jaw head-on at 344° and compare 326° and 49° at 3.8× against the [published views](references/muscle-symmetry-phone.jpg). Reproduce the marked views before editing. Review shows degrees. Pass radians to `setReview` using `yaw = degrees * Math.PI / 180`. The comparison image uses a 408 × 498 canvas, zoom 4.55, x 0 and y 1.625. For the [phone comparison](references/muscle-head-phone.jpg), use 337° at 5.6× and 328° and 48° at 2.9×.
3. Check the face, jaw underside and throat in rotation. Make local changes and check normals and baked shadows around the edits. Preserve curls, front proportions and the rest of the statue. Avoid smoothing the entire scan or shrinking the whole head and neck. Keep David unchanged.
4. Preserve all four statues’ carved shorts, shared marble grain and lighting. The still view can render up to 3,840 pixels tall internally. This improves edges but cannot restore missing carved detail.

## Check

- In `app/`, run `npm test` and `npm run build`. Verify closed surfaces, valid indices and no new intersections. Check all 28 muscle taps and highlight boundaries, especially the neck, chest and feet.
- Compare the marked angles before and after with the same camera and lighting. Inspect the front, both profiles, rear and a full turn at phone size and zoomed in. Check the fallback without the optional texture and compare David with his previous view.
- Use the person icon to switch characters with a muscle selected. Check that the highlight follows the new pose, the checkmark moves to the chosen name and the choice survives a reload.
- Test the red on the Body tab for each statue. Take screenshots there. **Review** hides the red while you inspect the statue. Rotate, move, pinch or use the zoom buttons up to 10×. Draw in color. Tap a marked angle to return to it and save each PNG before reloading. Attach the images manually.
- [Publish and verify the review build](../../app/README.md#publish-an-iphone-review-build) before giving Ben the [no-login iPhone link](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/) and matched views. Keep the live release separate and avoid workspace portal links.
- Record what changed and what remains at the top of `output/check.md`. Keep the first line `fail: <why>` while review is open. Update the [status table](../../_shared/characters.md) only for confirmed changes. Passing tests alone never finalizes a statue. Wait for Ben before moving on.

## Mesh format

Each module exports a default object after a license comment. Keep the comment. The group list is plain text. Binary fields use base64. Only the selected body downloads.

| Key | Contents |
|---|---|
| `g` | Array of names starting with `skin`, then the 28 muscles in David’s order |
| `p` | Int16 xyz × 10,000. About 1.81 tall, platform bottom at y 0, front +z |
| `n`, `c` | Int8 normals × 127 and Uint8 baked shadow |
| `keyOcclusion` | Optional shadow from the main light at eight angles, 45° apart. Each of 256 four-byte profiles pairs opposite angles in its low and high nibbles. One byte per point selects a profile after the table. |
| `i`, `k`, `w` | Uint8 primary group, secondary group and blend weight (0–127) |
| `f`, `indexBits` | Base64 triangle indices. Standard meshes use Uint16 (default) and at most 65,536 vertices; optional detail meshes use Uint32 with `indexBits: 32`, up to 262,144 vertices and 500,000 triangles. |
| `stone`, `uv`, `profileUV` | Optional JPEG relief and two normalized Uint16 triples per point. Each stores two coordinates and a coverage value for front/back or side detail. Keep weights fixed to the surface as it turns. |

### Full-body viewing

The finished app has no zoom. Prioritize full-body definition, a smooth turn and accurate taps. Keep zoom and annotation in the development Review tool only. Modern David uses a single 16-bit module across all interactions. His high-poly master stays out of the app and the UVs and normal map from the separate Meshy low-poly export do not fit this surface.

For future full-body statues start with a High-Poly GLB from Meshy. Aim for about 100,000–115,000 triangles after optimization, including the platform, and check the actual vertex count after any seam splits. The 16-bit path accepts up to 65,536 vertices. These are working targets based on David. Verify motion and selection on physical phones before increasing the budget.

### Optional high-detail assets for development Review only

Keep the current standard mesh for drawing during rotation, all muscle taps and older devices. A separate `mesh.detail.js`, `mesh-muscle.detail.js`, `mesh-female.detail.js` or `mesh-gym-girl.detail.js` (in both shared and app body folders) is loaded only for Review at 2× or greater after the camera rests for 350 ms. The viewer falls back to the standard mesh during movement, when a detail file is absent or invalid, on download/upload failure, or without the WebGL 32-bit index extension. The detail file must use the same 29-group list in the same order, including neutral skin, and all 28 muscle weights, pose, scale, and shading. It is not a substitute for anatomically accurate geometry. Do not generate detail by subdividing the existing mesh alone.

Keep the Meshy master outside the app. Reduce it to a single standard mesh, project the muscle weights onto the new surface, recalculate normals and eight-angle shadows, and export the matching fields. Build an extra variant only if a separate Review asset is requested. A baked tangent-space normal map can optionally add fine carving to either mesh: `normalMap` is a base64 PNG (maximum 2048 × 2048), `normalUV` is a base64 Uint16 pair per vertex normalized to 0–1, and `tangent` is a base64 Int8 xyz and handedness (±127) per vertex. Use UVs consistent with the image upload orientation. The viewer ignores the normal map on devices with insufficient shader capacity. Check the texture and untextured fallback with the shared marble finish.

The render resolution is capped at 2× display pixel density during motion and returns to up to 3× at rest. The exact triangle hit test uses height bins (yaw does not change height), preserving barycentric weights and skin neutrality. Test physical iPhone 12 Pro and an older supported iPhone before treating performance as verified.

After edits to positions, normals or triangles, regenerate the shadows with `blender -b --factory-startup --python-exit-code 1 --python _tools/bake_body_light.py` from the repo root before copying the modules to the app.

## Only when starting a new character

1. Show up to three suitable free scans with front and back images, source links, licenses verified on the original pages and a list of areas needing reconstruction. Stop for Ben’s choice.
2. Render the raw scan beside David in grey. Check its sharpness first. Remove props, adjust the pose locally, trace all 28 muscle areas and assign each viewing angle in `muscles.json`.
3. Add the ID to `BodyId` in `contract.ts` and copy to `app/src/types.ts`. Add the mesh module, then update the viewer, the shared `BODIES` list in `bodyChoice.ts` and tests including `muscles.test.ts` and `copies.test.ts`. Keep shared files and app copies in sync.
4. Update `_shared/credits.md`, `README.md`, `app/README.md` and `app/index.html`. Run the checks above for the new character.

<details>
<summary>Earlier scan research</summary>

| Scan | Reason it was set aside |
|---|---|
| [Farnese Hercules](https://www.myminifactory.com/object/3d-print-hercules-fernese-at-the-jardin-des-tuileries-paris-7290) | Old placeholder. NC license. A whole-body remesh softened the carving. |
| [Hercules at Versailles](https://www.myminifactory.com/object/3d-print-12367) | NC license. Lion skin covers the back. |
| [Borghese Gladiator](https://www.myminifactory.com/object/27753) | NC license. Deep lunge. |
| [Artemision Bronze](https://www.myminifactory.com/object/3d-print-the-artemision-bronze-25161) | Public domain SMK cast. Arms stretched wide. |

</details>
