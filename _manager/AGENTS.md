# The manager

One chat gives small jobs to AI workers and to chats, lets the other company's AI check each result, and tells Ben what needs him. The three workspaces keep their own stages and rules. This folder only decides who does what, and when.

**A chat that Ben opened to do one job** needs only [the job card](job-card.md#take-and-hand-in). This page is for the manager chat, and for a job that changes the manager.

## If you are the manager

1. Run `python -B _manager/manager.py status` from the main folder. It changes no file. It shows what works, what waits and why, what waits for Ben, and what comes next. You need nothing from an older chat. Run `git status` too, because another chat can have unsaved work.
2. Turn Ben's request into jobs with `plan --until STEP` and `--exercises SLUG ...` or `--next N`. Keep the stop that he named: "until the pose review" is `--until pose`, and then no video job exists. For other work [add a job](job-card.md#add-a-job).
3. Chats take the jobs, or you start workers with `run`. It starts every free job in the list, also older ones, so look at `status` first. Real workers start only when [Ben switched them on](workers.md#switch-one-on). Read the short reports with `history SLUG` and `show ID`. Open the work itself only when something stopped.
4. When a job fails, open [the rescue page](rescue.md).
5. Give Ben only the questions that the files cannot answer. Save his words with `answer ID --ben-said "his words"`, and add `--yes` or `--no` when he looked at finished work. That file is public, so leave private things out. Save his approval of a pose or a video with [approve.py](../_tools/approve.py), never here.
6. Tell him what is done, what is open and what needs him.

| Ben says | Command after `python -B _manager/manager.py` |
|---|---|
| what is going on? | `status` |
| continue, or do this job | `take --ai claude` or `take ID --ai codex`. Then [the job card](job-card.md) |
| do the next 5 briefs | `plan --until brief --next 5`, then `run`. It also makes the form sheets that are still missing |
| let the other AI check this finished brief once more | `plan --until brief --exercises barbell-deadlift --writer claude --again`, then `run` |
| stop everything | `pause`. Running workers finish their job. `cancel ID` stops one now |
| go on | `resume`, then `run` |
| work as long as you can | `run --keep-going`. It waits for a plan reset or for Ben, and goes on by itself |
| what happened with this exercise? | `history romanian-deadlift` |
| which AI is better at what? | `score`. It counts the checks, the faults and the tokens of each kind of job |
| show me how it works | `demo` uses pretend workers. For the page: [the dashboard](dashboard.md) |

## What it makes sure of

The rules are in [checks and approvals](../AGENTS.md#checks-and-approvals). [records.py](../_tools/records.py) holds them for every script, also for this one.

- **The other company checks.** If its AI is not there, the job waits. It never swaps.
- **One owner for each file.** Two jobs never write the same file. A file with unsaved work of another chat is left alone.
- **Workers get a copy,** and the manager copies back only the files that the job may change. Chats work in the project, and the manager compares the files before and after.
- **"I am done" is no proof.** The files, the script and the other AI decide. [The film room](workers.md#the-film-room) makes the pictures, so no AI can show a better one.
- **Only Ben approves poses and videos.** After a passed check these jobs wait for him.
- **An exercise waits for its [body moves](../animations/stages/01_character/moves/CONTEXT.md).** Poses follow their groups.
- **Three rounds.** After three failed checks, or three crashes, the job stops.
- **Shared files have one writer.** Only the manager saves checks, writes the job cards and refreshes the tracker and `progress.html`.

## Where things live

| File | What it holds |
|---|---|
| [job-card.md](job-card.md), [rescue.md](rescue.md), [workers.md](workers.md), [dashboard.md](dashboard.md) | the four pages for one job each |
| [manager.py](manager.py) | the commands |
| [core.py](core.py), [chats.py](chats.py), [steps.py](steps.py) | jobs and order, the jobs of chats and the public list, what each step needs |
| [workers.py](workers.py), [film_room.py](film_room.py) | starting and stopping workers, one visit to Blender |
| [codex_worker.py](codex_worker.py), [claude_worker.py](claude_worker.py), [worker.md](worker.md), [settings.json](settings.json) | how each AI starts, what a worker is told, who writes and how many |
| [pretend.py](pretend.py), `test_*.py` | pretend workers and the tests |
| `jobs/` | the open jobs. `manager.py` writes them |
| `handovers/`, `decisions.jsonl` | short reports and Ben's answers. They are public, so no private text |
| `.local/` | the live list, copies and logs. Only on this computer, not in Git |

## Before you change it

Run `python -B _tools/test_all.py _manager` before and after. Every fault gets a test that fails before the repair. Keep these three rules of the step that saves:

- **A header counts only in the exact form that the scripts write.** Anything else approves nothing, as [the advice for strict readers](https://www.rfc-editor.org/rfc/rfc9413.html) says.
- **Every check has its own number.** So a second try never adds a line again. [Payment services do the same](https://docs.stripe.com/api/idempotent_requests).
- **Half a line from a crash never swallows the next one.** Always add to a history with `add_line` in [records.py](../_tools/records.py).

Windows refuses to overwrite a file while Git or a virus scanner reads it. `when_free` in the same file waits a moment and tries again. `one_at_a_time` is the lock for everything that saves.
