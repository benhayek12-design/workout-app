# Design rules - the look

Match `mockups/body-tab.png` and `mockups/plan-tab.png` for layout and style. They were drawn before the switch and plan picker existed, so design those in the same style. Match `mockups/body-exercise-list.png`, `mockups/exercises-tab.png` and `mockups/muscle-picker.png` for the exercise screens. They are newer, so they win over `body-tab.png`.

| Token | Value | Use |
|---|---|---|
| ground | `#DDE1E4` | behind the 3D body |
| surface | `#FFFFFF` | cards, sheets, Exercises tab, Plan tab |
| ink | `#171B1F` | text, selected buttons |
| quiet text | `#5C666E` | done items, small text |
| line | `#D5DADD` | dividers |
| fill | `#E6EAEC` | picture background, empty bars |
| red | `#C4101F` | checkboxes |

- On Body, the bottom-left character icon opens a list of David, Hercules, Luna and Athena. The [picker](../stages/01_body-tab/references/character-picker.png) opens above the icon with a checkmark on the current character. Use two columns on short screens. Close the list on selection, another tap on the icon, a tap outside or Escape. Default to David and restore a saved choice. See [character status](characters.md).
- Preserve the broad warm light, cool fill, soft shadows and fine mineral veins on all four statues. Grain and veins stay fixed to the stone during rotation.
- Use the same 28 red regions in all views, including the three forearm groups, Outer quads and Ankles and feet. Review hides the highlights while drawing and has its own palette.
- Muscle reds come from `levelColor()` in `BodyViewer.js`. Do not make up a second red scale.
- Headings: Barlow Semi Condensed, 700. Text: Barlow, 400 to 600. Bundle the fonts with the app so they work offline.
- Page title 40 px. Card title 22 px. Text 14 to 16 px. Nothing under 12 px.
- Buttons and checkboxes: touch area at least 44 x 44 px.
- Three tabs at the bottom: Body, Exercises and Plan. Leave room for the iPhone's safe areas.
- Design for 390 px wide. Check 375 and 430 too.
- Phones are upright only. Ben chose this on December 28, 2026. A sideways phone shows **Turn your phone upright** and keeps the character, the muscle and the open tab. Do not design sideways phone layouts.
- No gradients, glow, emoji or decoration.
- Use real buttons, labels and alt text.
