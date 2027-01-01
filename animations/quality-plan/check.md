pass

# Check of the animation plan (job Plan A1)

Ben approved [the plan](plan-for-ben.md) on December 31, 2026, with the words "I approve the plan, start the tidy-up". Claude (Opus 5.6) wrote it, so only Codex may check it. Nothing from step B on starts before this check is done.

**Report only.** Do not build anything and do not change the plan. Ben already said yes to the direction. The question is: which mistakes in it would send the next chats the wrong way?

## Read

1. [The project rules](../../AGENTS.md) and [the animation rules](../AGENTS.md)
2. [The plan](plan-for-ben.md), all of it
3. For each statement, the file that proves it. Do not open the `mesh` files, the books or the 3D bodies
4. ChatGPT's plan, for sections 7 and 9. It is only on GitHub until job A2: `git show origin/claude/amazing-darwin-zn55hn:animations/quality-plan/CONTEXT.md`, and the four pages next to it

## Questions

| # | Question | Sections |
|---|---|---|
| 1 | Is every number and every statement about our own files right? | 2 to 5, 9 to 11, 14, 19 |
| 2 | Is the order right? Look for a job that needs something that comes later, and for two jobs that can run at the same time and change the same file | 6, 20 |
| 3 | Does a step break one of our rules, such as private bodies, approvals, publishing, costs or "do not add features"? | all |
| 4 | Is a page or script missing in the last column of the table "What moves"? Would an approval or a check stop counting? | 9 |
| 5 | Is a good idea from ChatGPT's plan lost, or described wrongly? | 7 |
| 6 | Can each job in section 20 really be checked by its "Done when"? | 20 |
| 7 | Is the split between the two AIs fair, and do the sources say what the table says? | 18 |

## What Claude tested, and where it is not sure

- **Tested on a copy:** the bar goal of the Barbell curl, the seat, the squat balance, the five waiting poses at up to 49 moments, the four changed scripts, the picture comparison and the filming time. The copy is deleted, because the bodies were in it.
- **Not sure:** the number of exercises per group in section 6 and per move in section 14. Claude counted them from the exercise list, not from the briefs.
- **Not sure:** if the goal script also works for other contacts than the bar, the seat and the feet.
- **Not sure:** the two comparisons of the AIs that disagree in section 18. Claude wrote about itself there.

## The answer

Write `pass` or `fail: <why>` in the first line of this page. Then, under "Result", one row for each mistake: the section, what is wrong, the file and line that prove it, and how to correct it. The biggest one first. Name your model. Claude corrects the plan after that, and writes here what changed.

## Result

Checked by Codex (`gpt-6.3-astra` on High) on December 31, 2026, in a copy without private files. Its answer, unchanged:

