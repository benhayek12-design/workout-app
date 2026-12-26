# 05_custom-plans - edit plans, swap, build your own

One job: let Ben enter his real routine.

## Inputs
- Reference (every run): [David, Muscle and the shared muscle rules](../../_shared/characters.md)
- Reference (every run): `../../_shared/data/muscles.json`
- Working (this run): `../04_plan-tab/output/check.md`
- Working (this run): `../../app/src/features/plan/`
- Working (this run): `../../app/src/features/plan-picker/`
- Working (this run): `../../app/src/lib/planRules.ts`
- Reference (every run): `../../_shared/product.md`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/contract.ts`
- Reference (every run): `../../_shared/credits.md`

Do NOT load: the `mesh` files, scoring rules, expected scores.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Let the user edit both set numbers on any exercise.
3. Add Swap, add, remove and reorder for exercises. Filter swaps by equipment and exact `mainMuscle`. Keep the three forearm groups distinct. Outer quads has no exercises of its own. It copies Quads. Brachialis, Hip flexors and Serratus anterior are never a main muscle, so no swap is based on them.
4. Build the custom plan editor. Derive missed muscles from all 28 IDs and the exercises’ worked groups. Keep the list independent of whether David or Muscle is selected.
5. Build Settings: equipment on or off, and the About page with the credits.

## Outputs
- the plan editor and Settings -> `../../app/src/features/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. Ben enters his own routine without help. Verify that a routine missing Ankles and feet lists it, adding Heel-to-toe walk clears it, a routine with no push-ups, presses, raises or planks lists Serratus anterior, and the four ready-made plans are unchanged. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
