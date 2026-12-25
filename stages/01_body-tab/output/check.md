fail: waiting for Ben's OK on the David head and the new muscle areas

Ben tried the first version and said it was good for now, but the head looked creepy. They asked for a head like the statue of David. It is in.

Ben then asked for outer quads, ankles and feet, and every type of forearm muscle. They are in too, so the body now has 25 muscles. If Ben likes both changes, make the first line `pass`.

## Tested (December 25, 2026)

- `npm test`: 17 tests pass. `npm run build` passes.
- The built app in Chromium with touch, at 390 x 844:
  - Up and down swipes leave the body exactly the same. Side swipes turn it and do not select a muscle.
  - Tapping chest, lats, quads and calves names the right muscle. So do 15 others: neck, front and rear shoulders, biceps, triceps, inner, outer and upper forearms, abs, traps, glutes, hamstrings, outer quads, shins, and ankles and feet.
  - Front and Back work. The chosen muscle is kept after a visit to the Plan tab.
  - With no WebGL, a list of all 25 muscles shows.
  - If the phone drops the 3D drawing, the body is drawn again.
- Layout looked at in 390, 375 and 430 px wide windows.

## Not tested

- The David head and the new muscle areas on a real iPhone. Safe areas and full screen also still need a test from the Home Screen.
- The deploy workflow. It runs for the first time when this work reaches `main` and Pages is on.

## For the next stage

- `forearms` is gone. It is now `forearm_flexors` (Inner forearms), `forearm_extensors` (Outer forearms) and `brachioradialis` (Upper forearms). `outer_quads` and `ankles_feet` are new.
- Seven exercises were added so each new muscle has at least one of its own: farmer's walk, reverse wrist curl, cross-body hammer curl, reverse curl, hack squat, single-leg calf raise and heel-to-toe walk. That makes 38 exercises and 73 pictures.
- The four plans have the same exercises and sets as before. None of the seven new exercises is in a plan.
- The new % worked values are estimates, like the old ones.
- The head comes from a public domain scan of Michelangelo's David. In `mesh.js` it is the extra part `h`. The body is still stored as one half and mirrored, but the head is stored whole because the hair is not symmetrical. `BodyViewer.js` draws both.
- The body and head together use 61,751 points. The limit is 65,535, so there is little room for more detail.
- `BodyView` takes `levels`, `turn`, `label`, `onPick` and `onFail`. To turn the body, pass a new `turn` object, even for the same angle.
- `App.tsx` holds the chosen muscle, so it survives a tab change. `BodyTab` is unmounted on the Plan tab.
- The body starts 64 px down, below the title. In the mockup they overlap, but long names like Front shoulders covered the face. The Exercise and Week switch will need room next to those long names.
- Before a muscle is tapped, the title is "Body" with "Tap a muscle" below it.
- The Exercise and Week switch and the exercise card are not built.
- `types.ts`, `src/data/` and the body files must match `_shared/`. `tests/copies.test.ts` fails if they do not.
- `public/icons/` does not exist yet, so the Home Screen icon is a plain one.
- The credits are in `app/README.md` and the page source. The app still needs them on its About page.
- Extra packages: `@fontsource/barlow` and `@fontsource/barlow-semi-condensed` bundle the fonts for offline use. `jsdom` lets the tests run without a browser.
