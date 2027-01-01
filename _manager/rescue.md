# When a job fails

One job: find what happened in the first column, and do what stands beside it. Nothing here needs an older chat.

**First rule: do not patch what you see.** Look up how professionals solve this problem, in good sources. Save the method as a page in [methods](../animations/_shared/methods/CONTEXT.md) with its source. Then fix the cause, and compare the result with the real thing. Ben wants this every time.

| What happened | What to do |
|---|---|
| A number or a form point is wrong in one exercise | A number goes back to the writer by itself. For a form point the checker hands in `fix` with the character, the picture, and what it must be |
| The same fault shows in several exercises | It is a [body move](../animations/stages/01_character/moves/CONTEXT.md). Set its state to `fix` in `moves.json`, so its exercises wait. Then add one repair job |
| A fault shows in one exercise only | Look at its goals and its equipment first. Never change the shared skin scripts for one exercise |
| A hand or a foot cannot reach its place | Check the stance and the place of the equipment. Never stretch an arm or a leg |
| The form sheet is unclear, or the books disagree | Back to the form sheet. Use what most sources say. If they cannot settle it, ask Ben. Never guess |
| The film script cannot do it, such as a new grip | One job for the script. The exercise waits for it. Write it in `moves.json` under `film_script` |
| A script changed old pictures | The change waits. Explain each difference, or bring the old look back. [Compare the pictures](../animations/_shared/methods/compare-pictures.md) |
| The film room stopped | It tries three times. Then read `room.txt` in the folder that `show ID` names. When Blender or a body is missing, it says so at once. After the repair: `retry ID`. The movement text is still there |
| A job waits because the film scripts have a change that is not saved | Compare the pictures, save the change in Git, and `run` again. So nobody films with a half-finished script |
| A checker cannot open a file or see a picture | That is not a pass. Say which file, and give the job back |
| Somebody changed a file after it was handed in | Find out who, with `git status` and `git diff`. When the old file is back, `retry ID` goes on. Otherwise `cancel ID` and add the job again, with the company that made the newest version as writer |
| A file has unsaved work of another chat | Leave it alone. Take another job |
| An AI stops, or a plan limit is reached | Nothing half-done is copied. The manager starts the job again after the reset, with `run --keep-going` by itself. After three crashes it stops |
| The computer restarts | Nothing is lost. A worker's job goes back to the list at the next `run`. A chat looks at `card ID` and goes on, or uses `give-back ID --why "..."` |
| A chat is gone and its job still says `working` | The list says so after a day. Ask Ben. Then use `give-back` |
| `_manager/.local` is lost, or the project moved | The next `take` or `add` reads the open jobs from `_manager/jobs/list.json` |
| Three failed checks, also with different faults, or nine starts | Stop. Finished work still gets its check after start nine. Tell Ben, and show him the results side by side. Nothing starts again by itself. With his yes: `retry ID --ben-said "his words"` |
| The card says “This is the last try” | This comes after two failed checks. Start nine alone gives no such warning. Do not do the same kind of repair again. Look up how professionals solve it, name that page with `--source`, and choose another way. No other way? Then `give-back`, and say what you tried |
| `status` says that the brake is on | Three jobs stopped, and none was finished in between. Put their reasons side by side with `show ID`, and find what they have in common: an unclear rule, a broken script, the computer. Make one job for that cause, which a chat can take. When it is repaired: `resume` |
| Ben says no | His words go on the card, and the job goes back to the writer |
| A fault is already in the live app | Ben decides. The last good video is in Git |

## What the report of a fault needs

The character, the picture or the time, the side you looked from, what you see, and what it must be. Without these the writer has to guess.
