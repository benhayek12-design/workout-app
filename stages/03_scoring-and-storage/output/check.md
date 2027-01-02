fail: the last GitHub run lacked `idb`. The dependency is now listed and the GitHub rerun is pending.

# App 03 scoring and storage

Codex wrote the code and tests. Claude's independent check and Ben's stage approval are pending.

## Tests on GitHub

Commit `ee05e23`, January 1, 2027, [run 53217886822](https://github.com/benhayek12-design/workout-app/actions/runs/53217886822):

- 10 of 11 test files passed, with 131 tests. All tests of the scoring are among them.
- `app/tests/storage.test.ts` did not load: `Failed to resolve import "idb" from "src/lib/storage.ts"`. So its tests, the type check and the build have not run.

**Repair on January 1, 2027.** Ben agreed to add `idb` as required by the [technical plan](../../../_shared/tech.md). Codex added version 8.0.4 to `app/package.json` and `app/package-lock.json`. The dependency lists match. The package metadata and archive checksum match the [npm registry](https://registry.npmjs.org/idb/8.0.4).

These two files are not in the list of the job, so name them in the hand-in. Ben also said yes to the push of this repair. The manager chat makes it, and writes the next result here.

## Local checks

- All 20 new test cases passed in a temporary JavaScript harness using the bundled Node runtime, shared data and an in-memory database. The project dependencies were unavailable locally, so this did not run Vitest or type-check the app.
- Both scoring examples, 224 muscle totals and eight set totals matched. Tests also cover the three forearm groups, Brachialis, the two quad regions, Ankles and feet, Hip flexors, Serratus anterior, edited sets, swaps and missed muscles.
- Tests covered a late Sunday, New Year, removing one entry and rejecting damaged backups before any write.
- After the repair, Edge ran the storage code with the real `idb` 8.0.4 package loaded in memory. Saving, date ranges, removing entries, deleting plans and restoring backups passed. A damaged backup and a forced transaction abort both left the previous plan, settings and log intact. GitHub still needs to run `npm test` and `npm run build`.

## For App 04

Use `localDate(new Date())` for the phone's day. Pass the inclusive Monday-to-Sunday log to `scoreLog`. Deleting a plan clears its active selection and keeps the workouts. Character choice stays outside scores and backups.

Record the tested commit and Claude's result before marking the stage passed.
