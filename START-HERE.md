# Start here (for Ben)

[Open the live app](https://benhayek12-design.github.io/workout-app/). [Open the draft on your iPhone](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/), which is an older build right now. To see everything on this computer, double-click `dashboard.cmd` in this folder.

## Where we are now

Last updated January 1, 2027, in the afternoon.

| Part | State |
|---|---|
| App | The Body tab and the exercise screens **passed** on your iPhone. Next is App 03, scoring and saving |
| Exercise cards | All 69 are written, checked and approved |
| Animations | Hammer curl is live with all four characters. Five poses are made and checked, and all five wait for your look. 13 more exercises have an approved brief, and most of them wait for a repair of a body move |
| Bodies | The elbows are good. The raised arms are repaired and checked, and your look at the Overhead extension is still missing. Deep hips and deep knees come after the films |
| The new animation plan | The system is built, and both AIs passed their exams. [How far each step is](animations/quality-plan/plan-for-ben.md#where-we-are-now) |
| The manager | **It works, but it cannot open Codex chats yet.** [What is built and what is missing](_manager/open-chats.md). It keeps the one list of jobs below, for both AIs. The dashboard has an **Office** page that shows who works on what. Each AI may start 50 times a day. Work that fails again and again stops and waits for you. The AIs in the background are switched off until you say yes |

What happened before is in [the history](HISTORY.md).

## What comes first now

**[Finish the manager, then tidy the ICM](_manager/next-plan.md).** You chose this on January 1, 2027. New poses and videos come after it.

## What waits for you

- **Five poses to look at:** Cross-body hammer curl, Reverse curl, Overhead extension, and the new Barbell curl and Lateral raise. Double-click `dashboard.cmd` and open **Approvals**. Do it on this computer, because GitHub still shows the old pictures. The hips and knees wait for the Cross-body hammer curl.
- **The new guardrails (MAN-0126).** You said yes on January 1, 2027. Claude corrected the three explanations, and ChatGPT checked them once more. Those three are right now. But ChatGPT found three other sentences that are not exact, so it did not pass and nothing is saved in Git. The code is still right. To finish it, Claude needs your yes for two things: save the manager pages in Git first, because the manager does not give out this job while another chat's changes are unsaved, and one more check by ChatGPT. The three sentences:
  - `_manager/AGENTS.md`, line 22: after three different jobs stopped in a row, no **new** worker starts. Running workers finish.
  - `_manager/workers.md`, lines 26 and 44: each video run that the manager starts counts toward the nine. A chat counts once, when it takes the job, also when it runs Blender twice.
  - `_manager/workers.md`, line 44: a new job keeps the old counts only when the job before it was cancelled.
  - For MAN-0131, in `_manager/manager-chat.md`: `book` is only for a start that the chat makes itself (line 29). A retry without your words works only when no limit is reached (line 60).
- **One question:** may the video of the Barbell shrug be 7.3 seconds long? The limit is 7. Answer it in the dashboard, or in a chat.
- **May Claude show cable exercises without the machine?** The videos would show only the pulley, the cable and the handle, because they have no gym room. The app's pictures show the whole machine.
- **App 03, scoring and saving,** is paused. Your yes for that night was only for the exams, the test and the checks. Say yes, and it can start.
- **A push to GitHub.** Everything from the last days is saved only on this computer.
- Every push to GitHub, every installation, and switching the AIs on get their own question.

For the chats: leave the changed files of these poses, the new pictures of the raised arms (`arm-overhead.jpg` and the Overhead extension), `exercise-cards/tracker.json` and `progress.html` out of every commit and push until he answered. Never push the local branch `poses-waiting-for-ben`.

## Start a new chat

Open a new chat in this folder. You do not have to paste anything.

- Type **manager** in Claude. It shows you what is open, you say the numbers, and [it gives out the jobs](_manager/manager-chat.md).
- Type **continue** in Claude or Codex, and that chat does the next job itself.

### Open work

The manager writes this table. Never edit it by hand. To take a job or to add one, see [the job card](_manager/job-card.md).

<!-- jobs:start -->

| Job | Next | State | Card |
|---|---|---|---|
| **Cross-body hammer curl: pose**, then [videos](_manager/jobs/ANIM-0013.md), then [videos for the app](_manager/jobs/INST-0014.md) | Ben | Look at the pose in Approvals | [ANIM-0012](_manager/jobs/ANIM-0012.md) |
| **Reverse curl: pose**, then [videos](_manager/jobs/ANIM-0016.md), then [videos for the app](_manager/jobs/INST-0017.md) | Ben | Look at the pose in Approvals | [ANIM-0015](_manager/jobs/ANIM-0015.md) |
| **Shoulders up, test page for all four characters** | Codex | open | [MOVE-0024](_manager/jobs/MOVE-0024.md) |
| **Barbell shrug: pose**, then [videos](_manager/jobs/ANIM-0029.md), then [videos for the app](_manager/jobs/INST-0030.md) | Ben | The Barbell shrug holds the top for one second. With your slow pace the video is 7.3 seconds long, and our limit is 7. May this one video be 7.3 seconds long? If not, the pause at the top gets shorter. | [ANIM-0028](_manager/jobs/ANIM-0028.md) |
| **Overhead extension: pose**, then [videos](_manager/jobs/ANIM-0077.md), then [videos for the app](_manager/jobs/INST-0078.md) | Ben | Look at the pose in Approvals | [ANIM-0076](_manager/jobs/ANIM-0076.md) |
| **Three special grips: the goblet, the front squat and a bar that hangs** | Claude | open | [SCRIPT-0091](_manager/jobs/SCRIPT-0091.md) |
| **Barbell curl: pose**, then [videos](_manager/jobs/ANIM-0108.md), then [videos for the app](_manager/jobs/INST-0109.md) | Ben | Look at the pose in Approvals | [ANIM-0107](_manager/jobs/ANIM-0107.md) |
| **Lateral raise: pose**, then [videos](_manager/jobs/ANIM-0111.md), then [videos for the app](_manager/jobs/INST-0112.md) | Ben | Look at the pose in Approvals | [ANIM-0110](_manager/jobs/ANIM-0110.md) |
| **Three clear rules for form sheets and briefs** | Claude | open | [PAGE-0124](_manager/jobs/PAGE-0124.md) |

**These wait for another job, or for a yes:**

| Job | Next | State | Card |
|---|---|---|---|
| **The manager opens the chats that Ben chooses** | Claude | waits: “50 starts a day, and a stop when the same work fails again and again” needs a correction | [MAN-0131](_manager/jobs/MAN-0131.md) |
| **The usage of each chat and each job, over time** | Claude | waits: “The manager opens the chats that Ben chooses” is not done yet | [MAN-0132](_manager/jobs/MAN-0132.md) |
| **Tidy the ICM: one home for each rule, and one place for the status** | Claude | waits: “The usage of each chat and each job, over time” is not done yet | [PAGE-0133](_manager/jobs/PAGE-0133.md) |
| **Dumbbell shrug: pose**, then [videos](_manager/jobs/ANIM-0026.md), then [videos for the app](_manager/jobs/INST-0027.md) | Claude | waits: the body move “Shoulders up” is not ready | [ANIM-0025](_manager/jobs/ANIM-0025.md) |
| **Deep hips in the squat, David and Hercules** | Codex | waits: “Cross-body hammer curl: videos” is not done yet | [MOVE-0031](_manager/jobs/MOVE-0031.md) |
| **Deep hips in the squat, Luna and Athena** | Codex | waits: “Deep hips in the squat, David and Hercules” is not done yet | [MOVE-0032](_manager/jobs/MOVE-0032.md) |
| **The first knee of Hercules, version A** | Codex | waits: “Deep hips in the squat, Luna and Athena” is not done yet | [MOVE-0033](_manager/jobs/MOVE-0033.md) |
| **The first knee of Hercules, version B** | Claude | waits: “Deep hips in the squat, Luna and Athena” is not done yet | [MOVE-0034](_manager/jobs/MOVE-0034.md) |
| **Barbell squat: pose**, then [videos](_manager/jobs/ANIM-0042.md), then [videos for the app](_manager/jobs/INST-0043.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready | [ANIM-0041](_manager/jobs/ANIM-0041.md) |
| **Goblet squat: pose**, then [videos](_manager/jobs/ANIM-0045.md), then [videos for the app](_manager/jobs/INST-0046.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready, the film script cannot do “special grip” yet | [ANIM-0044](_manager/jobs/ANIM-0044.md) |
| **Front squat: pose**, then [videos](_manager/jobs/ANIM-0048.md), then [videos for the app](_manager/jobs/INST-0049.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready, the film script cannot do “special grip” yet | [ANIM-0047](_manager/jobs/ANIM-0047.md) |
| **Romanian deadlift: pose**, then [videos](_manager/jobs/ANIM-0051.md), then [videos for the app](_manager/jobs/INST-0052.md) | Codex | waits: the body move “Deep hip bend” is not ready | [ANIM-0050](_manager/jobs/ANIM-0050.md) |
| **Barbell Romanian deadlift: pose**, then [videos](_manager/jobs/ANIM-0054.md), then [videos for the app](_manager/jobs/INST-0055.md) | Codex | waits: the body move “Deep hip bend” is not ready | [ANIM-0053](_manager/jobs/ANIM-0053.md) |
| **Straight-leg deadlift: pose**, then [videos](_manager/jobs/ANIM-0057.md), then [videos for the app](_manager/jobs/INST-0058.md) | Codex | waits: the body move “Deep hip bend” is not ready | [ANIM-0056](_manager/jobs/ANIM-0056.md) |
| **Barbell deadlift: pose**, then [videos](_manager/jobs/ANIM-0060.md), then [videos for the app](_manager/jobs/INST-0061.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready | [ANIM-0059](_manager/jobs/ANIM-0059.md) |
| **Dumbbell deadlift: pose**, then [videos](_manager/jobs/ANIM-0063.md), then [videos for the app](_manager/jobs/INST-0064.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready | [ANIM-0062](_manager/jobs/ANIM-0062.md) |
| **Deep knees of all four characters** | Codex | waits: “The first knee of Hercules, version A” is not done yet | [MOVE-0092](_manager/jobs/MOVE-0092.md) |
| **Lying or leaning on a pad, test page** | Codex | waits: “Deep hips in the squat, Luna and Athena” is not done yet | [MOVE-0093](_manager/jobs/MOVE-0093.md) |
| **Arms across the chest, test page** | Codex | waits: “Shoulders up, test page for all four characters” is not done yet | [MOVE-0094](_manager/jobs/MOVE-0094.md) |
| **One hip bent and the other straight, test page** | Codex | waits: “Deep knees of all four characters” is not done yet | [MOVE-0095](_manager/jobs/MOVE-0095.md) |
| **Heels or toes up, test page** | Codex | waits: “Shoulders up, test page for all four characters” is not done yet | [MOVE-0096](_manager/jobs/MOVE-0096.md) |
| **Leg out to the side or back, test page** | Codex | waits: “One hip bent and the other straight, test page” is not done yet | [MOVE-0097](_manager/jobs/MOVE-0097.md) |
| **One leg, or a foot that moves** | Claude | waits: “Three special grips: the goblet, the front squat and a bar that hangs” is not done yet | [SCRIPT-0098](_manager/jobs/SCRIPT-0098.md) |
| **Machines with moving parts** | Claude | waits: “One leg, or a foot that moves” is not done yet | [SCRIPT-0099](_manager/jobs/SCRIPT-0099.md) |
| **Bent wrists, test page** | Codex | waits: “Shoulders up, test page for all four characters” is not done yet | [MOVE-0100](_manager/jobs/MOVE-0100.md) |
| **Back curls or turns, test page** | Codex | waits: “Deep hips in the squat, Luna and Athena” is not done yet | [MOVE-0101](_manager/jobs/MOVE-0101.md) |
| **Hands, knees or elbows on the floor or a bench** | Claude | waits: “Machines with moving parts” is not done yet | [SCRIPT-0102](_manager/jobs/SCRIPT-0102.md) |
| **Sides that take turns, and still holds** | Claude | waits: “Hands, knees or elbows on the floor or a bench” is not done yet | [SCRIPT-0103](_manager/jobs/SCRIPT-0103.md) |
| **App 03: scoring and saving** | Codex | waits: This job is paused | [APP-0106](_manager/jobs/APP-0106.md) |
| **Save the four poses in Git** | Claude | waits: “Barbell curl: pose” waits for Ben | [PAGE-0113](_manager/jobs/PAGE-0113.md) |
| **The office also shows the jobs that only a chat can take** | Claude | waits: “50 starts a day, and a stop when the same work fails again and again” owns _manager/core.py | [MAN-0125](_manager/jobs/MAN-0125.md) |
| **50 starts a day, and a stop when the same work fails again and again** | Claude | waits: Another chat has unsaved work in _manager/AGENTS.md | [MAN-0126](_manager/jobs/MAN-0126.md) |

<!-- jobs:end -->

## More pages

- [How to use this folder](setup/how-to.md), and [what to test on your iPhone](setup/test-on-iphone.md)
- [The tracker on GitHub](https://benhayek12-design.github.io/workout-app/progress.html#overview): the app stages and the 69 exercises
- [The rules for checks and approvals](AGENTS.md#checks-and-approvals)
