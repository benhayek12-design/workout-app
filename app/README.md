# Workout app - the code

Vite, React and TypeScript. The rules and the folder map are in [../_shared/tech.md](../_shared/tech.md).

## Test the Body tab

[Open the iPhone review build](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/) to test a draft or [open the approved release](https://benhayek12-design.github.io/workout-app/). On **Body**, tap the [person icon at the bottom left](../stages/01_body-tab/references/character-picker.png). Check that the list marks the current character. Tap outside the list or press Escape and confirm the statue stays the same.

Tap a muscle. Use the icon to switch between **David**, **Hercules**, **Luna** and **Athena**. The list should close and the same muscle should stay highlighted. Reload and check that the phone remembers the character. Each statue has 28 selectable groups and its own viewing angles. Check the red at the chest, elbows, waist, knees and ankles.

With nothing selected, the Body tab shows the full body. A tapped muscle moves the view closer and opens its exercise list. To report a problem, take a screenshot and name the statue and the muscle. All four statues passed the iPhone check on December 28, 2026. See the [release notes and comparisons](../stages/01_body-tab/output/check.md).

## Test the exercise screens

Tap a muscle on **Body**, then an exercise. Open **Exercises** and try the search and both filters. **How to do it** is always open on a card. See the [App 02 check](../stages/02_exercise-cards/output/check.md) for the expected lists and pictures of each screen.

Use `claude/amazing-darwin-zn55hn` for further changes. Run `npm ci`, `npm test` and `npm run build` in `app/` before publishing.

## Where app content comes from

Use the [project map](../CONTEXT.md) on the working branch to trace the 69 exercise IDs from [card production](../exercise-cards/CONTEXT.md) to [animation](../animations/CONTEXT.md). Use [the playback rules](../animations/_shared/app-card.md) in the exercise interface. Source data lives in `../_shared/`. The app copy tests guard the matching files in `src/`.

## Publish an iPhone review build

Use the existing **Workout · iPhone Review** Site (`workout-review-ben12`). Ben approved public access for anyone with the link. The Site hosts a snapshot and does not follow GitHub pushes automatically.

1. Check the latest working branch, preserve concurrent edits and record the commit being tested. In `app/`, run `npm ci`, `npm test` and `npm run build -- --base=/`. This serves assets from the Site root. Keep the default `/workout-app/` base in Vite for GitHub Pages.
2. In Sites, find the existing project by its exact [review URL](https://workout-review-ben12.woodsyfrond8192.chatgpt.site/) and check its access is public. Replace the Site’s `dist/` with the fresh contents of `app/dist/`. Preserve its `.openai/hosting.json` and project ID. Publish that static version to the same Site and wait for success. Keep credentials, local files and private data out of the published build.
3. From the workout-app repo root, run `python3 _tools/check_review.py` before rebuilding for Pages. It fetches the hosted HTML and bundled assets without cookies, credentials or redirects and compares them with the local review build. Send Ben the verified URL, the branch commit and the comparison images.
4. If the page asks for a login, displays a portal error or shows an old build, check the hostname, Site access, deployed version and asset paths. Fix the cause and rerun the check. If blocked, share direct comparison links pinned to the tested GitHub commit and say which check failed. Never substitute a workspace preview URL or deploy to `main` as a workaround.

## Publish it on GitHub Pages

Only push to `main` with Ben’s explicit approval. Each push runs [Deploy to GitHub Pages](https://github.com/benhayek12-design/workout-app/actions/workflows/deploy.yml), which tests, builds and publishes `app/dist/`. Check that both the build and deploy jobs succeed. If the tests or build fail, the previous release stays online.

This is already set up. If publishing ever stops working, check these two settings on github.com:

- **Settings > General > Change visibility:** the repository must be public. Free GitHub Pages needs that, and anyone can read everything in it.
- **Settings > Pages > Build and deployment:** **Source** must be **GitHub Actions**.

If the repository is ever renamed, change `base` in `vite.config.ts` to match.

## Add it to the iPhone Home Screen

1. Open [Workout](https://benhayek12-design.github.io/workout-app/) in **Safari**.
2. Tap the **Share** button. On newer versions of iOS, tap the **...** button first.
3. Scroll down and tap **Add to Home Screen**.
4. If you see **Open as Web App**, leave it on. Tap **Add**.

It opens full screen, like a normal app. For now it needs the internet. Offline use comes in stage 06.

If an old version shows after a publish, close the app fully and open it again. GitHub can take up to 10 minutes to serve the new one.

## Run it on a computer

Needs Node 22.22.2 or later, or Node 24.15 or later.

```
cd app
npm install
npm run dev      # open the address it prints
npm test
npm run build
```

To see it on an iPhone on the same Wi-Fi, use `npm run dev -- --host` and open the Network address it prints.

## Credits

- Exercise data by [RepDB](https://repdb.co).
- Modern David uses Ben’s [Meshy](https://www.meshy.ai/) model. The high-resolution model was reduced and repaired for a single full-body view. The previous pose and 28 muscle mappings were adapted, and new shadows were baked. Keep the [Meshy CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution where applicable.
- Previous David, used for the pose and transferred muscle regions, was made from [a scan of Michelangelo's David](https://commons.wikimedia.org/wiki/File:David_%28Michelangelo%29.stl) by Scan the World, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changed: simplified, groin smoothed, sling and tree stump removed, left arm replaced by a mirrored right arm, muscle areas added, short split-hem trunks fitted to the pose.
- Muscle areas on the David body adapted from BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 Japan.
- Hercules uses the [Meshy](https://www.meshy.ai/) Classical Strength model supplied by Ben. The geometry was simplified and repaired, the 28 muscle regions were adapted to the new stance and the lighting was rebaked. Retain [Meshy CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution where applicable.
- The previous Hercules, used for the pose and regional map, uses the public domain [Lansdowne Hercules scan, KAS224](https://open.smk.dk/artwork/image/KAS224) from SMK, National Gallery of Denmark. The head and body contours were adapted for a new upright pose. The club and lion were removed. The limbs, shorts, base and 28 muscle areas were rebuilt for this design.
- Luna uses Ben’s [Meshy](https://www.meshy.ai/) Athletic Grace model. It was simplified, repaired and relit with 28 regions adapted from the previous Female model. Keep [Meshy CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution where applicable.
- Athena uses Ben’s [Meshy](https://www.meshy.ai/) Marble Champion model. The top was smoothed, the surface simplified and repaired, and the lighting rebaked. The 28 regions follow the new pose using the previous Gym Girl map. Keep [Meshy CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution where applicable.
- The previous Female and Gym Girl are Ben’s Marble Athlete models, created with [Meshy](https://www.meshy.ai/). Both have new facial and hair detail, marble shading and 28 mapped muscle areas. Gym Girl’s back, abs, top and shorts were reshaped. Meshy’s [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms apply to models generated under that license.

The rules for using them are in [../_shared/credits.md](../_shared/credits.md).
