# 02_exercise-cards - show exercises for each muscle

One job: let the user find any exercise from the Body tab or the new Exercises tab and open its card.

## Inputs
- Reference (every run): [The four characters and shared muscle rules](../../_shared/characters.md)
- Reference (every run): `../../_shared/data/muscles.json`
- Working (this run): `../01_body-tab/output/check.md`
- Working (this run): `../../app/src/features/explore/`
- Reference (every run): `../../_shared/product.md`
- Reference (every run): `../../_shared/data/form-tips.json`
- Reference (every run): `../../_shared/mockups/form-tips.png`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/credits.md`
- Reference (every run): `../../_shared/percentages.md`
- Reference (every run): `../../_shared/contract.ts`
- Reference (every run): `../../_shared/mockups/body-exercise-list.png`
- Reference (every run): `../../_shared/mockups/exercises-tab.png`
- Reference (every run): `../../_shared/mockups/muscle-picker.png`

- Reference (every run): [Catalog and export rules](../../CONTEXT.md#exercise-catalog)
- Reference (every run): [Card review workflow](../../exercise-cards/CONTEXT.md)
- Reference (every run): [Animation playback and picture fallback](../../animations/_shared/app-card.md)

Do NOT load: plan data, scoring rules, the `mesh` files. Read only the first two entries of `app/src/data/exercises.json` to see the shape.

## What is ready (December 28, 2026)

- All 69 exercises have muscle numbers, pictures, a description, three steps and one mistake in `_shared/data/`. Ben asked for this text to be sent, so all of it may be used.
- The new text is longer than the text in the mockups. The longest step is 182 characters and the longest description is 140. Make sure that both fit at 375 px without being cut off.
- Do not show book sources in the app. Ben decided this.
- The app stays upright on phones. Follow [these rules](../../_shared/tech.md#upright-phones) for touches, safe areas and sheets.
- Hammer curl has a clip for all four characters in `app/public/clips/`. Every other exercise uses its pictures.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Build `components/ExerciseCard.tsx` from the Exercise card rules in product.md. It takes an exercise and has no plan or saving code, because the Plan tab uses it too. Copy `form-tips.json` to `app/src/data/` and `contract.ts` to `app/src/types.ts`, and add the tips file to `app/tests/copies.test.ts`. Add an optional `tips` input. When it is given, the card shows **How to do it**. The Exercises tab gives it. The Body tab does not. Check the [approval rules](../../exercise-cards/AGENTS.md). Use approved wording that Ben authorized for export. Leave unsent cards in the card workspace.
3. Build `components/ExerciseList.tsx` from the Exercise list rules: main exercises first, then Also works.
4. On the Body tab, a tapped muscle opens the slide-up sheet with that list. A row opens its card. Keep the open exercise and selected muscle when switching characters with the [bottom-left picker](../01_body-tab/references/character-picker.png). Zoom the statue so the muscle shows above the sheet. Use `faceAngle[body]`. With a card open, shade each worked muscle by `% worked / 100`.
5. Add the Exercises tab between Body and Plan, with the search bar and the muscle and equipment filters. Follow the Exercises tab rules.
6. Add the Exercise or Week switch. Week shows an empty body until stage 04.
7. Check all 69 catalog IDs against app data and tips. Report missing entries before sign-off. Test every available picture, the selected character’s clip, clip fallback, switching characters and Reduce Motion. Missing clips may use the picture fallback. Each group has a main exercise except three. Outer quads shows the Quads exercises. Hip flexors and Serratus anterior show only Also works. Use the length of `pictures` to choose between a still and a pair.

## Outputs
- `ExerciseCard.tsx`, `ExerciseList.tsx`, the Exercises tab and the finished Body tab -> `../../app/src/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. Check that each of the 28 groups opens the right list on all four characters, and that the muscle stays visible above the sheet. Biceps lists 3 main exercises, then 10 under Also works biceps. In the Exercises tab, Biceps with Dumbbells shows 1 main and 4 also works. Biceps with Dip station shows the no-match message. With no filters, all 69 show. Searching "curl" shows 9, or 6 with Biceps chosen. **Show all exercises** clears the search and both filters. Back keeps the search and filters. **How to do it** opens and closes for all 69 exercises in the Exercises tab and does not show on Body. Verify Inner, Outer and Upper forearms separately, then Outer quads, Ankles and feet, Brachialis, Hip flexors and Serratus anterior. Brachialis lists Hammer curl and Cross-body hammer curl as main exercises. Hanging leg raise is first for Hip flexors and Push-up for Serratus anterior. Heel-to-toe walk opens as a main exercise at 40%. Side neck hold, Farmer's walk, Heel-to-toe walk and Plank have one still each. For exercises with two pictures, verify the static pair with Reduce Motion and the alternating pair when no video is available. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
