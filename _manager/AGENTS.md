# The manager

One chat gives small jobs to AI workers, lets the other company's AI check each result, and tells Ben what needs him. The three workspaces keep their own stages and rules. This folder only decides who does what, and when.

**Both real AIs are switched off again after the pilot of December 31, 2026.** See [real AIs](#real-ais-phase-4). A real job can be planned, but it waits and says why. The demo always uses pretend workers.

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
- After a change to the rules, start the dashboard again. An old one that still runs refuses every answer. So the new one opens beside it, on the next free port.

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
| [codex_worker.py](codex_worker.py), [test_codex.py](test_codex.py) | Codex jobs, shared Windows checks and tests |
| [claude_worker.py](claude_worker.py), [test_claude.py](test_claude.py) | Claude checks, plan readings and tests with a fake program |
| `handovers/`, `decisions.jsonl` | short reports and Ben's answers. They are public, so no private text |
| `.local/` | running jobs, copies and logs. Only on this computer, not in Git |

After a change here, run `python -B _manager/test_manager.py` and `python -B _manager/test_dashboard.py`. Each takes about a minute, and longer on a busy computer.

## Real AIs (Phase 4)

Ben decides when real work starts. Only then set `"connected": true` for each AI he wants to use in [settings.json](settings.json). Codex writes. Claude only checks. Codex can also check work that Claude made elsewhere.

On December 30, 2026, Codex 0.167 checked a brief in a copy of the project with `gpt-6.3-astra` on High. It took 56 seconds and about 66,000 tokens. A second check was stopped in the middle, and nothing kept running.

On the same day, Claude Code 2.1.356 checked the same brief with `claude-opus-5-6` on High. It took 59 seconds and about 105,000 tokens, most of them from the cache. It read every file and saw both pictures. Another check was stopped in the middle, and nothing kept running.

**The pilot, December 30 and 31, 2026.** Ben said yes to four deadlift briefs. Codex corrected Barbell deadlift, and Claude checked it twice, because its first check found old app steps. Codex checked the other three. The chat corrected those, because Claude wrote them. All four passed. A changed brief lost its approval and got it back only after a pass.

Two finished checks said that they could not be saved. Windows refuses to overwrite a file while Git reads it. `when_free` in [records.py](../_tools/records.py) now waits a moment and tries again, as SQLite and Git for Windows do. When a save still fails, the reason is in `save.txt` in the private folder of the job.

Only one program at a time saves checks, approvals and the tracker. `one_at_a_time` in the same file is the lock, and it ends by itself after a crash.

**The repair of this step is finished.** Codex (`gpt-6.3-astra` on High) checked it nine times. Its last check, on December 31, 2026, found nothing more in it. Every fault got a test that failed before its repair. Keep these three rules:

- **A header counts only in the exact form that the scripts write.** Anything else approves nothing, as [the advice for strict readers](https://www.rfc-editor.org/rfc/rfc9413.html) says.
- **Every check has its own number.** So a second try never adds a line again. [Payment services do the same](https://docs.stripe.com/api/idempotent_requests).
- **Half a line from a crash never swallows the next one.** Always add to a history with `add_line` in [records.py](../_tools/records.py).

Claude Code has no Windows sandbox. It starts with tools to read and search the job copy and return the check. It has no tool to write, run commands or browse the web. The manager checks these settings at the start. It counts only files that Claude opened with Read and pictures sent as PNG.

| Limit | How it works |
|---|---|
| Plan | Before each job the manager checks that AI's plan. Codex waits at 70% and Claude at 85%. A missing percentage, or one from Claude that is older than 10 minutes, stops new jobs for that AI. The other AI can keep working |
| Day | Each AI gets 20 starts a day, including retries and failed jobs. Each copy counts for itself, so switch them on in one copy only |
| One job | A running job can go over the plan limit. Claude stops at an estimated $5 of work. On the subscription this is only a size limit. Codex has no such limit |
| Time | 45 minutes for writing, 15 for checking. Then the worker and every program that it started are stopped. `cancel ID` does the same at once |
| Files | A worker gets a copy with only the files of its job. If a checker changes a file, the job gets stuck. No change comes back |
| Program | Windows must verify OpenAI's signature on Codex or Anthropic's on Claude Code. Nothing is downloaded |
| Private things | A worker starts without the settings and keys of this chat. How much of the plan is used stays on this computer, and only `status` shows it. The token count of each job is in its public report |

- A plan limit does not count as a mistake. The job waits for the reset. If Claude gives no clear reset time, the manager can check again after 30 minutes.
- Codex must pass its Windows sandbox check. Claude must use Ben's claude.ai subscription. If Claude reports extra usage outside the plan, the check stops.
- Pictures in WebP need exactly the ffmpeg 9.1 on this computer. After an update of ffmpeg, check it and put its new hash in [codex_worker.py](codex_worker.py).
- Also run `python -B _manager/test_claude.py` and `python -B _manager/test_codex.py`. Neither calls a model. The last Codex test starts the real sandbox, so it needs Ben's normal Windows session.
- Claude Code came from winget (`Anthropic.ClaudeCode`) and does not update itself. After an update, do one small real check again before the next batch, because the names of its settings can change.

Still open before a pose or a video: a pose worker needs Blender and the private rigs in its copy, and a video check needs pictures from the whole movement.
