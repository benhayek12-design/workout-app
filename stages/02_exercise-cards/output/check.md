fail: waiting for `npm test` and `npm run build` on GitHub, and for Ben's iPhone test

# App 02 handoff

The exercise screens are built. They work in a browser on Ben's computer. December 28, 2026.

## Pictures of each screen

- [Body tab](../references/body-tab.jpg): the body, the list for a muscle, an open exercise and Week.
- [Exercises tab](../references/exercises-tab.jpg): the list, both filter sheets and both filters on.
- [Search and card](../references/search-and-card.jpg): search, no match, an exercise and **How to do it**.
- [The four characters](../references/characters.jpg), each with its own Hammer curl video.
- [A small phone](../references/small-phone.jpg), and the still pictures with Reduce Motion on.

## Still open

| Check | State |
|---|---|
| `npm test` | not run. This computer has no Node.js. It runs on GitHub after a push |
| `npm run build` | not run, for the same reason |
| Ben's iPhone test | not done. The review site still has an older build |

## What was tested

The app ran in Microsoft Edge without a window, at iPhone sizes. The test files ran in the browser with a small stand-in for Vitest. This does not replace `npm test`.

| Test | Result |
|---|---|
| All 8 test files, 103 tests | pass |
| TypeScript check, with version 5.9.3 (GitHub uses 7.1.2) | no problems |
| All 28 muscles on all four characters, on three screen sizes | the right list opens every time, and at least 99% of the muscle shows above the sheet |
| 280 taps on muscles: whole body, close-up and David on a sideways phone | each tap picks the right muscle |
| Biceps on Body | 3 main exercises, then 10 under Also works biceps |
| Biceps with Dumbbells | 1 main and 4 also works |
| Biceps with Dip station | the no-match message |
| No filters | all 69 |
| Search "curl" | 9, or 6 with Biceps |
| **Show all exercises** | clears the search and both filters |
| Back | keeps the search, the filters and the place in the list |
| **How to do it** | opens and closes for all 69 in the Exercises tab, and does not show on Body |
| All 69 cards at 375 and 430 px | text, steps, mistake, muscles and pictures are there, and nothing is cut off |
| Catalog, app data and tips | the same 69 IDs, none missing |
| Side neck hold, Farmer's walk, Heel-to-toe walk and Plank | one still each |
| The other 65 | two pictures that take turns, or side by side with Reduce Motion |
| Hammer curl video | each character plays its own |
| A video that is missing or does not load | Hercules's video plays, or the pictures show |
| Plain Body view | looks the same as before this stage on all four characters |

Outer quads shows the Quads exercises. Brachialis has Hammer curl and Cross-body hammer curl as main exercises. Hanging leg raise is first for Hip flexors, and Push-up for Serratus anterior. Heel-to-toe walk is a main exercise at 40%.

## Choices to check with Ben

- Names over nine letters, such as Brachialis, use smaller letters so that they fit beside the switch.
- The bottom sheet covers 57% of the screen. The character list has two columns while the sheet is open, so it stays above the sheet.
- The video box is gray like the videos. The picture box is light blue like the pictures.
- A tap on a video pauses it.

## For the next stages

- **Plan tab (App 04):** use `ExerciseCard` with `tips`, and `ExerciseList` for rows. Neither has any plan or saving code.
- **Week (App 04):** the switch works, but Week always shows an empty body and "Nothing checked off yet". The saved scores must fill it.
- **The viewer** has a new `focusOn()`. It zooms to a muscle and keeps it above the sheet. Pass `null` to show the whole body again. `_shared/body/BodyViewer.js` and its copy in `app/src/body/` must stay the same.
- **Videos:** the app reads `clips/clips.json` once. A new video needs only its files and its line in that list. The gray of the box is `#e3e7e9`, measured from the Hammer curl videos.
- **Offline (App 06):** the pictures, the clip list and the videos are not saved for offline use yet.
- **On a sideways phone** the whole app is turned. For sizes inside the app, use `offsetTop` and `%`, not the window size.
