# Scoring rules - how muscles turn red

`muscle score = sum of (sets done x set value x % worked / 100)` for the week, Monday to Sunday.

| Set | Set value |
|---|---|
| any High rep set | 1 |
| High intensity set, leg exercise | 1 |
| High intensity set, any other exercise | 2 |
| warm-up | not logged |

- Score 0 is grey-white. Score 10 or more is full red. The level is `score / 10`, never above 1.
- **Exercise** view: the level is `% worked / 100`.
- The numbers live in `data/settings.json`. Read them from there. Do not type them into code.
- [percentages.md](percentages.md) explains the % worked values.
- Never save a score. Work it out from the log each time.

## Muscle IDs

Score the 28 IDs in [muscles.json](data/muscles.json) independently. Keep `forearm_flexors`, `forearm_extensors` and `brachioradialis` separate. `outer_quads` always has the same score as `quads`. Keep `ankles_feet` separate from `calves` and `shins`. All four characters use identical scores. Body choice and review marks never enter the calculation.

## Sets for each mode

| Exercise | High rep | High intensity |
|---|---|---|
| leg | the plan's number | the same number |
| big, not leg | the plan's number | 2 |
| small, not leg | the plan's number | 1 |

`leg` and `size` are fields on each exercise. These are starting numbers. The user can edit them.

## Reps for each mode

Big: 12 to 15, or 5 to 8. Small: 15 to 20, or 8 to 12. If the exercise has `holdSeconds`, show that time in place of reps.

## Examples to test against

High rep, 4 sets of `pull-up` and 2 sets of `cable-row`: lats 5.7, mid_back 5.2, biceps 3.7, brachioradialis 2.5, forearm_flexors 2.2, rear_delts 2.1, abs 1.0, brachialis 3.3.

High intensity, 2 sets of `pull-up`: lats 4.0. The same as 4 High rep sets.

Full-week scores for every plan are in `data/expected-scores.json`. Round to 1 decimal before comparing.

Red shows how much planned work was done. It does not measure muscle growth or strength.
