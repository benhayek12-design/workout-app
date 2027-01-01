# The manager opens the chats

One job: what is built, what was tested and what is missing, so that a fresh chat can finish it. Written on January 1, 2027. When it is finished, move what stays true into [the manager](AGENTS.md) and [the workers](workers.md), and delete this page.

## What Ben wants

1. The manager chat is Claude. It shows him a numbered list of open items in simple English. He says which ones to start.
2. The manager opens a chat for each one, for Claude jobs and for ChatGPT jobs. The card of MAN-0131 names only Codex, but both count. He never has to open a chat himself, and he never copies a text.
3. Codex runs on his ChatGPT subscription. No key and no extra bill.
4. He sees how much each chat and each job used, over time.
5. **No locked folders or files.** What a chat may do stands in the files: on its card and in [the job card page](job-card.md#when-the-manager-opened-your-chat). The manager only compares the files afterwards, as it does for every chat.
6. **The prompt only says where to start.** Every instruction has its home in a page.
7. **Only Claude Code and Codex, never a normal chat.** A normal Claude or ChatGPT chat can't see this folder. Every chat starts in the main folder of this project, sees the ICM folders, and reads and changes the real files. The tools below fit to that: `start_session` opens a Claude Code chat, and `codex app-server` opens a Codex chat. Give `thread/start` the main folder as its `cwd`.

## Tested on this computer

| What | Result |
|---|---|
| Sign-in | `codex login status` says "Logged in using ChatGPT" |
| Open a chat with `codex app-server`, `thread/start`, without a question | It works and costs nothing. Its source is `vscode`, the same as the chats of the app. So it should show up in Ben's app. Nobody looked there yet |
| Open a Claude chat | The Claude app gives its chats the tool `start_session` of `ccd_session`. Use `initiation: "user_asked"`, `context: "fresh"` and `use_worktree: false`, so the chat works in this folder. The app tells the manager chat when it is finished. Seen in the description of the tool, not tried here |
| The ChatGPT app | It is installed, and Windows knows links that begin with `codex://`. The program also has `codex app PATH`, which opens the app, and `codex queue`, which sends a message to an existing chat. None of them was tried. Look up in OpenAI's documentation which one opens a new chat in the app |
| How full is a Claude chat, and the plan | The tool `get_usage` of `ccd_session_mgmt` says it. It works |
| Writing in the normal mode of Codex (`:workspace`) | It wrote a file in a test folder |
| Blender in the sandbox | It loaded David's body, found the graphics card and saved a small picture. Nobody looked at the picture, and it is not proven that the card made it. The film scripts did not run there yet |
| Python in the sandbox | Only with its full path. `python` alone is not found |
| Git in the sandbox | It refuses the folder, because the chat is another Windows user. `GIT_CONFIG_COUNT` with `safe.directory` helped. `manager.py take` still failed, because the manager removes the Git settings of its caller. So the manager has to take the job and hand it in from outside |
| [usage.py](usage.py) | It read 16 chats of this project in 4 seconds, and the next look took no time. It saves only counts, times and titles, in `.local/`. It finds a Codex chat only when the name of the project stands near its beginning |

The weights in `usage.py` come from [Claude's prices](https://platform.claude.com/docs/en/about-claude/pricing) and [OpenAI's rate card](https://help.openai.com/en/articles/20001106-codex-rate-card): text read again counts 0.05, written text counts 5. They were found with a search, so open both pages once.

## Not tested, and not finished

Two jobs on the list: first opening the chats, then the usage page.

[delegate.py](delegate.py) is a first version. **It never ran.** It calls three things that do not exist yet:

- `take(ai, id, opened)` and `chat_is(id, thread, before)` in `chats.py`. They save which chat has the job. `show` must then give that chat back.
- `give_back(id, why, usage)` in `chats.py`, and `save()` in `usage.py`.
- `chat_minutes` in [settings.json](settings.json).

Then these are missing:

1. The commands `open ID`, `items` (the numbered list for Ben) and `usage` in `manager.py`. Then name them in [the manager chat](manager-chat.md).
2. A Claude chat knows its number from `CLAUDE_CODE_SESSION_ID`, a Codex chat from `CODEX_THREAD_ID`. Save it with `take`, and write the tokens of the job into its report at `hand-in`. Mark it as a chat there, or the day counts twice. Background workers write their tokens there already. Keep the report short, as [point 7 of the next plan](next-plan.md#what-ben-wants) says.
3. A usage page in the dashboard: by day, by job and by chat. Chat titles may only show in the live version, never in the saved report, because that one is public.
4. Real tests in `test_delegate.py`. It fails on purpose until they exist.
5. One real try with a small job, before a big one. Count the start with `book`. Look at whether the chat shows up in Ben's app.
6. Start only the jobs that Ben chose. `run` starts every free job, and it has no way to name one.
7. One small try with a Claude Code chat too.
8. The proof for both kinds: the new chat names its main folder, finds `AGENTS.md` and its card by itself, and changes one file of its job. Ben sees it in Claude Code or in Codex, not in the list of normal chats.
9. Until this is finished, [the way in the computer notes](../setup/computer.md#ask-codex-for-a-check-from-a-claude-chat) still works for checks. It leaves no chat and no count behind.

Today's checks that a Claude chat started that way, 16 of 34, are in no usage list.
