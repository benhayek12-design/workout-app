fail: Ben has to test the open steps and the pause button on his iPhone, and pick the video background

# App 02 handoff

The exercise screens are built. They work in a browser on Ben's computer. December 28, 2026.

## Pictures of each screen

- [Body tab](../references/body-tab.jpg): the body, the list for a muscle, an open exercise and Week.
- [Exercises tab](../references/exercises-tab.jpg): the list, both filter sheets and both filters on.
- [Search and card](../references/search-and-card.jpg): search, no match, an exercise and **How to do it**.
- [The four characters](../references/characters.jpg), each with its own Hammer curl video.
- [The pause button and the open steps](../references/pause-and-steps.jpg), added after Ben's first test. The pictures above are older and still show the **Show** button.
- The background choices for the videos: [nine blacks, grays and whites](../references/video-backgrounds-black-gray-white.jpg) are open, with the original dark equipment. Ben asked for them after [ten neutral colors](../references/video-backgrounds-neutral-ten.jpg) and [five earlier neutral ones](../references/video-backgrounds-neutral.jpg). Ben wants it neutral, nice and elegant, not multi colored, with the person and the equipment easy to see. He does not want a lighter spot in the middle. He asked for neutral colors after [six rich ones](../references/video-backgrounds-rich.jpg). He turned down gold equipment with [very dark colors](../references/video-backgrounds-luxury.jpg), so the dark equipment stays. He also turned down [these four](../references/video-backgrounds-modern.jpg), which look like an old rug to him. The [first five](../references/video-backgrounds.jpg) came before that.
- [A small phone](../references/small-phone.jpg), and the still pictures with Reduce Motion on.

## Still open

| Check | State |
|---|---|
| Ben's first iPhone test, December 28, 2026 | the [live app](https://benhayek12-design.github.io/workout-app/) works. He asked for the three changes below |
| **How to do it** always open | in the live app since December 28, 2026. Ben has to test it on his iPhone |
| A pause button beside the character. A tap on the video does nothing | in the live app since December 28, 2026. Ben has to test it on his iPhone |
| A video background that is not so close to the gray of the character | Ben has to pick a color. Then the four Hammer curl videos get it, and he has to approve them again |

## What was tested

`npm test` and `npm run build` passed [on GitHub](https://github.com/benhayek12-design/workout-app/actions/runs/52410172211) for commit `65f3987` on the working branch.

With Ben's yes, the same app went on `main` in [this commit](https://github.com/benhayek12-design/workout-app/commit/9cf4135f8425f5677913ce10a62c122bdc8a17c2). The live app was then tested in Edge: a tap on the chest, all four characters, the search, all 69 cards and the Hammer curl video work. All 144 picture, video and page files match.

The open steps and the pause button passed [on GitHub](https://github.com/benhayek12-design/workout-app/actions/runs/52433179376) for commit `2e1209c`. With Ben's yes they went on `main` as `375bdf0`. The live app was tested again: all 69 cards, the pause button at 375, 390 and 430 px, all four characters and the search work.

For the other tests, the app ran in Microsoft Edge without a window, at iPhone sizes.

| Test | Result |
|---|---|
| `npm test` on GitHub, 103 tests in 8 files | pass |
| `npm run build` on GitHub | pass |
| The picture check of each statue in Chrome, on GitHub | pass |
| All 28 muscles on all four characters, on three screen sizes | the right list opens every time, and at least 99% of the muscle shows above the sheet |
| 280 taps on muscles: whole body, close-up and David on a sideways phone | each tap picks the right muscle |
| Biceps on Body | 3 main exercises, then 10 under Also works biceps |
| Biceps with Dumbbells | 1 main and 4 also works |
| Biceps with Dip station | the no-match message |
| No filters | all 69 |
| Search "curl" | 9, or 6 with Biceps |
| **Show all exercises** | clears the search and both filters |
| Back | keeps the search, the filters and the place in the list |
| **How to do it** | always open for all 69 in the Exercises tab, and does not show on Body |
| All 69 cards at 375 and 430 px | text, steps, mistake, muscles and pictures are there, and nothing is cut off |
| Catalog, app data and tips | the same 69 IDs, none missing |
| Side neck hold, Farmer's walk, Heel-to-toe walk and Plank | one still each |
| The other 65 | two pictures that take turns, or side by side with Reduce Motion |
| Hammer curl video | each character plays its own |
| The pause button | pauses and plays, and sits beside the video at 375, 390 and 430 px. A tap on the character does nothing. With Reduce Motion there is no video and no button |
| A video that is missing or does not load | Hercules's video plays, or the pictures show |
| Plain Body view | looks the same as before this stage on all four characters |

Outer quads shows the Quads exercises. Brachialis has Hammer curl and Cross-body hammer curl as main exercises. Hanging leg raise is first for Hip flexors, and Push-up for Serratus anterior. Heel-to-toe walk is a main exercise at 40%.

## Choices to check with Ben

- Names over nine letters, such as Brachialis, use smaller letters so that they fit beside the switch.
- The bottom sheet covers 57% of the screen. The character list has two columns while the sheet is open, so it stays above the sheet.
- The picture box is light blue like the pictures.

## For the next stages

- **Plan tab (App 04):** use `ExerciseCard` with `tips`, and `ExerciseList` for rows. Neither has any plan or saving code.
- **Week (App 04):** the switch works, but Week always shows an empty body and "Nothing checked off yet". The saved scores must fill it.
- **The viewer** has a new `focusOn()`. It zooms to a muscle and keeps it above the sheet. Pass `null` to show the whole body again. `_shared/body/BodyViewer.js` and its copy in `app/src/body/` must stay the same.
- **Videos:** the app reads `clips/clips.json` once. A new video needs only its files and its line in that list. The box behind a video must have the same color as the video. It is `#e3e7e9` now, in `ExerciseCard.css`. The videos get their color from `background` in `animations/_shared/settings.json`. Change both together. See [how to change the background](../../../animations/stages/04_render/CONTEXT.md#change-the-background-later).
- **Offline (App 06):** the pictures, the clip list and the videos are not saved for offline use yet.
- **On a sideways phone** the whole app is turned. For sizes inside the app, use `offsetTop` and `%`, not the window size.
