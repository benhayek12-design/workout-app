# Deep knee bend

**Needs a repair on all four bodies.** It starts after the [hips](deep-hip.md).

| | |
|---|---|
| Script | none yet |
| Methods | [Shape the skin for the bend](../../../_shared/methods/correct-the-skin.md). A bone for the kneecap that follows the knee is a good first try |
| Test movement | the example `barbell-squat`, at 50, 75 and 100%, on the way down and on the way up |

## Known faults

- The back of the knee folds sharply, on all four. 3 to 5% of the skin goes through itself at the bottom of the squat.
- Athena has dents in the knee.

## It is good when

1. The knee looks like the knee of a real person in a squat: a clear kneecap in front, no pinched skin behind, and the thigh keeps its size.
2. The kneecap does not slide over the skin.
3. The feet do not move.
4. The knee, hip, seated and standing tests pass on the final version, on both sides, going down and up.
5. At most 2% of the skin goes through itself. Then the limit in `measure.py` and in [the numbers](../../../_shared/methods/numbers.md) goes down from 5 to 2.

Two versions get made in separate copies, one by each company. Each checks the other's. Then Ben chooses without seeing the names, and the winner makes the other knees.
