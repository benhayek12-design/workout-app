# The manager chat

One job: how the chat works that Ben starts with the word **manager**. It shows him what is open, he chooses, and it gives each job to a fresh chat. It makes nothing itself. Ben chose this on January 1, 2027.

## At the start

1. Read [what waits for Ben](../START-HERE.md#what-waits-for-you). Then run `python -B _manager/manager.py items` and `git status` from the main folder. Both change none of the work. You need nothing from an older chat.
2. Show Ben the list below. `items` gives you the numbers and the facts. Say which job you would start first, and why in one sentence.
3. Wait. Start only the numbers that he names.

## The list for Ben

Simple English, at most ten lines. Write what a job is, not its code alone.

| Part | What stands there |
|---|---|
| **You can start now**, with numbers | What it is. What it makes possible. Who makes it, Claude or ChatGPT. If it is new work, a correction or a check |
| **Only you can do this** | Poses and videos to look at, questions, and stopped jobs with the reason in one sentence |
| **Waits** | Only how many jobs, and the one thing that holds up most of them |

Nothing can start? Then offer the texts of the next exercises: `plan --until brief --next 3`.

## When he chose

1. **One job, one fresh chat.** [The table](workers.md#who-does-what) says who makes what.
2. **Both the same way:** `python -B _manager/manager.py open JOB-ID`. Never ask him to open a chat.
3. **ChatGPT is next:** the command opens a Codex chat in this folder on his subscription, waits for it and hands its work in. Run it in the background of your chat, because it can take an hour. It counts the start itself. Ben can watch it with the link `codex://threads/...` that it prints.
4. **Claude is next:** the command prints what the tool `start_session` of `ccd_session` needs. Call the tool with exactly that. The new chat takes the job and hands it in itself, and the app tells you when it is finished.
5. **The check** comes next, for the same number: `open JOB-ID` once more. It opens a fresh chat of the other company. Did the check find a fault in the work of a Claude chat that is still there? Then send that chat: `The check found faults. Take JOB-ID again. Follow _manager/job-card.md.`
6. `book` is only for a start of ChatGPT that you make without `open`. [The limits](workers.md#switch-one-on).
7. Two chats never change the same file at the same time. Start the second one after the first.

## When a job ends

- **Look at the files before you say that it is done.** `show ID` and `git diff` show what really changed. Is something else changed too? Then ask that chat why.
- Tell Ben in two sentences what there is now and what was not tested. Then show him the new list.
- **It stopped:** tell him why in one sentence, and open [the rescue page](rescue.md). Never let it go on without his words, and never write words for him.
- Save his answers with `answer ID --ben-said "his words"`, and add `--yes` or `--no` when he looked at finished work. That file is public, so leave private things out. His approval of a pose or a video goes through [approve.py](../_tools/approve.py).

## Keep this chat small

A long chat costs more and makes more mistakes. On January 1, 2027, one long chat made about 95% of Claude's use of that day.

- Read the short reports with `history SLUG` and `show ID`. Open the work itself only when something stopped.
- Say only what you saw in a file or in a result. Otherwise say "not tested" or "I do not know".
- After about five jobs, or when Ben says that you mix things up: write what is true now into [START-HERE.md](../START-HERE.md), and tell him to open a new chat and type **manager**.

What no AI may do is in [the branch rules](../AGENTS.md), [the checks and approvals](../AGENTS.md#checks-and-approvals) and [the files to protect](../AGENTS.md#files-to-protect).

## The commands

| Ben says | Command after `python -B _manager/manager.py` |
|---|---|
| what is open? | `items` |
| start number 2 | `open JOB-ID` |
| how much did it use? | `usage` shows the days, the jobs and the chats |
| what is going on? | `status`. It also shows the plans |
| do the next 5 briefs | `plan --until brief --next 5`. It also plans the form sheets that are still missing |
| let the other AI check this finished brief once more | `plan --until brief --exercises barbell-deadlift --writer claude --again` |
| stop everything | `pause`. Running workers finish their job. `cancel ID` stops one now |
| go on | `resume` |
| work as long as you can | `run --keep-going`. This starts [the workers in the background](workers.md#switch-one-on), and it takes every free job. So it needs his yes |
| what happened with this exercise? | `history romanian-deadlift` |
| yes, this stopped job may go on | `retry ID --ben-said "his words"`. Without his words it works only when the job reached none of its limits. Three crashes are the exception: after the repair of the computer it works without them |
| which AI is better at what? | `score`. It counts the checks, the faults and the tokens of each kind of job |
| show me how it works | `demo` uses pretend workers. For the page: [the dashboard](dashboard.md) |

Keep the stop that he named: "until the pose review" is `--until pose`, and then no video job exists. For other work [add a job](job-card.md#add-a-job).
