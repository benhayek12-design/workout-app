# 02_exercise-cards - show exercises for each muscle

One job: show a full exercise card for every muscle on the Body tab.

## Inputs
- Working (this run): `../01_body-tab/output/check.md`
- Working (this run): `../../app/src/features/explore/`
- Reference (every run): `../../_shared/product.md`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/credits.md`
- Reference (every run): `../../_shared/contract.ts`
- Reference (every run): `../../_shared/mockups/body-tab.png`

Do NOT load: plan data, scoring rules, `mesh.js`, `mesh-muscle.js`. Read only the first two entries of `app/src/data/exercises.json` to see the shape.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Build `components/ExerciseCard.tsx` from the Exercise card rules in product.md. It takes an exercise and has no plan or saving code, because the Plan tab uses it too.
3. On the Body tab, show the card for the selected muscle, with buttons for its other exercises. Shade the body by `% worked / 100`.
4. Add the Exercise or Week switch. Week shows an empty body until stage 04.
5. Test the data: every muscle is the main muscle of at least one exercise, and every picture file exists.

## Outputs
- `ExerciseCard.tsx` and the finished Body tab -> `../../app/src/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. Ben taps all 25 muscles. Each opens a card with a picture that matches its name. The picture moves, except for Neck, which has one still. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
