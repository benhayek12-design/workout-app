# 01_body-tab - set up the app and show the 3D body

Use the approved [character picker](references/character-picker.png) on the [Body tab](https://benhayek12-design.github.io/workout-app/) for David, Hercules, Luna and Athena. Keep all four designs, the shared marble finish and the separate muscle maps. Stage 01 passed on December 28, 2026. Keep the four saved IDs stable.

The app uses a full-body view with no zoom. The draft Review tool was for testing Stage 01. Ben had it removed on December 28, 2026.

For further character work, follow [characters.md](characters.md) and the [latest check](output/check.md). The setup steps below describe the existing app.

## Inputs
- Reference (every run): [The four characters and shared muscle rules](../../_shared/characters.md)
- Reference (every run): `../../_shared/product.md`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/tech.md`
- Reference (every run): `../../_shared/contract.ts`
- Reference (every run): `../../_shared/body/BodyViewer.d.ts`
- Reference (every run): `../../_shared/data/muscles.json`
- Reference (every run): `../../_shared/mockups/body-tab.png`

Do NOT load: the `mesh` files, `BodyViewer.js`, the exercise or plan data.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Set up Vite, React and TypeScript in `app/`. Keep the `public/pictures/` folder that is there.
3. Copy `_shared/contract.ts` to `app/src/types.ts`, the files in `_shared/body/` to `app/src/body/`, and `muscles.json`, `exercises.json`, `plans.json` and `settings.json` to `app/src/data/`. Copy them with commands. Do not retype them.
4. Write `BodyView.tsx`, a small React wrapper for `createBodyViewer`. Call `destroy()` when it unmounts.
5. Build the two bottom tabs. The Plan tab is empty for now. Stage 02 adds the Exercises tab between them.
6. On the Body tab, a tap shows the muscle’s name, shades it and turns to `faceAngle[body]`. Do not add Front and Back buttons. Ben removed them. Use one bottom-left person icon for the character list. Switching statues closes the list, saves the choice and keeps the same muscle selected.
7. Show a list of muscles if `loadBody` fails or `createBodyViewer` throws. If the download fails, show the four names directly so the user can retry.
8. Add a GitHub Pages deploy workflow, and write the steps to publish and to add the app to the Home Screen in `app/README.md`.

## Outputs
- the running app -> `../../app/`
- [Current handoff](output/check.md) and [preserved review history](output/review-history.md) in `output/`

## Check
For the phone test, [publish and verify the draft](../../app/README.md#publish-an-iphone-review-build) on the [iPhone review site](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/). It opens without a workspace login. GitHub Pages stays on the approved release.

`npm test` and `npm run build` pass. The names David, Hercules, Luna and Athena are final. Ben opens the app on his iPhone. Check the picker with the phone upright. Turn the phone sideways, both ways. The app must stay upright, and taps and turning the statue must still work. Check dismissal without selecting a muscle, and restoring the saved character on reload. Check all 28 regions on all four statues, including the three forearm groups, Outer quads, Ankles and feet, Brachialis, Hip flexors and Serratus anterior. Confirm smooth rotation, no vertical tilt and correct labels for chest, lats, quads and calves on the phone. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
