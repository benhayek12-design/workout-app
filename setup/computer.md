# Working on Ben's computer

One job: what an AI has to know before it runs a program here. Checked December 28 to 31, 2026. It is a Windows computer.

- **No Node.js.** `npm test` and `npm run build` cannot run here. They run on GitHub after a push to the working branch. Watch them with `gh run watch`. Ask Ben before each push.
- **The iPhone Review Site is a ChatGPT Site.** Claude has no tool to update it. If you cannot update it, tell Ben. Then the phone test needs his clear yes to publish on `main`.
- **Blender 5.3.1 and ffmpeg 9.1 are installed** for Animations 03 and 04. See [how to start them here](../animations/setup/tools.md#on-bens-windows-computer). Ask Ben before you install anything else.
- Before each push run the Python checks: `python _tools/check_data.py`, `python -B _tools/links.py` and `python -B exercise-cards/tools/status.py`. All tests at once: `python -B _tools/test_all.py`.
- **Git** has no name or email set. Use Ben's GitHub noreply address for a commit, never his personal email.
- Several chats can share this folder. Check `git status` first, and do not undo changes that you did not make. Never bring back an older version of a file that another chat changed, also not for a moment.

## Ask Codex for a check from a Claude chat

It uses Ben's ChatGPT plan, so ask once for a finished piece, not for each small step. First count the start with `python -B _manager/manager.py book --ai codex --why "..."`. If that says no, wait. The program is the newest `codex.exe` under `%LOCALAPPDATA%\OpenAI\Codex\bin\`. Tested on December 29, 2026, with the task on standard input:

```
codex exec --ignore-user-config --ephemeral -s read-only -c 'windows.sandbox="elevated"' --disable apps --disable browser_use --disable computer_use -m gpt-6.3-astra -c model_reasoning_effort=high --output-schema <file> -o <file> -i <picture> -
```

- Without the `windows.sandbox` part it cannot read files. Keep it on `read-only` for checks.
- Give it the exact files to read, and PNG pictures. If it says that it could not read or see something, that is not a pass.
- Ben wants the newest smart model, on High. The list of models is in `~/.codex/models_cache.json`.
