fail: the tests of the saving cannot start on GitHub, because the package `idb` is missing in the app.

# App 03 scoring and storage

Codex wrote the code and tests. Claude's independent check and Ben's stage approval are pending.

## Tests on GitHub

Commit `ee05e23`, January 1, 2027, [run 53217886822](https://github.com/benhayek12-design/workout-app/actions/runs/53217886822):

- 10 of 11 test files passed, with 131 tests. All tests of the scoring are among them.
- `app/tests/storage.test.ts` did not load: `Failed to resolve import "idb" from "src/lib/storage.ts"`. So its tests, the type check and the build have not run.

**The repair.** [The technical plan](../../../_shared/tech.md) names `idb`, but `app/package.json` never got it. Ben said yes to adding it on January 1, 2027. Add version 8.0.4 to `dependencies` in `app/package.json`, and by hand to `app/package-lock.json`, because there is no npm on this computer: once in the list of the app itself, and once as `node_modules/idb` in the right place of the alphabet. It has no dependencies of its own. From the npm registry:

- `resolved`: `https://registry.npmjs.org/idb/-/idb-8.0.4.tgz`
- `integrity`: `sha512-jd0ITCrN+Zah4J7R/Z2jnR3W7A4BXDAjmo62MwWuSjxCiueUAf7X5rbodEdidWzeknwXHmLpdZkoiiCppNi30Q==`
- `license`: `ISC`

These two files are not in the list of the job, so name them in the hand-in. Ben also said yes to the push of this repair. The manager chat makes it, and writes the next result here.

## Local checks

- All 20 new test cases passed in a temporary JavaScript harness using the bundled Node runtime, shared data and an in-memory database. The project dependencies were unavailable locally, so this did not run Vitest or type-check the app.
- Both scoring examples, 224 muscle totals and eight set totals matched. Tests also cover the three forearm groups, Brachialis, the two quad regions, Ankles and feet, Hip flexors, Serratus anterior, edited sets, swaps and missed muscles.
- Tests covered a late Sunday, New Year, removing one entry and rejecting damaged backups before any write.
- Edge also passed an IndexedDB check using a temporary adapter in place of the unavailable `idb` package. A forced abort during restore preserved the old plan, settings and log. GitHub still needs to check the actual package integration.

## For App 04

Use `localDate(new Date())` for the phone's day. Pass the inclusive Monday-to-Sunday log to `scoreLog`. Deleting a plan clears its active selection and keeps the workouts. Character choice stays outside scores and backups.

Record the tested commit and Claude's result before marking the stage passed.
