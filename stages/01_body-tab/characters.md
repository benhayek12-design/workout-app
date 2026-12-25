# Characters - build the Muscle and Female statues

One job: replace the Muscle placeholder and add the Female statue. David is done.

Do one character at a time. Ben approves it before the next one starts.

## Inputs
- Reference (every run): `../../_shared/characters.md`
- Reference (every run): `../../_shared/credits.md`
- Reference (every run): `../../_shared/design.md`
- Reference (every run): `../../_shared/contract.ts`
- Reference (every run): `../../_shared/body/BodyViewer.js`
- Reference (every run): `../../_shared/body/BodyViewer.d.ts`
- Reference (every run): `../../_shared/data/muscles.json`
- Working (this run): `output/check.md`

Read the `mesh` files with a script only. Never open them.

## Process
1. Find up to three free scans that fit the rules in `characters.md`. For each one, show Ben a picture of the front and back, a link, the license, and which parts would have to be made up.
2. Stop. Ben picks one. Do not build before that.
3. Draw the raw scan in the app's grey style and show it to Ben next to David. If the raw scan already looks like clay, pick another one.
4. Remove everything that is not the body. Stand it up straight. Change only the parts that need it, and leave the rest of the scan as it was.
5. Trace the 25 muscle areas on the statue's own muscle lines.
6. Write the file, add its `faceAngle` values to `muscles.json`, and add its credit lines to `credits.md`, `README.md`, `app/README.md` and `app/index.html`. When the Hercules placeholder goes, remove its two credit lines and its rule.
7. For Female, add `female` to `BodyId` in `contract.ts` first. Then add it to `BodyViewer.js`, `BodyTab.tsx`, `bodyChoice.ts` and the tests.
8. Copy the changed `_shared/` files to `app/src/`.
9. Update the status table in `characters.md`.

## Why Hercules looked like clay
- The scan was soft from the start. Its head had about a third of the surface detail of David's head. This was the main cause.
- The whole statue was then rebuilt on a 2.5 mm grid and smoothed, to take out the club and lion skin. That lost about another quarter of the detail.
- The viewer draws one flat matte color with no stone grain, so a soft scan has nothing to hide behind.

What to try:
- Choose a sharp scan with little to remove. This matters most.
- Cut and patch only the bad spots. Do not rebuild or smooth the whole statue.
- If fine lines are still lost, save the detail of the full scan as a picture (a normal map) and let `BodyViewer.js` draw it. It has to work without the picture too, so David stays the same unless Ben says otherwise.

## File format
Each file is `export default {...}` with a license comment on top. All lists are base64.

| Key | Holds |
|---|---|
| `g` | group names: `skin`, then the 25 muscles, in the same order as `mesh.js` |
| `p` | x, y, z of each point, times 10,000, Int16. About 1.81 tall, bottom of the platform at y 0, front faces +z |
| `n` | direction each point faces, times 127, Int8 |
| `c` | shadow, 0 to 255, Uint8 |
| `i` | group number of each point, Uint8 |
| `k`, `w` | a second group and how much of it to mix in (0 to 127), for soft edges, Uint8 |
| `f` | triangles, Uint16. So one body has to stay under 65,536 points |

Each file is about 1.8 MB. Only the picked body is downloaded.

## Scans already looked at

| Scan | Result |
|---|---|
| [Farnese Hercules](https://www.myminifactory.com/object/3d-print-hercules-fernese-at-the-jardin-des-tuileries-paris-7290) | NC license. The placeholder is made from it |
| [Hercules at Versailles](https://www.myminifactory.com/object/3d-print-12367) | NC license. A lion skin covers the back |
| [Borghese Gladiator](https://www.myminifactory.com/object/27753) | NC license. Deep lunge |
| [Artemision Bronze](https://www.myminifactory.com/object/3d-print-the-artemision-bronze-25161) | public domain, by the museum SMK. Nothing to remove, but the arms are stretched wide |

SMK, the national gallery of Denmark, shares public domain scans of its plaster casts of famous statues. That is a good place to look first for both characters.

## Outputs
- `mesh-muscle.js` and `mesh-female.js` -> `../../_shared/body/` and `../../app/src/body/`
- the test result -> `output/check.md`

## Check
- `npm test` and `npm run build` pass.
- Tapping each of the 25 muscles names the right one, and the red follows the carving.
- Pictures of the front, both sides and the back, next to David, show the same sharpness.
- Ben says it looks right. Only then change its status to done.

Work on a branch. Do not put it on `main` until Ben says so.
