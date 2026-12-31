pass

# App 02 handoff

App 02 passed on December 31, 2026. Claude asked Ben if he had tested the live app on his iPhone and if App 02 could be marked as passed. He said: "Yes, it passed". The live app was at commit `656253c` on `main`.

The exercise screens are built. They work in a browser on Ben's computer. December 28, 2026.

## Pictures of each screen

- [Body tab](../references/body-tab.jpg): the body, the list for a muscle, an open exercise and Week.
- [Exercises tab](../references/exercises-tab.jpg): the list, both filter sheets and both filters on.
- [Search and card](../references/search-and-card.jpg): search, no match, an exercise and **How to do it**.
- [The four characters](../references/characters.jpg), each with its own Hammer curl video.
- [The pause button and the open steps](../references/pause-and-steps.jpg), added after Ben's first test. The pictures above are older and still show the **Show** button.
- [The four characters with the Snow background](../references/snow-background.jpg). Ben picked Snow, number 8, on December 29, 2026.
- The background choices for the videos: [nine blacks, grays and whites](../references/video-backgrounds-black-gray-white.jpg), with the original dark equipment. Number 8 won. Ben asked for them after [ten neutral colors](../references/video-backgrounds-neutral-ten.jpg) and [five earlier neutral ones](../references/video-backgrounds-neutral.jpg). Ben wants it neutral, nice and elegant, not multi colored, with the person and the equipment easy to see. He does not want a lighter spot in the middle. He asked for neutral colors after [six rich ones](../references/video-backgrounds-rich.jpg). He turned down gold equipment with [very dark colors](../references/video-backgrounds-luxury.jpg), so the dark equipment stays. He also turned down [these four](../references/video-backgrounds-modern.jpg), which look like an old rug to him. The [first five](../references/video-backgrounds.jpg) came before that.
- [A small phone](../references/small-phone.jpg), and the still pictures with Reduce Motion on.

## What Ben asked for and tested

| Check | State |
|---|---|
| Ben's first iPhone test, December 28, 2026 | the [live app](https://benhayek12-design.github.io/workout-app/) works. He asked for the three changes below |
| **How to do it** always open | in the live app since December 28, 2026. Ben tested it on December 29, 2026, and it is always open |
| A pause button beside the character. A tap on the video does nothing | in the live app since December 28, 2026. Ben tested it on December 29, 2026: "Pause button works" |
| Elbows that do not fold in | Ben saw it on December 29, 2026: "the elbows kind of fold in on each other". It is in the Snow videos and in the live videos. He chose to fix the elbows first. Codex made the fix, and the elbows do not fold in any more. Ben looked at [the front](../references/hammer-curl-new-elbows.jpg) and [the back](../references/hammer-curl-new-elbows-back.jpg) on the same day and did not approve them: "there elbows look like they dont have a point like this image and all humans do". He was right. Codex added the point, and Claude checked it: [the elbows look real now](../../../animations/stages/01_character/elbow-real-compare.jpg). Codex then removed a small slit beside Luna's left elbow, and Claude checked it: [before and now](../../../animations/stages/01_character/elbow-fixes-done.jpg). Ben approved the four Hammer curl poses on December 29, 2026: "Approve all four". They are filmed again, and Codex found no fault in the videos. See the [joint check](../../../animations/stages/01_character/moves/history.md#fixes-1-and-2-checked-again-by-claude-on-december-29-2026) |
| A video background that is not so close to the gray of the character | Ben picked Snow, `#F9F9FA`, and approved it as the background on December 29, 2026: "Approve the snow". The four Hammer curl videos have it. Codex found a stutter in the first version: every third frame showed twice. The coloring tool is fixed, checks this itself now, and the four videos are new. Ben's approval of the first version does not count for them. After the elbow fix all four were filmed again on December 29, 2026. They pass `check_clip.py` and Codex's video check: 157 pictures each, none repeated, a clean loop. Ben approved all four on December 30, 2026: "Approve all four". `add_to_app.py` put them in the app, and `.motion.clip` in `ExerciseCard.css` is now `#f9f9f9`, which is how the videos come out. [The five screens](../references/hammer-curl-snow-in-app.jpg). In the live app since December 30, 2026. Ben's iPhone test passed on December 31, 2026. See [the check](#the-new-videos-in-the-app-december-30-2026) |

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

## The new videos in the app, December 30, 2026

Commit `4551969` on the working branch.

