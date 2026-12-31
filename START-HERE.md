# Start here (for Ben)

[Open the live app](https://benhayek12-design.github.io/workout-app/). [Open the draft on your iPhone](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/), which is an older build right now. To see everything on this computer, double-click `dashboard.cmd` in this folder.

## Where we are now

Last updated December 31, 2026.

| Part | State |
|---|---|
| App | The Body tab and the exercise screens **passed** on your iPhone. Next is App 03, scoring and saving |
| Exercise cards | All 69 are written, checked and approved |
| Animations | Hammer curl is live with all four characters. Four poses wait for you. 11 more exercises have an approved brief, and most of them wait for a repair of a body move |
| Bodies | The elbows are good. The raised arms are repaired since your no, and the checks come next. Deep hips and deep knees come after the films |
| The new animation plan | You approved it, and you opened all its steps on December 31, 2026. [The plan](animations/quality-plan/plan-for-ben.md) |
| The manager | It keeps the one list of jobs below, for both AIs. The AIs in the background are switched off until you say yes |

What happened before is in [the history](HISTORY.md).

## What waits for you

- **Four poses to look at:** Cross-body hammer curl, Barbell curl, Reverse curl and Lateral raise. Double-click `dashboard.cmd` and open **Approvals**. Do it on this computer, because GitHub still shows the old pictures.
- **One question:** may the video of the Barbell shrug be 7.3 seconds long? The limit is 7. Answer it in the dashboard, or in a chat.
- Every push to GitHub, every installation, and switching the AIs on get their own question.

For the chats: leave the changed files of these poses, the new pictures of the raised arms (`arm-overhead.jpg` and the Overhead extension), `exercise-cards/tracker.json` and `progress.html` out of every commit and push until he answered. Never push the local branch `poses-waiting-for-ben`.

## Start a new chat

Open a new chat in this folder, in Claude or in Codex. Type **continue**. You do not have to paste anything.

### Open work

The manager writes this table. Never edit it by hand. To take a job or to add one, see [the job card](_manager/job-card.md).

<!-- jobs:start -->

| Job | Next | State | Card |
|---|---|---|---|
| **Barbell curl: pose**, then [videos](_manager/jobs/ANIM-0010.md), then [videos for the app](_manager/jobs/INST-0011.md) | Ben | Look at the pose in Approvals | [ANIM-0009](_manager/jobs/ANIM-0009.md) |
| **Cross-body hammer curl: pose**, then [videos](_manager/jobs/ANIM-0013.md), then [videos for the app](_manager/jobs/INST-0014.md) | Ben | Look at the pose in Approvals | [ANIM-0012](_manager/jobs/ANIM-0012.md) |
| **Reverse curl: pose**, then [videos](_manager/jobs/ANIM-0016.md), then [videos for the app](_manager/jobs/INST-0017.md) | Ben | Look at the pose in Approvals | [ANIM-0015](_manager/jobs/ANIM-0015.md) |
| **Lateral raise: pose**, then [videos](_manager/jobs/ANIM-0019.md), then [videos for the app](_manager/jobs/INST-0020.md) | Ben | Look at the pose in Approvals | [ANIM-0018](_manager/jobs/ANIM-0018.md) |
| **Raised arms, all four characters** | Codex | ready to check | [MOVE-0022](_manager/jobs/MOVE-0022.md) |
| **Barbell shrug: pose**, then [videos](_manager/jobs/ANIM-0029.md), then [videos for the app](_manager/jobs/INST-0030.md) | Ben | The Barbell shrug holds the top for one second. With your slow pace the video is 7.3 seconds long, and our limit is 7. May this one video be 7.3 seconds long? If not, the pause at the top gets shorter. | [ANIM-0028](_manager/jobs/ANIM-0028.md) |
| **Incline dumbbell curl: form sheet**, then [brief](_manager/jobs/ANIM-0037.md) | Claude | open | [CARDS-0036](_manager/jobs/CARDS-0036.md) |
| **Romanian deadlift: brief with the new steps of the app**, then [pose](_manager/jobs/ANIM-0050.md), then [videos](_manager/jobs/ANIM-0051.md), then [videos for the app](_manager/jobs/INST-0052.md) | Claude | needs a fix | [ANIM-0038](_manager/jobs/ANIM-0038.md) |
| **Barbell row: form sheet**, then [brief](_manager/jobs/ANIM-0040.md) | Claude | open | [CARDS-0039](_manager/jobs/CARDS-0039.md) |
| **App 03: scoring and saving** | Codex | open | [APP-0065](_manager/jobs/APP-0065.md) |
| **Write the exam for new chats** | Codex | open | [MAN-0066](_manager/jobs/MAN-0066.md) |

**These wait for another job, or for a yes:**

| Job | Next | State | Card |
|---|---|---|---|
| **Save the four poses in Git** | Claude | waits: “Barbell curl: pose” waits for Ben | [PAGE-0021](_manager/jobs/PAGE-0021.md) |
| **Goals in place of angles** | Claude | waits: “Raised arms, all four characters” owns animations/_tools/film.py | [SCRIPT-0023](_manager/jobs/SCRIPT-0023.md) |
| **Shoulders up, test page for all four characters** | Codex | waits: “Goals in place of angles” is not done yet | [MOVE-0024](_manager/jobs/MOVE-0024.md) |
| **Dumbbell shrug: pose**, then [videos](_manager/jobs/ANIM-0026.md), then [videos for the app](_manager/jobs/INST-0027.md) | Claude | waits: the body move “Shoulders up” is not ready | [ANIM-0025](_manager/jobs/ANIM-0025.md) |
| **Deep hips in the squat, David and Hercules** | Codex | waits: “Barbell curl: videos” is not done yet | [MOVE-0031](_manager/jobs/MOVE-0031.md) |
| **Deep hips in the squat, Luna and Athena** | Codex | waits: “Deep hips in the squat, David and Hercules” is not done yet | [MOVE-0032](_manager/jobs/MOVE-0032.md) |
| **The first knee of Hercules, version A** | Codex | waits: “Deep hips in the squat, Luna and Athena” is not done yet | [MOVE-0033](_manager/jobs/MOVE-0033.md) |
| **The first knee of Hercules, version B** | Claude | waits: “Deep hips in the squat, Luna and Athena” is not done yet | [MOVE-0034](_manager/jobs/MOVE-0034.md) |
| **Two special grips: the goblet and the front squat** | Claude | waits: “Goals in place of angles” is not done yet | [SCRIPT-0035](_manager/jobs/SCRIPT-0035.md) |
| **Barbell squat: pose**, then [videos](_manager/jobs/ANIM-0042.md), then [videos for the app](_manager/jobs/INST-0043.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready | [ANIM-0041](_manager/jobs/ANIM-0041.md) |
| **Goblet squat: pose**, then [videos](_manager/jobs/ANIM-0045.md), then [videos for the app](_manager/jobs/INST-0046.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready, the film script cannot do “special grip” yet | [ANIM-0044](_manager/jobs/ANIM-0044.md) |
| **Front squat: pose**, then [videos](_manager/jobs/ANIM-0048.md), then [videos for the app](_manager/jobs/INST-0049.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready, the film script cannot do “special grip” yet | [ANIM-0047](_manager/jobs/ANIM-0047.md) |
| **Barbell Romanian deadlift: pose**, then [videos](_manager/jobs/ANIM-0054.md), then [videos for the app](_manager/jobs/INST-0055.md) | Codex | waits: the body move “Deep hip bend” is not ready | [ANIM-0053](_manager/jobs/ANIM-0053.md) |
| **Straight-leg deadlift: pose**, then [videos](_manager/jobs/ANIM-0057.md), then [videos for the app](_manager/jobs/INST-0058.md) | Codex | waits: the body move “Deep hip bend” is not ready | [ANIM-0056](_manager/jobs/ANIM-0056.md) |
| **Barbell deadlift: pose**, then [videos](_manager/jobs/ANIM-0060.md), then [videos for the app](_manager/jobs/INST-0061.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready, the film script cannot do “more than two key moments” yet | [ANIM-0059](_manager/jobs/ANIM-0059.md) |
| **Dumbbell deadlift: pose**, then [videos](_manager/jobs/ANIM-0063.md), then [videos for the app](_manager/jobs/INST-0064.md) | Codex | waits: the body move “Deep hip bend” is not ready, the body move “Deep knee bend” is not ready, the film script cannot do “more than two key moments” yet | [ANIM-0062](_manager/jobs/ANIM-0062.md) |
| **Both AIs take the exam for new chats** | Claude | waits: “Write the exam for new chats” is not done yet | [MAN-0067](_manager/jobs/MAN-0067.md) |
| **Write the exam for checkers** | Codex | waits: “Write the exam for new chats” is not done yet | [MAN-0068](_manager/jobs/MAN-0068.md) |
| **Both AIs take the exam for checkers** | Claude | waits: “Write the exam for checkers” is not done yet | [MAN-0069](_manager/jobs/MAN-0069.md) |
| **The Hammer curl through the whole line, in a private copy** | Claude | waits: “Both AIs take the exam for checkers” is not done yet | [MAN-0070](_manager/jobs/MAN-0070.md) |

<!-- jobs:end -->

## More pages

- [How to use this folder](setup/how-to.md), and [what to test on your iPhone](setup/test-on-iphone.md)
- [The tracker on GitHub](https://benhayek12-design.github.io/workout-app/progress.html#overview): the app stages and the 69 exercises
- [The rules for checks and approvals](AGENTS.md#checks-and-approvals)
