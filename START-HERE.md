# Start here - how to use this folder (for Ben)

[Open the iPhone review build in Safari](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/) to test the latest uploaded draft. Anyone with the link can open it without signing in. If you see “You don’t have access to this portal”, close the old preview and use this link. Save it as your review bookmark.

[Open the approved release](https://benhayek12-design.github.io/workout-app/) for the version on `main`. The two sites remember your character separately. In the review build, choose **David**, **Hercules**, **Luna** or **Athena**. Older builds call Hercules **Muscle**, Luna **Skinny Strong Girl** and Athena **Muscular Female**. App 01 is open for iPhone review. Exercise content and animation preparation are underway. The Exercises screen is still to come.

## Where we are now

Last updated December 28, 2026.

| Part | State |
|---|---|
| App 01, Body tab | Built. Ben tested it on his iPhone and it was good. He chose the names David, Hercules, Luna and Athena, and phones stay upright. The upright change is not on his iPhone yet, so this stage is still open. |
| Exercise cards | All 69 are written, checked and approved, with no open questions. |
| App data | All 69 exercises have muscle numbers, card text and pictures. No screen shows them yet. |
| App 02, exercise screens | Not started. Needs App 01 to pass. |
| App 03, scoring and saving | Not started. Needs App 01 to pass. |
| Animations | No videos yet. Ben approved the Hammer curl pose. It still needs a checked form sheet before filming. |

**The live app is behind.** `main` still has the old names Skinny Strong Girl and Muscular Female, and the app still flips there. Everything newer is on the working branch only.

## Start a new chat

Copy one of these. Use a new chat for each one.

### 1. Finish the Body tab

Does the last iPhone check and closes App 01.

> Work in my workout-app folder, on the branch claude/amazing-darwin-zn55hn. Read AGENTS.md and "Where we are now" in START-HERE.md first. Task: finish App 01, the Body tab. The last open check is that the app stays upright when I turn my iPhone sideways. Read stages/01_body-tab/output/check.md. Tell me what would change in the live app, ask if you may put it on main, then give me the link and tell me what to test. When I say it works, write the pass. Use simple English. Ask me before you push, and never touch main without my clear yes.

### 2. Build the exercise screens

Do this after App 01 passes.

> Work in my workout-app folder, on the branch claude/amazing-darwin-zn55hn. Read AGENTS.md and "Where we are now" in START-HERE.md first. Task: do App 02, the exercise screens. Read stages/02_exercise-cards/CONTEXT.md and follow it. The text and pictures of all 69 exercises are ready in the app data. Show me a picture of each screen before you call it done, then stop so I can test it. Use simple English. Ask me before you push, and never touch main without my clear yes.

### 3. Start the animations

Can run at the same time as the app work.

> Work in my workout-app folder, on the branch claude/amazing-darwin-zn55hn. Read AGENTS.md and "Where we are now" in START-HERE.md first. Task: start the animations with Hammer curl, exercise 10. I already approved its pose. Read exercise-cards/AGENTS.md, then do exercise-cards/stages/05-animations/CONTEXT.md for it: write the form sheet, and have another AI check it. Then compare the approved pose with the sheet. Tell me what must be installed before you can make the video, and ask before you install anything. Stop before you film. Use simple English. Ask me before you push, and never touch main without my clear yes.

### 4. Build the scoring and saving

Do this after App 01 passes. It can run at the same time as App 02.

> Work in my workout-app folder, on the branch claude/amazing-darwin-zn55hn. Read AGENTS.md and "Where we are now" in START-HERE.md first. Task: do App 03, scoring and saving. Read stages/03_scoring-and-storage/CONTEXT.md and follow it. Do not touch the files of App 02. Stop at its check and tell me what you tested. Use simple English. Ask me before you push, and never touch main without my clear yes.

## Choose the work you want to do

- [Open the tracker](https://benhayek12-design.github.io/workout-app/progress.html#overview) to see the six app stages and the 69 exercises. For local progress, ask for “read-only status across all three ICMs”.
- For a screen or a feature, start with the [app stages](CONTEXT.md#app-stages).
- For an exercise, start with [card research and review](exercise-cards/AGENTS.md). For example, ask for “exercise 69” to prepare Straight-leg deadlift.
- For movement, start with the [animation guide](animations/AGENTS.md). Review the brief, then the four previews, then the videos. Each approval covers only what you reviewed.

## Test the Body tab

1. Tap the [person icon at the bottom left](stages/01_body-tab/references/character-picker.png). A checkmark shows the current character. Tap a name to switch or tap outside to close the list. Turn your phone sideways. The app should not flip, and taps should still pick the right muscle.
2. Drag left and right to rotate, then try **Front** and **Back**. Vertical swipes should leave the statue upright.
3. Tap the chest, lats, quads and calves on each statue. Check the name, the angle and the red outline. Try the edges where the shoulders meet the upper arms and where the shins meet the calves. The middle of the shorts should stay clear. Switch characters and check that the same muscle remains selected.
4. To report a highlight issue, take a screenshot on the Body tab. Note the statue and muscle. **Review** hides the red so you can inspect the stone and draw corrections. Save each marked angle as a PNG before reloading. Attach your screenshots or PNGs to the chat.

For Hercules’ jaw, open **Review** and turn to **344°**. For Athena’s top and shorts, select **Back** before opening **Review**. The [release notes](stages/01_body-tab/output/check.md) link to matching views of the characters and highlights.

## After Stage 01 passes

1. Open this whole folder in the tool.
2. Ask the tool to **read AGENTS.md, do stage 02 and stop**. Use the number of the next stage.
3. Test the branch on your iPhone. GitHub Pages updates when an approved change reaches `main`.
4. When it works, confirm that Stage 02 passed and ask the tool to write the check file.
5. Move to the next stage. You can use a different AI each time, because everything it needs is in the folder.

## With a chat-only AI (no folder access)

Upload `AGENTS.md`, the stage's `CONTEXT.md`, every file listed under its Inputs, and a zip of `app/`. Ask for complete files back, then put them in `app/` yourself. A folder tool is much easier.

## Two AIs at the same time

Only stages 02 and 03 can overlap. Give each AI its own copy of the folder. When both pass, ask one AI to merge them into one `app/`.

## What is here

- `blueprint.pdf`: the full plan with drawings, for you to read. It is a copy from December 23, 2026, and some of it has changed. A note on page 1 says so, and the full list is below. The AIs use `_shared/`, which is up to date.
- `_shared/data/`: the current app data and four plans. [The catalog](exercise-cards/shared/exercises.csv) and the app data both have all 69 exercises.
- `app/public/pictures/`: 134 exercise pictures.

## Changed since the blueprint

Where they differ, `_shared/` is right and `blueprint.pdf` is old.

- **Muscle groups** grew from 21 to 28. Inner forearms, Outer forearms and Upper forearms are separate. Outer quads, Ankles and feet, Brachialis, Hip flexors and Serratus anterior are new. See the [names, IDs and exercises](_shared/characters.md#shared-muscle-data).
- **Exercises** grew from 31 to 68, then to 69 with Straight-leg deadlift. The first seven were Farmer's walk, Reverse wrist curl, Cross-body hammer curl, Reverse curl, Hack squat, Single-leg calf raise and Heel-to-toe walk. The next 30 include deadlifts, barbell lifts, dips, push-ups, lunges and planks. The four plans do not use them yet.
- **Leg exercises:** hack squat, single-leg calf raise and heel-to-toe walk count as leg exercises too.
- **Pictures** include a start and an end picture for 65 exercises. Side neck hold, Farmer's walk, Heel-to-toe walk and Plank have one still each.
- **Muscle percentages** now come from a review Ben supplied. They are estimates. See [percentages.md](_shared/percentages.md).
- **Scoring example:** the exercises and scores changed. Use the one in [scoring.md](_shared/scoring.md). The scoring rule is the same.
- **Body** has one icon for switching between four marble statues and a zoomable review tool. The [character rules](_shared/characters.md) cover each pose, outfit and muscle map.
- **Planned Exercises tab** goes between Body and Plan. It will list all 69 exercises with a search bar and filters for muscle and equipment. On Body, a tapped muscle will open a list of exercises instead of one card with buttons. Both are planned for stage 02. See the [product rules](_shared/product.md#exercises-tab).
- **Form tips** are new: three steps and one common mistake for each exercise, shown on the Exercises and Plan tabs. Use the [card review process](exercise-cards/AGENTS.md) and export approved text only when Ben asks.
- **Build order and folders:** use `CONTEXT.md` and `_shared/tech.md`. The blueprint's steps and folder map are older.

The four plans still have the same exercises and sets, and each one trains all 28 muscles.

## To change something later

Change the file in `_shared/` first, then ask the AI to update the app. For example, full red is `fullRedScore` in `_shared/data/settings.json`.
