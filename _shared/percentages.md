# Muscle percentages - what they mean and where they come from

The % says how hard an exercise works a muscle compared with that muscle's main exercise. The main muscle of every exercise is always 100.

**Example:** in one study, pull-ups worked the mid back at 80 and seated rows worked it at 99. 80 / 99 is about 80%, so pull-up has mid back 80.

## Two kinds of numbers

- **From a study.** Listed in [percent-sources.json](data/percent-sources.json) with the study, its numbers and the math. `closestExerciseTested` means the study tested a similar exercise, not this exact one.
- **Estimate.** Every other number below 100. No study was checked for it.

## Rules

1. Compare the same muscle in the same study. Divide this exercise by the main exercise. With two studies, average the two results.
2. A few chest press numbers join two studies by multiplying. They have `"combine": "multiply"`. Treat them as less certain.
3. Round to the nearest 5. Stop at 100.
4. When a number changes, change `percent-sources.json` and `exercises.json` together, then run `python _tools/check_data.py`. It repeats the math and fails if they differ.

## Limits

These studies measure muscle activity with sensors on the skin. They are small, and results differ between studies. The numbers do not measure muscle growth. Tell the user on the About page that percentages are approximate.
