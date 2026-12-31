# Start here - how to use this folder (for Ben)

[Open the iPhone review build in Safari](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/) to test the latest uploaded draft. It still has an older build than the live app. Anyone with the link can open it without signing in. If you see “You don’t have access to this portal”, close the old preview and use this link. Save it as your review bookmark.

[Open the approved release](https://benhayek12-design.github.io/workout-app/) for the version on `main`. The two sites remember your character separately. In the review build, choose **David**, **Hercules**, **Luna** or **Athena**. Older builds call Hercules **Muscle**, Luna **Skinny Strong Girl** and Athena **Muscular Female**. App 01 and App 02 have passed.

## Where we are now

Last updated December 31, 2026.

| Part | State |
|---|---|
| App 01, Body tab | **Passed** on December 28, 2026. Ben tested it on his iPhone and it works. The names are David, Hercules, Luna and Athena, and the app stays upright on a sideways phone. |
| Exercise cards | All 69 are written, checked and approved, with no open questions. |
| App data | All 69 exercises have muscle numbers, card text and pictures. The new exercise screens show them all. |
| App 02, exercise screens | **Passed** on December 31, 2026. You tested the live app on your iPhone: "Yes, it passed". The tests on GitHub passed. [See the pictures and the tests](stages/02_exercise-cards/output/check.md). After your first iPhone test you asked for three changes. **How to do it** stays open and the video has a pause button. Both are in the live app and you tested them on December 29, 2026. You picked Snow as the video background. Codex added the rounded elbow point you asked for. Claude checked it, and [the elbows look real now](animations/stages/01_character/elbow-real-compare.jpg). Codex smoothed the skin beside the elbow points and spread the turn along the forearms. Claude checked that too, and [it passed](animations/stages/01_character/elbow-fixes-done.jpg). You approved the four new Hammer curl poses on December 29, 2026: "Approve all four". All four are filmed again on Snow, and Codex checked the videos: no fault. You approved the four videos on December 30, 2026: "Approve all four". They have a Snow box around them ([picture](stages/02_exercise-cards/references/hammer-curl-snow-in-app.jpg)). **They are in the live app since December 30, 2026:** you said "Yes, publish". Claude tested the live app in a browser and it works. |
| Quiz tab, temporary | **In the live app since December 29, 2026.** You asked to publish it so that you can give [the link](https://benhayek12-design.github.io/workout-app/) to people. It has 8 questions to tap, 4 short ones to write and a box for notes. People send you their answers from their own phone by Messages or email. You sent the answers to yourself on December 30, 2026, and it looks good. [How it works and how to remove it](_shared/product.md#quiz-tab-temporary). [What was tested](stages/02_exercise-cards/output/check.md#the-temporary-quiz-tab). |
| App 03, scoring and saving | Not started. Ready to start. |
| Checks and approvals | **New on December 29, 2026.** Codex checks what Claude makes, and Claude checks what Codex makes. Since December 31, 2026 both make things. Your approvals now belong to the exact picture or video that you saw, and the scripts refuse to film or install anything without them. [The rules](AGENTS.md#checks-and-approvals). This is Phase 1 of the manager plan. |
| The manager | **The dashboard is ready (Phase 3).** Double-click `dashboard.cmd` in the main folder. You see what waits for you, the jobs, the poses, the videos and the history, and you can approve or ask for a change with a button. It works only on this computer. The page on GitHub stays read-only. [How it works](_manager/AGENTS.md#the-dashboard). **Both AIs passed the pilot (Phase 5) on December 31, 2026, and are switched off again.** They checked and corrected four deadlift briefs. Codex writes and Claude only checks. Each has its own limits for the plan, the day and the time. More real work starts only with your yes. [The limits](_manager/AGENTS.md#real-ais-phase-4). The step that saves the checks is repaired since December 31, 2026. |
| Animations | **Finished:** Hammer curl. The live app has the new four videos, on Snow and with the new elbows, since December 30, 2026. **Briefs:** 15 more are approved. Ben approved the first ten. Another AI approved the five deadlifts, because Ben chose [a checklist](animations/stages/02_brief/ai-check.md) for that on December 28, 2026. **Elbows.** Codex changed how the skin bends in [the renderer](animations/_tools/elbows.py) and made large previews for David, Hercules, Luna and Athena in Hammer curl, Cross-body hammer curl, Barbell curl, Reverse curl, Lateral raise and Overhead extension. The rigs, motion files and videos are unchanged. Claude [checked the shape](animations/stages/01_character/joint-check.md) and spotted sliding marble veins. Codex fixed the texture mapping. The highest median slide across both arms on all four characters was under 0.001 cm. The elbow shape stayed the same. Codex remade all 24 large previews and all six form checks passed. Claude checked the correction and the new poses. Ben then spotted the missing [elbow point](animations/stages/01_character/joint-check.md#the-elbow-has-no-bone-point). Codex added a rounded tip that turns with the forearm, following [Blender Studio’s approach to adjusting a bent elbow](https://studio.blender.org/blog/rig-with-shape-keys-like-never-before/). The inside fold and relaxed arms stayed the same. Codex checked both arms from four angles, remade all 24 large previews and repeated the six form checks. All six passed. Claude [checked the new shape and pictures](animations/stages/01_character/joint-check.md#the-new-elbow-point-checked-by-claude-on-december-29-2026). The elbow point is right. Claude found thin slits beside the elbow points and waves in the barbell curl. Codex smoothed the slits on Luna and Athena, spread the turn from elbow to wrist on all four characters and corrected two small crossings near Luna’s left wrist. The elbow point stayed rounded. Codex remade the 24 large previews and all six form checks passed. Claude [checked both fixes and the new pictures](animations/stages/01_character/joint-check.md#fixes-1-and-2-checked-again-by-claude-on-december-29-2026). The four curls and the lateral raise pass for all four characters. Codex fixed the hips and shorts on David and Hercules in the [renderer](animations/_tools/hips.py). Codex found no hip crossings in five seated positions and 21 positions in the squat example. The five standing exercises stayed the same. Only the two overhead extension pictures changed. The form check passed. Claude [checked the hips and the new pictures](animations/stages/01_character/joint-check.md#hips-and-shorts-checked-by-claude-on-december-30-2026) on December 30, 2026. **Seated passes for both, so the overhead extension is ready for Ben to look at.** The squat needs two more fixes for both: a step in the belly at the bottom and a kick at the start. The knees and the other characters’ squat hips still need work too, before leg exercises. [What is done and what we learned](animations/stages/03_animate/output/handoff.md). The other ten are not posed yet: Dumbbell shrug, Barbell shrug, Goblet squat, Barbell squat, Front squat, Romanian deadlift, Barbell Romanian deadlift, Straight-leg deadlift, Dumbbell deadlift and Barbell deadlift. Only Ben approves poses and videos. **Next:** see [Open work](#open-work). The new words of the four deadlift cards are in the live app since December 30, 2026. |
| The animation plan | **Approved on December 31, 2026.** You said: "I approve the plan, start the tidy-up". [The plan](animations/quality-plan/plan-for-ben.md) has seven steps. Only step A, the tidy-up, is open. Codex checked the plan three times, and Claude corrected what it found. [What changed](animations/quality-plan/plan-for-ben.md#what-changed-after-codex-checked-it). The four 3D bodies have a private copy since December 31, 2026, in the place that you picked. Every later step, every push and every installation still gets its own question. |

**The live app is up to date.** Ben said yes to the exercise screens and the Hammer curl videos, and they went on `main` on December 28, 2026. The new Hammer curl videos and the words of four deadlift cards followed on December 30, 2026. `main` got the new names and the sideways fix on December 28, 2026. The **Review** button is gone too, because it was only for testing.

## Start a new chat

Open a new chat in this folder, in Claude or in Codex. Type **continue**. You do not have to paste anything. The chat reads [AGENTS.md](AGENTS.md) by itself, and then this list.

### Open work

Each job says whose turn it is. The top job comes first.

| Job | Next | State | Read first | Done when |
|---|---|---|---|---|
| **Plan A1 and A4. One last short check.** In its third check Codex found seven small things. Claude corrected six with Codex's own words. For the seventh, `--check` in [backup.py](_tools/backup.py) now looks at every copy. Ben's rule stops the rounds after three, so look only at these seven. Report only | Codex | ready to check | [The end of the check page](animations/quality-plan/check.md#third-check) | the first line of that page says `pass`, or Ben knows what is left |
| **Plan A2. Save the open files.** After Ben's answers on the five poses, in this order: 1. the save step and the manager, 2. the four deadlift briefs with their checks and handovers, 3. the plan and the backup script, 4. the five poses with his answers, the tracker and `progress.html`. Then bring in ChatGPT's commit `cc7d299` from GitHub. It conflicts in two places of this page: keep our rows and leave its job 9 out, because the plan replaced it. Leave `workout-app-claude-code-plan.md` out, it is Ben's own file | Claude | waits for Ben: the five poses. The save step (A3) is finished. A scan on December 31, 2026 found nothing private in these files | [Checks and approvals](AGENTS.md#checks-and-approvals) | a fresh count finds no unsaved work of the project, and all tests pass. Then ask Ben for the push. Never push `poses-waiting-for-ben` |
| **1. Hips in the squat, David and Hercules.** Remove the step in the belly (fix 4) and the kick at the start (fix 5). Make the square corner of Hercules' buttocks softer. The only code to change is `animations/_tools/hips.py` | Codex | after job 7 b has filmed all the poses that Ben approved. So each video fits the pose that he saw | [The check with the causes and ideas](animations/stages/01_character/joint-check.md#hips-and-shorts-checked-by-claude-on-december-30-2026) | [this list](animations/stages/01_character/joint-check.md#the-squat-is-done-when) is true. The overhead extension stays as good as now. If its pictures change, make them again with the form check. Then Claude checks |
| **2. Pose the Dumbbell shrug and the Barbell shrug.** The legs stay straight, so they do not need job 1 | Claude: Dumbbell shrug. Codex: Barbell shrug | waits for step D of [the plan](animations/quality-plan/plan-for-ben.md). They are its first real test | [Animation rules](animations/AGENTS.md), [pose guide](animations/stages/03_animate/CONTEXT.md), [notes for posing](animations/stages/02_brief/notes-for-posing.md), [what we learned](animations/stages/03_animate/output/handoff.md) | all four characters have large previews and the form check passes. Then the other company checks, then Ben looks. No video before his yes |
| **3. The hips of Luna and Athena in the squat, then the knees of all four.** They fold too sharply | Codex: the hips. Both: the first knee, in separate copies. The one that Ben picks: the other knees | after job 1 and step C of [the plan](animations/quality-plan/plan-for-ben.md#20-the-jobs-that-build-it) | [The joint check](animations/stages/01_character/joint-check.md) | they look like real people at 50, 75 and 100%. Then the other company checks |
| **4. Pose the other eight:** three squats and five deadlifts. Their briefs are approved | Codex | after step D of the plan, and after jobs 1 and 3 | the same as job 2 | the same as job 2 |
| **5. App 03, scoring and saving.** Do not touch the files of App 02 | Codex | open | [The stage](stages/03_scoring-and-storage/CONTEXT.md) | its check. The tests need GitHub, so ask Ben for a push. Then Claude checks |
| **6. More briefs.** The Incline curl needs its form sheet first. The next new one is Barbell row (`barbell-row`) | Codex | open | [Form sheets](exercise-cards/stages/05-animations/CONTEXT.md), then [briefs](animations/stages/02_brief/CONTEXT.md) | first the form sheet is written and checked. Then the brief is written or refreshed, and checked too. Claude checks both |
| **7. Finish the work of the App 02 chat.** Ben wants the manager to give this to a new chat when it is ready. **a)** After Ben's yes: put the working branch on `main`, check the live app, let him test it on his iPhone and close App 02. **b)** After his answers on the five poses: first plan A2 above, then film the approved ones on Snow, and bring the videos through both checks and his yes into the app. **c)** Check what Codex made in jobs 1 to 3 | Claude | **a)** is done: App 02 passed on December 31, 2026. **b)** waits for Ben: he said "not yet for the poses". **c)** waits for Codex. The chat "Continue with job 7" has this job | [App 02 check](stages/02_exercise-cards/output/check.md), [joint check](animations/stages/01_character/joint-check.md), [pose handoff](animations/stages/03_animate/output/handoff.md), [filming](animations/stages/04_render/CONTEXT.md) | App 02 starts with `pass`, and the approved poses have their videos in the app |
| **8. The manager** | Claude | The pilot (Phase 5) and the repair of the [save step](_manager/AGENTS.md#real-ais-phase-4) are done. New work on the manager waits for step B of [the plan](animations/quality-plan/plan-for-ben.md#20-the-jobs-that-build-it). **Small job, open:** the brief of Romanian deadlift still has the app's old steps. Refresh it, correct what it says about the app, and have the other AI check it. The brief of Incline curl has the same fault, but it waits for its form sheet in job 6 | [The manager](_manager/AGENTS.md) and its row above | see there |

**Waiting for Ben.** A chat never does these by itself:

- **Five poses to look at:** Cross-body hammer curl, Barbell curl, Reverse curl, Lateral raise and Overhead extension. Double-click `dashboard.cmd` and open Approvals, or open `progress.html` in this folder and press **Review poses one by one**. Do it on this computer, because GitHub still shows the old pictures. Ben wants poses on GitHub only after he looked. **For the chats:** leave the changed files of these five poses, `exercise-cards/tracker.json` and `progress.html` out of every commit and push until he answered. A copy is in the local branch `poses-waiting-for-ben`. Never push that branch.

### How a chat uses the list

1. Run `git status`. Take the first job where **Next** names your company and the state is `ready to check`, `needs a fix` or `open`. ChatGPT is Codex. If Ben names a job, take that one.
2. Write `working: Codex, December 31, 14:00` in **State** before you start, with your own name and time. Skip a job that another chat works on. Two chats never change the same file. This page is the exception: change only your own row, right after you read it again. If a mark is older than a day, ask Ben.
3. When you made something, put the other company in **Next** and `ready to check` in **State**. In the notes of that job write which files changed, what you tested and what you are not sure about. That is the check request. Do not give Ben a text to copy.
4. A checker changes no work. The notes, the review record and this list are not part of the work, so you may write there. When you checked something, record it with the official tool and write the faults in the same notes. Put the maker back in **Next** when it needs a fix, or move the job to **Waiting for Ben** when it passed and he has to look. The [rules for checks](AGENTS.md#checks-and-approvals) stay the same.
5. When a job is finished, take it out of the list and update [where we are now](#where-we-are-now). Add new jobs that you found.
6. Then tell Ben in a few short lines what changed and what waits for him. Do one job, then stop.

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