| Number | Section of the plan | What is wrong | Proof (file and line) | How to correct it | before step B or small |
|---|---|---|---|---|---|
| 1 | 9, 11, 12, 20 — C3 and C4 | Ben will approve a moving preview, but today his approval covers only a still PNG and `motion.json`. The moving preview could change without losing his yes. The new script fingerprint alone does not solve this. | `_tools/records.py:169–175,188–194,353–366`, `exercise-cards/tools/make_tracker.py:129–133,228`, `AGENTS.md:67–69` | Include the exact moving preview in the approval and check records. Test that changing it stops filming. Keep unchanged older approvals valid under their old rules. | before step B |
| 2 | 10, 12, 20 — C4 | Nobody makes the passing `form-check.md`. The writer may change only `motion.json`. The checker may change nothing. Today the manager requires the form check **before** it sends the work to the checker. | `animations/quality-plan/plan-for-ben.md:187–194,218–221`, `animations/_tools/check_form.py:52–71`, `_manager/steps.py:204–209`, `_manager/core.py:906–909` | Give the film room the job of preparing the questions and saving the checker's answers. Change the order so the independent check can happen before the final form pass is required. Test a wrong answer and a changed preview. | before step B |
| 3 | 6, 20 — A2, E1 and job 7 | After Ben answers, three jobs can touch the same work. A2 saves the five poses, job 7 films them, and E1 can change the Overhead extension previews. A film could use a different hip repair from the one Ben saw. | `START-HERE.md:36,42,47,52`, `animations/_tools/render_clip.py:893–895,938–940`, `animations/stages/01_character/joint-check.md:287–293` | Save the answers first. Give one chat ownership of the affected previews and checks. Finish filming the approved version before changing it, or wait for the repair and repeat the affected checks and approvals. | before step B |
| 4 | 6, 20 — job order | The detailed job list does not enforce the order Ben approved. B1 can start without A1 or A4. C5 can start before B4. D1 and D2 can start before C7. E2 and E3 can need picture checks before the checkers have passed C6. | `animations/quality-plan/plan-for-ben.md:69–75,120,288–290,346–367`, `animations/quality-plan/check.md:5` | Add the missing waits. Say explicitly which early repair checks use the existing rules. Keep the permission to switch on workers separate from approval of the plan. | before step B |
| 5 | 6, 9, 20 — B3 and E1 | B3 cannot finish until E1 finishes its hip page. B4 waits for B3, and C1 waits for B4. This can stop all of C while E1 is still running, although section 6 says they can run together. B1 can also remove the page that E1 needs. | `animations/quality-plan/plan-for-ben.md:73,170,350–354,364`, `animations/stages/01_character/joint-check.md:308–313` | Move the existing hip facts and test list in B3. Mark the repair open. Let E1 update the result later. Keep its old link working until the handover is complete. | before step B |
| 6 | 6, 9, 11, 20 — the new order of exercises | The manager still chooses exercises from the old batches. No job clearly changes that choice or builds and tests the rule that stops a pose when a required move has failed. A list of moves by itself will not stop a squat. | `_manager/core.py:479–486`, `_manager/steps.py:54–59,168–171`, `animations/CONTEXT.md:23`, `animations/stages/02_brief/CONTEXT.md:6`, `animations/_shared/batches.json:2–9` | Give B3 or C5 the work of connecting the exercise list, the move results and the manager. Test that an eligible shrug starts, a blocked squat waits, and a failed move closes the affected jobs again. | before step B |
| 7 | 9, 12, 20 — keeping old checks | Keeping a file in the same folder does **not** keep its check valid if its contents change. Moving posing notes into approved briefs or adding required moves to them can cancel existing checks. Even Goblet squat has an old approval tied to its exact text. | `_tools/records.py:151–166,188–199,227–238,302–311`, `exercise-cards/stages/04-check/earlier-records.json:172–177`, `animations/stages/02_brief/output/goblet-squat.md:59–61` | Keep new technical notes and move requirements separate from unchanged approved briefs, or list the affected briefs and arrange fresh checks. Compare approval and check results before and after the move. | before step B |
| 8 | 7, 11, 16, 20 — film checks | The two-loop check is promised in section 7 but missing from the jobs. The six views are not enough to prove that the checker saw the whole movement. The current manager also requires the checker to report reading the MP4 itself. | `chatgpt-plan/manager.md:12–13`, `chatgpt-plan/motion.md:19–21`, `exercise-cards/stages/04-check/ai-check.md:16`, `_manager/core.py:1102–1112`, `animations/_tools/check_clip.py:41–46` | Add a job to decode the exact MP4, keep its code and frame numbers, and check both loops at normal and slow speed. Test a cut-off video, a missing middle frame and sheets from an older video. Change the manager's proof of viewing accordingly. | before step B |
| 9 | 20 — C7 | The Hammer curl test can pass without doing any work. The manager skips completed steps and refuses `--again` for poses and films. Its pretend copy contains pretend bodies. | `_manager/core.py:408–412,440–444`, `_manager/pretend.py:227–229`, `animations/stages/03_animate/output/hammer-curl/approved.md:1–8`, `animations/stages/04_render/output/hammer-curl/approved.md:1–8` | Define a private test copy with real read-only bodies and separate outputs. Require proof that every intended step actually ran for all four characters. Define what must match the live clips. Never create a new approval for Ben. | before step B |
| 10 | 10, 12, 20 — D3 | The Barbell shrug needs a one-second hold at the top. The normal timing gives only six hold frames. Changing that to 24 while keeping the normal return and other hold gives 175 frames, over the seven-second limit. The 14 questions do not check the hold. | `animations/stages/02_brief/output/barbell-shrug.md:13,23,26–42`, `animations/_shared/look.md:9`, `animations/_tools/render_clip.py:888–889,942–945`, `animations/_shared/settings.json:10,15`, `animations/_tools/check_clip.py:54–55` | Resolve the timing before D3. Keep Ben's chosen pace and the required hold, and agree on any necessary change to the length rule. Add a measured hold-time check. | before step B |
| 11 | 7, 13, 20 — D1 and the private film room | The promise that movement data cannot open files is not true of the old format that the plan keeps. It accepts a motion file and an equipment model file. | `animations/_shared/motion-format.md:64,78`, `animations/_tools/render_clip.py:527–528,829–835`, `animations/AGENTS.md:37–40` | Give the film room a checked list of allowed fields and assets. Reject worker-supplied file locations. Test that a worker cannot make it open an unapproved file or return private material. Keep trusted older motions working separately. | before step B |
| 12 | 6, 20 — work that already exists | The new list leaves out some unfinished work. The five waiting poses still need filming and installation after approval. Romanian deadlift and Incline curl need corrected briefs. The current Romanian deadlift brief still reports an old app instruction. | `START-HERE.md:41–43`, `animations/stages/02_brief/output/romanian-deadlift.md:13,60`, `_shared/data/form-tips.json:33`, `animations/stages/02_brief/output/incline-curl.md:3,19`, `chatgpt-plan/CONTEXT.md:5` | Give B2 a check that every open job, owner, decision and unfinished part survives the move. Keep the five filming jobs and both brief repairs visible. Refresh and recheck changed briefs. | before step B |
| 13 | 19, 20 — exercise 70 | A new catalog row and the animation files are not enough. The brief script stops without an app entry and tips. The status script requires a batch entry. App tests expect exactly 69 exercises. | `CONTEXT.md:17–24`, `animations/_tools/brief.py:71–77`, `animations/_tools/status.py:46–59`, `app/tests/exercises.test.tsx:63,154,174`, `chatgpt-plan/catalog.md:16` | Restore ChatGPT's intake checklist. Check for duplicates, add the stable ID, approved percentages, sources, pictures, tips and batch entry, sync the app data and update the count tests. Keep Ben's permission for card export and publishing. | before step B |
| 14 | 6, 7, 14, 20 — hips and knees | E2 and E3 can pass without repeating the earlier hip tests on the final combined repair. The plan also misses the known failure when one leg goes forward and the other goes back. Passing a squat does not clear a lunge. | `chatgpt-plan/rig.md:9,13–19`, `animations/stages/01_character/joint-check.md:297–299,308–313`, `animations/_tools/hips.py:145–149` | Repeat the hip, knee, seated and standing comparisons on the combined version. Test both sides and both directions. Give the one-leg case and turned bench contact their own tests before those exercises start. | before step B |
| 15 | 7, 20 — D3, F and G | “Your yes” does not prove that the videos reached the app correctly. The plan loses ChatGPT's checks for switching characters and showing pictures when a clip is missing. Two installation jobs also write the same `clips.json`. | `chatgpt-plan/motion.md:23–25`, `animations/stages/05_add-to-app/CONTEXT.md:12–21`, `animations/_tools/add_to_app.py:33–41`, `animations/_shared/app-card.md:5–8` | Give installation its own job and one owner of `clips.json` at a time. Require the correct four clips, the status and build checks, saved character choice, switching, looping and fallback. Keep publishing separate. | before step B |
| 16 | 9 — What moves | The table misses the pose handoff in three rows. It links to `joint-check.md`, `notes-for-posing.md` and the Open work section. The plan itself links to the old squat checklist. The normal link checker ignores section names. | `animations/stages/03_animate/output/handoff.md:3,21,43`, `animations/quality-plan/plan-for-ben.md:364`, `chatgpt-plan/rig.md:3`, `_tools/links.py:10–12,99–105` | Add those pages to the table. Test the section links separately. Keep a working route to the old reports because saved review history names them. Do not rewrite that history. | before step B |
| 17 | 9, 20 — B1 and B2 | B1 must prove that every card is under 8,000 tokens, but B2 creates the cards. The current manager can also give a worker the whole catalog and several guides. The plan does not say how to count the reading. | `animations/quality-plan/plan-for-ben.md:155,350–351`, `_manager/steps.py:75–93`, `_manager/worker.md:42–47` | Put the card-size test after B2. Name the counting method and what counts. Test real examples of each job, including a form, brief and repair. Check that the smaller reading list still includes every required source. | before step B |
| 18 | 16, 20 — C2, C6 and D1 | “Finds the known faults”, “both AIs pass” and “as good or better” have no complete pass test. There is no rule for a checker that calls every good picture bad. Hammer curl cannot supply limits for every other movement. | `animations/quality-plan/plan-for-ben.md:272,282–290,355,359,361`, `animations/stages/01_character/joint-check.md:251–264,308–313`, `animations/stages/02_brief/notes-for-posing.md:16–17` | List the test cases, expected answers, allowed errors and measurements for each move. Include good pictures, the known missed collisions and the 1.6 mm hip limit. Compare all six exercises on all four bodies and record each result. | before step B |
| 19 | 17, 20 — failure handling | After three rounds the plan allows another attempt instead of always stopping and telling Ben. It also waits too long to require research when something looks wrong. | `animations/quality-plan/plan-for-ben.md:303`, `AGENTS.md:66,98`, `_manager/AGENTS.md:12,51`, `_manager/core.py:762–765` | Research the cause before trying a repair. After three rounds with the same problem, stop and tell Ben. Do not restart automatically. | before step B |
| 20 | 6, 11, 20 — A3 | The plan treats the three save repairs as untouched work that starts after A2. The copy already contains changes for all three, and Claude has claimed A3. Its check is still open. | `START-HERE.md:43`, `_tools/records.py:284–299`, `exercise-cards/tools/record_review.py:42–54`, `_manager/core.py:1066–1084`, `_tools/test_records.py:412,465`, `_manager/test_manager.py:637,661` | Say that A3 is in progress. Keep its owner, inspect the current changes and run the relevant tests and independent check. Do not start a second repair or count the existing work as passed. | before step B |
| 21 | 6, 14 — exercise counts | There are 13 machine exercises, but group 6 has 12. The plan does not identify the thirteenth exercise's group. The remaining group and move counts have no list of IDs to check against. | `animations/quality-plan/plan-for-ben.md:57,77–88,247–253`, `animations/_shared/batches.json:9`, `exercise-cards/shared/exercises.csv:17,22,27,35,37,49,51,54,56,61,63,65,67` | List each exercise once under its first eligible group and separately list all its required moves. Show where the thirteenth machine exercise belongs. Calculate both tables from those lists. Keep unconfirmed counts marked as estimates. | before step B |
| 22 | 18, 20 — fair comparison | The two shrugs test different things. One has two dumbbells and a rear view. The other has one rigid bar, a front view and a longer hold. Their results cannot by themselves show which AI is better. In the pilot, one of Codex's two findings was about where a sentence belonged. | `animations/stages/02_brief/output/dumbbell-shrug.md:23,47–54`, `animations/stages/02_brief/output/barbell-shrug.md:23,50–57`, `exercise-cards/stages/04-check/review-history/barbell-romanian-deadlift.brief.jsonl:3` | Keep the approved split as a first trial. Judge comparable jobs with the same measures. Separate form mistakes from checklist mistakes. For the knee trial, have each company check the other company's version before using the winner. | small |
| 23 | 12 — frame count | The 97 different pictures are right for the current movement timing. The finished Hammer curl has 157 frames and lasts about 6.5 seconds, including the holds. Six seconds covers the moving parts only. | `animations/stages/03_animate/output/hammer-curl/motion.json:5`, `animations/_tools/render_clip.py:888–889,943–945,1012–1017`, `animations/stages/04_render/output/hammer-curl/check-muscle.md:3` | Say 97 different rendered pictures and 157 displayed frames for this example. Check every displayed frame in order, including holds and the loop. Calculate the number again for each new timing. | small |
| 24 | 6 — unsaved files | The supplied Git count is 71 entries and 76 files, not about 65 files. The working branch is also one commit behind its remote. | `git-facts.txt:3,67–79,94–99`, `START-HERE.md:47` | Update the count and check it again at A2. Keep the five waiting poses and both reports out of commits until Ben answers. Never push the private waiting branch. | small |
| 25 | 19 — storage | The video estimate counts one set of MP4s. The project keeps another set in the animation outputs. It also keeps WebP stills. The table does not distinguish the size of the website from the size of the working files. | `git-facts.txt:110–114`, `animations/stages/04_render/CONTEXT.md:28–29`, `animations/_tools/add_to_app.py:36–42` | Show separate totals for the website, the working files and new previews. Count the copied MP4s and stills in the working files. Keep private clear videos separate. | small |

