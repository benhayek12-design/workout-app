# The manager

One chat gives small jobs to AI workers, lets the other company's AI check each result, and tells Ben what needs him. The three workspaces keep their own stages and rules. This folder only decides who does what, and when.

**No real AI works here yet.** Codex is built in but switched off, and Claude still needs a sign-in. See [real AIs](#real-ais-phase-4). A real job can be planned, but it waits and says why. The demo always uses pretend workers.

## If you are the manager

1. Run `python -B _manager/manager.py status` from the main folder. It changes no file. It shows what works, what waits and why, what waits for Ben, and what comes next. You need nothing from an older chat.
2. Turn Ben's request into jobs with `plan --until STEP` and `--exercises SLUG ...` or `--next N`. Keep the stop that he named: "until the pose review" is `--until pose`, and then no video job exists.
3. Start them with `run`. Read the short reports with `history SLUG` and `show ID`. Open the work itself only when something is stuck.
4. When a result is wrong, look up how professionals solve that problem, and send the worker the method with the correction. The rule is in [how Ben likes to work](../AGENTS.md#how-ben-likes-to-work).
5. Give Ben only the questions that the files cannot answer. Save his words with `answer ID --ben-said "his words"`. That file is public, so leave private things out. Save his approval of a pose or a video with [approve.py](../_tools/approve.py), never here.
6. Tell him what is done, what is open and what needs him.

| Ben says | Command after `python -B _manager/manager.py` |
|---|---|
| what is going on? | `status` |
| do the next 5 briefs | `plan --until brief --next 5`, then `run`. It also makes the form sheets that are still missing |
| let the other AI check this finished brief once more | `plan --until brief --exercises barbell-deadlift --writer claude --again`, then `run` |
| stop everything | `pause`. Running workers finish their job. `cancel ID` stops one now |
| go on | `resume`, then `run` |
| what happened with this exercise? | `history romanian-deadlift` |
| show me how it works | `demo`. It uses pretend workers in a temporary folder |
| open the dashboard | Not a manager command. See [the dashboard](#the-dashboard) |

## The dashboard

Ben opens it with a double click on [dashboard.cmd](../dashboard.cmd), or you run `python -B _manager/dashboard.py`. `python -B _manager/dashboard.py demo` opens a pretend project where he can try every button. The page is [progress.html](../progress.html) in two versions:

| | Live, on this computer | Report, on GitHub or as a file |
|---|---|---|
| Shows | the files as they are now, and the jobs | the last saved report, with its date and a warning when it is old |
| Answers | saves Ben's yes, no and answers | copies his answers, and he pastes them in the chat |
| Buttons | pause, go on, stop, try again, fresh report | none of these |

- **Only this computer can open the live version.** It listens on `127.0.0.1`, needs a new key at each start and refuses requests from other websites. Keep it like that. Never make it public.
- **A yes counts only for the version on his screen.** The dashboard compares the code again and then runs [approve.py](../_tools/approve.py). It saves which button he pressed, and his own words for a no.
- **A no starts a correction.** When each character has an answer, the job goes back to the writer with his reasons.
- After a change to the rules, close the dashboard and start it again. It refuses answers until then.

## What it makes sure of

The rules are in [checks and approvals](../AGENTS.md#checks-and-approvals). [records.py](../_tools/records.py) holds them for every script, also for this one.

- **The other company checks.** If its AI is not there, the job waits. It never swaps.
- **One owner for each file.** Two jobs never write the same file. A file with unsaved work of another chat is left alone.
- **Workers get a copy.** The manager looks at the result first, and then copies only the files that the job may change.
- **The end of a worker is no proof.** The files, the script and the other AI decide.
- **Only Ben approves poses and videos.** After a passed check these jobs wait for him.
- **Three rounds.** After three failed checks, or three crashes, the job is stuck and the manager looks at it.
- **Shared files have one writer.** Only the manager saves checks and refreshes the tracker and `progress.html`.

## Where things live

| File | What it holds |
|---|---|
| [manager.py](manager.py) | the commands |
| [core.py](core.py), [steps.py](steps.py), [workers.py](workers.py) | jobs and order, what each step needs, starting and stopping workers |
| [settings.json](settings.json) | how many workers, who writes and who checks |
| [worker.md](worker.md) | what a worker is told |
| [dashboard.py](dashboard.py), [test_dashboard.py](test_dashboard.py) | the live dashboard and its tests |
| [pretend.py](pretend.py), [test_manager.py](test_manager.py) | pretend workers and the tests |
| [codex_worker.py](codex_worker.py), [test_codex.py](test_codex.py) | Windows worker, limits and tests without a model |
| `handovers/`, `decisions.jsonl` | short reports and Ben's answers. They are public, so no private text |
| `.local/` | running jobs, copies and logs. Only on this computer, not in Git |

After a change here, run `python -B _manager/test_manager.py` and `python -B _manager/test_dashboard.py`. Each takes about a minute, and longer on a busy computer.

## Real AIs (Phase 4)

Codex is built in, and both AIs are switched off. Ben decides when the first real work starts. Then set `"connected": true` for Codex in [settings.json](settings.json). Claude needs its own program and one sign-in from Ben. Until then every check by Claude waits.

Tested on December 30, 2026 in a copy of the project, with Codex 0.167 and `gpt-6.3-astra` on High. One real check of a brief took 56 seconds and about 66,000 tokens. A second one was stopped in the middle, and nothing kept running. A real job that writes files is not tested yet.

| Limit | How it works |
|---|---|
| Plan | Before each job the manager asks Codex how much of the plan is used. From 70% on, or when it cannot read the number, it starts nothing. Jobs that already run can go over it, because Codex has no limit for one job |
| Day | 20 starts, also failed and repeated ones. Each copy of the project counts for itself, so switch Codex on in one copy only |
| Time | 45 minutes for writing, 15 for checking. Then the worker and every program that it started are stopped. `cancel ID` does the same at once |
| Files | A worker gets a copy with only the files of its job. It has no internet, and a check cannot write. The manager looks at the result before it copies anything back |
| Program | Only the Codex on this computer with a valid OpenAI signature. Nothing is downloaded |
| Private things | A worker starts without the settings and keys of this chat. How much of the plan is used stays on this computer, and only `status` shows it. The token count of each job is in its public report |

- When Codex says that the plan is used up, the job waits for the reset. It does not count as a mistake.
- If the Windows sandbox does not work, the job stops. There is no weaker way around it.
- Pictures in WebP need exactly the ffmpeg 9.1 on this computer. After an update of ffmpeg, check it and put its new hash in [codex_worker.py](codex_worker.py).
- After a change here, also run `python -B _manager/test_codex.py`. It uses no AI. Run it from Ben's normal Windows session, because its last test starts the real sandbox.

Still open for the pilot: a pose worker needs Blender and the private rigs in its copy, and a video check needs pictures from the whole movement.
