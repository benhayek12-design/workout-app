# Start here - how to use this folder (for Ben)

[Open the iPhone review build in Safari](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/) to test the latest uploaded draft. It still has an older build than the live app. Anyone with the link can open it without signing in. If you see “You don’t have access to this portal”, close the old preview and use this link. Save it as your review bookmark.

[Open the approved release](https://benhayek12-design.github.io/workout-app/) for the version on `main`. The two sites remember your character separately. In the review build, choose **David**, **Hercules**, **Luna** or **Athena**. Older builds call Hercules **Muscle**, Luna **Skinny Strong Girl** and Athena **Muscular Female**. App 01 has passed. The exercise screens are in the live app and wait for your iPhone test.

## Where we are now

Last updated December 29, 2026.

| Part | State |
|---|---|
| App 01, Body tab | **Passed** on December 28, 2026. Ben tested it on his iPhone and it works. The names are David, Hercules, Luna and Athena, and the app stays upright on a sideways phone. |
| Exercise cards | All 69 are written, checked and approved, with no open questions. |
| App data | All 69 exercises have muscle numbers, card text and pictures. The new exercise screens show them all. |
| App 02, exercise screens | **In the live app, not passed yet.** The tests on GitHub passed. [See the pictures and the tests](stages/02_exercise-cards/output/check.md). You tested it on your iPhone and it works. You asked for three changes. **How to do it** stays open and the video has a pause button. Both are in the live app and wait for your iPhone test. You will pick the video background later. |
| App 03, scoring and saving | Not started. Ready to start. |
| Checks and approvals | **New on December 29, 2026.** Codex checks what Claude makes, and Claude checks what Codex makes. Heavy jobs go to Codex. Your approvals now belong to the exact picture or video that you saw, and the scripts refuse to film or install anything without them. [The rules](AGENTS.md#checks-and-approvals). This is Phase 1 of the manager plan. |
| The manager | **The dashboard is ready (Phase 3).** Double-click `dashboard.cmd` in the main folder. You see what waits for you, the jobs, the poses, the videos and the history, and you can approve or ask for a change with a button. It works only on this computer. The page on GitHub stays read-only. [How it works](_manager/AGENTS.md#the-dashboard). **The connection to Codex is built and tested (Phase 4), but switched off.** It has limits for the plan, the day and the time. On December 30, Codex added checks for unsafe outputs, Git-ignored files and the Windows sandbox. Claude still needs to check the changes and run the sandbox test on this computer. Claude still needs its own program and one sign-in from you. [The limits](_manager/AGENTS.md#real-ais-phase-4). |
| Animations | **Finished:** Hammer curl. Its four videos are in the live app. **Briefs:** 15 more are approved. Ben approved the first ten. Another AI approved the five deadlifts, because Ben chose [a checklist](animations/stages/02_brief/ai-check.md) for that on December 28, 2026. **Poses:** Cross-body hammer curl, Barbell curl, Reverse curl, Lateral raise and Overhead extension are posed for all four characters. Another AI checked them and they passed. Ben has not approved them. [What is done and what we learned](animations/stages/03_animate/output/handoff.md). The other ten are not posed yet: Dumbbell shrug, Barbell shrug, Goblet squat, Barbell squat, Front squat, Romanian deadlift, Barbell Romanian deadlift, Straight-leg deadlift, Dumbbell deadlift and Barbell deadlift. Only Ben approves poses and videos. **Next:** 1. From `animations/`, run `python -I _tools/status.py`. It shows the state of each exercise. 2. Ben looks at the first five poses in [the tracker](progress.html), with **Review poses one by one**. 3. Then pose the other ten with [the pose guide](animations/stages/03_animate/CONTEXT.md). Read [these notes](animations/stages/02_brief/notes-for-posing.md) first. For more briefs, use [the brief guide](animations/stages/02_brief/CONTEXT.md). The next one is Barbell row (`barbell-row`). **Not in the app yet:** four deadlift cards have new words. When Ben says "send to app", run `python tools/send_to_app.py {slug}` from `exercise-cards/` for `romanian-deadlift`, `barbell-romanian-deadlift`, `dumbbell-deadlift` and `barbell-deadlift`. |

**The live app is up to date.** Ben said yes to the exercise screens and the Hammer curl videos, and they went on `main` on December 28, 2026. `main` got the new names and the sideways fix on December 28, 2026. The **Review** button is gone too, because it was only for testing.

## Start a new chat

Copy one of these. Use a new chat for each one.

### 1. Finish the exercise screens

They are in the live app with the open steps and the pause button. Your iPhone test of those two and the video background are left.

> Work in my workout-app folder, on the branch claude/amazing-darwin-zn55hn. Read AGENTS.md and "Where we are now" in START-HERE.md first. Task: finish App 02, the exercise screens. Read stages/02_exercise-cards/output/check.md, then do what is still open there. Fix what I report from my iPhone. Use simple English. Ask me before you push, and never touch main without my clear yes.

### 2. Start the next animations

Hammer curl is finished. Fifteen more briefs are approved: ten by you, and five deadlifts by another AI with a checklist. The poses for the first five are being made. The other ten are not posed yet. This can run at the same time as the app work.

> Work in my workout-app folder, on the branch claude/amazing-darwin-zn55hn. Read AGENTS.md and "Where we are now" in START-HERE.md first. Task: make the poses for the animation briefs that say "status: approved" in animations/stages/02_brief/output. Do not pose a brief that is not approved. Read animations/AGENTS.md and animations/stages/03_animate/CONTEXT.md first. Pose each exercise for all four characters. Then the other company's AI checks the poses, as AGENTS.md says under Checks and approvals. Then stop and show me the pictures. Do not film anything before I approve the poses. Use simple English. Ask me before you push, and never touch main without my clear yes.

### 3. Build the scoring and saving

App 01 has passed, so this can start. App 02 is built, so its files should stay as they are.

> Work in my workout-app folder, on the branch claude/amazing-darwin-zn55hn. Read AGENTS.md and "Where we are now" in START-HERE.md first. Task: do App 03, scoring and saving. Read stages/03_scoring-and-storage/CONTEXT.md and follow it. Do not touch the files of App 02. Stop at its check and tell me what you tested. Use simple English. Ask me before you push, and never touch main without my clear yes.

## Choose the work you want to do

- [Open the tracker](https://benhayek12-design.github.io/workout-app/progress.html#overview) to see the six app stages and the 69 exercises. For local progress, ask for “read-only status across all three ICMs”.
- For a screen or a feature, start with the [app stages](CONTEXT.md#app-stages).
- For an exercise, start with [card research and review](exercise-cards/AGENTS.md). For example, ask for “exercise 69” to prepare Straight-leg deadlift.
- For movement, start with the [animation guide](animations/AGENTS.md). Another AI checks the brief. You review the four previews, then the videos. Each approval covers only what you reviewed.

## Test the Body tab

1. Tap the [person icon at the bottom left](stages/01_body-tab/references/character-picker.png). A checkmark shows the current character. Tap a name to switch or tap outside to close the list. Turn your phone sideways. The app should not flip, and taps should still pick the right muscle.
2. Drag left and right to rotate, all the way around to the back. Vertical swipes should leave the statue upright.
3. Tap the chest, lats, quads and calves on each statue. Check the name, the angle and the red outline. Try the edges where the shoulders meet the upper arms and where the shins meet the calves. The middle of the shorts should stay clear. Switch characters and check that the same muscle remains selected.
4. To report a highlight issue, take a screenshot on the Body tab. Note the statue and muscle, and attach the screenshot to the chat.

The [release notes](stages/01_body-tab/output/check.md) link to matching views of the characters and highlights.

## Test the exercise screens

1. On **Body**, tap a muscle. The body moves closer and a list opens. The red muscle should stay above the list.
2. Tap an exercise. Its muscles turn red, and stronger red means more work. Open **Hammer curl** to see the first video. Pause it with the button beside the character. Try it with each character.
3. Tap the back arrow, then the **X**. The whole body should come back.
4. Open **Exercises**. Search for "curl", then pick a muscle and equipment. Open an exercise. **How to do it** is already open. Go back. Your search and filters should still be there.
5. **Week** is empty for now. It fills in after App 04.

## For each next stage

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
- **Body** has one icon for switching between four marble statues. The [character rules](_shared/characters.md) cover each pose, outfit and muscle map.
- **Exercises tab** is new, between Body and Plan. It lists all 69 exercises with a search bar and filters for muscle and equipment. On Body, a tapped muscle opens a list of exercises instead of one card with buttons. See the [product rules](_shared/product.md#exercises-tab).
- **Form tips** are new: three steps and one common mistake for each exercise, shown on the Exercises and Plan tabs. Use the [card review process](exercise-cards/AGENTS.md) and export approved text only when Ben asks.
- **Build order and folders:** use `CONTEXT.md` and `_shared/tech.md`. The blueprint's steps and folder map are older.

The four plans still have the same exercises and sets, and each one trains all 28 muscles.

## To change something later

Change the file in `_shared/` first, then ask the AI to update the app. For example, full red is `fullRedScore` in `_shared/data/settings.json`.
