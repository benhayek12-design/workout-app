# 01_body-tab - set up the app and show the 3D body

The [Body tab](https://benhayek12-design.github.io/workout-app/) is published. Ben likes both David and Muscle. Keep the two current designs, their shared marble finish and their separately traced highlights. Both remain drafts pending iPhone review. Brachialis, Hip flexors and Serratus anterior were added on the working branch and wait for Ben's visual review. Female has not started.

For further character work, follow [characters.md](characters.md) and the [latest check](output/check.md). The setup steps below describe the existing app.

## Inputs
- Reference (every run): [David, Muscle and the shared muscle rules](../../_shared/characters.md)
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
6. On the Body tab, a tap shows the muscle’s name, shades it and turns to `faceAngle[body]`. Preserve Front, Back, Review and the saved body choice. Switching statues keeps the same muscle selected.
7. Show a list of muscles if `loadBody` fails or `createBodyViewer` throws.
8. Add a GitHub Pages deploy workflow, and write the steps to publish and to add the app to the Home Screen in `app/README.md`.

## Outputs
- the running app -> `../../app/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. Ben opens the app on his iPhone. Check all 28 regions on both statues, including the three forearm groups, Outer quads, Ankles and feet, Brachialis, Hip flexors and Serratus anterior. Confirm smooth rotation, no vertical tilt and correct labels for chest, lats, quads and calves on the phone. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
