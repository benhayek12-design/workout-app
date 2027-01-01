# SCRIPT-0023 · Goals in place of angles

The manager writes this card. Never edit it by hand. **Claude** is next: working: a chat since January 01, 02:22.

1. **Goal.** A movement text can say where something has to be, such as "the bar is 7 mm in front of the thighs", and the script finds the angles for each body. It can also have more than two key moments. Old movements keep working and look the same.
2. **Read** only this, about 29,555 tokens:
   - [animations/_shared/methods/goals.md](../../animations/_shared/methods/goals.md)
   - [animations/_shared/motion-format.md](../../animations/_shared/motion-format.md)
   - [animations/_tools/film.py](../../animations/_tools/film.py)
   - [animations/_tools/goals.py](../../animations/_tools/goals.py)
   - [animations/_tools/motion.py](../../animations/_tools/motion.py)
   - [animations/_tools/test_clip.py](../../animations/_tools/test_clip.py)
   - [animations/_tools/test_film.py](../../animations/_tools/test_film.py)
   - [animations/stages/01_character/moves/moves.json](../../animations/stages/01_character/moves/moves.json)
   - [animations/_tools/CONTEXT.md](../../animations/_tools/CONTEXT.md)
   Open these only when you need them:
   - [animations/_tools/film.py](../../animations/_tools/film.py)
   - [animations/_tools/motion.py](../../animations/_tools/motion.py)
   - [animations/_tools/measure.py](../../animations/_tools/measure.py)
   - [animations/quality-plan/plan-for-ben.md](../../animations/quality-plan/plan-for-ben.md)
   - [animations/stages/03_animate/output/barbell-curl/motion.json](../../animations/stages/03_animate/output/barbell-curl/motion.json)
   - [animations/stages/03_animate/output/cross-body-hammer-curl/motion.json](../../animations/stages/03_animate/output/cross-body-hammer-curl/motion.json)
   - [animations/stages/03_animate/output/reverse-curl/motion.json](../../animations/stages/03_animate/output/reverse-curl/motion.json)
   - [animations/stages/03_animate/output/lateral-raise/motion.json](../../animations/stages/03_animate/output/lateral-raise/motion.json)
   - [animations/stages/03_animate/output/hammer-curl/motion.json](../../animations/stages/03_animate/output/hammer-curl/motion.json)
   - [animations/stages/03_animate/output/overhead-extension/motion.json](../../animations/stages/03_animate/output/overhead-extension/motion.json)
3. **You may change** only this:
   - [animations/_tools/goals.py](../../animations/_tools/goals.py)
   - [animations/_tools/film.py](../../animations/_tools/film.py)
   - [animations/_tools/motion.py](../../animations/_tools/motion.py)
   - [animations/_tools/test_film.py](../../animations/_tools/test_film.py)
   - [animations/_tools/test_clip.py](../../animations/_tools/test_clip.py)
   - [animations/_shared/motion-format.md](../../animations/_shared/motion-format.md)
   - [animations/_shared/methods/goals.md](../../animations/_shared/methods/goals.md)
   - [animations/stages/01_character/moves/moves.json](../../animations/stages/01_character/moves/moves.json)
4. **Waits for:** nothing.
5. **What comes out:** the files of point 3.
6. **How it is checked:** Codex reads the files and answers point by point. The manager runs these tests when you hand it in:
   - `python -B animations/_tools/test_film.py`
   - `python -B animations/_tools/test_clip.py`
7. **Who checks:** Codex. Claude makes it. Nobody swaps.
8. **If it fails:** the card comes back with the faults. After three rounds it stops, and Ben hears it. See [the rescue page](../rescue.md).
9. **Done when:** For the six posed exercises and each body, the numbers with goals stand beside the numbers of today, and none is worse. Every angle that is still extra has a written reason. compare.py shows no change in the stored pictures.
10. **What comes next:** The test page for Shoulders up.

**Stop and ask when:** A goal needs a longer arm or leg.

## Correct these faults first

- goals.py 55: a hand that should be closer to the shoulder than it can be is not measured. film.py 189: lining up a bar replaces the wanted place by the reached one, so the miss disappears. Measure the last grip against the first wanted place
- motion.py 239: with turns about several axes one direction can still go a little past a key moment. Test each direction alone, and correct the curve or promise less
- numbers.txt: the Hammer curl is missing. Put its four unchanged columns beside the others
- raised.py 538: only 17 places of the movement are looked at, so a short high moment between them can pass the 115 degrees and is not learned. Look at each key moment too

## Take it, and hand it in

From the main folder:

```
python -B _manager/manager.py take SCRIPT-0023 --ai claude
python -B _manager/manager.py hand-in SCRIPT-0023 --model "your model" --result done --did "what changed" --tested "what you tested" --unsure "what you are not sure about"
```

For a question that only Ben can answer use `--result ask --question "the question"`. If you cannot go on, use `give-back` with `--why`. Never approve anything, and never push.
