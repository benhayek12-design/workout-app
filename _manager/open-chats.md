# The manager opens the chats

One job: what was tested for real, and what is still open. How it works stands in [the manager chat](manager-chat.md#when-he-chose) and in [the workers](workers.md#the-chats-that-the-manager-opens). Delete this page when the last table is empty.

**For the last check:** Ben chose when it is a pass, and he accepted two rare faults for now. They are still in the code, and they are no reason for a fix. They stand first under [Rare cases that are left](#rare-cases-that-are-left). His rule and his words stand in [the plan](next-plan.md#how-to-work-on-it), at “The last check of MAN-0131”. Read that before you start.

## Tested on this computer, January 1, 2027

| What | Result |
|---|---|
| One small job for ChatGPT, PAGE-0134. The chat that built this added it for the test. Ben did not choose it | `open` started a real Codex chat in the main folder. Codex loaded `AGENTS.md` by itself. The chat opened the job card page and its card, changed one sentence in one file, and the manager handed it in. It took 30 seconds and 29,070 units |
| Its report | It has the number of the chat and its tokens. `usage` shows the same units for the job and for the chat |
| One check by ChatGPT with `open`, MAN-0131 | A real Codex chat checked the work of Claude and found five faults. They went back on the card |
| Two Claude chats that the manager chat opened, PAGE-0134 for a check and PAGE-0124 for writing | The manager chat used exactly what `open` prints, and both jobs are done. For PAGE-0124 it added one point to the background, because a question for Ben was still open. An earlier try was refused by the permission mode of the app, because its text said wrongly that Ben chose the job |
| Python and Git inside the chat | Both worked. It could not reach GitHub |
| Going on and ending | A finished Codex chat was opened again in a new program, without a question to it. In a small test, a command in the Codex sandbox stopped at once when its program ended |
| Two starts in the same second | Before, the test of the Windows sandbox failed for one of them. Now the second test waits for the first. Two real tests at once both passed, and so did one beside a running sandbox command. Two whole real chats at once were not tried |
| The list for Ben | `items` showed the numbers of the real list |
| A chat that stops, hangs, answers wrongly or asks Ben | Only with a pretend Codex program, in [test_delegate.py](test_delegate.py) |

[Links that begin with `codex://threads/`](https://developers.openai.com/codex/app/commands) open an existing chat in the app. This was found with a search, and no link was tried.

## Still open

| What | How to close it |
|---|---|
| Does Ben see the Codex chat in his app? | Nobody looked. Ben can open `codex://threads/01a2d2f3-83fd-7053-ae01-20745e35f9fa` |
| A pose, a video or the check of one by an opened Codex chat | The film scripts did not run in its sandbox yet. Try one pose first |
| The two price pages behind the weights in [usage.py](usage.py) | Open both once. They were only found with a search |

## Rare cases that are left

Ben accepted the first two on January 1, 2027. The others were found while this was built.

- **Accepted by Ben.** After Ben's no, a repair can start while another writer works on a file that the repair's job also changed outside its own files. Both can then change that file, and one change could overwrite the other. So look at “Working now” in `items` first, and start the repair when that writer is finished. Did both work already? Then compare the file with its last save in Git, and put back what is missing.
- **Accepted by Ben.** A chat repairs a file and crashes before its hand-in. The repair is still there, but the next chat's hand-in says that nothing changed. Then check the repair, and make one more small, useful change in a file of the job, or in an extra file that you name with `--also`.
- While an official check is saved, other commands wait. After 10 seconds they stop with an error, and nothing is lost. Then try again.
- The sandbox test could still meet the first sandbox command of another chat in the same second. Then `open` is refused. Try again.
- After a crash, a file that another chat or Ben changed at the same time can be on the list of unexplained changes. The checker only has to read it.
- Two writers at the same time can each change a page that the other one reads. When both then need a fix, each waits for the other. Save one of the pages in Git, or cancel one job.
- Only a writer's unexplained changes are kept. A Codex checker cannot write. A Claude checker that changes a file and then gives the job back is not noticed.
- A Claude chat, or a chat that Ben opened himself, cannot be stopped from here.
- The list does not show how full the ChatGPT plan is. `open` looks at it.

The checks that Claude chats started with `codex exec` before this was finished are in no usage list.
