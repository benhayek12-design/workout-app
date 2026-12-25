# Tech rules - tools and folder map

- Vite, React and TypeScript in strict mode. Vitest for tests. `idb` for IndexedDB. `vite-plugin-pwa` in stage 06.
- No Three.js. `BodyViewer.js` already draws the 3D body.
- No other library unless a stage needs it. Say why in the check notes.
- Host on GitHub Pages from a public repository. Set Vite's `base` to the repository name. Load pictures with `import.meta.env.BASE_URL`.

```
app/
  public/pictures/       already here
  public/icons/          Home Screen icon
  src/
    types.ts             copy of _shared/contract.ts
    data/                copies of _shared/data (not expected-scores.json)
    body/                mesh.js, mesh-muscle.js, mesh-female.js (to do), BodyViewer.js, BodyViewer.d.ts, BodyView.tsx
    components/          ExerciseCard.tsx
    features/explore/    Body tab
    features/plan/       Plan tab
    features/plan-picker/
    features/history/
    features/settings/
    lib/                 bodyChoice.ts, scoring.ts, planRules.ts, storage.ts
  tests/
```

- `types.ts` and `src/data/` are copies. Change the original in `_shared/` first, then copy it again.
- `lib/bodyChoice.ts` keeps the picked body in localStorage, so it is known before anything is drawn. It is not in a backup.
- Only the picked body is downloaded. Stage 06 must save all of them for offline use.
- Only `lib/storage.ts` touches IndexedDB. `lib/scoring.ts` and `lib/planRules.ts` have no screen code.
- If a picture is missing, show a plain placeholder. If the 3D body fails, show a list of muscles. If saving fails, tell the user and put the checkbox back.
- Use the phone's local date, not UTC. A late workout must land on the right day.
