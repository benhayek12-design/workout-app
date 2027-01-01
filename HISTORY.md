# History: what was done, and when

One job: the longer reports about finished work, for looking something up. What is true now is in [START-HERE](START-HERE.md#where-we-are-now). The reports about the elbows and the hips are in [the history of the body moves](animations/stages/01_character/moves/history.md) and in [the joint check](animations/stages/01_character/joint-check.md).

## The app

**App 01, Body tab.** **Passed** on December 28, 2026. Ben tested it on his iPhone and it works. The names are David, Hercules, Luna and Athena, and the app stays upright on a sideways phone.

**App 02, exercise screens.** **Passed** on December 31, 2026. You tested the live app on your iPhone: "Yes, it passed". The tests on GitHub passed. [See the pictures and the tests](stages/02_exercise-cards/output/check.md). After your first iPhone test you asked for three changes. **How to do it** stays open and the video has a pause button. Both are in the live app and you tested them on December 29, 2026. You picked Snow as the video background. Codex added the rounded elbow point you asked for. Claude checked it, and [the elbows look real now](animations/stages/01_character/elbow-real-compare.jpg). Codex smoothed the skin beside the elbow points and spread the turn along the forearms. Claude checked that too, and [it passed](animations/stages/01_character/elbow-fixes-done.jpg). You approved the four new Hammer curl poses on December 29, 2026: "Approve all four". All four are filmed again on Snow, and Codex checked the videos: no fault. You approved the four videos on December 30, 2026: "Approve all four". They have a Snow box around them ([picture](stages/02_exercise-cards/references/hammer-curl-snow-in-app.jpg)). **They are in the live app since December 30, 2026:** you said "Yes, publish". Claude tested the live app in a browser and it works.

**Quiz tab, temporary.** **In the live app since December 29, 2026.** You asked to publish it so that you can give [the link](https://benhayek12-design.github.io/workout-app/) to people. It has 8 questions to tap, 4 short ones to write and a box for notes. People send you their answers from their own phone by Messages or email. You sent the answers to yourself on December 30, 2026, and it looks good. [How it works and how to remove it](_shared/product.md#quiz-tab-temporary). [What was tested](stages/02_exercise-cards/output/check.md#the-temporary-quiz-tab).

**The live app is up to date.** Ben said yes to the exercise screens and the Hammer curl videos, and they went on `main` on December 28, 2026. The new Hammer curl videos and the words of four deadlift cards followed on December 30, 2026. `main` got the new names and the sideways fix on December 28, 2026. The **Review** button is gone too, because it was only for testing.

## The videos and the bodies

**Finished:** Hammer curl. The live app has the new four videos, on Snow and with the new elbows, since December 30, 2026. **Briefs:** 15 more are approved. Ben approved the first ten. Another AI approved the five deadlifts, because Ben chose [a checklist](animations/stages/02_brief/ai-check.md) for that on December 28, 2026.

**Elbows.** Codex changed how the skin bends in [the renderer](animations/_tools/elbows.py) and made large previews for David, Hercules, Luna and Athena in Hammer curl, Cross-body hammer curl, Barbell curl, Reverse curl, Lateral raise and Overhead extension. The rigs, motion files and videos are unchanged. Claude [checked the shape](animations/stages/01_character/joint-check.md) and spotted sliding marble veins. Codex fixed the texture mapping. The highest median slide across both arms on all four characters was under 0.001 cm. The elbow shape stayed the same. Codex remade all 24 large previews and all six form checks passed. Claude checked the correction and the new poses. Ben then spotted the missing [elbow point](animations/stages/01_character/moves/history.md#the-elbow-has-no-bone-point). Codex added a rounded tip that turns with the forearm, following [Blender Studio’s approach to adjusting a bent elbow](https://studio.blender.org/blog/rig-with-shape-keys-like-never-before/). The inside fold and relaxed arms stayed the same. Codex checked both arms from four angles, remade all 24 large previews and repeated the six form checks. All six passed. Claude [checked the new shape and pictures](animations/stages/01_character/moves/history.md#the-new-elbow-point-checked-by-claude-on-december-29-2026). The elbow point is right. Claude found thin slits beside the elbow points and waves in the barbell curl. Codex smoothed the slits on Luna and Athena, spread the turn from elbow to wrist on all four characters and corrected two small crossings near Luna’s left wrist. The elbow point stayed rounded. Codex remade the 24 large previews and all six form checks passed. Claude [checked both fixes and the new pictures](animations/stages/01_character/moves/history.md#fixes-1-and-2-checked-again-by-claude-on-december-29-2026). The four curls and the lateral raise pass for all four characters.

Codex fixed the hips and shorts on David and Hercules in the [renderer](animations/_tools/hips.py). Codex found no hip crossings in five seated positions and 21 positions in the squat example. The five standing exercises stayed the same. Only the two overhead extension pictures changed. The form check passed. Claude [checked the hips and the new pictures](animations/stages/01_character/joint-check.md#hips-and-shorts-checked-by-claude-on-december-30-2026) on December 30, 2026. **Seated passes for both, so the overhead extension is ready for Ben to look at.** The squat needs two more fixes for both: a step in the belly at the bottom and a kick at the start. The knees and the other characters’ squat hips still need work too, before leg exercises. [What is done and what we learned](animations/stages/03_animate/notes/CONTEXT.md).

The other ten are not posed yet: Dumbbell shrug, Barbell shrug, Goblet squat, Barbell squat, Front squat, Romanian deadlift, Barbell Romanian deadlift, Straight-leg deadlift, Dumbbell deadlift and Barbell deadlift. Only Ben approves poses and videos. **Next:** see [Open work](START-HERE.md#open-work). The new words of the four deadlift cards are in the live app since December 30, 2026.

**December 31, 2026.** Ben looked at the Overhead extension in the dashboard and said no for all four characters: "skin looks twisted and back shots reveal the arm that looks mangles". The arm above the head is now a [body move](animations/stages/01_character/moves/arm-overhead.md) that needs a repair.

## The manager and the checks

**Checks and approvals.** **New on December 29, 2026.** Codex checks what Claude makes, and Claude checks what Codex makes. Since December 31, 2026 both make things. Your approvals now belong to the exact picture or video that you saw, and the scripts refuse to film or install anything without them. [The rules](AGENTS.md#checks-and-approvals). This is Phase 1 of the manager plan.

**The dashboard and the pilot.** **The dashboard is ready (Phase 3).** Double-click `dashboard.cmd` in the main folder. You see what waits for you, the jobs, the poses, the videos and the history, and you can approve or ask for a change with a button. It works only on this computer. The page on GitHub stays read-only. [How it works](_manager/dashboard.md). **Both AIs passed the pilot (Phase 5) on December 31, 2026, and are switched off again.** They checked and corrected four deadlift briefs. Codex writes and Claude only checks. Each has its own limits for the plan, the day and the time. More real work starts only with your yes. [The limits](_manager/workers.md). The step that saves the checks is repaired since December 31, 2026.

**First tests of the real AIs, December 30, 2026.** Codex 0.167 checked a brief in a copy of the project with `gpt-6.3-astra` on High. It took 56 seconds and about 66,000 tokens. A second check was stopped in the middle, and nothing kept running. On the same day, Claude Code 2.1.356 checked the same brief with `claude-opus-5-6` on High. It took 59 seconds and about 105,000 tokens, most of them from the cache. It read every file and saw both pictures. Another check was stopped in the middle, and nothing kept running.

**The pilot, December 30 and 31, 2026.** Ben said yes to four deadlift briefs. Codex corrected Barbell deadlift, and Claude checked it twice, because its first check found old app steps. Codex checked the other three. The chat corrected those, because Claude wrote them. All four passed. A changed brief lost its approval and got it back only after a pass.

**The step that saves the checks, December 31, 2026.** Two finished checks of the pilot said that they could not be saved. Windows refuses to overwrite a file while Git reads it. `when_free` in [records.py](_tools/records.py) now waits a moment and tries again, as SQLite and Git for Windows do. Codex (`gpt-6.3-astra` on High) checked the repair nine times. Its last check found nothing more in it. Every fault got a test that failed before its repair.

## The animation plan

**Approved on December 31, 2026.** You said: "I approve the plan, start the tidy-up". [The plan](animations/quality-plan/plan-for-ben.md) has seven steps. Only step A, the tidy-up, is open. Codex checked the plan three times, and Claude corrected what it found. [What changed](animations/quality-plan/plan-for-ben.md#what-changed-after-codex-checked-it). The four 3D bodies have a private copy since December 31, 2026, in the place that you picked. Every later step, every push and every installation still gets its own question. On the same day you said about the rest: "Can you finish the new plan implementation".

**The night to January 1, 2027.** You slept and said yes to both AIs for the exams, one test run and the checks. What came out:

- **The checks of steps B and C.** Codex found faults in the film room, the job list and the exams. Claude corrected them, and they passed. [The list](animations/quality-plan/check.md#check-of-steps-b-and-c).
- **The exams.** Both AIs passed both. [The results](_manager/exam/results.md).
- **The whole line.** The Hammer curl went from the brief to four checked videos in a private copy. The new videos are 99.8 % alike to the live ones. [The report](_manager/exam/whole-line.md).
- **Exercise 70.** A pretend exercise went through a private copy, and no folder had to change.
- **The office.** The dashboard has a page that shows who works on what.
- **Two new poses.** The Barbell curl and the Lateral raise are filmed again on the repaired bodies.
- **Three new briefs:** Barbell row, Incline curl and Rope pushdown. Codex checked them.
- **Too many starts.** Codex had 28 starts, and the limit is 20. The manager counted 16. Claude had started 12 more checks without the manager, and noticed it at 05:30. Then it switched both AIs off.

**50 starts a day, January 1, 2027.** You said: "yes, raise both to 50 starts a day and add some gaurdrails if its having trouble with one job or problem over and over again". A start of ChatGPT takes about 0.1% of its week. [The limits](_manager/workers.md#switch-one-on) now also stop work that fails again and again. Later that day you changed one rule: "when a job fails three times, only that job stops. All other jobs go on, and only jobs that need the stopped one wait." Before, three stopped jobs in a row stopped all workers. On the same day ChatGPT checked the last four things of that night, and all four passed: the whole line, the exam fix, and the new poses of the Barbell curl and the Lateral raise.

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
