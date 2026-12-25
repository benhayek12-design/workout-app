# 05_custom-plans - edit plans, swap, build your own

One job: let Ben enter his real routine.

## Inputs
- Working (this run): `../04_plan-tab/output/check.md`
- Working (this run): `../../app/src/features/plan/`
- Working (this run): `../../app/src/features/plan-picker/`
- Working (this run): `../../app/src/lib/planRules.ts`
- Reference (every run): `../../_shared/product.md`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/contract.ts`
- Reference (every run): `../../_shared/credits.md`

Do NOT load: `mesh.js`, `mesh-muscle.js`, scoring rules, expected scores.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Let the user edit both set numbers on any exercise.
3. Add Swap, add, remove and reorder for exercises.
4. Build Build my own, with the list of missed muscles.
5. Build Settings: equipment on or off, and the About page with the credits.

## Outputs
- the plan editor and Settings -> `../../app/src/features/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. Ben enters his own routine without help, and the ready-made plans are unchanged. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
