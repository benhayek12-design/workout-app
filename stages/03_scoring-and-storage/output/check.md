fail: GitHub has yet to run `npm test` and `npm run build` for APP-0106.

# App 03 scoring and storage

Codex wrote the code and tests. No commit or push was made. Claude's independent check and Ben's stage approval are pending.

## Local checks

- All 20 new test cases passed in a temporary JavaScript harness using the bundled Node runtime, shared data and an in-memory database. The project dependencies were unavailable locally, so this did not run Vitest or type-check the app.
- Both scoring examples, 224 muscle totals and eight set totals matched. Tests also cover the three forearm groups, Brachialis, the two quad regions, Ankles and feet, Hip flexors, Serratus anterior, edited sets, swaps and missed muscles.
- Tests covered a late Sunday, New Year, removing one entry and rejecting damaged backups before any write.
- Edge also passed an IndexedDB check using a temporary adapter in place of the unavailable `idb` package. A forced abort during restore preserved the old plan, settings and log. GitHub still needs to check the actual package integration.

## For App 04

Use `localDate(new Date())` for the phone's day. Pass the inclusive Monday-to-Sunday log to `scoreLog`. Deleting a plan clears its active selection and keeps the workouts. Character choice stays outside scores and backups.

Wait for Ben's permission before pushing the working branch. Record the tested commit and Claude's result before marking the stage passed.
