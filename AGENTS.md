# Workout app - build workspace

Start with the [project map](CONTEXT.md). The three ICMs share exercise IDs and feed one iPhone app. Stage numbers are local to each ICM. Name the workspace when you hand work to another chat.

| Request | Where to start | Where to stop |
|---|---|---|
| Overall status, next task or progress | Run `python -B exercise-cards/tools/status.py` from this folder | Report the open checks and pending work. This command only reads files. |
| App UI, scoring, plans or offline use | [App stages](CONTEXT.md#app-stages), then the matching guide below | That app stage’s check |
| Research, exercise numbers, notes, card text, AI checks or form sheets | [Cards instructions](exercise-cards/AGENTS.md) and [stages](exercise-cards/CONTEXT.md) | Follow that workspace’s review rules |
| Character rigs, exercise briefs, poses or clips | [Animation instructions](animations/AGENTS.md) and [stages](animations/CONTEXT.md) | Ben’s approval at the relevant step |
| Dashboard or a stale report | [Tracker workflow](CONTEXT.md#progress-and-reports) | Verify the source files and working copy before any refresh |

Run each workspace’s commands from its own folder unless the command gives a path from the project root. The app rules below govern work on the app. The branch and privacy rules apply everywhere.

Work on `claude/amazing-darwin-zn55hn`. Check the latest `main` for published changes before editing. GitHub Pages publishes from `main`. Ben approved the [bottom-left character picker](stages/01_body-tab/references/character-picker.png) for this release. Keep future changes off `main` until he explicitly approves them. App 01 passed on December 28, 2026. See [where we are now](START-HERE.md#where-we-are-now), and update that section when you finish a task. Read the [latest review](stages/01_body-tab/output/check.md) before continuing.

## iPhone review for each app stage

Ben approved [Workout · iPhone Review](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/) for anyone with the link, without sign-in. Use this separate Site for drafts. Never send a `*.preview.chatgpt.site` portal, localhost or a workspace address as the phone link. Those portals have repeatedly denied Ben access.

1. Follow [the review build and access check](app/README.md#publish-an-iphone-review-build). Update the existing Site from the tested working branch. Git pushes to workout-app do not refresh it.
2. Run `python3 _tools/check_review.py` from the repo root against that build. A local test or an HTTP 200 alone can miss a sign-in page or an older version.
3. Give Ben the verified review URL, the tested commit and direct links to the comparison images. If verification fails, fix it or report the blocker and give the images. Keep the iPhone check open until Ben confirms it.

The GitHub Pages link shows the approved release. Even when review access fails, keep `main` unchanged until Ben explicitly approves publishing.

## Where things live

| Folder | What it holds |
|---|---|
| [CONTEXT.md](CONTEXT.md) | the six stages and their order |
| `stages/` | one folder per stage, each with its instructions |
| `_shared/` | the rules, names, data, 3D body and mockups. These stay the same in every stage |
| `app/` | the app's code. Every stage adds to it |
| `_tools/` | scripts for data checks, link checks and statue lighting |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| asked to do a stage | that stage's `CONTEXT.md` in `stages/` | its Check |
| asked to work on a character, statue or body | [characters.md](stages/01_body-tab/characters.md) and the [latest review](stages/01_body-tab/output/check.md) | Ben’s visual review |
| asked to start or continue | the lowest stage in [CONTEXT.md](CONTEXT.md) that is not complete | its Check |
| asked for app stage checks | `stages/*/output/check.md` | report which app stages pass |
| asked to change a rule or name | the file in `_shared/`, then the code | the stage's Check |

## Rules for every stage

1. Do one stage, then stop. Ben tests it before the next one starts.
2. Read only the files listed under Inputs. Do not open the `mesh` files in `_shared/body/`. They are millions of letters of shape data.
3. Every stage uses the [shared character rules](_shared/characters.md) and [28 muscle groups](_shared/data/muscles.json). Use the exact IDs in `_shared/contract.ts`. Keep the single person icon on Body and the saved character choice across screens.
4. `_shared/` wins over the mockups. The mockups show the look only. Their exercises and numbers are old.
5. Add to the code in `app/`. Do not start over or rewrite another stage's work.
6. No paid services, login or tracking.

## Working on Ben's computer

Checked December 28, 2026. It is a Windows computer.

- **No Node.js.** `npm test` and `npm run build` cannot run here. They run on GitHub after a push to the working branch. Watch them with `gh run watch`. Ask Ben before each push.
- **The iPhone Review Site is a ChatGPT Site.** Claude has no tool to update it. If you cannot update it, tell Ben. Then the phone test needs his clear yes to publish on `main`.
- **Blender 5.3.1 and ffmpeg 9.1 are installed** for Animations 03 and 04. See [how to start them here](animations/setup/tools.md#on-bens-windows-computer). Ask Ben before you install anything else.
- Run the Python checks before each push: `python _tools/check_data.py`, `python _tools/links.py` and `python -B exercise-cards/tools/status.py`.
- Git has no name or email set. Use Ben's GitHub noreply address for a commit, never his personal email.
- Several chats can share this folder. Check `git status` first, and do not undo changes that you did not make.

## How Ben likes to work

- Simple English and short answers. Everyday words on the cards.
- Tell him what changed and what is not done. Ask one clear question when you need a decision.
- When sources disagree, use the answer that most of them give.

## Files to protect

Keep private books, extracted pages, model files and credentials out of this public repo. Keep review history, original references and credit records. Preserve the stable exercise slugs and character IDs when labels change. Never approve a pose or video on Ben’s behalf. Only send card text to the app on his request.
