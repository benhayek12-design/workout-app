# The two AIs and the film room: who does what, and their limits

One job: what the manager has to know before it gives a job to Claude or Codex, or switches one on.

**Both are switched off as workers in the background.** Ben decides when real work starts. That does not stop the chats: the manager chat [opens one](manager-chat.md#when-he-chose) for each job that he chose.

## Who does what

Ben chose on December 31, 2026 that both make things, because he has Claude Max now. The other company always checks. `python -B _manager/manager.py score` counts for each AI and each kind of job how often the first try was right, how many checks it took, what Ben found later, and the tokens. After ten jobs of each kind, look at those numbers and correct this table.

| Job | Who makes it | Why |
|---|---|---|
| Form sheets and briefs | Claude | The worst mistake is an invented fact, and Claude invents fewer |
| Movement texts | First try: Dumbbell shrug by Claude, Barbell shrug by Codex | Codex is stronger in 3D. With goals, the job is more like writing a brief |
| Repairs of skin and joints | Codex | People liked its 3D work more in blind votes. It also built the repairs of the elbows and hips |
| The first knee | Both, in separate copies | Then Ben chooses without seeing the names |
| Film scripts, the manager and the pages | Claude | About equal in tests, and Ben likes Claude |
| The manager chat | Claude | A manager must stay inside the rules |
| App stages | Codex, unless Ben says something else | It has App 03 in the list already |
| Every check | The company that did not make it | [The rules](../AGENTS.md#checks-and-approvals) |

The sources are in [the plan](../animations/quality-plan/plan-for-ben.md#18-who-does-what-claude-or-codex). [settings.json](settings.json) holds who writes and who checks each step.

## The film room

Blender makes the pictures and the videos. It is no AI, so a visit costs nothing of a plan and is never one of the 50 starts of the day. But each video run that the manager starts is one of [the nine starts of its job](#switch-one-on). A chat counts once, when it takes the job, also when it runs Blender twice.

1. An AI writes only the movement text. A script checks it before Blender starts.
2. [The film room](film_room.py) measures all four characters. When a number is over its limit, the job goes back to the writer with that number, and nobody waits for pictures.
3. Then it makes the pictures and the moving previews in the private folder. The manager copies the text and the pictures into the project together.
4. The checker gets the pictures, and sheets that show the movement step by step. It answers each question of the form check for each character. Without all the answers a check does not count.
5. For a video no AI writes anything. The film room films the pose that Ben approved, and a script measures the finished file.

A worker never gets the 3D bodies. The film room does not start while a film script has a change that is not saved in Git.

## Switch one on

Only after Ben's yes: set `"connected": true` for that AI in [settings.json](settings.json). Do it in one copy of the project only, because each copy counts its limits for itself. Switch it off again when the jobs are done, if he did not say something else.

| Limit | How it works |
|---|---|
| Plan | Before each job the manager checks that AI's plan. Codex waits at 70% and Claude at 85%. A missing percentage, or one from Claude that is older than 10 minutes, stops new jobs for that AI. The other AI can keep working |
| Day | Each AI gets 50 starts a day, including retries and failed jobs. Ben chose 50 on January 1, 2027. When a chat starts the other AI itself, it counts that start first: `python -B _manager/manager.py book --ai codex --why "..."`. If that says no, do not start it |
| The same work | After three failed checks, or nine starts, it stops. Finished work still gets its check after start nine. If that check finds a fault, the job stops. For a video, each run that the manager starts is one of the nine starts, but not one of the 50 of the day. A chat counts once, when it takes the job. For a pose only the starts of its AIs count. A job that stopped three times for any reason waits for Ben too. When a job was cancelled, a new job for the same work keeps its counts. Only Ben lets it go on: `retry ID --ben-said "his words"` |
| A stopped job | Only that job stops. All other jobs go on. Only jobs that need it wait, or jobs that need a file with its unsaved or finished work |
| One job | A running job can go over the plan limit. Claude stops at an estimated $5 of work. On the subscription this is only a size limit. Codex has no such limit |
| Time | 45 minutes for writing, 15 for checking, 40 for the film room. Then the worker and every program that it started are stopped. `cancel ID` does the same at once |
| Files | A worker gets a copy with only the files of its job. If a checker changes a file, the job stops. No change comes back |
| Program | Windows must verify OpenAI's signature on Codex or Anthropic's on Claude Code. Nothing is downloaded |
| Private things | A worker starts without the settings and keys of this chat, and never gets the 3D bodies. How much of the plan is used stays on this computer, and only `status` shows it. The token count of each job is in its public report |

- A plan limit does not count as a mistake. The job waits for the reset. `run` then ends. `run --keep-going` stays, looks again, and goes on by itself, also after Ben's answer. It ends when only a person can help. If Claude gives no clear reset time, the manager can check again after 30 minutes.
- Codex must pass its Windows sandbox check. Claude must use Ben's claude.ai subscription. If Claude reports extra usage outside the plan, the check stops.
- Claude Code has no Windows sandbox. It starts with tools to read and search the job copy. It has no tool to write, run commands or browse the web. When it writes, it returns the text of each file, and the manager's own program saves only text files that the job allows. In a check only files count that Claude opened with Read, and pictures sent as PNG.

## The chats that the manager opens

- **ChatGPT:** [delegate.py](delegate.py) uses `codex app-server`, [the official way](https://developers.openai.com/codex/app-server) for other programs. The chat runs in the main folder with the normal mode of Codex. A checker can only read.
- **Claude:** only the Claude app can open a Claude Code chat, with its tool `start_session`. So the manager chat does that.
- **Nobody writes into a free job:** before the manager looks at the files and before a job is free again, it ends the Codex chat with all its commands. `give-back` and `cancel` do the same. **It cannot do that with a chat in the Claude app, or with a chat that Ben opened himself.** `give-back` and `cancel` only free the job there, and that chat can still change files. So stop it in its app first. Its late hand-in is refused.
- **It stops in the middle:** the job is free again with the reason on its card, and the half-done files stay. The next `open` lets the same Codex chat go on. After three crashes in a row the job stops, like a job in the background. A full plan or a chat that says why it cannot go on is no crash. Files that changed without a reason go on the card, and the next check reads them.
- **Limits:** 90 minutes for writing and 30 for checking, at most three Codex chats at once, and the same 70% and 50 starts a day as above.
- **Inside Codex,** Git and Python work because the manager gives it their places. It is another Windows user, so without that it finds neither. The film scripts did not run there yet.

## After an update

- **ffmpeg:** pictures in WebP need exactly the ffmpeg 9.1 on this computer. Check the new one and put its hash in [codex_worker.py](codex_worker.py).
- **Claude Code** came from winget (`Anthropic.ClaudeCode`) and does not update itself. After an update, do one small real check before the next batch, because the names of its settings can change.
- **A new model:** change its name in [settings.json](settings.json), and do one small real check first.
- Run `python -B _manager/test_claude.py` and `python -B _manager/test_codex.py`. Neither calls a model. The last Codex test starts the real sandbox, so it needs Ben's normal Windows session.

How the first real jobs went is in [the history](../HISTORY.md#the-manager-and-the-checks).
