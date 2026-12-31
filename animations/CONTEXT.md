# Exercise animations - the pipeline

[Project map](../CONTEXT.md) · [Animation instructions](AGENTS.md) · [Card form sheets](../exercise-cards/stages/05-animations/CONTEXT.md) · [App playback](../stages/02_exercise-cards/CONTEXT.md)

Plan 69 exercises across four characters, or 276 final clips. [Batches](_shared/batches.json) use the slugs in the [exercise catalog](../exercise-cards/shared/exercises.csv). A batch entry reserves work. A missing app ID or tips entry is pending integration. Resolve that gap before creating the brief.

Use approved cards and independently checked form sheets. A visual approval can predate the form sheet, as with Hammer curl. Confirm the current form check and pose review before rendering. Only install videos for the characters that passed their checks and received Ben’s approval. App 02 uses the [clip manifest](_shared/app-card.md), and App 06 owns offline behavior.

The flow in one line: put bones in each character once, then for each exercise take the form from the books, write it down, pose it once, film it four times and add it to the app.

| Stage | Job | Runs | Who checks |
|---|---|---|---|
| [01_character](stages/01_character/CONTEXT.md) | take off the stone base and add bones | once per character | script, then Ben |
| 01_character, [body moves](stages/01_character/moves/CONTEXT.md) | make a move such as a deep hip bend look right on all four | once per move | another AI, then Ben |
| [02_brief](stages/02_brief/CONTEXT.md) | write the start, the end, the angle and the equipment, from the book form | per exercise | script, then [another AI](stages/02_brief/ai-check.md) |
| [03_animate](stages/03_animate/CONTEXT.md) | pose it, preview it and compare it with the book form | per exercise | script, then Ben |
| [04_render](stages/04_render/CONTEXT.md) | make the final looping MP4s | per exercise, all characters | script, then Ben |
| [05_add-to-app](stages/05_add-to-app/CONTEXT.md) | copy the MP4s into the app | per exercise | script |

A mistake costs a minute to fix in a brief, and a whole render to fix in stage 04. That is why another AI checks each brief first. Ben sees the poses before anything is filmed.

Factory (stable): `_shared/`. Product (new each run): each stage's `output/`, one folder or file per exercise ID. In stage 04 each folder holds one MP4 per character.

**Order of work.** Form sheets and briefs follow [batches.json](_shared/batches.json), easiest first. Posing follows the groups in [moves.json](stages/01_character/moves/moves.json): an exercise is posed when all its body moves have passed. Take up to five exercises at a time through stages 02 and 03, so Ben can check them together.

**Status** is what exists on disk. `python -I _tools/status.py` reads it. Nobody keeps a list by hand.

**One rule broken on purpose.** Stage 05 writes to `../app/public/clips/`, not to its own `output/`, because the app needs the files there.
