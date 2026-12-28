# Tech rules - tools and folder map

- Vite, React and TypeScript in strict mode. Vitest for tests. `idb` for IndexedDB. `vite-plugin-pwa` in stage 06.
- No Three.js. `BodyViewer.js` already draws the 3D body.
- No other library unless a stage needs it. Say why in the check notes.
- Host on GitHub Pages from a public repository. Set Vite's `base` to the repository name. Load pictures with `import.meta.env.BASE_URL`.

The folder map below includes planned components. See the [current handoff](../stages/01_body-tab/output/check.md) and [project map](../CONTEXT.md) for implementation status.

```
app/
  public/pictures/       already here
  public/clips/          approved animation clips, posters and clips.json when available
  public/icons/          Home Screen icon
  src/
    types.ts             copy of _shared/contract.ts
    data/                copies of _shared/data (not expected-scores.json)
    body/                mesh.js, mesh-muscle.js, mesh-female.js, mesh-gym-girl.js, BodyViewer.js, BodyViewer.d.ts, BodyView.tsx
    components/          ExerciseCard.tsx, ExerciseList.tsx
    features/explore/    Body tab
    features/exercises/  Exercises tab and its filters
    features/plan/       Plan tab
    features/plan-picker/
    features/history/
    features/settings/
    lib/                 bodyChoice.ts, upright.ts, scoring.ts, planRules.ts, storage.ts
  tests/
```

- `types.ts` and `src/data/` are copies. Change the original in `_shared/` first, then copy it again.
- `lib/bodyChoice.ts` keeps the picked body in localStorage, so it is known before anything is drawn. It is not in a backup.
- The viewer loads the selected body on demand. Use the same [muscle IDs and body choice](characters.md) in the Body tab, plan preview and history. Stage 06 must cache all four models even if the user has selected only one.
- Edit the viewer and models in `_shared/body/` and copy changed files exactly to `app/src/body/`. [Character maintenance](../stages/01_body-tab/characters.md) covers the shadow bake, hit testing and review images.
- Only `lib/storage.ts` touches IndexedDB. `lib/scoring.ts` and `lib/planRules.ts` have no screen code.
- If a picture is missing, show a plain placeholder. If the 3D body fails, show a list of muscles. If saving fails, tell the user and put the checkbox back.
- Use the phone's local date, not UTC. A late workout must land on the right day.

## Upright phones

An iPhone does not let a web app lock the screen. Safari ignores `orientation` in the manifest and has no `screen.orientation.lock()`. So when a phone goes sideways, the app turns itself back by a quarter turn. `lib/upright.ts` sets `data-phone-top` on the page and `index.css` does the turn. Tablets and computers are left alone.

Follow these rules in every new screen:

- Use `var(--safe-top)`, `--safe-right`, `--safe-bottom` and `--safe-left`. Do not use `env(safe-area-inset-...)` in a screen.
- For a touch or drag position, use `pointOn(element, event)`. For the size of an element, use `sizeOf(element)`. `getBoundingClientRect()` and `clientX` are wrong while the app is turned.
- Put sheets and pop-ups inside `.app`, so they turn with it. A `<dialog>` opened with `showModal()` sits above the app and needs its own turn: `[data-phone-top] dialog { transform: rotate(-90deg); }`, and `rotate(90deg)` for `[data-phone-top='right']`. Limit its width with `dvh` and its height with `vw`.
- `vw`, `vh` and width media queries measure the sideways screen. Inside the app, use `%` or flexible layouts.
- A list that scrolls must be tried on a sideways phone too.
- App 06 sets `orientation: 'portrait'` in the manifest. Android phones follow it. An iPhone still needs the turn.
