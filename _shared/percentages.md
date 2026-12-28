# Muscle percentages - what they mean and where they come from

The % shows how strongly an exercise targets a muscle. Each muscle is scored on its own from 0 to 100, so the numbers in one exercise can add up to more than 100.

| % | Meaning |
|---|---|
| 100 | main target |
| 80 to 95 | very high. Used only where noted in rule 2 |
| 50 to 75 | strong |
| 30 to 45 | moderate |
| 15 to 25 | smaller role |

## Where they come from

The values in [exercises.json](data/exercises.json) come from two reviews that Ben supplied. The first is from December 25, 2026. The second is from December 26 and changed 23 exercises. On December 27, Ben added Serratus anterior at 20 to four chest presses, because the books name it: barbell bench press, dumbbell bench press, incline dumbbell press and chest press. The 20 is an estimate. On December 28, Ben asked to use the answer that most sources give. That changed 13 exercises, and the new numbers are estimates. The reasons are in the notes for each exercise, in `exercise-cards/stages/02-notes/output/`. They are judgment calls, not measurements. A 5 point difference means little.

[percent-sources.json](data/percent-sources.json) keeps 40 comparison numbers from published studies. They do not set the values. Use them when a value is questioned.

## Rules

1. Every exercise has one main muscle at 100. The exception is Heel-to-toe walk. It is a balance drill, so its main muscle, Ankles and feet, is 40.
2. A muscle that is not the main one stops at 80. This keeps one set from counting almost fully for two muscles. The review made two exceptions: Glutes in Step-up at 95 and Mid back in Single-arm dumbbell row at 85.
3. Outer quads always copies Quads. No exercise has Outer quads as its main muscle.
4. Traps means the upper traps. Mid back means the middle traps and rhomboids. Glutes means the gluteus maximus. Inner forearms includes grip.
5. Hip flexors and Serratus anterior have no main exercise. Their highest scores are 75 and 50.
6. Two exercises follow the form in the app's own pictures and tips. Single-leg calf raise is scored while holding on to something. Back extension is the seated machine that holds the hips still, so it lists only Lower back.
7. The first review also scored shoulder external rotators. The statues have no area for them, so they are left out.
8. Small values from 15 to 30 stay, because the app only uses these numbers to color the body.
9. After any change, run `python _tools/check_data.py`.

The numbers do not measure muscle growth. The About page says they are approximate.