**Checked and found right**

- The catalog, batches, app data and tips contain the same 69 exercise IDs. There are 69 approved cards, 16 form sheets and 17 briefs. Sixteen briefs are approved. Incline curl is still waiting.
- Six exercises have poses. Four use extra settings for individual characters. There are 24 large output previews and five separate example previews.
- All 24 output PNGs, four MP4s and four WebP stills match their saved review codes. The four app MP4s match the rendered MP4s byte for byte.
- The Barbell shrug has 14 form questions. The current equipment check samples five moments.
- The four-brief pilot passed. Both workers are switched off. The two restrictions on Claude writing, the daily limits and the manager stopping when idle are in the code.
- The existing elbow repair, seated hip repair and open squat problems agree with the reports. The earlier check did describe contact with Luna's hair.
- The main direction agrees with the project rules on private bodies, independent checking, Ben's approvals, publishing and keeping new app features out.

**Could not check**

- Claude's deleted test copy, the private bodies, book pages, manager database, filming times, exact contact measurements or the new goal script. Their absence is intentional.
- The exact exercise counts per body move, because the plan gives no complete mapping and most briefs do not exist yet.
- The web sources, AI benchmark scores, licence claims and GitHub limits. The AI assignments are reasonable as a trial. The available project records do not prove that either AI is generally better.
- I did not run Blender, workers or project tests. A file search returned some text from the app's public mesh copies. I did not open anything in `project/_shared/body/`. I changed nothing.

