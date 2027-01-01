# SCRIPT-0102 · Hands, knees or elbows on the floor or a bench

The manager writes this card. Never edit it by hand. **Claude** is next: waits: Job SCRIPT-0099 is not done yet.

1. **Goal.** Any two or more contact points can carry the body, not only the feet.
2. **Read** only this, about 6,382 tokens:
   - [animations/_shared/methods/goals.md](../../animations/_shared/methods/goals.md)
   - [animations/_tools/CONTEXT.md](../../animations/_tools/CONTEXT.md)
   - [animations/_tools/goals.py](../../animations/_tools/goals.py)
   Open these only when you need them:
   - [animations/_tools/film.py](../../animations/_tools/film.py)
   - [animations/_tools/body.py](../../animations/_tools/body.py)
   - [animations/_tools/motion.py](../../animations/_tools/motion.py)
   - [animations/_tools/equipment.py](../../animations/_tools/equipment.py)
   - [animations/_tools/measure.py](../../animations/_tools/measure.py)
   - [animations/_shared/motion-format.md](../../animations/_shared/motion-format.md)
   - [animations/_shared/methods/numbers.md](../../animations/_shared/methods/numbers.md)
3. **You may change** only this:
   - [animations/_tools/goals.py](../../animations/_tools/goals.py)
   - [animations/_tools/film.py](../../animations/_tools/film.py)
   - [animations/_tools/motion.py](../../animations/_tools/motion.py)
   - [animations/_tools/test_film.py](../../animations/_tools/test_film.py)
   - [animations/_shared/motion-format.md](../../animations/_shared/motion-format.md)
   - [animations/_shared/methods/goals.md](../../animations/_shared/methods/goals.md)
   - [animations/stages/01_character/moves/moves.json](../../animations/stages/01_character/moves/moves.json)
4. **Waits for:** SCRIPT-0099, queued.
5. **What comes out:** the files of point 3.
6. **How it is checked:** Codex reads the files and answers point by point. The manager runs these tests when you hand it in:
   - `python -B animations/_tools/test_film.py`
7. **Who checks:** Codex. Claude makes it. Nobody swaps.
8. **If it fails:** the card comes back with the faults. After three rounds, or nine starts, it stops, and Ben hears it. See [the rescue page](../rescue.md).
9. **Done when:** Test movements with all four characters: a push-up, a plank on the elbows, and one knee and one hand on a bench. Every contact point moves less than 3 mm and does not sink in. A wrong text is refused in plain words, and the number sheet finds the new kind of fault. compare.py shows no change in the stored pictures. “hands, knees or elbows on the floor or a bench” says ready in moves.json.
10. **What comes next:** Push-up, Plank, Single-arm dumbbell row and Cable crunch.

**Stop and ask when:** A contact point needs a body part that the bones cannot place.

**Time.** A worker in the background stops after 45 minutes. A chat that cannot finish today gives the job back and says how far it got.
