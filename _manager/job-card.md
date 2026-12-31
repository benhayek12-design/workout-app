# The job card

One job: how work is written down, taken and handed in. The manager writes one card for each open job into [jobs/](jobs/). A worker in the background and a chat that Ben opens use the same list, the same cards and the same checks.

## Take and hand in

From the main folder. `ChatGPT` is `codex`.

```
python -B _manager/manager.py take --ai claude
python -B _manager/manager.py hand-in ID --model "your model" --result done --did "..." --tested "..." --unsure "..."
```

1. **Take.** You get the next free job for your company, and its card. Checks come first, then repairs, then new work. Add the ID when Ben names a job. No other chat can get the same job or the same files.
2. **Work.** Read what point 2 of the card names. Change only the files of point 3. Write down what you are not sure about, because the checker looks there first.
3. **Hand in.** The manager compares the files, runs the tests of the card and gives the job to the other company. It refuses a change outside the job. When that change is right, say why with `--also "FILE=why"`.
4. **Check.** The checker takes the job in the same way and only reports: `--result pass`, or `--result fix --fix "..."` once for each fault. For a pose it also answers each question of the card: `--answer "1: yes yes no yes"`.
5. Every answer ends with the next free job. Tell Ben in a few short lines what changed and what waits for him. Then take the next job only if he asked for more than one.

One chat has one job at a time. If you cannot go on: `give-back ID --why "..."`. If you have no Python, or see the project only on GitHub, read the card and tell Ben that this chat cannot take a job.

## The ten points of a card

| Point | What stands there |
|---|---|
| 1. Goal | One sentence: what is there when it is done |
| 2. Read | The exact files, and pictures to look at. A script counts the letters and divides by four. A job with more than 8,000 is refused |
| 3. May change | The exact files or folders. Nobody else can change them until the job is done |
| 4. Waits for | Other jobs, an approval, a body move or a skill of the film script |
| 5. What comes out | The same files, and for which characters |
| 6. How it is checked | Tests that the manager runs itself, and what the other AI compares |
| 7. Who checks | Always the other company |
| 8. If it fails | The faults come back on the card. After three rounds: [the rescue page](rescue.md) |
| 9. Done when | Something that anybody can check |
| 10. What comes next | The next job, or Ben's look |

## Add a job

Steps of an exercise come from `plan`. No free job? Then the texts of the next exercises can always go on:

```
python -B _manager/manager.py plan --until brief --next 3
python -B _manager/manager.py plan --until install --exercises barbell-row
```

The first line takes the next three exercises, in the order of their body moves. The second goes on until the videos are in the app. Everything else is a small JSON file, and then `python -B _manager/manager.py add FILE`:

```json
{"subject": "hips-in-the-squat", "step": "move", "title": "Hips in the squat, David and Hercules",
 "goal": "...", "inputs": ["..."], "outputs": ["..."], "support": ["..."],
 "writer": "codex", "reviewer": "claude", "done_when": "...", "stop_when": "...",
 "tests": ["animations/_tools/test_film.py"], "needs": ["ANIM-0012"], "next": "...", "look": "Does the test page look right?"}
```

| `step` | For | It always reads |
|---|---|---|
| `notes`, `card`, `form`, `brief`, `pose`, `film` | one exercise. `plan` fills everything in | the page of its stage and its check |
| `move` | a repair of a body move | [body moves](../animations/stages/01_character/moves/CONTEXT.md) |
| `script` | a change of the film scripts | [how to change them](../animations/_tools/CONTEXT.md) |
| `install` | approved videos into the app | [the stage](../animations/stages/05_add-to-app/CONTEXT.md) |
| `manager` | a change of the manager | [the manager](AGENTS.md) |
| `page` | a page of the project | [the project map](../CONTEXT.md) |
| `app` | a stage of the app | what you write in `inputs` |

- `support` holds files that are opened only when needed. They do not count as reading.
- `needs` waits until the other job is done. `after` waits until it is done, or stopped, or with Ben.
- `look` is the question for Ben. After a passed check the job waits for his yes or no. His yes belongs to the exact files that were checked.
- `start` is `check` or `fix` when the work exists already, `look` when a pose or a video only waits for Ben's look, and `ask` with a `question` when only Ben can go on.
- `rank` is 0. A lower number comes first in the list.
