# How the exercise card plays a clip

For whoever builds the app's stage 02. This replaces the flipping start and end pictures when a clip exists. If there is no clip, keep the pictures.

- `clips/clips.json` lists the clips: `{ "female": ["hammer-curl"], "muscle": ["hammer-curl"] }`. Load it with `import.meta.env.BASE_URL`.
- The files are `clips/<body>/<exercise id>.mp4` and `.webp`. No change to `contract.ts` or `exercises.json` is needed.
- The picked character is already saved by `bodyChoice.ts`. Use its value as `<body>`. When the user switches character with a card open, switch the clip too.
- Use the clip of the character the user picked. If it has none, use `muscle`. If that has none, use the pictures.

```html
<video src="…/clips/female/hammer-curl.mp4" poster="…/clips/female/hammer-curl.webp"
       width="720" height="720" autoplay muted loop playsinline disablepictureinpicture
       aria-label="Hammer curl, start to end"></video>
```

- `muted` and `playsinline` are both needed. Without them an iPhone will not play it by itself inside the page.
- **No controls and no rotation.** Ben chose this. A tap may pause it.
- **Reduce Motion is on:** show the start and end pictures side by side, as now.
- **Play only the open card.** Lists keep their small still pictures.
- **Offline.** Each clip may be up to 300 KB. One character's 68 clips stay under about 20 MB, and all 272 under about 82 MB. So download only the picked character's clips. Stage 06 saves a clip after it is first watched, or offers one download button for that character.