Codex (GPT-6)

## What Claude changed

Claude (Opus 5.6) agrees with all 25 points and corrected [the plan](plan-for-ben.md) on December 31, 2026.

| Number | What changed | Section |
|---|---|---|
| 1 | Ben's yes covers the exact moving preview. A changed preview stops the film. Old approvals stay valid under their old rule | 11, C3 |
| 2 | The film room writes the form questions and saves the checker's answers | 10, 11, 12, C4 |
| 3 | The order is now: save the answers, film the five poses, then repair the hips. Job 1 in START-HERE waits too | 6, 8, 20 |
| 4 | Every missing wait is in the job table. The yes to run the AIs is a wait of its own in B4 and C6 | 20 |
| 5 | B3 only points to the old hip page while E1 is open. So C does not wait for E1 | 9, B3 |
| 6 | C5 connects the order and the list of moves to the manager, with three tests | 11, C5 |
| 7 | Moves and notes never go into an approved brief. B1 compares all approvals and checks before and after | 9, B1, B3 |
| 8 | New job C8: picture sheets from the exact MP4, over two loops and at two speeds | 11, 12, C8 |
| 9 | C7 runs in a private copy with the real bodies, and a log proves each step | C7 |
| 10 | D3 waits for Ben's answer about the length. The stop at the top is measured | first list, 10, 13, 16, D3 |
| 11 | The film room opens only files from a fixed list | 13, C4 |
| 12 | The five films and the two briefs have rows. B2 must find every open job again | 20 |
| 13 | Exercise 70 has a checklist with eight points | 19, G |
| 14 | E2 and E3 repeat the earlier tests with the final version. One leg in front and a turned pad get their own test page | 14, 20 |
| 15 | New job D4: the videos go into the app one exercise at a time, with a test in the app | 9, 12, D4, F |
| 16 | The table names the pose handoff, `rig.md` and the plan. B1 also tests section names. Old reports keep a page that shows the new place | 9 |
| 17 | B2 tests the size of a card on a form sheet, a brief and a repair. The way to count is written down | 10, B2 |
| 18 | The exam and the jobs C2, D1, E1 to E3 have limits that a script can test. Each move gets its own limits | 14, 15, 16, 20 |
| 19 | Research comes first. After three rounds the system stops and tells Ben. Nothing starts again by itself | 17 |
| 20 | A3 says that the repair had already started. Its state stands in START-HERE | 3, 6, 20 |
| 21 | New file with all 69 exercises, their group and their moves. The 13th machine is Back extension, in group 7. The counts stay estimates | [the list](../stages/01_character/moves/moves.json), 6, 14 |
| 22 | The shrugs are only a hint. The knee versions get checked by the other company. The sentence about the pilot is right now | 18 |
| 23 | 97 different pictures, 157 with the stops | 12 |
| 24 | The number of open files is right | 6 |
| 25 | Website and working files have separate rows, with the still pictures | 19 |

