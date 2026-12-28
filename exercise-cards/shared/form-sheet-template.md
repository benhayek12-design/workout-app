# Form sheet format

The file name is the slug, for example `incline-curl.md`. `../animations/_tools/brief.py` reads this file, so keep the headings the same.

The example below shows the format only. **Its page numbers are made up.**

```
---
id: 1
slug: incline-curl
name: Incline dumbbell curl
status: draft
---

# Incline dumbbell curl: form sheet

## Positions
| Moment | Body and arms | Hands and wrists | Source |
|---|---|---|---|
| Start | Back on the bench, arms hang straight down | Palms forward, wrists straight | delavier p. 0 |
| Way up | Only the forearms move | The hands start to turn | delavier p. 0 |
| Top | Elbows still point down | The pinky side is higher than the thumb side | delavier p. 0 |
| Way down | Slow, until the arms are straight | The hands turn back | nsca-technique p. 0 |

## Must see
- At the top: turn the hand so that the pinky side is higher than the thumb side.
- The upper arms stay still.

## Must not see
- The wrists bend back.
- The back comes off the bench.
```

- `Start` is where the app's video starts. For a squat, that is standing up. `Way up` and `Way down` can change places.
- Copy each of Ben's details from `shared/form-details.md` into `Must see` with the same words. The script checks this.
- Write only things that a person can see in a picture.
- When the sheet is complete, change the status to `ready`.
