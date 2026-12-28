# 06_history-and-offline - past weeks, backup, offline use

One job: finish the app so it is safe to rely on at the gym.

## Inputs
- Reference (every run): [The four characters and shared muscle rules](../../_shared/characters.md)
- Reference (every run): `../../_shared/data/muscles.json`
- Reference (every run): `../../_shared/contract.ts`
- Working (this run): `../05_custom-plans/output/check.md`
- Working (this run): `../../app/src/lib/storage.ts`
- Working (this run): `../../app/src/features/settings/`
- Working (this run): `../../app/vite.config.ts`
- Reference (every run): `../../_shared/product.md`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/tech.md`
- Reference (every run): `../../_shared/credits.md`

- Reference (every run): [Clip and offline rules](../../animations/_shared/app-card.md)

Do NOT load: the `mesh` files, plan data.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Build Past weeks. Render the saved character from the same 28 score IDs. Draw each small body as a still from one shared viewer. Phones limit how many 3D canvases can be open at once.
3. Add Save backup and Restore backup to Settings. Ask before replacing data. Keep body choice on the device and review drawings in memory. Recalculate all muscle scores from the restored log.
4. Add `vite-plugin-pwa` with `display: standalone` and `orientation: 'portrait'` (see [upright phones](../../_shared/tech.md#upright-phones)). Cache the app, all four lazy-loaded statue files, fonts and all app pictures for offline use, even if only one statue was opened. Cache clips on first play or offer a download for the chosen character. Check picture fallback for uncached clips offline. Add an icon.
5. Ask the browser to keep the data with `navigator.storage.persist()`.
6. Run the full test suite, and fix anything earlier stages left open in their check notes.

## Outputs
- the finished app -> `../../app/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. On his iPhone, Ben opens the app in airplane mode, checks off a workout, saves a backup, deletes the app, installs it again and restores his log. Test all four statues offline. Check that restored scores for all 28 groups match, including the three forearm groups, Outer quads, Ankles and feet, Brachialis, Hip flexors and Serratus anterior. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
