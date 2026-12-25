# Workout app - the code

Vite, React and TypeScript. The rules and the folder map are in [../_shared/tech.md](../_shared/tech.md).

## Test the character branch

Use `claude/amazing-darwin-zn55hn` for the current drafts. In `app/`, run `npm ci` then `npm run dev`. Open **Body → Muscle → Review** and check the [marked angles](../stages/01_body-tab/output/check.md). GitHub Pages follows `main`.

## Publish it on GitHub Pages

The app is online at **https://benhayek12-design.github.io/workout-app/**. Every change to `main` publishes by itself:

1. Only merge into `main` after Ben explicitly authorizes it. This runs the tests, builds the app and publishes it. It takes a few minutes.
2. Open the **Actions** tab and wait for a green check on **Deploy to GitHub Pages**. If the tests or the build fail, the old version stays online.

This is already set up. If publishing ever stops working, check these two settings on github.com:

- **Settings > General > Change visibility:** the repository must be public. Free GitHub Pages needs that, and anyone can read everything in it.
- **Settings > Pages > Build and deployment:** **Source** must be **GitHub Actions**.

If the repository is ever renamed, change `base` in `vite.config.ts` to match.

## Add it to the iPhone Home Screen

1. Open the address above in **Safari**.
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
- Muscle uses the public domain [Lansdowne Hercules scan, KAS224](https://open.smk.dk/artwork/image/KAS224) from SMK, National Gallery of Denmark. The head and body contours were adapted for a new upright pose. The club and lion were removed. The limbs, shorts, base and 25 muscle areas were rebuilt for this design.

The rules for using them are in [../_shared/credits.md](../_shared/credits.md).
