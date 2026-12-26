# Muscle percentages - what they mean and where they come from

The % shows how strongly an exercise targets a muscle. Each muscle is scored on its own from 0 to 100, so the numbers in one exercise can add up to more than 100.

| % | Meaning |
|---|---|
| 100 | main target |
| 80 to 95 | very high |
| 50 to 75 | strong |
| 30 to 45 | moderate |
| 15 to 25 | smaller role |

## Where they come from

The values in [exercises.json](data/exercises.json) come from a review that Ben supplied on December 25, 2026. They are judgment calls, not measurements. A 5 point difference means little.

[percent-sources.json](data/percent-sources.json) keeps 40 comparison numbers from published studies. They do not set the values. Use them when a value is questioned.

## Rules

1. Every exercise has one main muscle at 100. The exception is Heel-to-toe walk. It is a balance drill, so its main muscle, Ankles and feet, is 40.
2. Outer quads always copies Quads. No exercise has Outer quads as its main muscle.
3. Traps means the upper traps. Mid back means the middle traps and rhomboids. Glutes means the gluteus maximus. Inner forearms includes grip.
4. Brachialis, Hip flexors and Serratus anterior have no main exercise. Their highest scores are 90, 90 and 50.
5. The review also scored shoulder external rotators. The statues have no area for them, so they are left out.
6. After any change, run `python _tools/check_data.py`.

The numbers do not measure muscle growth. The About page says they are approximate.
