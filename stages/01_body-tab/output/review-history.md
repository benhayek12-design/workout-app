fail: Stage 01 awaits a physical iPhone check of the four statues and 3D viewer.

## Final names · December 28, 2026

Ben chose the final character names: David, Hercules, Luna and Athena. Luna was Female, then Skinny Strong Girl. Athena was Gym Girl, then Muscular Female. Hercules was Muscle. The saved IDs, models and muscle maps did not change. The entries below keep the names used at the time.

---

## Skinny Strong Girl detail pass · December 26, 2026

Ben approved publishing the revised Athletic Grace model to [GitHub Pages](https://benhayek12-design.github.io/workout-app/) after testing. The [Muscular Female release](https://github.com/benhayek12-design/workout-app/commit/d2eb26609305e3b5dda5eb74b632a45178a998c6) and the [triceps correction](https://github.com/benhayek12-design/workout-app/commit/a6fbfb360b428a6f4899c6403c4175cac4bfde25) remain in place. Only the Skinny Strong Girl asset changes in the running app. Keep the saved `female` ID, viewer settings and muscle data.

[Full body comparison](../references/athletic-grace-hd-comparison.jpg) · [Face and clothing detail](../references/athletic-grace-hd-details.jpg) · [Twelve views](../references/athletic-grace-hd-rotation.jpg) · [28 selectable regions](../references/athletic-grace-hd-muscles.jpg)

The original master supplied the face, hair, neckline, waistband, folds and hems. The new surface uses 113,892 triangles, 56,942 distinct points and 61,082 vertices after splitting texture coordinates. The point count near the base fell from 14,135 to 3,219. Ambient and directional shadows were baked again. The closed surface passed index, winding and intersection checks. Every split preserves positions, normals, weights and group IDs. A 1,216 × 1,280 tangent-space normal map restores fine relief on supported devices. The revised mesh still works when the texture is unavailable. The compressed production asset increased from about 1.07 MB to 1.55 MB.

[Browser checks](https://github.com/benhayek12-design/workout-app/actions/runs/52039681098) compared the same view with and without the normal map, verified the detail changed the rendered pixels and passed all 28 visible tap checks. All 54 app tests passed. The build against main passed rotation, 2× to 3× recovery, saved selection and four portrait and landscape sizes.

Review the face, sports top, shorts, folds and hem definition at full-body size on an iPhone 12 Pro and an older supported phone. Check first load and smooth rotation in Safari. Keep Stage 01 open until Ben confirms the result.

---

## Muscular Female · December 26, 2026

Ben approved replacing Gym Girl with **Muscular Female** for testing on [GitHub Pages](https://benhayek12-design.github.io/workout-app/). The picker uses the existing `gym_girl` ID, including for saved choices. David, Hercules and Skinny Strong Girl keep their models.

[Front and back comparison](../references/marble-champion-comparison.jpg) · [Full turn](../references/marble-champion-rotation.jpg) · [All 28 highlights](../references/marble-champion-muscles.jpg) · [Four examples](../references/marble-champion-highlights.jpg)

The supplied Marble Champion master contained 1,158,918 triangles. The separate low-poly file had 23,006. The optimized master uses 113,534 triangles and 56,763 vertices with 16-bit indices. Both raised points on the top were reshaped to follow the surrounding fabric. The folds and piping remain. The single closed mesh passed winding, triangle area, index and crossing checks. Ambient and eight-direction shadows were recalculated. The compressed source module went from 1,637,037 to 1,116,944 bytes.

[Browser and app tests](https://github.com/benhayek12-design/workout-app/actions/runs/52038821651) passed all 54 app tests. Chrome selected all 28 red regions on Muscular Female at their assigned viewing angles. Both feet selected Ankles and feet. The tested points on the base, hands, kneecaps and centre of the shorts stayed neutral. The picker fit 320 × 568 and 390 × 844 screens in portrait and landscape. Rotation, 2× motion and 3× resting resolution on a simulated 3× display, and reloading the saved selection passed.

On an iPhone 12 Pro and an older supported phone, check the material across the front of the top, the highlights near the ponytail and ribs, and how quickly each model loads and turns. Keep Stage 01 open until Ben confirms the result.

---

## Viewer and character update · December 26, 2026

[Main commit 4017513](https://github.com/benhayek12-design/workout-app/commit/401751336bc908799816ced819d4e211a98d87e2) includes the approved release. Ben approved publishing the upgraded viewer and both new models to [GitHub Pages](https://benhayek12-design.github.io/workout-app/) for phone testing. Use **Body** and the bottom-left person icon. **Hercules** replaces Muscle and **Skinny Strong Girl** replaces Female. Saved IDs remain `muscle` and `female`. David and Gym Girl keep their existing meshes. Drag horizontally to rotate, then tap a muscle.

| Model | Triangles | Vertices | Comparison | Angles | Highlights |
|---|---:|---:|---|---|---|
| Hercules | 111,984 | 55,992 | [Before and after](../references/classical-strength-comparison.jpg) | [Full turn](../references/classical-strength-rotation.jpg) | [28 regions](../references/classical-strength-muscles.jpg) |
| Skinny Strong Girl | 111,962 | 55,979 | [Before and after](../references/athletic-grace-comparison.jpg) | [Full turn](../references/athletic-grace-rotation.jpg) | [28 regions](../references/athletic-grace-muscles.jpg) |

The Athletic Grace master had 1,011,000 triangles. The alternate low-poly export had 20,028. The optimized master has a single closed surface and passed checks for winding, collapsed triangles and crossings. The weights were adapted to the narrower arms and waist, fitted shorts and new stance. Ambient and eight-direction shadows were recalculated.

The viewer caps the drawing buffer at 2× during rotation and up to 3× at rest. The same mesh drives picking and the visible red regions at all times in Body. There is no extra close-up asset. Zoom and annotation are for the current Review tool only. Keep the final app at full-body scale.

[Automated checks](https://github.com/benhayek12-design/workout-app/actions/runs/52037199370) passed all 54 app tests and both builds. Chrome WebGL showed and selected every region at its saved angle on David, Hercules and Skinny Strong Girl. The hands, kneecaps, centre of the shorts and platform samples were neutral. Both feet selected Ankles and feet. At 3×, both new statues rendered at 780 × 1,380 during motion and 1,170 × 2,070 at rest on a 390 × 690 CSS pixel canvas.

The [phone-size browser test](https://github.com/benhayek12-design/workout-app/actions/runs/52037443031) confirmed both models rotated, the viewer returned from 2× to 3× after a drag, and reloading restored the last selection. The picker fit both portrait and landscape at the tested widths.

Check actual Safari load time, smooth rotation, the small tap targets and character switching in portrait and landscape on the iPhone 12 Pro and an older supported phone. Keep Stage 01 open until Ben confirms the result.

---

## Classical Strength (Hercules) · December 26, 2026

[Previous and new Hercules](../references/classical-strength-comparison.jpg) · [Twelve angles](../references/classical-strength-rotation.jpg) · [All 28 highlights](../references/classical-strength-muscles.jpg) · [Four examples](../references/classical-strength-highlights.jpg)

The supplied Meshy master had 1,293,264 triangles and the low-poly alternative had 26,518. The working branch uses a single 16-bit full-body model reduced from the master to 111,984 triangles and 55,992 vertices. It keeps the Hercules ID `muscle`, viewing angles and all 28 muscle regions. The compressed source module fell from 2,355,648 to 1,069,892 bytes. David, Female and Gym Girl are unchanged.

The geometry is a single closed surface with consistent winding, no degenerate triangles and no detected crossing pairs. The new stance, waistband and hems guide the muscle weights. Contact shadows and eight lighting directions were recalculated using the same ray tracing method as Modern David.

[Draft checks for 8845cd7](https://github.com/benhayek12-design/workout-app/actions/runs/52035935508) passed all 54 tests and both builds. The software WebGL checks rendered all 28 red regions and simulated taps inside each one for Hercules and David. The sampled hands, kneecaps, middle of the shorts and platform stayed neutral. Both feet selected Ankles and feet.

At 390 × 690 CSS pixels in Chrome the 3× Hercules test measured 780 × 1,380 pixels during a drag and 1,170 × 2,070 at rest. The 2× David test measured 780 × 1,380 in both states. Display scale governs pixel density. The selected character keeps the same geometry. These checks do not measure iPhone frame rate.

The review host and its Git endpoint did not resolve from this workspace. The review Site and the approved release remain unchanged. Publish and verify the draft separately when reachable. Check portrait and landscape, first load, sustained rotation, red boundaries, switching characters with a selection and reloading on iPhone 12 Pro and an older supported device. Await Ben’s visual review.

---

## Modern David · December 26, 2026

[Previous and new David](../references/modern-david-comparison.jpg) · [Twelve angles](../references/modern-david-rotation.jpg) · [All 28 highlights](../references/modern-david-muscles.jpg) · [Four closer examples](../references/modern-david-highlights.jpg)

The development branch uses the supplied Modern David Meshy master, reduced from 1,275,900 triangles to 111,930 with 55,959 vertices. The separate low-poly export has 26,334 triangles. One 16-bit mesh serves rotation, rest and picking. Keep the final app at full-body scale without zoom. The draft Review controls remain for inspection. No separate David detail file is needed. The compressed source module is about 26% smaller than the previous David. This measures transfer size, not device speed.

The updated model keeps the saved David ID, existing muscle names, viewing angles and shared marble finish. The transfer follows the new stance, waistband and shorts. Contact shadows and eight lighting directions were rebaked with a custom ray intersection tool. The optimized surface passed closed-edge, winding and triangle intersection checks. The other three characters are unchanged.

[Draft renderer checks](https://github.com/benhayek12-design/workout-app/actions/runs/52034440339) passed all 54 tests and both builds. In Chrome with software WebGL at 390 × 690 CSS pixels and 2× density, all 28 highlights produced visible red regions. A simulated tap within each returned the expected muscle. Both feet selected Ankles and feet. Sample taps on the base, hands, knees and centre of the shorts returned no muscle. The comparison sheets use the shared renderer.

The review Site could not be updated or verified from the workspace because its Git host did not resolve. Keep the public release unchanged. Publish and verify the separate review build when reachable. On an iPhone 12 Pro and an older supported phone, check first load, sustained rotation, tap accuracy, switching with a selection, and reloading the saved character. Keep Stage 01 open for Ben’s review.

---

## High-detail viewer support · December 26, 2026

The current four character meshes and their 28 muscle maps are unchanged. The normal Body view continues to use the existing 16-bit files. Optional 32-bit detail files (up to 262,144 vertices / 500,000 triangles) load only after zooming into a stationary Review at 2× or greater; movement and unsupported devices use the original mesh. Normal map support is optional and bounded to 2K. The shared and app viewer copies are changed together.

The renderer caps pixel density at 2× while moving and restores up to 3× when still. Exact triangle hit testing uses height bins rather than scanning the whole body; it still interpolates the existing primary/secondary muscle weights and treats neutral skin as neutral. No high-detail character asset has been supplied yet. The newest character refinements and the Hercules saved ID are preserved.

Local Node smoke test passed: synthetic 16- and 32-bit meshes, all 28 muscle groups and neutral skin from front/back, indices above 65,535, lazy detail loading and standard fallback during motion or without the 32-bit extension. The GPU test used a mock WebGL context, not real Safari. GitHub Actions at `fa4022e` passed 54 tests, TypeScript, the production build and the root-based iPhone review build; the updated test additionally checks selectability on real triangles for all four statues. The compiled review artifact was created, but this environment cannot fetch it for Site publication because network/DNS access is unavailable. Real iPhone performance and visual comparison remain to be verified. Check Body rotation, all 28 taps on all four characters, selection persistence, Review pinch/zoom and PNG export. Keep Stage 01 open.

---

## Hercules display name · December 26, 2026

On the [iPhone review site](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/), open **Body** and tap the person icon. Choose **Hercules**, reload and check that he stays selected. Open **Review** and save a view. The heading, PNG caption and filename should all say **Hercules**.

The [earlier picker](../references/character-picker.png) and older notes call him **Muscle**. His saved ID remains `muscle`. The model, muscle map, viewing angles and the other characters are unchanged.

All 43 tests passed, including selection, reload, Review and download retry. Both builds, TypeScript and the data checks passed. Checked the PNG caption and filename at 61°, 261°, 77° and 274° with a simulated canvas.

---

## David’s toe separation, foot length and underarm · December 26, 2026

[Compare David with the previous draft](../references/david-toes-and-underarm.jpg). The two columns use the same WebGL viewer, marble, lighting and camera. These are closer views at the angles from Ben’s screenshots.

- **303°** · Blended the sharp ridge between the left chest and upper arm into a rounded hollow. The fine grey vein across the shoulder is part of the shared marble.
- **276° and 310°** · Shortened the raised left foot’s heel-to-toe projection along its axis from 218.5 to 201.4 mm at model scale, another 7.9%. Reshaped the toe tips and their contact with the stone, keeping the ankle and heel support fixed.
- **59° and 0°** · Rebuilt the planted right forefoot with five separate toe tips and reshaped the rock beneath them. Turn toward the front to check the four gaps. Simplified parts of the plinth to stay within the 16-bit vertex limit.

David has 65,420 vertices and 130,856 triangles in one closed surface. Winding and indices are valid. Blender found no degenerate triangles or nonadjacent intersections. Recalculated local contact shading and baked all eight light directions. Both mesh copies match. The viewer and the other three statues are unchanged from `5afada1`.

Checked the full body, feet and underarm every 15°. Mobile Chromium at 390 × 844 passed all 112 muscle selections, both feet, neutral stone, character switching, selection persistence and reload. Checked chest and foot highlights, 10× zoom, purple markup, undo, redo, return to the marked angle and PNG export. All 43 tests, TypeScript, production build and shared data checks passed. The existing chunk size warnings for Female, Gym Girl and Muscle remain.

**iPhone review** · Choose David and open Review. Check the fold at 303° and 2.3×, then the feet at 276° and 59° at 2.1×. Save any marked angles. Tap Done and check that either foot selects Ankles and feet while the stone stays neutral. Wait for Ben’s approval before closing Stage 01.

## Gym Girl’s hands and feet · December 26, 2026

Open **Body → person icon → Gym Girl → Review** in the test build. The comparisons show the original and revised statue with matching cameras and lighting.

- [Hands at 67°, 265° and 124° (8.4×)](../references/gym-girl-hands.jpg). Check the gaps between the fingers on each hand, then turn toward the back to see the relaxed curl. Each finger now has its own joints and tapered tip.
- [Feet at 0°, 34° and 293° (9.8×)](../references/gym-girl-feet.jpg). Look at the smaller toes from the front and the toe pads from the side. Each toe now has its own contour and meets the base individually.

Tap **Done** and select a toe on each foot. **Ankles and feet** should turn red while the base stays neutral. Check that all three forearm highlights stop above the hands.

Rebuilt the fingers and forefeet on the existing mesh. Recalculated local normals, contact shading and eight light directions, preserving the original shading elsewhere. Gym Girl has one closed surface with 65,453 vertices and 130,950 triangles, valid indices, consistent winding and no collapsed faces. Blender flagged the same two triangle pairs at the shorts as before and none at the hands or feet. The viewer and the other three models are unchanged from `f907ead`.

All 43 tests, TypeScript, the production build and the shared data check passed. Vite still flags the size of the Female, Muscle and Gym Girl downloads. Checked the full statue and close-ups every 15°, the texture fallback, 10× zoom, markup and PNG export. Mobile Chromium at 390 × 844 returned the expected labels and highlights for all 112 muscle selections. The character picker retained the selected muscle and restored Gym Girl on reload.

Keep this revision on `claude/amazing-darwin-zn55hn` until Ben approves publication.

---

## Muscle’s hands and feet · December 26, 2026

In the test build, open **Body → person icon → Muscle → Review**. The comparisons use the app’s WebGL viewer with matching cameras and lighting.

- [Hands at 77° (5×) and 274° (5.2×)](../references/muscle-hands.jpg). Check the gaps between the little and ring fingers and the curl of the thumbs. Reshaped the fingers, knuckles and tendons and rounded the fingertips.
- [Feet at 61° and 261° (3.3×)](../references/muscle-feet.jpg). Check the toes and the space under the arches. Varied the lengths and widths of the toes, carved shallow nail beds and fitted the soles to the slope of the base.

On **Body**, tap each foot for **Ankles and feet**. The hands and base should stay neutral. Rotate with **Outer quads** selected to check the thigh behind the fingers.

Recalculated the local normals and contact shading and baked all eight light directions. Muscle has 65,525 vertices and 131,046 triangles. The figure and base are closed, with valid indices, consistent winding and no collapsed triangles. Blender found no intersections at the hands or feet. All 111 remaining intersecting triangle pairs were present outside these areas before the edit. The shared viewer and the other three models are unchanged from `d0f2b46`.

All 43 tests, TypeScript, the build and the shared data check passed. Vite still warns about the separate Female, Muscle and Gym Girl download sizes. Mobile Chromium at 390 × 844 returned the expected labels and highlights for all 112 muscle selections. Checked switching characters, restoring Muscle on reload, 10× zoom, drawing and PNG export. Inspected Muscle every 15° at phone size and in close-ups, plus the four views without the optional texture.

Keep this draft on `claude/amazing-darwin-zn55hn` until Ben approves publication.

---

## Female’s feet · December 26, 2026

[Compare both feet at 351°, 325° and 78°](../references/female-feet.jpg). The left column shows the published Female model. The right shows the revised model with the same camera, marble and lighting.

On **Body → Female → Review**, start at **351° and 3.1×** to match the screenshot. Look for five distinct toes on each foot. Turn to **325°** to inspect the toe tips and **78°** to check how the toes and heels rest on the base. On **Body**, tap the toes for **Ankles and feet**. The base should stay clear.

- Replaced the continuous strip of stone under the feet with separate toe pads, rounded heels and space under the arches. Preserved the stance, ankles and the rest of the figure. Recalculated local normals, contact shading and eight directions of shadow. Kept the existing lighting on the unchanged vertices.
- Verified 51,502 vertices and 103,072 triangles in one closed surface with valid indices, consistent winding and no collapsed faces. Blender found no intersections. Inspected a full turn at 15° intervals at 1× and 3.1× and checked the texture fallback.
- All 43 tests, TypeScript, the production build and the shared data check passed. Mobile Chromium returned the expected names for all 112 selections across the four statues. Checked all 28 Female highlights, each toe separately, the neutral base, character switching, reload and PNG export. Vite flags the separate Female, Muscle and Gym Girl files for size. Female now downloads at about 1.31 MB compressed.

Keep the draft on `claude/amazing-darwin-zn55hn` until Ben approves publishing.

---

## David’s armpit and both feet · December 26, 2026

[Compare the previous and revised model at 303°, 276°, 59° and 0°](../references/david-armpit-and-feet.jpg). These are matched software renders using the viewer’s orthographic projection and lighting equations, without the procedural marble grain. They are not screenshots from Safari.

- **303° at 2.3×:** softened the pinched left pectoral-to-upper-arm fold and its shading without flattening the natural armpit hollow.
- **276° at 2.1×:** shortened the raised left foot’s heel-to-toe projection from approximately 242 mm to 219 mm at model scale (about 9.8%). Tapered the outer toes, leaving the ankle and existing heel support in place. The small adjacent contact area of the rock moves with the forefoot so it remains connected.
- **59° at 2.1× and 0°:** subdivided the planted right forefoot locally, rounded the toe caps, carved shallow grooves between them and improved the separation from the rock. The planted toes still join the base; this is a local relief refinement, not a detached-foot reconstruction. Mapped the additional toe surface to Ankles and feet while preserving neutral rock.
- Kept the head, shorts, hands, stance, shared viewer and other three statue meshes unchanged. Recalculated local normals/contact values and baked the eight directional shadows for David. Both mesh copies are identical.
- Validated 65,504 vertices and 131,020 triangles: one closed connected surface, consistent winding, valid indices, no degenerate triangles or nonadjacent intersections detected by Blender. Inspected full-body and close-up software renders every 15°. Geometric ray tests using the viewer’s visible-triangle weighting found a selectable point for all 112 muscle/character combinations, including both David feet; sampled rock stayed neutral.
- All 43 automated tests, TypeScript, production build and shared data check passed. The existing Muscle and Gym Girl chunk-size warnings remain. The local Chromium binary was unavailable, so actual browser touch interaction, procedural grain and physical iPhone/Safari appearance have not been reverified.

**Ben’s review:** inspect the marked angles above and the front at 0°. Confirm the right toes look sufficiently distinct and the raised foot’s length looks natural. In Body, select Ankles and feet on both feet and check the rock remains neutral. Keep this on `claude/amazing-darwin-zn55hn`; do not publish to main or advance Stage 01 until approved.

---

## Character picker · Stage 01 release · December 26, 2026

[Open Workout in Safari](https://benhayek12-design.github.io/workout-app/). On **Body**, tap the person icon at the bottom left. [Compare the closed and open picker](../references/character-picker.png). A check marks the current character. Choose David, Muscle, Female or Gym Girl to switch. Tap outside the list, press the icon again or use Escape to close it without changing the body or the selected muscle.

- The picker in `630970b` replaces the four permanent buttons. It preserves David’s hand, shorts, foot and [heel support](../references/david-heel-platform.jpg) updates through `300fece`. A failed download still shows all four names for a direct retry. The picker does not change the models, lighting or muscle maps.
- All 43 tests, TypeScript, the production build and the shared data check passed. Vite still flags the existing Muscle and Gym Girl file sizes.
- In mobile Chromium, checked 320, 375, 390 and 430 px portrait widths and three landscape sizes. Every choice was at least 44 px tall. Verified outside tap, keyboard dismissal, all four switches with Chest selected, Review and restoring Gym Girl on reload.

On iPhone, check the picker above the tabs in both orientations. Confirm the 28 muscle targets on all four characters, including the left foot and neutral rock on David. Keep future changes off `main` until Ben approves them.

---

## Small rock platform under David’s left heel · December 26, 2026

[Compare the heel before and after at 245°, 270° and 40°](../references/david-heel-platform.jpg)

In **Body → David → Review**, turn to **245°** and zoom in on the left heel. Check that it sits on the small rock, that the arch has space beneath it and that the toes remain distinct. Turn to **40°** to see the other side.

- Raised a small section of the existing rock to meet the heel. Adjusted the underside of the heel and recalculated local shading and shadows. The rock stays neutral when **Ankles and feet** is selected.
- Checked the full statue and the foot every 15° through a full turn. The mesh has 65,094 vertices and 130,200 triangles with valid indices, consistent winding and one closed surface. Blender detected no intersections.
- All 41 tests, the data check, TypeScript and the production build passed. Mobile Chromium returned the expected results for all 112 muscle taps across the four models. The left toes selected **Ankles and feet**. The base stayed neutral.

Included on `main` in `300fece`.

---

## David’s waist, thighs, hands and left foot · December 26, 2026

[Before and after at 15° and 190°](../references/david-marked-views.jpg) · [Right hand and left foot close-ups](../references/david-hand-and-foot.jpg)

On **Body → David → Review**, compare the front at **15° (2.7×)** and back at **190° (2.5×)**. Check the shadows above the waistband and below both hems. Look at his right hand from behind, then move down to his left foot at **310°** and **245°**. On **Body**, try **Outer quads** behind the hand and **Ankles and feet** at the left toes.

- Joined the shorts to the waist and thighs along their carved edges. Rebuilt the curled fingers on both mirrored hands and separated the right hand from the thigh. Reshaped the rock under the left foot so the forefoot rests on the base and the heel and arch clear it. Updated the highlights on the exposed thigh and left foot.
- Recalculated the surface normals, contact shading and eight light directions. Fitted the shadow palette and contact values together on the revised surfaces to smooth the transitions in rotation. The shared viewer, marble finish and other three character files are unchanged.
- Checked 64,764 vertices and 129,536 triangles. The model has one closed surface with consistent winding, valid indices, no collapsed faces and no intersections detected by Blender. Inspected a full turn at 15° intervals at phone size and in close-ups. David uses the marble shader without an optional relief image.
- All 41 tests, the data check, TypeScript and the production build passed. Mobile Chromium returned the expected labels for all 112 muscle selections. The left toes selected **Ankles and feet**. The hands, center of the shorts and base stayed neutral. Vite still flags the size of the separate Muscle and Gym Girl downloads.

Included on `main` in `e0c456f`. The subsequent heel support revision is recorded above.

---

## Four characters on the Body tab · December 26, 2026

[Open Workout in Safari](https://benhayek12-design.github.io/workout-app/). Ben approved the Stage 01 changes through `bc54698`. Use these four drafts for future work. Get fresh approval before publishing any further changes.

| Character | What changed | Compare |
|---|---|---|
| David and Muscle | Obliques follows the waist below the ribs. Serratus anterior has its own highlight. | [Waist and abs](../references/abs-and-obliques.jpg) |
| Muscle | Centered the chin, balanced the jawline and blended the left cheek, neck and shoulders. Preserved the head turn and curls. | [Three angles](../references/muscle-jaw-symmetry.jpg) · [Marked views](../references/muscle-symmetry-phone.jpg) · [Left cheek](../references/muscle-left-cheek.jpg) |
| Female and Gym Girl | Added both Marble Athlete models with the shared marble, lighting and baked shadows. Each has 28 muscle regions and its own viewing angles. | [Front and back](../references/marble-athletes.jpg) · [Highlights](../references/marble-athletes-muscles.jpg) |
| Gym Girl | Defined the abs and shaped the scoop back, straps, waistband, center seam and hems. | [Back and shorts](../references/gym-girl-comparison.jpg) · [Front](../references/abs-and-obliques-phone.jpg) |

**Checks completed.** A clean install, all 41 tests, TypeScript, the production build and the data check passed. The built assets match the reviewed preview. Mobile Chromium returned all 112 expected muscle names. The app loads only the selected statue. Vite still flags the size of the separate Muscle and Gym Girl files. The [credits](../../../_shared/credits.md) include Meshy and a conditional license link because the GLBs did not specify the setting.

**On iPhone.** Rotate each statue and check that vertical swipes leave it upright. Test all 28 highlights, especially the three forearm regions, Brachialis, Hip flexors, Serratus anterior, Outer quads and Ankles and feet. Check the edges of the chest, lats, quads and calves, then switch statues with a muscle selected. Take screenshots of the red on **Body**. In **Review**, inspect Muscle’s jaw head-on at **344°** and at **326°** and **49°** at **3.8×**. Save marked images before reloading.

---

## Review history

The notes below describe each draft at the time of review. The release approval above supersedes the earlier holds on publishing.

## Muscle’s jaw and chin symmetry · Stage 01 review · December 26, 2026

Open **Body → Muscle → Review**. Rotate to **344°** to look directly at the face. Check the two sides at **312°** and **16°**, then compare the previously marked **326°** and **49°** views at **3.8×**.

[Face and jaw from three matching angles](../references/muscle-jaw-symmetry.jpg) · [Original and revised at 326° and 49°](../references/muscle-symmetry-phone.jpg)

- Centered the chin under the mouth, evened the jaw corners and blended both contours into the upper neck. The head turn, lips, upper face and curls are unchanged. Recalculated contact shading and the eight light directions. The existing lighting still gives each side a different highlight.
- In the central jaw and chin area, the mean distance from sampled vertices to the reflected surface dropped from 3.9 mm to 0.4 mm at model scale. The shape remains slightly asymmetric where the turned jaw meets the neck.
- Confirmed closed edges, consistent winding, valid indices and no new intersecting triangles. All 28 muscle maps and the three other characters are unchanged. David’s front render matched the previous version pixel for pixel.
- All 41 tests, the shared data check, TypeScript and the build passed. All 112 muscle selections returned the expected names in mobile Chromium. Checked Neck, Chest, Obliques and Ankles and feet on Body. Inspected a full rotation at 15° intervals at 1× and 3.8× and compared the marked views without the optional relief texture. Vite still warns about the separate Gym Girl and Muscle downloads.

Physical iPhone review and the earlier [Meshy attribution check](../../../_shared/credits.md) remain open.

---

## Muscle’s chin, left cheek and neck · Stage 01 review · December 26, 2026

Open **Body → Muscle → Review**. Compare **326°** and **49°** at **3.8×**. Turn toward **306°** and **284°** to check the transition below his left ear. On Body, tap **Neck** to see the red boundary under the jaw.

[Before and after at the two marked angles](../references/muscle-jaw-review.jpg) · [Left cheek at three angles, original on the left](../references/muscle-left-cheek.jpg) · [Previous abs and obliques review](../references/abs-and-obliques.jpg)

- The chin is slightly wider and about 3–4 mm lower at the model’s scale. Kept the jaw angle close to its existing width. Moved the head 5 mm toward the body’s center and shaped the neck into the shoulders. The eyes, curls and gaze retain their original shape and orientation.
- Blended the narrow crease below the left ear, corrected the shading along the old join and baked the light from eight directions. Checked the cheek with and without the optional relief texture and inspected a full rotation at 15° intervals at 1× and 3.8×.
- The mesh still has 65,457 vertices and 130,910 triangles. Closed edges, winding and index checks passed. Blender found the same intersecting triangle pairs as in the previous model and no new ones. The 28 muscle maps and the other three character files are unchanged.
- All 41 tests, the shared data check, TypeScript and the production build passed. Mobile Chromium returned the correct labels for 112 muscle taps. Checked Neck, Chest, Ankles and feet, and Obliques on Body. David’s front render matched the previous version pixel for pixel. Vite still warns about the separate Gym Girl and Muscle downloads.

Physical iPhone testing and the earlier [Meshy attribution check](../../../_shared/credits.md) remain open.

---

## Gym Girl’s abs and the male obliques · Stage 01 review · December 26, 2026

[Before and after in the same light](../references/abs-and-obliques.jpg) · [Body on the phone layout](../references/abs-and-obliques-phone.jpg) · [Both new characters, front and back](../references/marble-athletes.jpg) · [Gym Girl’s back and shorts](../references/gym-girl-comparison.jpg)

- On **Body**, select **Gym Girl → Front**. Open **Review** to zoom in with the red hidden. The paired abdominal contours are carved into the surface. The scoop back, fitted shorts and shared marble material are unchanged. Regenerated normals and contact shading locally and baked the eight light directions again.
- For **David** and **Muscle**, tap the side of the waist just above the shorts. **Obliques** now follows the waist below the ribs, with two continuous regions that follow each pose. Tap higher on the side of the rib cage for **Serratus anterior**. Verified that both male meshes and their other 27 muscle weights are unchanged.
- Gym Girl now has 65,330 vertices and 130,664 triangles. Checked indices, closed edges, winding and normals. Blender found no overlapping triangle pairs. Checked all three revised figures at 15° intervals at 1× and 2.2×, including the texture fallback where applicable.
- All 41 tests, the shared data check, TypeScript and the build passed. All 112 selections returned the expected labels in mobile Chromium. Vite still flags the separate Gym Girl and Muscle downloads.

Confirm the appearance and touch targets on a physical iPhone. The [Meshy attribution check](../../../_shared/credits.md) remains open before any public release.

---

## Female and Gym Girl · Stage 01 review · December 26, 2026

On **Body**, choose **Female** (bun) or **Gym Girl** (ponytail). Tap **Back → Review** for an unhighlighted view. Save marked PNGs before reloading. Check the red on Body before opening Review.

[Front and back on the phone layout](../references/marble-athletes.jpg) · [Gym Girl before and after at 180° and 135°](../references/gym-girl-comparison.jpg) · [Muscle highlights](../references/marble-athletes-muscles.jpg)

- Ben supplied two Meshy Marble Athlete GLBs with positions and triangles. Both now use the existing marble grain, light rig and red scale, with new normals, contact shadows and eight-angle shadows. Added shallow facial carving and optional hair relief. David and Muscle retain their original meshes. David remains the default.
- Gym Girl’s top has a lower scoop, narrow straps and a raised band. The shorts have a curved waistband, center seam and fitted hems. The comparison uses the same camera and lighting for the original and revised surfaces.
- Each new pose has its own 28 muscle regions and viewing angles. The hands, kneecaps, base and front center of the shorts stay neutral. Check the three forearm regions, Brachialis, Serratus anterior, hips and Outer quads on an iPhone. Some of the narrow targets are around 14 CSS pixels across on a 390 px screen.
- Female has 42,978 vertices and 85,976 triangles. Gym Girl has 64,073 vertices and 128,150 triangles. Both are closed with consistent winding, valid indices, no collapsed faces and no overlapping triangle pairs found by Blender.
- All 41 tests, TypeScript, the production build and the shared data check passed. In mobile Chromium the 112 muscle selections returned their expected labels. Checked both new figures at 15° intervals at 1× and 2.2×, without hair relief, and in Review through 10×. Verified saved choices, markup and PNG downloads. Checked layouts from 320 to 430 px wide and in landscape.
- Only the chosen model downloads. Vite warns about the separate Gym Girl and Muscle files. The new compressed downloads are about 1.15 MB for Female and 1.64 MB for Gym Girl.

Physical iPhone and Safari testing remains open. Confirm the [Meshy attribution terms](../../../_shared/credits.md) before public release. This review does not authorize a push to main.

---

## Brachialis, Hip flexors and Serratus anterior added · waiting for Ben's iPhone check

Ben approved putting this on `main` on December 25, 2026 so he can test it on his iPhone. See [all three areas on David and Muscle](../references/new-muscles.jpg).

- The app now has 28 muscle groups. Brachialis is the strip on the outer upper arm between biceps and triceps. Hip flexors is a slanted area on the front outer side of each hip. The middle of the shorts stays neutral. Serratus anterior is the finger-shaped area on the side of the ribs, below the chest and in front of the lats.
- Only the muscle maps changed. The shape, normals and shadows of both statues are the same as before.
- All 34 tests, the type check, the build and the data check pass. In mobile Chromium, taps select Brachialis, both hips and both sides of Serratus anterior on each statue. A calculated check found a visible spot for all 28 groups at their own angle. The Brachialis target is about 14 px wide, so check it on an iPhone.

## Body tab release · December 26, 2026

[Open the app in Safari](https://benhayek12-design.github.io/workout-app/). Ben likes **David** and **Muscle** and approved publishing both to `main`. Keep the two current designs for future work. The reviewed app code is at `0a2fe6a`. Female has not started. Continue on `claude/amazing-darwin-zn55hn` and get approval for the next release.

| Included in this release | Before and after |
|---|---|
| Muscle’s eyes, jaw and neck with the existing front proportions | [Six angles](../references/muscle-head-comparison.jpg) and [phone views](../references/muscle-head-phone.jpg) |
| Shared marble, light and rotating shadows | [Upper bodies](../references/marble-busts.jpg), [faces](../references/marble-faces.jpg) and [full figures](../references/marble-figures.jpg) |
| Separate muscle maps and taps on the visible surface | [Upper body](../references/highlights-upper.jpg) and [lower body](../references/highlights-lower.jpg) |

**Across all six stages**, use the [shared muscle rules](../../../_shared/characters.md) and [muscle IDs](../../../_shared/data/muscles.json). David and Muscle use the same names and scores, with a different viewing angle for each statue where needed. Keep Inner forearms, Outer forearms, Upper forearms, Outer quads and Ankles and feet distinct. The exercise cards, tracking, plans and offline screens are future work.

**Checks.** A clean install, all 34 tests and the production build passed. The shared data check at that release covered 38 exercises, 73 pictures and four plans in both modes. All eight plan and mode combinations cover all 25 groups. Earlier mobile Chromium testing covered 50 selections, 800 boundary samples, 18 neutral spots, rotation, texture fallback, markup and PNG export. Vite still warns about the separately loaded Muscle file. David’s existing mesh irregularities are unchanged.

**Open checks.** On an iPhone, verify smooth rotation, no tilt on vertical swipes, and correct labels and outlines for chest, lats, quads and calves on both statues. Capture the red on **Body**. Use **Review** for the unshaded stone and save each marked PNG before reloading. Ben has not yet confirmed the stage check or finalized either statue.

---

## Previous reviews

The notes below record earlier drafts and approval status at the time.


## Muscle and David · Red highlights · December 26, 2026

**In Body, select either statue and tap the muscle you want to inspect.** Compare the [upper body](../references/highlights-upper.jpg) and [lower body](../references/highlights-lower.jpg). The left column shows `a261b8e`. The right column shows this draft at the same angle, zoom and light.

| Area | What to check |
|---|---|
| Chest, shoulders and arms | The two pectorals meet along the breastbone. The three shoulder regions taper into the upper arm. Check the elbow and the split between the three forearm regions. |
| Neck, back and waist | The neck stops under the jaw. The traps taper down the spine, with mid back and lats on either side. David’s tilted shoulders and waistband have their own boundaries. |
| Hips and thighs | The abs end above the waistband. The front of the shorts stays clear. Outer hips and glutes use the side and back of the shorts so they remain selectable. Rotate past the hand to see the outer hip. Check the inner thigh, quads and outer quads separately. |
| Knees, shins and feet | The quads end above the kneecaps. The shin highlights follow the front and outside of the lower legs and narrow toward the ankle. The calves sit behind them. The base stays clear. |

The viewer now selects the visible triangle at the tap and interpolates the same group weights used to draw the red. Near-miss assistance applies only outside the silhouette. Updated only `i`, `k` and `w` in each model. Verified all other fields against `a261b8e` and matched the shared files to the app copies. Positions and triangles are identical, with valid indices, no open edges and no new intersections. David’s existing mesh defects are unchanged.

- Checked all 25 muscle selections on each statue in mobile Chromium at 390 × 690 and 3× pixel density. Inspected all 50 pairs at their assigned angles, plus a full turn in 15° steps at 1× and 2.2× with several intensity levels. Tested the optional JPEG fallback and Review controls through 10× zoom.
- For each rendered outline, sampled eight pairs of points on the stone, one red and one neutral for that selection. The new tap logic agreed with all 800 samples and left 18 additional neutral points unselected. This tests agreement between the display and touch handling. Anatomical placement still needs visual review.
- All 28 automated tests and the production build passed. Vite still warns about the size of the separate Muscle asset. Compared 21 unhighlighted renders including the six head angles. The maximum channel difference was one step out of 255.

For feedback, note the statue, muscle and angle. Both statues remain drafts pending Ben’s iPhone review. Leave `main` and the live app untouched.

## Muscle and David · Marble and light · December 26, 2026

**In Body, select Muscle or David and tap Review.** Compare the [upper bodies](../references/marble-busts.jpg), [faces](../references/marble-faces.jpg) and [full figures](../references/marble-figures.jpg). On the left is `b0ff689`. On the right is the new finish on `claude/amazing-darwin-zn55hn`. Each pair uses the same camera and geometry.

- A wide, warm light from the upper left casts soft shadows under the hair, jaw, arms and shorts. Cooler light fills the shadows, with a little light reflected from below. The two statues share the lighting and polish. Fine, irregular veins stay fixed in the stone as it turns. The grain fades at smaller sizes.
- Check the jaw and throat on Muscle at 337° (5.6×), 328° (2.9×) and 48° (2.9×). Compare David’s eyes and curls at 318° (4.55×). Rotate each slowly to check the highlights on the chest, shoulders and waistband. Muscle’s earlier head review remains open below.
- The viewer blends shadows calculated from each statue at eight angles. The bake adds about 62 KB compressed per statue. Light diffusion through the stone is an approximation. Only the selected statue loads. Vite still flags Muscle’s asset at 3.72 MB, 2.45 MB compressed.
- Every original mesh field matched `b0ff689` exactly, including positions, indices, normals, baked contact shadows, relief and muscle weights. No new intersections are possible with identical triangles. Indices are valid and both statues have no open boundary edges. Muscle is closed with consistent winding. David retains 59 edges shared by four faces and 219 zero-area triangles in the quantized mesh. No shape repairs were made during this pass.
- All 28 tests and the production build passed. In mobile Chromium at 390 × 690 with 3× pixel density, all 25 taps on each statue returned the right muscle and the highlight boundaries were inspected. Checked front, both sides, back, a full turn every 15° at 1× and 4.55×, and the phone angles. Tested the missing JPEG fallback, zoom to 10×, rotation, drawing, undo, redo, returning to a marked angle and PNG export.

Physical iPhone and Safari review is pending. Save marked PNGs before reloading. Both statues need Ben’s approval. Leave `main` and the live site untouched.

## Muscle · Head, jaw and neck · December 25, 2026

**Review on `claude/amazing-darwin-zn55hn` in Body → Muscle → Review.** Compare the [six matching views](../references/muscle-head-comparison.jpg) and the [three phone exports](../references/muscle-head-phone.jpg). The left column is the previous mesh at `a8061cd`, the right column is this draft. The app used the same lighting for both.

| View | Change | What to check on the phone |
|---|---|---|
| 337° · 5.6× | Lifted the upper lids slightly, shaped the lower lids and cut shallow irises and pupils into the stone. | Does the gaze feel calm and alert? The eye cuts are a new design choice. |
| 328° · 2.9× | Rounded the chin corners, carried the jawline into the cheeks and softened the shadow under the jaw. | Does the chin read as one continuous form in motion? |
| 48° · 2.9× | Set the head 11 mm farther back and curved the underside of the jaw into the throat. Shaped the neck down to the collarbones. | Compare the head position over the shoulders and the curve in both profiles. |

The six views use a 408 × 498 canvas at 4.55×, x 0 and y 1.625. The curls moved with the head. The front outline shifted by less than 0.8 mm per side in sections sampled every 0.5 mm through the neck and jaw. The chest, limbs, shorts, feet, base, muscle assignments, viewing angles, shared lighting and grain are unchanged. David matched his previous front, rear and both side views pixel for pixel.

- Recalculated local normals and contact shadows and reduced the old texture band across the throat. Added 447 neutral points around the eyes. The figure and platform are closed with consistent winding, 65,457 points, 130,910 triangles and valid indices. Blender found the same 788 pre-existing overlapping triangle pairs in both versions, none in the jaw or neck and no new pairs.
- Reviewed a turn every 15° at full length and at 4.55×. Checked the untextured views and forced the optional JPEG to fail in the app. The neck still highlighted and Review reached 10×.
- All 28 tests and the production build passed. Vite still warns about the separate Muscle asset (3.63 MB, 2.39 MB compressed). All 25 taps gave their expected labels in Chromium at 390 × 690 and 3× pixel density. Inspected the highlights, including the neck, chest and feet. Tested rotation, pinch, Move, drawing, undo, redo, returning to a marked angle and PNG download.

The profiles remain reconstructions. Physical iPhone and Safari review is pending. Save any marked PNGs before reloading and attach them manually. Wait for Ben’s approval before publishing or moving on.

## Muscle head review · December 25, 2026

**Start here on `claude/amazing-darwin-zn55hn`.** The top row reproduces the three angles Ben marked. The bottom row adds both profiles and the front. All six are renders of the current app at `abfabbf` shown at equal scale. The table gives the original phone zoom.

![Muscle at 337°, 328° and 48° above the 270°, 0° and 90° comparisons](../references/muscle-head-abfabbf.jpg)

| Marked view | What looks wrong | What to aim for |
|---|---|---|
| 337° · 5.6× | Heavy upper lids and faint lower lids make the eyes look almost shut. The cheeks narrow abruptly into a small, squared chin. | A calm, alert expression in carved stone. Keep the curls and facial identity. Give the eyelids and cheek-to-jaw transition clearer shape. |
| 328° · 2.9× | A dark triangular plane on the viewer’s right makes the underside of the chin look like a separate bulge. The throat looks full just below it. | Follow the jaw from the ear to the chin. The underside should curve back into the throat without a second ridge or a sharp notch. |
| 48° · 2.9× | The chin projects forward over a nearly horizontal ledge. The neck cuts inward under the jaw, then widens quickly toward the shoulders. The head looks pushed forward. | Check ear and chin placement over the shoulders. Keep a readable jaw angle and a gradual transition from throat to collarbones. |

**Fix the jaw-to-throat curve first.** Both profiles show a nearly flat underside meeting the throat at a sharp corner. In a temporary render with the relief texture and baked shadows disabled and normals recalculated from the mesh, the corner remained. Shading deepens the shadow, but the silhouette itself needs work. Earlier edits moved the head forward 15.5 mm, lifted the chin underside, drew the throat back and narrowed mid-neck by about 14%. Inspect that local contour and head placement before considering any further change in overall neck width.

**Next pass** should stay on Muscle’s head and neck. Preserve the front proportions, chest, stance, shorts, repaired right toes and David. Compare before and after at the three marked views, at 0° and both profiles, then watch a full turn at phone size. Show the branch preview and stop for Ben’s review. The 316° button is visible in the screenshots, but no separate image of that angle was supplied here.

This review changed documentation only. All 28 tests and the production build passed. The existing Vite size warning for the Muscle mesh remains. Earlier entries below record previous versions.

## Body tab · Statue review · December 25, 2026

- Review opens at the current angle on David or Muscle. Drag to rotate, pinch to zoom up to 10× or pan with two fingers. The zoom buttons and Move support one-handed use. Tap the zoom number to fit the statue.
- Pick a color to draw or tap a spot. Each marked angle keeps its own drawing in the camera plane. Tap its angle to restore the view. Undo and redo include clearing an angle. Done restores the workout controls. Drafts stay in memory for each statue across tab changes until the app reloads.
- Save prepares a PNG of the current view with the name, angle and zoom. Download it or use the system share sheet where supported. Nothing is uploaded by the app. The mesh files and muscle definitions are unchanged.
- Tested pinch zoom while drawing, multiple colors, undo, redo, clearing, restoring marked angles, switching bodies and switching tabs in Chromium. Checked 320, 375, 390 and 430 px widths and 844 × 390 landscape. A 390 × 690 viewport at 3× exported a 1170 × 1575 PNG. Returning to muscle selection worked without WebGL errors. All 25 Muscle taps returned the expected labels.
- All 28 automated tests and the production build passed. Vite still warns about the separate Muscle asset. Physical iPhone gestures and the native share sheet await review.

## Muscle · Jawline, neck and toes · December 25, 2026

- Lifted the area under the chin, tucked the throat back and narrowed the middle of the neck by about 14%. Kept the previous chest profile.
- Rebuilt the front of the statue’s right foot, on the viewer’s left from the front. Fitted the other foot’s toe shapes to the existing arch and stance. The opposite foot and both heels are unchanged.
- Verified that the figure and platform are closed, with 65,010 points and 130,016 triangles in total. Blender found no self-intersections in the edited areas. The replacement points retain the ankles and feet assignment. The group names and viewing angles are unchanged.
- Compared both statues from the front, back and both sides. Rendered Muscle at 12 angles. All 23 automated tests and the production build passed. Vite reported the existing size warning for the separate 3.61 MB Muscle download (2.37 MB compressed).
- All 25 Muscle taps selected the correct label in Chromium. Inspected the highlights on the neck, chest and both feet. Turns at 33°, −58° and −90°, switching to the back and switching back to David completed without WebGL errors at 390 × 690 and 3× pixel density. The four main David views matched the previous build pixel for pixel.
- Review on a physical iPhone is still pending.

## Muscle · Chest and neck profile · December 25, 2026

- Brought the collarbones forward and drew the lower chest back to reduce the abrupt curve above the ribs. Moved the head forward 15.5 mm, angled the neck into the shoulders and rounded the underside of the jaw into the throat. Updated the local surface normals and shadows.
- Compared the front at 656 × 1,469. The silhouette matched at 50% opacity. Only six edge pixels changed opacity, all around the neck. The width coordinates, lower body, triangle indices and muscle assignments are unchanged. Both surfaces remain closed, with 65,309 points and 130,614 triangles in total.
- Compared the front, back and both sides against David. All four David renders matched the previous version pixel for pixel. Checked the built app at 390 × 690 and 3× pixel density in Chromium, including turns to 33°, −58° and −90°, the back view and switching back to David. No WebGL errors occurred.
- All 25 Muscle taps returned the right labels. Inspected the chest, neck, front and side shoulder and mid back highlights. All 23 tests passed and the production build succeeded with the existing size warning for the 3.63 MB Muscle download (2.39 MB compressed).
- The side profile is reconstructed. Ben’s review on a physical iPhone is still pending.

## David and Muscle · Stone detail and rotation · December 25, 2026

- Both statues now use the same studio light and fine mineral grain fixed to the 3D surface. Recalculated the contact shadows from 220 directions. David retains all 65,505 original points including his shorts.
- Adjusted Muscle’s chest, rib cage, lumbar curve, knees and feet. The largest displacement was 8.8 mm. The profile detail now contributes local contrast under the same light as the front. The trim follows both side splits. Both parts of the mesh remain closed with 65,309 points and 130,614 triangles in total. Both figures retain their original muscle assignments.
- The viewer renders at up to 3× display density during motion. When still, it draws the central strip containing the statue at up to 3,840 pixels tall, then filters it to screen size. A 390 × 690 Chromium viewport at 3× used a 1,738 × 3,840 intermediate buffer and a 1,170 × 1,710 canvas for both statues. This improves edge quality. The scan and the source photographs still limit fine anatomical detail.
- Checked a full turn at 20° intervals, plus 57°, 117° and −129° from the phone screenshots. Compared David and Muscle from the front, back and both sides. Tested restoration after WebGL context loss and drew a highlighted chest without the optional texture or high-resolution buffer.
- All 50 taps in Chromium selected the correct label, 25 per statue. Inspected chest, side shoulder, mid back, glute and quad highlights on both.
- All 23 automated tests and the production build passed. The lazy Muscle download triggered the existing size warning at 3.63 MB, or 2.39 MB compressed.
- The profile remains a reconstruction. Physical iPhone appearance and rotation speed still need review.

## David · Short trunks · December 25, 2026

- Fitted short split-hem trunks to David’s tilted hips. The hems follow each thigh and clear the lowered hand. The original statue keeps its shape, surface normals and muscle assignments.
- The added garment forms a closed surface with 10,754 points and 21,504 triangles. David now uses 65,505 points and 131,108 triangles, within the 16-bit index limit.
- All 25 muscle taps returned the right label in Chromium. Checked the highlights on the shorts for the glutes, outer hips, quads and inner thighs.
- Compared both statues from the front, back and both sides. All four Muscle renders matched the previous build pixel for pixel. Switching from David to Muscle and back and opening the rear view worked without WebGL errors at 390 × 690 with 3× pixel density.
- All 23 tests passed and the production build succeeded. Review on a physical iPhone is still pending.

## Muscle version 2 · Three-quarter views · December 25, 2026

Phone screenshots showed a second nose, a dark patch on the shoulder blade and a broken waistband. The renderer had blended front, back and side details according to the viewing angle. Those details now stay on the same parts of the sculpture as it turns.

- Both texture weights are fixed on the mesh. The first UV set retains signed front and back coverage. The second now addresses the full texture so the band can wrap around the hips. Areas hidden by the arms use the carved surface for shading.
- Raised the side splits and carried the folds around the shorts. The exported mesh has the same 65,309 points, 130,614 triangles, muscle assignments and viewing angles. The figure and platform are closed, with no collapsed or reversed triangles from this edit.
- Reviewed 16 angles, including the three views from the screenshots. All 25 labels passed touch checks in Chromium. The final material adjustment kept the same geometry and hit areas.
- Checked the built app at 390 × 690 and 3× pixel density at 57°, 117° and −129°. The texture loaded with no WebGL errors. Compared the four main views with David. All four David renders matched the earlier build pixel for pixel.
- All 23 tests passed and the production build succeeded. Vite warned about the separate 3.57 MB Muscle asset, 2.35 MB compressed.
- The profile and hidden areas remain reconstructions. Keep this character open until Ben checks the rotation on his phone.

## Muscle version 2 · Side proportions · December 25, 2026

Ben preferred the updated front but flagged the side view on his phone. This pass changes depth on the same 3D mesh. It keeps the front outline, the 25 muscle assignments and the viewing angles.

- Reshaped the transition from chest to ribs and the curve through the waist and hips. Set the arms farther back beside the thighs and adjusted the knees, calves and heels. Both sides use one generated profile study based on the selected design. The profile is an approximation.
- The stone texture now includes a 256-pixel side region alongside the original front and back. Each `profileUV` entry stores two normalized Uint16 coordinates and a coverage value. The viewer fades this detail when turning to the front or back. It excludes the hand from the thigh and the forearm from the torso.
- Verified that all 65,309 points kept their x and y coordinates, both surfaces remain closed and the 130,614 triangles and group data are unchanged. Compared both sides, the front, back and intermediate views. David matched all four previous renders pixel for pixel.
- All 23 tests passed and the production build succeeded. Vite warned about the separate Muscle download at 3.57 MB, or 2.33 MB compressed.
- Verified all 25 labels with taps in Chromium at 390 × 844. Checked both profiles at 390 × 690 and 3× pixel density. Checked neck and chest selection, context restoration and the fallback without textures at 355 × 594.
- Physical iPhone and Safari review is pending. Keep Muscle open for Ben’s approval.

## Muscle version 2 · Prototype match · December 25, 2026

Ben compared the phone view with the approved no-props image. The previous head tilted up, the highlights looked metallic and the abdominal lines were too deep. This revision is for review on `claude/amazing-darwin-zn55hn`.

- Adjusted the gaze, neck width, shoulder slopes, chest, waist, split hems and stance. Corrected the winding of the stone base. The exported figure and base are closed, outward-facing surfaces with 65,309 points and 130,614 triangles in total.
- Mapped the selected front and rear designs onto the SMK-derived mesh. The optional `stone` JPEG contains the two texture regions. Each `uv` entry has three normalized Uint16 values for texture coordinates and signed coverage. The shader uses the carved geometry for side lighting. The profiles, hands and feet are still approximations.
- Compared the front render to the approved design on black and checked both profiles, three additional angles and the back. The Body tab keeps its grey background. David’s four comparison renders matched pixel for pixel.
- All 23 tests and the production build passed. Vite reported a size warning for the lazy Muscle asset, now 2.97 MB or 1.93 MB compressed. The other body does not request it.
- Chromium touch tests at 390 × 844 selected all 25 correct labels. At 355 × 594 and 3× pixel density, verified the texture loaded, checked neck and chest highlights, restored WebGL after context loss and forced an image decode failure to check the untextured fallback.
- Physical iPhone and Safari review remains with Ben. Keep the character open until approved.

## Muscle version 2 · Render revision · December 25, 2026

Ben’s phone recording showed a seam around the neck and soft body detail. This revision stays on `claude/amazing-darwin-zn55hn` for review.

- Joined the head, jaw, neck and shoulders into one continuous surface. Straightened the angle of the head and kept the facial features and curls from SMK KAS224. The transition into the shoulders and the areas hidden in the original pose are reconstructed.
- Refined the torso, arms and legs and transferred surface directions from the detailed sculpture. The figure and platform use 65,309 points and 130,614 triangles in total. Both surfaces are closed after rounding for the app.
- Muscle uses a separate lighting shader with local shadows and fine stone grain. The canvas now supports up to 3× pixel density on Muscle. David keeps the existing lighting and resolution.
- All 23 tests and the production build passed. Touch tests on the built app in Chromium at 390 × 844 selected all 25 muscle names correctly. At 390 × 760 with 3× pixel density, checked the neck, chest, abs and side shoulder highlights.
- Compared the front, back and both profiles beside David. The four David images matched the previous render pixel for pixel. A physical iPhone and Safari still need review on the private test link. Wait for Ben’s approval.

## Muscle version 2 · Initial build · December 25, 2026

Ben chose the second design with no club or lion, relaxed hands, more defined muscles and short, split-hem trunks. The working branch is `claude/amazing-darwin-zn55hn`. David remains the default. Leave this stage open until Ben approves both new characters.

- Source — [Lansdowne Hercules, SMK KAS224](https://open.smk.dk/artwork/image/KAS224). The supplied public domain STL had 4,000,048 triangles. The unedited scan was rendered beside David in grey for comparison.
- The model keeps the scan’s carved head and fits the scanned body contours to the front and back designs. The sides and areas hidden by the club and lion were reconstructed. The new pose, fingers, toes, shorts and base differ from the museum cast. The side views are estimates.
- The new mesh uses 64,249 points and 128,464 triangles. Its `c` values include stone shading from the two reference views. The optional `bakedStone` flag reduces the directional light contrast for this mesh only. David keeps its original mesh, lighting and angles.
- All 25 areas were traced for the new pose. Glutes and outer hips light up on the shorts. The other covered parts of the shorts stay neutral.
- Checked the front, both sides and back beside David in the WebGL viewer. Muscle has fine carved curls, a more upright stance and softer light on the limbs. Review the reconstructed profiles and neck join on a phone.
- `npm test` passed all 23 tests. `npm run build` passed. A Chromium touch test on the built app at 390 × 844 selected the correct label for each of the 25 areas. Reviewed the highlight shapes and checked that the two copies of the mesh, viewer and muscle data match.
- No physical iPhone or Safari test. No deployment or merge. Wait for Ben’s visual review before moving to Female.

## Previous checks, before the replacement

Ben tried the first version and said it was good for now, but the head looked creepy. They asked for a head like the statue of David. It is in.

Ben then asked for outer quads, ankles and feet, and every type of forearm muscle. They are in too, so the body now has 25 muscles. Ben then passed the stage.

### Earlier testing on December 25, 2026

- `npm test`: 23 tests pass. `npm run build` passes.
- The built app in Chromium with touch, at 390 x 844:
  - Up and down swipes leave the body exactly the same. Side swipes turn it and do not select a muscle.
  - Tapping each of the 25 muscles names the right one, on both bodies.
  - David shows first. Muscle switches the body and keeps the chosen muscle. The choice is kept after a visit to the Plan tab and after the page is opened again.
  - Only the picked body is downloaded. If the download fails, a message and the muscle list show, and tapping the body's button tries again.
  - Front and Back work. The chosen muscle is kept after a visit to the Plan tab.
  - With no WebGL, a list of all 25 muscles shows.
  - If the phone drops the 3D drawing, the body is drawn again.
- Layout looked at in 390, 375 and 430 px wide windows.
- The GitHub Pages deploy worked with the earlier body.

### Not tested

- The AI that built this could not use a real iPhone or Safari. Ben said the stage passed, but did not say which parts were tried on the iPhone.
- Still worth a look on the iPhone: smooth spinning, taps on the five new areas, and the app opened from the Home Screen, with nothing hidden at the top or bottom.

## For the next stage

- `forearms` is gone. It is now `forearm_flexors` (Inner forearms), `forearm_extensors` (Outer forearms) and `brachioradialis` (Upper forearms). `outer_quads` and `ankles_feet` are new.
- Seven exercises were added so each new muscle has at least one of its own: farmer's walk, reverse wrist curl, cross-body hammer curl, reverse curl, hack squat, single-leg calf raise and heel-to-toe walk. That makes 38 exercises and 73 pictures.
- The four plans have the same exercises and sets as before. None of the seven new exercises is in a plan. Outer forearms gets the least work, about one set a week.
- Neck hold, farmer's walk and heel-to-toe walk have one still picture. They show a time from `holdSeconds` in place of reps.
- The new % worked values are estimates, like the old ones.
- `BodyId` is `david` or `muscle`. `App.tsx` holds the picked one, and `lib/bodyChoice.ts` remembers it in localStorage. Pass it to every `BodyView`.
- `loadBody(id)` downloads a shape, then `createBodyViewer(canvas, shape, options)` draws it.
- The David body is a scan of Michelangelo's statue, stored whole in `mesh.js`. It is not mirrored, because the statue is not symmetrical. The muscle areas were traced on the statue's own muscle lines.
- The Muscle body in `mesh-muscle.js` is based on SMK KAS224 and the approved version 2 design.
- Both body files now have the same format, so the old code for half a body is gone from `BodyViewer.js`.
- `faceAngle` has one value for each body, because they stand differently. Use `faceAngle[body]`.
- On David, the sling and tree stump were removed, and the left arm is a mirrored copy of the right one, because Ben wanted both arms straight.
- David including shorts uses 65,505 points and Muscle uses 65,010. Keep each under 65,536.
- `BodyView` takes `body`, `levels`, `turn`, `label`, `onPick`, `onReady` and `onFail`. Review uses the viewer passed to `onReady`. To turn the body, pass a new `turn` object, even for the same angle.
- `App.tsx` holds the chosen muscle, so it survives a tab change. `BodyTab` is unmounted on the Plan tab.
- The body starts 64 px down, below the title. In the mockup they overlap, but long names like Front shoulders covered the face. The Exercise and Week switch will need room next to those long names.
- Before a muscle is tapped, the title is "Body" with "Tap a muscle" below it.
- The Exercise and Week switch and the exercise card are not built.
- `types.ts`, `src/data/` and the body files must match `_shared/`. `tests/copies.test.ts` fails if they do not.
- `public/icons/` does not exist yet, so the Home Screen icon is a plain one.
- `blueprint.pdf` is out of date. `START-HERE.md` lists what changed.
- The credits are in `app/README.md` and the page source. The app still needs them on its About page.
- Extra packages: `@fontsource/barlow` and `@fontsource/barlow-semi-condensed` bundle the fonts for offline use. `jsdom` lets the tests run without a browser.
