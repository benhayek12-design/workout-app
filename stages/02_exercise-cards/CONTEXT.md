# 02_exercise-cards - show exercises for each muscle

One job: show a full exercise card for every muscle on the Body tab.

## Inputs
- Reference (every run): [David, Muscle and the shared muscle rules](../../_shared/characters.md)
- Reference (every run): `../../_shared/data/muscles.json`
- Working (this run): `../01_body-tab/output/check.md`
- Working (this run): `../../app/src/features/explore/`
- Reference (every run): `../../_shared/product.md`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/credits.md`
- Reference (every run): `../../_shared/contract.ts`
- Reference (every run): `../../_shared/mockups/body-tab.png`

Do NOT load: plan data, scoring rules, the `mesh` files. Read only the first two entries of `app/src/data/exercises.json` to see the shape.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Build `components/ExerciseCard.tsx` from the Exercise card rules in product.md. It takes an exercise and has no plan or saving code, because the Plan tab uses it too.
3. Look up the card by `mainMuscle` and show buttons for the other exercises in that group. Keep the selected exercise when switching David and Muscle. Use `faceAngle[body]` and shade each worked muscle by `% worked / 100`.
4. Add the Exercise or Week switch. Week shows an empty body until stage 04.
5. Test all 38 exercises and 73 pictures. Each of the 25 groups has a main exercise. Use the length of `pictures` to choose between a still and a pair.

## Outputs
- `ExerciseCard.tsx` and the finished Body tab -> `../../app/src/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. Check that each of the 25 groups opens the right card on David and Muscle. Verify Inner, Outer and Upper forearms separately, then Outer quads and Ankles and feet. Side neck hold, Farmer's walk and Heel-to-toe walk have one still each. The other 35 exercises alternate two pictures or show them side by side with Reduce Motion. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
