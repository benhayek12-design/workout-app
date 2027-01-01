# The manager

One chat gives small jobs to AI workers and to chats, lets the other company's AI check each result, and tells Ben what needs him. The three workspaces keep their own stages and rules. This folder only decides who does what, and when.

| You are | Read |
|---|---|
| the manager chat. Ben typed **manager**, or he wants to know what is open | [the manager chat](manager-chat.md) |
| a chat with one job | [the job card](job-card.md#take-and-hand-in) |
| in front of a job that failed | [the rescue page](rescue.md) |
| changing the manager itself | the rest of this page |

## What it makes sure of

The rules are in [checks and approvals](../AGENTS.md#checks-and-approvals). [records.py](../_tools/records.py) holds them for every script, also for this one.

- **The other company checks.** If its AI is not there, the job waits. It never swaps.
- **One owner for each file.** Two jobs never write the same file. A file with unsaved work of another chat is left alone.
- **Workers get a copy,** and the manager copies back only the files that the job may change. Chats work in the project, and the manager compares the files before and after.
- **"I am done" is no proof.** The files, the script and the other AI decide. [The film room](workers.md#the-film-room) makes the pictures, so no AI can show a better one.
- **Only Ben approves poses and videos.** After a passed check these jobs wait for him.
- **An exercise waits for its [body moves](../animations/stages/01_character/moves/CONTEXT.md).** Poses follow their groups.
- **Nothing goes round and round.** After three failed checks, three crashes or nine starts, a job stops. The faults of the three checks can be different ones. Finished work still gets its check after start nine. After two failed checks the writer is told to find another way. Start nine alone gives no such warning. Only that job stops. All other jobs go on, and only jobs that need it wait. [The limits](workers.md#switch-one-on).
- **Shared files have one writer.** Only the manager saves checks, writes the job cards and refreshes the tracker and `progress.html`.

## Where things live

| File | What it holds |
|---|---|
| [manager-chat.md](manager-chat.md), [job-card.md](job-card.md), [rescue.md](rescue.md), [workers.md](workers.md), [dashboard.md](dashboard.md) | the five pages for one job each |
| [manager.py](manager.py) | the commands |
| [core.py](core.py), [chats.py](chats.py), [steps.py](steps.py) | jobs and order, the jobs of chats and the public list, what each step needs |
| [workers.py](workers.py), [film_room.py](film_room.py) | starting and stopping workers, one visit to Blender |
| [codex_worker.py](codex_worker.py), [claude_worker.py](claude_worker.py), [worker.md](worker.md), [settings.json](settings.json) | how each AI starts, what a worker is told, who writes and how many |
| [delegate.py](delegate.py), [usage.py](usage.py) | the numbered list and the chats that the manager opens, and how many tokens each chat used |
| [pretend.py](pretend.py), `test_*.py` | pretend workers and the tests |
| `jobs/` | the open jobs. `manager.py` writes them |
| `handovers/`, `decisions.jsonl` | short reports and Ben's answers. They are public, so no private text |
| `.local/` | the live list, the token counts of the chats, copies and logs. Only on this computer, not in Git |

## Before you change it

Run `python -B _tools/test_all.py _manager` before and after. Every fault gets a test that fails before the repair. The limits against endless tries follow a professional method: Amazon [takes a message out of the line](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html) after a fixed number of tries, and the other messages go on. Keep these three rules of the step that saves:

- **A header counts only in the exact form that the scripts write.** Anything else approves nothing, as [the advice for strict readers](https://www.rfc-editor.org/rfc/rfc9413.html) says.
- **Every check has its own number.** So a second try never adds a line again. [Payment services do the same](https://docs.stripe.com/api/idempotent_requests).
- **Half a line from a crash never swallows the next one.** Always add to a history with `add_line` in [records.py](../_tools/records.py).

Windows refuses to overwrite a file while Git or a virus scanner reads it. `when_free` in the same file waits a moment and tries again. `one_at_a_time` is the lock for everything that saves.
