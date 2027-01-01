# SCRIPT-0091 · Three special grips: the goblet, the front squat and a bar that hangs

The manager writes this card. Never edit it by hand. **Claude** is next: open.

1. **Goal.** The hands can hold one dumbbell in front of the chest, a bar on the front of the shoulders, and a bar that hangs in the hands while the shoulders go up. On all four characters.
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
   - [animations/stages/01_character/moves/shoulders-up.md](../../animations/stages/01_character/moves/shoulders-up.md)
3. **You may change** only this:
   - [animations/_tools/goals.py](../../animations/_tools/goals.py)
   - [animations/_tools/equipment.py](../../animations/_tools/equipment.py)
   - [animations/_tools/film.py](../../animations/_tools/film.py)
   - [animations/_tools/motion.py](../../animations/_tools/motion.py)
   - [animations/_tools/test_film.py](../../animations/_tools/test_film.py)
   - [animations/_shared/motion-format.md](../../animations/_shared/motion-format.md)
   - [animations/_shared/methods/hands-and-grip.md](../../animations/_shared/methods/hands-and-grip.md)
   - [animations/stages/01_character/moves/moves.json](../../animations/stages/01_character/moves/moves.json)
4. **Waits for:** nothing.
5. **What comes out:** the files of point 3.
6. **How it is checked:** Codex reads the files and answers point by point. The manager runs these tests when you hand it in:
   - `python -B animations/_tools/test_film.py`
7. **Who checks:** Codex. Claude makes it. Nobody swaps.
8. **If it fails:** the card comes back with the faults. After three rounds, or nine starts, it stops, and Ben hears it. See [the rescue page](../rescue.md).
9. **Done when:** Each grip has a test picture with all four characters. No finger goes through the weight, and both hands stay on it. In a Barbell shrug the hands slide at most 3 mm on the bar. Today it is 12 to 15 mm. compare.py shows no change in the stored pictures. “special grip” says ready in moves.json.
10. **What comes next:** The Barbell shrug. Then the Goblet squat and the Front squat, after the hips and the knees.

**Stop and ask when:** A grip needs fingers that the bodies do not have.

**Time.** A worker in the background stops after 45 minutes. A chat that cannot finish today gives the job back and says how far it got.

## Take it, and hand it in

From the main folder:

```
python -B _manager/manager.py take SCRIPT-0091 --ai claude
python -B _manager/manager.py hand-in SCRIPT-0091 --model "your model" --result done --did "what changed" --tested "what you tested" --unsure "what you are not sure about"
```

For a question that only Ben can answer use `--result ask --question "the question"`. If you cannot go on, use `give-back` with `--why`. Never approve anything, and never push.
