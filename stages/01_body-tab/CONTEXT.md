# 01_body-tab - set up the app and show the 3D body

The Body tab is built. For the open statue review, follow [characters.md](characters.md). Start with Muscle’s head and neck. David also awaits approval. Female has not started. The steps below describe the original setup.

One job: start the project and make the body spin and answer taps on a real iPhone.

## Inputs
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
5. Build the two bottom tabs. The Plan tab is empty for now.
6. On the Body tab: tapping a muscle shows its name, shades it, and turns the body with `faceAngle`. Add Front and Back buttons, and a button for each body to pick it.
7. Show a list of muscles if `loadBody` fails or `createBodyViewer` throws.
8. Add a GitHub Pages deploy workflow, and write the steps to publish and to add the app to the Home Screen in `app/README.md`.

## Outputs
- the running app -> `../../app/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. Ben opens the app on his iPhone. The body spins smoothly, up and down swipes do not tilt it, and tapping chest, lats, quads and calves names the right muscle. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
