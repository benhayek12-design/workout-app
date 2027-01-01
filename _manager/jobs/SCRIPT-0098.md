# SCRIPT-0098 · One leg, or a foot that moves

The manager writes this card. Never edit it by hand. **Claude** is next: waits: Job SCRIPT-0091 is not done yet.

1. **Goal.** The film script can put the weight on one foot, lift the other one, and let a foot step to a new place.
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
4. **Waits for:** SCRIPT-0091, queued.
5. **What comes out:** the files of point 3.
6. **How it is checked:** Codex reads the files and answers point by point. The manager runs these tests when you hand it in:
   - `python -B animations/_tools/test_film.py`
7. **Who checks:** Codex. Claude makes it. Nobody swaps.
8. **If it fails:** the card comes back with the faults. After three rounds, or nine starts, it stops, and Ben hears it. See [the rescue page](../rescue.md).
9. **Done when:** Test movements with all four characters: standing on one foot, a lunge with a step, and a step up on a box. The foot on the floor moves less than 3 mm, and the middle of the body stays over the foot that carries it. A wrong text is refused in plain words, and the number sheet finds the new kind of fault. compare.py shows no change in the stored pictures. “one leg or a moving foot” says ready in moves.json.
10. **What comes next:** Group 5: lunges, Split squat, Step-up, Single-leg calf raise.

**Stop and ask when:** The text would need more than one new word for each foot.

**Time.** A worker in the background stops after 45 minutes. A chat that cannot finish today gives the job back and says how far it got.
