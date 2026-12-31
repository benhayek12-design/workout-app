# Exercise 70 and later

One job: the steps that take a new exercise from an idea to its videos in the app. No folder changes for it. If one has to, fix the system first.

Start only after Ben's yes to the idea. Each step keeps its own check.

1. **Is it really new?** Look in [the catalog](../exercise-cards/shared/exercises.csv) for the same exercise under another name, and for a variant of it. Tell Ben what you found.
2. **A new row in the catalog.** The next number, and a slug that never changes. Compare the slugs exactly. Report a double or a missing one.
3. **Muscle percentages.** Ben decides them. [How they work](percentages.md).
4. **Book pages, notes and card,** each with its check. See [the cards](../exercise-cards/AGENTS.md).
5. **App data:** words, pictures with their source, and form tips. The words go into the app only when Ben asks. This has to be done before the brief, because the brief script reads them there.
6. **Its place in the lists:** its group and its body moves in [moves.json](../animations/stages/01_character/moves/moves.json), and a row in [batches.json](../animations/_shared/batches.json), which gives the order of the texts.
7. **The app tests** that expect exactly 69 exercises get the new number.
8. **Form sheet, brief, movement text, previews, Ben's look, videos, Ben's look, app.** `python -B _manager/manager.py plan --until brief --exercises SLUG` makes the first jobs. A new kind of bench, cable, machine or grip is one job for the film script first.

- Use the equipment and the body fitting of an older exercise again. Never copy its form, its check or its approval.
- A new skill of the film script is tested on one old exercise and on all four characters before anybody uses it for more.
- Count the exercises from the catalog. Never write the number into a script.