## Second check

By the same Codex model on the same day. Its answer, unchanged except for the form of the list:

FIX: at least one point would still send a chat the wrong way.

- **1.** Sections 11 and 20, C3 — Only Ben’s approval is tied to the moving preview. “The checker’s pass and Ben’s approval both cover the exact moving preview. A changed preview needs both again.”
- **3.** Sections 6 and 8 — Waiting for all five films can block the hips if Ben rejects a pose. “Wait until job 7b has filmed all the poses Ben approved.”
- **4.** Sections 6 and 20 — Job 7b can start before the backup, and B1 can start while filming is still open. “Job 7b waits for A1 to A4. B1 waits for A1 to A4 and job 7b.”
- **7.** Section 12, step 2 — It still puts the required moves in the brief, against section 9. “The brief covers camera, equipment and key moments. Record its required moves separately in `moves.json`.”
- **8.** Sections 11 and 20, C8 — Still PNG sheets cannot show playback speed. “Check two complete loops of the exact MP4 at normal and slow speed. Keep the numbered sheets and the MP4 fingerprint as evidence.”
- **9.** Section 20, C7 — The real bodies are not marked read-only. “Use a private test copy with read-only access to the real bodies and separate outputs.”
- **10.** Opening list, point 5, and section 13 — The one-second hold and 7.3 seconds are stated for both shrugs. “The Barbell shrug needs a one-second hold and lasts 7.3 seconds at your pace. Use the Dumbbell shrug’s own timing.”
- **11.** Sections 13 and 20, C4 — The fixed file list still leaves the worker’s file choices and private output unclear. “Workers cannot supply file paths or receive private files. Only trusted older movements may use the old file fields.”
- **12.** Section 20, job 8 — “Nothing” misses the Incline curl’s missing form sheet in Open work, job 6. “The Incline curl brief waits for its checked form sheet. Refresh and recheck both corrected briefs.”
- **13.** Section 19, point 5 — The checklist does not require the app data to be synced before the brief starts. “Sync the app entry and tips before making the brief. Ask Ben before exporting the card or publishing.”
- **14.** Sections 14 and 20, E2 and E3 — Both legs are covered, but both directions are missing. “Repeat the hip, knee, seated and standing tests on the combined repair, on both sides and in both directions.”
- **15.** Sections 12 and 20, D4 — The status check, build check and saved character choice are missing. “Run the status and build checks. Test all four clips, looping, switching characters, remembering the choice and showing pictures when a clip is missing.”
- **16.** Section 9, What moves — Open work has three links into `quality-plan`, not two. “Update the links in Plan A1 and jobs 2 and 3.”
- **20.** Section 20, A2 and A3 — A2 can save the manager repair while Claude is still working on it. “A3 stays with its current Claude chat. A2 waits for A3’s independent pass before saving that repair.”
- **24.** Section 6 — About 80 files is a fair estimate, but the branch being one commit behind and the fresh check are missing. “At A2, count the open files again and check the branch against its remote. Never push `poses-waiting-for-ben`.”
- **25.** Section 19 — The two public copies are counted, but private clear videos are still missing. “Count private clear videos separately from the website, animation outputs and previews.”

