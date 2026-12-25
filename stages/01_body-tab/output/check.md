fail: the Muscle and Female statues are not done

Ben passed the stage with the earlier body, which had only David's head. Ben then asked for the whole body to be David, with no sling or tree stump and both arms straight. They also asked for more exact muscle areas, and then for better shins. Ben likes this David. Ben then asked for a way to pick a muscle body instead, made from a statue like one in a photo they sent. That is now a statue of Hercules. Ben asked for nothing but the body, standing straight, with the muscle detail kept. Ben also said the abs color was slightly off, so the abs were traced again on both bodies. Ben did not like the Hercules. It looks too smooth, like clay. It stays in the app only as a placeholder.

Ben now wants three characters, all free to use: David, a muscular statue and a female statue. The plan is in `../characters.md`. All of this is on the branch `claude/amazing-darwin-zn55hn` only. Write `pass` when Ben has approved both new statues.

Ben tried the first version and said it was good for now, but the head looked creepy. They asked for a head like the statue of David. It is in.

Ben then asked for outer quads, ankles and feet, and every type of forearm muscle. They are in too, so the body now has 25 muscles. Ben then passed the stage.

## Tested (December 25, 2026)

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
- The GitHub Pages deploy worked with the earlier body. The David body, the Hercules body and the switch are not online yet.

## Not tested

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
- The Muscle body is a scan of the Farnese Hercules, stored whole in `mesh-muscle.js`. The skin that was hidden behind the club and lion skin was rebuilt, partly by copying his right side. His left hand comes from a scan of another statue. His right hand covers part of the lower back.
- Both body files now have the same format, so the old code for half a body is gone from `BodyViewer.js`.
- The Hercules scan is CC BY-NC-SA 4.0, which is not free enough. It has to be replaced. Until then the app must stay free, with no ads.
- `faceAngle` has one value for each body, because they stand differently. Use `faceAngle[body]`.
- On David, the sling and tree stump were removed, and the left arm is a mirrored copy of the right one, because Ben wanted both arms straight.
- David uses 54,751 points and Hercules 55,462. The limit is 65,535.
- `BodyView` takes `body`, `levels`, `turn`, `label`, `onPick` and `onFail`. To turn the body, pass a new `turn` object, even for the same angle.
- `App.tsx` holds the chosen muscle, so it survives a tab change. `BodyTab` is unmounted on the Plan tab.
- The body starts 64 px down, below the title. In the mockup they overlap, but long names like Front shoulders covered the face. The Exercise and Week switch will need room next to those long names.
- Before a muscle is tapped, the title is "Body" with "Tap a muscle" below it.
- The Exercise and Week switch and the exercise card are not built.
- `types.ts`, `src/data/` and the body files must match `_shared/`. `tests/copies.test.ts` fails if they do not.
- `public/icons/` does not exist yet, so the Home Screen icon is a plain one.
- `blueprint.pdf` is out of date. `START-HERE.md` lists what changed.
- The credits are in `app/README.md` and the page source. The app still needs them on its About page.
- Extra packages: `@fontsource/barlow` and `@fontsource/barlow-semi-condensed` bundle the fonts for offline use. `jsdom` lets the tests run without a browser.
