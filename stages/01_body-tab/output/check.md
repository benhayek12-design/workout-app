fail: waiting for Ben's iPhone test

Everything that can be checked without an iPhone passes. If Ben's test works, change the first line to `pass`.

## Tested (December 25, 2026)

- `npm test`: 16 tests pass. `npm run build` passes.
- The built app in Chromium with touch, at 390 x 844:
  - Up and down swipes leave the body exactly the same. Side swipes turn it and do not select a muscle.
  - Tapping chest, lats, quads and calves names the right muscle. So do 10 others: front and rear shoulders, biceps, triceps, forearms, abs, traps, glutes, hamstrings and shins.
  - Front and Back work. The chosen muscle is kept after a visit to the Plan tab.
  - With no WebGL, a list of all 21 muscles shows.
  - If the phone drops the 3D drawing, the body is drawn again.
- Layout looked at in 390, 375 and 430 px wide windows.

## Not tested

- A real iPhone or Safari. Smooth spinning and the safe areas need Ben's phone.
- The deploy workflow. It runs for the first time when this work reaches `main` and Pages is on.

## For the next stage

- `BodyView` takes `levels`, `turn`, `label`, `onPick` and `onFail`. To turn the body, pass a new `turn` object, even for the same angle.
- `App.tsx` holds the chosen muscle, so it survives a tab change. `BodyTab` is unmounted on the Plan tab.
- The body starts 64 px down, below the title. In the mockup they overlap, but long names like Front shoulders covered the face. The Exercise and Week switch will need room next to those long names.
- Before a muscle is tapped, the title is "Body" with "Tap a muscle" below it.
- The Exercise and Week switch and the exercise card are not built.
- `types.ts`, `src/data/` and the body files must match `_shared/`. `tests/copies.test.ts` fails if they do not.
- `public/icons/` does not exist yet, so the Home Screen icon is a plain one.
- The credits are in `app/README.md` and the page source. The app still needs them on its About page.
- Extra packages: `@fontsource/barlow` and `@fontsource/barlow-semi-condensed` bundle the fonts for offline use. `jsdom` lets the tests run without a browser.
