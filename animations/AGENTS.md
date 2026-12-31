# Exercise animations - workspace

Turns the workout app's statues into short looping exercise videos. Each exercise is posed once, then filmed with all four characters. The MP4s go into `../app/`, and the app plays the one for the character the user picked.

Ben decided: each video plays from one fixed angle. The user never rotates it. So the app plays a plain video and needs no new 3D viewer.

Use the [69-exercise catalog](../exercise-cards/shared/exercises.csv) and [handoff rules](../CONTEXT.md#exercise-catalog). The [app](../stages/02_exercise-cards/CONTEXT.md) uses each slug as the exercise ID. A scheduled exercise may still need app data, a form sheet or approval. Check these before briefing.

## Where things live

| Folder | What it holds |
|---|---|
| [CONTEXT.md](CONTEXT.md) | the five stages in one screen |
| `stages/` | the pipeline, in order |
| `_shared/` | rules, settings, exercise batches and joint lists. These stay the same every run |
| [_shared/methods/](_shared/methods/CONTEXT.md) | how professionals solve a problem, one page per method, with its source |
| [stages/01_character/moves/](stages/01_character/moves/CONTEXT.md) | the 14 body moves: which body passed which move, and which moves each exercise needs |
| `_templates/` | the blank brief |
| `_tools/` | the scripts the stages call. Read [how to change them safely](_tools/CONTEXT.md) before you change one |
| [setup/tools.md](setup/tools.md) | what to install once |
| [quality-plan/](quality-plan/plan-for-ben.md) | the plan that Ben approved on December 31, 2026. Jobs start from [Open work](../START-HERE.md#open-work), never from the plan |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| first time on this computer | [setup/tools.md](setup/tools.md) | the test at the end |
| a character is new, changed or has no `rigged.glb` | [01_character](stages/01_character/CONTEXT.md) | Ben's look at the test pose |
| asked to start or continue | the animation jobs in [Open work](../START-HERE.md#open-work). `python -I _tools/status.py` shows the state of each exercise | that stage's Check |
| a joint, the skin or a body part looks wrong | [body moves](stages/01_character/moves/CONTEXT.md) | the check of the test page |
| starting an exercise | [exercise-cards stage 5](../exercise-cards/stages/05-animations/CONTEXT.md), then [02_brief](stages/02_brief/CONTEXT.md) | the [AI check of the brief](stages/02_brief/ai-check.md) |
| a brief says `status: approved` | [03_animate](stages/03_animate/CONTEXT.md) | Ben's look at `preview.png` |
| Ben approved a preview and the form check passed | [04_render](stages/04_render/CONTEXT.md) | Ben's look at the MP4 |
| Ben approved a clip | [05_add-to-app](stages/05_add-to-app/CONTEXT.md) | the script's result |
| asked for status | run `python -I _tools/status.py` | report what it prints |

## Rules

1. Nothing moves on until it is approved. The [checks and approvals](../AGENTS.md#checks-and-approvals) say who checks what. **Briefs:** the other company's AI checks each one with [this checklist](stages/02_brief/ai-check.md), and a script approves it when every check passes. Ben chose this on December 28, 2026. **Poses and videos:** only Ben approves them. Never write an approval by hand that he did not give.
2. Run commands from this folder, `animations/`.
3. Do not edit the statues in `../_shared/body/`. This workspace only reads them.
4. Git branches and publishing follow [the app's rules](../AGENTS.md).
5. The form comes from the books, through `../exercise-cards/`. Never write a book fact or page that is not in that sheet.
6. Never commit a GLB, FBX or BLEND file. The repo is public.
7. From TalktoFit we take ideas only, in our own scripts. No wrong-form videos, exercises, characters, screens or features. The checked form sheet decides how a movement looks.
8. Only one open job at a time writes to a shared script or list. After a change to a script, the affected pictures are made again and compared before anybody goes on.
