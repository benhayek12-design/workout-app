# Exercise animations - the pipeline

The flow in one line: put bones in each character once, then for each exercise take the form from the books, write it down, pose it once, film it four times and add it to the app.

| Stage | Job | Runs | Who checks |
|---|---|---|---|
| [01_character](stages/01_character/CONTEXT.md) | take off the stone base and add bones | once per character | script, then Ben |
| [02_brief](stages/02_brief/CONTEXT.md) | write the start, the end, the angle and the equipment, from the book form | per exercise | Ben |
| [03_animate](stages/03_animate/CONTEXT.md) | pose it, preview it and compare it with the book form | per exercise | script, then Ben |
| [04_render](stages/04_render/CONTEXT.md) | make the final looping MP4s | per exercise, all characters | script, then Ben |
| [05_add-to-app](stages/05_add-to-app/CONTEXT.md) | copy the MP4s into the app | per exercise | script |

A mistake costs a minute to fix in a brief, and a whole render to fix in stage 04. That is why Ben checks early.

Factory (stable): `_shared/`. Product (new each run): each stage's `output/`, one folder or file per exercise ID. In stage 04 each folder holds one MP4 per character.

**Order of work.** Follow [batches.json](_shared/batches.json), easiest first. Take up to five exercises at a time through stages 02 and 03, so Ben can check them together.

**Status** is what exists on disk. `python -I _tools/status.py` reads it. Nobody keeps a list by hand.

**One rule broken on purpose.** Stage 05 writes to `../app/public/clips/`, not to its own `output/`, because the app needs the files there.
