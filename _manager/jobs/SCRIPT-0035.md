# SCRIPT-0035 · Two special grips: the goblet and the front squat

The manager writes this card. Never edit it by hand. **Claude** is next: waits: Job SCRIPT-0023 is not done yet.

1. **Goal.** The hands can hold one dumbbell in front of the chest, and a bar on the front of the shoulders, on all four characters.
2. **Read** only this, about 7,053 tokens:
   - [animations/_shared/methods/hands-and-grip.md](../../animations/_shared/methods/hands-and-grip.md)
   - [animations/_tools/CONTEXT.md](../../animations/_tools/CONTEXT.md)
   - [animations/_tools/equipment.py](../../animations/_tools/equipment.py)
   - [animations/_tools/goals.py](../../animations/_tools/goals.py)
   Open these only when you need them:
   - [animations/_tools/film.py](../../animations/_tools/film.py)
   - [animations/_tools/body.py](../../animations/_tools/body.py)
   - [animations/_tools/motion.py](../../animations/_tools/motion.py)
   - [animations/stages/02_brief/output/goblet-squat.md](../../animations/stages/02_brief/output/goblet-squat.md)
   - [animations/stages/02_brief/output/front-squat.md](../../animations/stages/02_brief/output/front-squat.md)
   - [animations/_shared/motion-format.md](../../animations/_shared/motion-format.md)
3. **You may change** only this:
   - [animations/_tools/goals.py](../../animations/_tools/goals.py)
   - [animations/_tools/equipment.py](../../animations/_tools/equipment.py)
   - [animations/_tools/film.py](../../animations/_tools/film.py)
   - [animations/_tools/motion.py](../../animations/_tools/motion.py)
   - [animations/_tools/test_film.py](../../animations/_tools/test_film.py)
   - [animations/_shared/motion-format.md](../../animations/_shared/motion-format.md)
   - [animations/_shared/methods/hands-and-grip.md](../../animations/_shared/methods/hands-and-grip.md)
   - [animations/stages/01_character/moves/moves.json](../../animations/stages/01_character/moves/moves.json)
4. **Waits for:** SCRIPT-0023, working.
5. **What comes out:** the files of point 3.
6. **How it is checked:** Codex reads the files and answers point by point. The manager runs these tests when you hand it in:
   - `python -B animations/_tools/test_film.py`
7. **Who checks:** Codex. Claude makes it. Nobody swaps.
8. **If it fails:** the card comes back with the faults. After three rounds it stops, and Ben hears it. See [the rescue page](../rescue.md).
9. **Done when:** Each grip has a test picture with all four characters. No finger goes through the weight, and both hands stay on it. compare.py shows no change in the stored pictures. "special grip" says ready in moves.json.
10. **What comes next:** The Goblet squat and the Front squat, after the hips and the knees.

**Stop and ask when:** A grip needs fingers that the bodies do not have.