- **New 26.** Sections 6 and 20, D2 — Section 6 puts the comparison first, but D2 can start alongside D1. “D2 waits for D1.”
- **New 27.** Sections 16 and 20, C7 — The Hammer curl is listed under the old checking rules, although C7 waits for the checker exam. “The existing Hammer curl keeps its old approval. The C7 test uses the new checks and qualified checkers.”
- **New 28.** Sections 18 and 20, D3 and E3 — Open work still gives both shrugs and the knee work to Codex, with Claude checking. “Replace those assignments in Open work when taking over the jobs. Claude makes the Dumbbell shrug, Codex makes the Barbell shrug, and each company checks the other’s work, including the first knee.”

The 69 exercise IDs are unique. All eight group counts, cumulative totals and 14 body-move counts match. There are 13 machine exercises, including Back extension in group 7. No circle was found in the 27 job dependencies.

Codex (GPT-6)

**What Claude changed after it:** all of these points. Three of them in another way than Codex wrote, on purpose. Codex agreed with that in its third check:

- **4:** job 7 b waits for A2 only, because filming reads the bodies and never changes them.
- **8:** nobody has shown that an AI can watch an MP4 on this computer. So a script measures the speed and each stop in the exact MP4.
- **11:** older movements that already passed may still use the old file fields, with files from a fixed list. Workers never can.