- **What changed:** the four Hammer curl videos with their still pictures, and one color in `ExerciseCard.css`.
- **Maker:** Claude Opus 5.6. **Checker:** Codex, gpt-6.2-sol. **Result: pass.** The first try said `fix`, because Claude's instruction named the wrong way to make the version codes. With the right rule all four codes fit Ben's approval.
- **In a hidden browser on Ben's computer:** each character plays their own video, on Body and in Exercises. A tap on the video does nothing, and the button pauses and plays it. The button stays beside the character on three screen sizes. With Reduce Motion the pictures show instead.
- **The tests of the app:** 102 of 103 pass there. The one that fails belongs to the Quiz tab and is about copying without a share sheet. That code did not change and the test passed on GitHub on December 29, 2026, so the hidden browser is the likely reason. On GitHub `npm test`, `npm run build` and the checks of the four characters in Chrome all passed on December 30, 2026, for commit `f4335d8` ([the run](https://github.com/benhayek12-design/workout-app/actions/runs/52903529301)).
- **Words of four deadlift cards, December 30, 2026:** Ben said "Send them now". `send_to_app.py` put the approved words of Romanian deadlift, Barbell Romanian deadlift, Dumbbell deadlift and Barbell deadlift in `form-tips.json`. Only the feet position, the push and the way down changed. The words passed the checks of their cards before. They have no video yet. They are in the live app since December 30, 2026, in commit `656253c` on `main`. The App 02 chat had asked Ben for one yes for the videos and these words together, and he answered "yes to 2, but not 1 yet". Number 1 was the five poses. The tests on GitHub passed. Claude found the new words in the live app, and the old ones are gone.
- **In the live app, December 30, 2026:** Ben said "Yes, publish". Commit [`b329cd0`](https://github.com/benhayek12-design/workout-app/commit/b329cd0002dac617dc4a50094354901a296f864a) put only the four videos, their still pictures and the background color on `main`. The tests and the release [passed on GitHub](https://github.com/benhayek12-design/workout-app/actions/runs/52904427891). The live files are the same as the approved ones.
- **The live app in a browser at 390 px:** each character plays their own video in Exercises, a tap on the video does nothing, and the button pauses and plays it. All 69 cards show their text, steps, muscles and pictures. On Body, a tap on David's biceps opens Hammer curl with his video. At 375 and 430 px the button stays inside the video box and nothing is cut off. The Quiz tab opens. No errors.
- **Not tested again on the live app:** Reduce Motion. Its code did not change.

![David, Hercules, Luna and Athena on Body, and Athena in Exercises](../references/hammer-curl-snow-in-app.jpg)

## The temporary Quiz tab

Ben asked for it on December 29, 2026. It is not part of App 02, and it does not change this stage's result. [The rules for it](../../../_shared/product.md#quiz-tab-temporary). [A picture of the start and the middle](../references/quiz-tab.jpg).

| Check | State |
|---|---|
| Maker | Claude, claude-opus-5-6 |
| Checker | Codex, gpt-6.2-sol: **pass** for the published version. It could not test on a real iPhone |
| Commit | `1ece677` on the working branch, `eb7c21a` on `main`. Ben asked on December 29, 2026: "push the github so i can give it to people" |
| `npm test` and `npm run build` | [passed on GitHub](https://github.com/benhayek12-design/workout-app/actions/runs/52677603668), 115 tests in 9 files |
| The live app, in a browser at 390 px | pass. All 13 questions show, the answers stay after another tab, and the other tabs still work |
| At 320 px, on Ben's computer | pass. Nothing is cut off, and the answers are kept after a reload |
| At 375 and 430 px, on a sideways phone, with two copies open and when saving fails | pass, on earlier and longer versions of the quiz |
| Send and copy | pass with a stand-in for the share sheet and the clipboard |
| The real share sheet and the keyboard on an iPhone | open. Ben tests it |

Ben cut it down himself. 34 questions were too long, scores from 1 to 5 give no real information, and he does not need to know the favorite character.

**Two small things that stay.** With the app open in two Safari tabs, answers changed in both at almost the same moment can be sent one step old. Codex found this three times, Claude told Ben, and Ben then asked to publish. If the phone could not save an answer, the warning also stays after a later answer is saved.

## Choices to check with Ben

- Names over nine letters, such as Brachialis, use smaller letters so that they fit beside the switch.
- The bottom sheet covers 57% of the screen. The character list has two columns while the sheet is open, so it stays above the sheet.
- The picture box is light blue like the pictures.

## For the next stages

- **Plan tab (App 04):** use `ExerciseCard` with `tips`, and `ExerciseList` for rows. Neither has any plan or saving code.
- **Week (App 04):** the switch works, but Week always shows an empty body and "Nothing checked off yet". The saved scores must fill it.
- **The viewer** has a new `focusOn()`. It zooms to a muscle and keeps it above the sheet. Pass `null` to show the whole body again. `_shared/body/BodyViewer.js` and its copy in `app/src/body/` must stay the same.
- **Videos:** the app reads `clips/clips.json` once. A new video needs only its files and its line in that list. The box behind a video must have the same color as the video. It is `#f9f9f9` now, in `ExerciseCard.css`. The videos get their color from `background` in `animations/_shared/settings.json`. Change both together. See [how to change the background](../../../animations/stages/04_render/CONTEXT.md#change-the-background-later).
- **Offline (App 06):** the pictures, the clip list and the videos are not saved for offline use yet.
- **On a sideways phone** the whole app is turned. For sizes inside the app, use `offsetTop` and `%`, not the window size.
