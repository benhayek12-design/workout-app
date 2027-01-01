# The dashboard

One job: how Ben sees everything and answers with a button, and what an AI must not break in it.

Ben opens it with a double click on [dashboard.cmd](../dashboard.cmd), or you run `python -B _manager/dashboard.py`. `python -B _manager/dashboard.py demo` opens a pretend project where he can try every button. The page is [progress.html](../progress.html) in two versions:

| | Live, on this computer | Report, on GitHub or as a file |
|---|---|---|
| Shows | the files as they are now, and the jobs | the last saved report, with its date and a warning when it is old |
| Answers | saves Ben's yes, no and answers | copies his answers, and he pastes them in the chat |
| Buttons | pause, go on, stop, try again, fresh report | none of these |

- **Only this computer can open the live version.** It listens on `127.0.0.1`, needs a new key at each start and refuses requests from other websites. Keep it like that. Never make it public.
- **A yes counts only for the version on his screen.** The dashboard compares the code again and then runs [approve.py](../_tools/approve.py). It saves which button he pressed, and his own words for a no.
- **The office shows, and saves nothing.** It draws the jobs of the Manager page as desks: Claude, ChatGPT, the film room and Ben. An AI sleeps when it is switched off and no chat works for it. In a saved report they all stand still, and the board says from when it is.
- **A no starts a correction.** When each character has an answer, the job goes back to the writer with his reasons. A no to a video first makes a job for its pose.
- **A pose moves.** The review plays the small moving preview of each character, with the large still picture below it. A yes belongs to both.
- After a change to the rules, start the dashboard again. An old one that still runs refuses every answer. So the new one opens beside it, on the next free port.
- The code is in [dashboard.py](dashboard.py). The page itself is written by hand, except the data between the two `exercises:` marks. After a change run `python -B _manager/test_dashboard.py`.
