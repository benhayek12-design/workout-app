# Workout app - the code

Vite, React and TypeScript. The rules and the folder map are in [../_shared/tech.md](../_shared/tech.md).

## Test the Body tab

[Open the current release](https://benhayek12-design.github.io/workout-app/). On **Body**, tap the [person icon at the bottom left](../stages/01_body-tab/references/character-picker.png). Check that the list marks the current character. Tap outside the list or press Escape and confirm the statue stays the same.

Tap a muscle. Use the icon to switch between **David**, **Muscle**, **Female** and **Gym Girl**. The list should close and the same muscle should stay highlighted. Reload and check that the phone remembers the character. Each statue has 28 selectable groups and its own viewing angles. Check the red at the chest, elbows, waist, knees and ankles.

Use **Review** to inspect the unshaded statue, mark an angle and save a PNG. For the red overlay, take a screenshot before entering Review. Choose **Gym Girl → Back → Review** to check the scoop, waistband and hems. For a straight-on view of Muscle’s jaw, choose **Muscle → Review** and rotate to **344°**. All four statues are drafts. See the [release notes and comparisons](../stages/01_body-tab/output/check.md).

Use `claude/amazing-darwin-zn55hn` for further changes. Run `npm ci`, `npm test` and `npm run build` in `app/` before publishing.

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
- David body made from [a scan of Michelangelo's David](https://commons.wikimedia.org/wiki/File:David_%28Michelangelo%29.stl) by Scan the World, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changed: simplified, groin smoothed, sling and tree stump removed, left arm replaced by a mirrored right arm, muscle areas added, short split-hem trunks fitted to the pose.
- Muscle areas on the David body adapted from BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 Japan.
- Muscle uses the public domain [Lansdowne Hercules scan, KAS224](https://open.smk.dk/artwork/image/KAS224) from SMK, National Gallery of Denmark. The head and body contours were adapted for a new upright pose. The club and lion were removed. The limbs, shorts, base and 28 muscle areas were rebuilt for this design.
- Female and Gym Girl are Ben’s Marble Athlete models, created with [Meshy](https://www.meshy.ai/). Both have new facial and hair detail, marble shading and 28 mapped muscle areas. Gym Girl’s back, abs, top and shorts were reshaped. Meshy’s [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms apply to models generated under that license.

The rules for using them are in [../_shared/credits.md](../_shared/credits.md).