## Third check

Codex looked at the changed lines and at the backup script. The first line of its answer is about the script, the second about the plan. Unchanged except for the form of the list:

FIX — Invalid dates are rejected, but another folder can still hide damage.
FIX — The plan and Open work still give conflicting instructions.

- **B1.** `_tools/backup.py:43` — I reproduced a false pass with a good folder ending `9-00-00` hiding a damaged one ending `09-00-00`. Parse the date into `stamp`, then use `if folder.name == stamp.strftime(NAME): found.append((stamp, folder))`. Add this case to the test.

- **3.** `START-HERE.md:39` — Still requires all five films. “After job 7 b has filmed all the poses Ben approved.”

- **12.** `START-HERE.md:44,46` — Job 6 still puts both checks last. “Check the Incline curl form sheet first. Then refresh its brief and have it checked.”

- **14.** Plan section 20, E3 — Both directions are specified for the earlier tests but omitted for the knee test itself. “The knee, hip, seated and standing tests pass on the final version, on both sides, going down and up.”

- **20.** `START-HERE.md:37` — A2 still waits only for Ben. “Wait for Ben’s five answers and the independent pass of A3.”

- **24.** Plan section 20, A2, and `START-HERE.md:37` — “Nothing is unsaved” conflicts with leaving Ben’s own untracked file out. “A fresh count finds no unsaved project work. Leave `workout-app-claude-code-plan.md` untouched and uncommitted.”

- **28.** `START-HERE.md:41,45` — The remaining knees still appear assigned to Codex regardless of who wins. “Codex does the hips. Both do the first knee separately. Ben’s winner does the remaining knees. Each company checks the other’s work.”

All other requested remarks are corrected. Claude’s alternatives for 4, 8 and 11 are sound.

I tested the backup selection in memory. No files changed.

GPT-6 (Codex)

**What Claude changed after it:**

- **3, 12, 14, 20, 24 and 28:** the words that Codex wrote, in the plan and in [Open work](../../START-HERE.md#open-work).
- **B1:** the same kind of fault came back three times, because the script picked the newest copy by its name. Now `--check` looks at every copy in the place, as [restic](https://restic.readthedocs.io/en/latest/045_working_with_repos.html), a known backup program, reads all its files in a full check. A test has folders with wrong names and `9-00-00`, and none of them hides a damaged copy.

Ben's rule stops the rounds after three. So Claude started no fourth check by itself. Ben heard what was left, and then said: "Can you finish the new plan implementation".

## Last short check

Codex (`gpt-6.3-astra` on High) looked only at these seven points on December 31, 2026. Its answer, unchanged:

PASS

- B1 solved — No other folder can hide a damaged `bodies *` copy, whatever its name or date. Copies renamed outside that pattern are skipped.
- 3 solved
- 12 solved
- 14 solved
- 20 solved — A3 is already finished.
- 24 solved
- 28 solved

GPT-6 (Codex)

## Check of steps B and C

Codex (`gpt-6.3-astra` on High) checked everything that was built in steps B and C, in the night to January 1, 2027. Claude wrote this summary. The result of each job is in [the handovers](../../_manager/handovers/).

| Part | What Codex found first | After the corrections |
|---|---|---|
| Goals in place of angles | The grip was measured against the wrong point. Very slow movements lost moments in the middle | passed |
| Film room and numbers | The comparison could write over the original picture, and then compare it with itself. A renamed video or missing pictures were not noticed | passed |
| Folders and job list | A file that was deleted and already noted in Git was not noticed | passed |
| Exam for new chats | It took facts about the practice job from the real project | passed |
| Exam for checkers | A rule with words cannot judge a sentence. It failed three times, so the rule is gone. Now there are 24 pictures, and a guess passes once in about 16,000 tries | passed |
| Office page | The result is in its handover | passed |

**Not checked yet:** the [report of the whole line](../../_manager/exam/whole-line.md), and a later correction of the exam: it could pick a practice job that nobody could solve. Both wait for a Codex chat, because Codex had used its starts for that day.
