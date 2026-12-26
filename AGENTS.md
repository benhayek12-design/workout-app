# Workout app - build workspace

This folder holds the finished plan for a free iPhone workout app and builds it in six stages. The working app comes out in `app/`.

Work on `claude/amazing-darwin-zn55hn`. Check the latest `main` for published changes before editing. GitHub Pages publishes from `main`. Ben approved the [bottom-left character picker](stages/01_body-tab/references/character-picker.png) for this release. Keep future changes off `main` until he explicitly approves them. Stage 01 remains open for the iPhone check. Read the [latest review](stages/01_body-tab/output/check.md) before continuing.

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
| asked for status | `stages/*/output/check.md` | report which stages pass |
| asked to change a rule or name | the file in `_shared/`, then the code | the stage's Check |

## Rules for every stage

1. Do one stage, then stop. Ben tests it before the next one starts.
2. Read only the files listed under Inputs. Do not open the `mesh` files in `_shared/body/`. They are millions of letters of shape data.
3. Every stage uses the [shared character rules](_shared/characters.md) and [28 muscle groups](_shared/data/muscles.json). Use the exact IDs in `_shared/contract.ts`. Keep the single person icon on Body and the saved character choice across screens.
4. `_shared/` wins over the mockups. The mockups show the look only. Their exercises and numbers are old.
5. Add to the code in `app/`. Do not start over or rewrite another stage's work.
6. No paid services, login or tracking.
