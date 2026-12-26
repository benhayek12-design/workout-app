# 03_scoring-and-storage - write the math, plan rules and saving

One job: write the three files in `lib/`, with tests and no screens.

## Inputs
- Reference (every run): [The four characters and shared muscle rules](../../_shared/characters.md)
- Reference (every run): `../../_shared/data/muscles.json`
- Working (this run): `../01_body-tab/output/check.md`
- Reference (every run): `../../_shared/scoring.md`
- Reference (every run): `../../_shared/percentages.md`
- Reference (every run): `../../_shared/data/exercises.json`
- Reference (every run): `../../_shared/tech.md`
- Reference (every run): `../../_shared/contract.ts`
- Reference (every run): `../../_shared/data/settings.json`
- Reference (every run): `../../_shared/data/plans.json`
- Reference (every run): `../../_shared/data/expected-scores.json`

Do NOT load: design rules, mockups, anything in `app/src/features/`.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Write `lib/scoring.ts` to match `Scoring` in the contract. Score each of the 28 IDs independently. Switching among the four characters leaves the scores, logs and backups unchanged.
3. Write `lib/planRules.ts` to match `PlanRules`. Swaps have the same `mainMuscle`, use only equipment the user has, and leave out the exercise being swapped.
4. Write `lib/storage.ts` to match `Storage`. Check every field of a backup before saving any of it.
5. Test both scoring examples and all 28 scores for each of four plans in both modes against `expected-scores.json`. Keep the three forearm totals distinct. Outer quads always equals Quads. Check Ankles and feet, Brachialis, Hip flexors and Serratus anterior separately.
6. Test removing an entry, a late Sunday night, a week that crosses New Year and a damaged backup.

## Outputs
- `scoring.ts`, `planRules.ts`, `storage.ts` and tests -> `../../app/src/lib/` and `../../app/tests/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. The tests cover every case in step 5. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
