# Workout app - the code

Vite, React and TypeScript. The rules and the folder map are in [../_shared/tech.md](../_shared/tech.md).

## Publish it on GitHub Pages

Do steps 1 and 2 once, in this order, before the first publish.

1. **Make the repository public.** Free GitHub Pages only works on a public repository, and anyone can then read everything in it. On github.com open the repository, then **Settings > General**. At the bottom, choose **Change visibility** and pick public.
2. **Turn on Pages.** Open **Settings > Pages**. Under **Build and deployment**, set **Source** to **GitHub Actions**.
3. **Merge the work into `main`.** This starts the publish. It takes a few minutes.
4. Open the **Actions** tab and wait for a green check on **Deploy to GitHub Pages**. If it is red because steps 1 or 2 were missing, fix them, open the failed run and choose **Re-run all jobs**.

The app is then at **https://benhayek12-design.github.io/workout-app/**. Every later change to `main` publishes by itself.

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
- Body model adapted from BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 Japan.
- Head adapted from [a scan of Michelangelo's David](https://www.myminifactory.com/object/3d-print-head-of-michelangelo-s-david-52645) by SMK, Statens Museum for Kunst, public domain.

The rules for using both are in [../_shared/credits.md](../_shared/credits.md).
