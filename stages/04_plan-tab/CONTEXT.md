# 04_plan-tab - pick a plan, check off, turn red

One job: make the Plan tab work from choosing a plan to red muscles.

## Inputs
- Reference (every run): [David, Muscle and the shared muscle rules](../../_shared/characters.md)
- Reference (every run): `../../_shared/data/muscles.json`
- Working (this run): `../02_exercise-cards/output/check.md`
- Working (this run): `../03_scoring-and-storage/output/check.md`
- Working (this run): `../../app/src/lib/`
- Working (this run): `../../app/src/components/`
- Reference (every run): `../../_shared/product.md`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/scoring.md`
- Reference (every run): `../../_shared/contract.ts`
- Reference (every run): `../../_shared/mockups/plan-tab.png`

Do NOT load: the `mesh` files, `storage.ts` internals beyond its functions, stage 05 and 06 rules in product.md.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Build the empty state: no plan is selected on first open.
3. Build the plan picker: list, body preview, switch, weekdays, Use this plan. Show Build my own as coming soon.
4. Build the Plan tab: switch, days, sets and reps, warm-up reminder, checkboxes, and the shared exercise card with its form tips.
5. Log on check and remove on uncheck, using `lib/storage.ts`.
6. Connect Week on the Body tab to this week's scores. The plan preview and Week use the saved David or Muscle choice and the same 28 IDs. Use `levelColor()` for matching red shades outside the viewer.
7. Add Change plan.

## Outputs
- the Plan tab and plan picker -> `../../app/src/features/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. On High rep, Ben checks 4 sets of pull-ups and 2 of cable rows. The lats score 5.7, Upper forearms 2.5 and Inner forearms 2.2. Brachialis scores 3.3. Outer forearms, Hip flexors and Serratus anterior stay at zero. Switch statues and verify that the same groups show the same levels. Check Outer quads, Ankles and feet, Brachialis, Hip flexors and Serratus anterior in a full plan preview. Unchecking both turns the body grey. After closing and reopening the app, the plan and boxes are still there. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
