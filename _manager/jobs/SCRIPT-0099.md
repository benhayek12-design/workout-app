# SCRIPT-0099 · Machines with moving parts

The manager writes this card. Never edit it by hand. **Claude** is next: waits: Job SCRIPT-0098 is not done yet.

1. **Goal.** A machine has parts that turn or slide, and the hands or feet lead them or follow them.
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
   - [animations/_shared/look.md](../../animations/_shared/look.md)
3. **You may change** only this:
   - [animations/_tools/goals.py](../../animations/_tools/goals.py)
   - [animations/_tools/film.py](../../animations/_tools/film.py)
   - [animations/_tools/motion.py](../../animations/_tools/motion.py)
   - [animations/_tools/test_film.py](../../animations/_tools/test_film.py)
   - [animations/_tools/equipment.py](../../animations/_tools/equipment.py)
   - [animations/_shared/motion-format.md](../../animations/_shared/motion-format.md)
   - [animations/_shared/methods/goals.md](../../animations/_shared/methods/goals.md)
   - [animations/stages/01_character/moves/moves.json](../../animations/stages/01_character/moves/moves.json)
4. **Waits for:** SCRIPT-0098, queued.
5. **What comes out:** the files of point 3.
6. **How it is checked:** Codex reads the files and answers point by point. The manager runs these tests when you hand it in:
   - `python -B animations/_tools/test_film.py`
7. **Who checks:** Codex. Claude makes it. Nobody swaps.
8. **If it fails:** the card comes back with the faults. After three rounds, or nine starts, it stops, and Ben hears it. See [the rescue page](../rescue.md).
9. **Done when:** One test machine with a part that turns and one with a part that slides, each with all four characters. The body touches the handle or the pad in every picture, by at most 4 mm too deep and with no gap. A wrong text is refused in plain words, and the number sheet finds the new kind of fault. compare.py shows no change in the stored pictures. “moving machine” says ready in moves.json.
10. **What comes next:** The 12 machine exercises of group 6.

**Stop and ask when:** A real machine would have to be copied from a maker, with its name or its exact shape.

**Time.** A worker in the background stops after 45 minutes. A chat that cannot finish today gives the job back and says how far it got.
