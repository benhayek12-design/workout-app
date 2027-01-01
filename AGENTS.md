# Workout app - build workspace

Three ICMs share exercise IDs and feed one iPhone app: the app, the exercise cards and the animations. The [project map](CONTEXT.md) shows how they fit together. Stage numbers are local to each ICM, so name the workspace when you hand work to another chat.

| Request | Where to start | Where to stop |
|---|---|---|
| “Continue”, or a new chat without a task | [Open work](START-HERE.md#open-work). Take the next job of your company with `python -B _manager/manager.py take --ai claude` or `--ai codex` | One job is handed in |
| Overall status, next task or progress | `python -B exercise-cards/tools/status.py`. It only reads files | Report the open checks and the pending work |
| App UI, scoring, plans or offline use | [App stages](CONTEXT.md#app-stages): the lowest stage that is not complete | That stage’s Check |
| A character, statue or body in the app | [characters.md](stages/01_body-tab/characters.md) and its [latest review](stages/01_body-tab/output/check.md) | Ben’s visual review |
| A rule or a name | The file in `_shared/`, then the code | The stage’s Check |
| Research, exercise numbers, notes, card text or form sheets | [Cards](exercise-cards/AGENTS.md) | Its review rules |
| Rigs, body moves, briefs, poses or clips | [Animations](animations/AGENTS.md) | Ben’s approval at that step |
| Exercise 70 or later | [The checklist](_shared/new-exercise.md) | Ben’s yes to the idea |
| “Manager”, what is open, several jobs at once, or who works on what | [The manager chat](_manager/manager-chat.md) | Ben has the list. Only what he chose is started |
| A job failed, or something looks wrong | [The rescue page](_manager/rescue.md) | The step that it names |
| Open the dashboard | `python -B _manager/dashboard.py`, or double-click `dashboard.cmd`. [How it works](_manager/dashboard.md) | It works only on this computer |
| A stale report, or a change to the dashboard | [Progress and reports](CONTEXT.md#progress-and-reports) | Check the source files before any refresh |

Run each workspace’s commands from its own folder, unless the command starts with a path from the main folder. The branch and privacy rules count everywhere. Read [the notes about this computer](setup/computer.md) before you run Blender, Codex or a build, and before a push.

**Branches.** Work on `claude/amazing-darwin-zn55hn`. Check the latest `main` for published changes first. GitHub Pages publishes from `main`, so keep every change off `main` until Ben says yes to publishing. Ask him before each push. New pictures of a pose stay out of every commit and push until he looked at them. Drafts for his phone go to [the review site](setup/iphone-review.md).

## Checks and approvals

Ben chose these rules on December 29, 2026. All three workspaces and the app code follow them. Other pages link here.

1. **The AI of a different company checks the work.** Codex checks what Claude made. Claude checks what Codex made. ChatGPT counts as Codex. Another chat or another model of the same company does not count.
2. **No swap.** If the other AI is not available, the work waits for its check. Say so.
3. **Both AIs make things.** Ben chose this on December 31, 2026, because he has Claude Max now. [This table](_manager/workers.md#who-does-what) shows who starts with what.
4. **The checker only reports.** It starts fresh, reads the real files and pictures, and changes nothing. The AI that made the work corrects it, and then it is checked again. After three rounds with the same problem, stop and tell Ben.
5. **A check belongs to exact files.** Save it with [record_review.py](exercise-cards/tools/record_review.py). It names both AIs and their models. If one of the files changes, the check does not count any more. For app code, write both AIs, the commit and the result in the stage's `output/check.md`.
6. **Only Ben approves poses, videos, app stages and publishing.** Save his answer with [approve.py](_tools/approve.py), with his own words and the codes that the dashboard shows. In the [live dashboard](_manager/dashboard.md) he can press the buttons himself. An AI never presses them for him. Never write `approved.md` by hand. A changed picture or video needs a new yes.
7. **Older checks and approvals stay valid** while their files stay the same. Nobody wrote down which AI made them, so their AI is unknown. Never add a name later.

| Step | It opens when |
|---|---|
| Card | the script, the check of the notes and the check of the card pass |
| Posing | the script, the check of the form sheet and the check of the brief pass |
| Filming | the brief, the form check and the pose check still fit, and Ben approved that character |
| Into the app | the clip check and the video check still fit, and Ben approved that video |

[records.py](_tools/records.py) holds these rules for every script. The film and app scripts stop by themselves when something is missing. After a change to it, run `python -B _tools/test_records.py`.

## How Ben likes to work

- Simple English and short answers. Everyday words on the cards.
- **He does not want to copy texts from one chat to another.** Hand work over in [Open work](START-HERE.md#open-work), also when the other company's AI has to check or fix something. The next chat reads it there.
- Tell him what changed and what is not done. Ask one clear question when you need a decision.
- When sources disagree, use the answer that most of them give.
- When something looks or works wrong, such as an elbow that does not bend like a real one, look up how professionals solve it before you try a fix. Use good sources and name them. Then fix the cause, and compare the result with the real thing. [The rescue page](_manager/rescue.md) shows the steps.
- No paid services, login or tracking. Ask him before you install anything.

## Files to protect

Keep private books, extracted pages, model files and credentials out of this public repo. The 3D bodies exist only on Ben’s computer and in his private copy. After each change to one, run `python -B _tools/backup.py` for a [new copy](_tools/backup.py). It knows the place. Never write that place in a page. Do not open the `mesh` files in `_shared/body/`: they are millions of letters of shape data. Keep review history, original references and credit records. Preserve the stable exercise slugs and character IDs when labels change. Never approve a pose or video on Ben’s behalf. Only send card text to the app on his request. Never write his personal email address into a file or a commit.
