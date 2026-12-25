# 06_history-and-offline - past weeks, backup, offline use

One job: finish the app so it is safe to rely on at the gym.

## Inputs
- Working (this run): `../05_custom-plans/output/check.md`
- Working (this run): `../../app/src/lib/storage.ts`
- Working (this run): `../../app/src/features/settings/`
- Working (this run): `../../app/vite.config.ts`
- Reference (every run): `../../_shared/product.md`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/tech.md`
- Reference (every run): `../../_shared/credits.md`

Do NOT load: `mesh.js`, `mesh-muscle.js`, plan data.

## Process
1. If an input is missing, or an earlier stage it needs has not passed, stop and say which.
2. Build Past weeks. Draw each small body as a still picture from one shared viewer. Phones limit how many 3D canvases can be open at once.
3. Add Save backup and Restore backup to Settings. Ask before a restore replaces data.
4. Add `vite-plugin-pwa` with `display: standalone`. Save the app, both 3D bodies, fonts and all 73 pictures for offline use. Add an icon.
5. Ask the browser to keep the data with `navigator.storage.persist()`.
6. Run the full test suite, and fix anything earlier stages left open in their check notes.

## Outputs
- the finished app -> `../../app/`
- `check.md` -> `output/`

## Check
`npm test` and `npm run build` pass. On his iPhone, Ben opens the app in airplane mode, checks off a workout, saves a backup, deletes the app, installs it again and restores his log. Write `check.md`: first line `pass` or `fail: <why>`, then what was tested and anything the next stage should know.
