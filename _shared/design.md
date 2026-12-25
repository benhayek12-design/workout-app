# Design rules - the look

Match `mockups/body-tab.png` and `mockups/plan-tab.png` for layout and style. They were drawn before the switch and plan picker existed, so design those in the same style.

| Token | Value | Use |
|---|---|---|
| ground | `#DDE1E4` | behind the 3D body |
| surface | `#FFFFFF` | cards, Plan tab |
| ink | `#171B1F` | text, selected buttons |
| quiet text | `#5C666E` | done items, small text |
| line | `#D5DADD` | dividers |
| fill | `#E6EAEC` | picture background, empty bars |
| red | `#C4101F` | checkboxes |

- The bottom-left buttons select David or Muscle. Default to David and restore a saved choice. Female is planned. See [character status](characters.md).
- Both statues share studio lighting and fine marble grain that stays fixed as the body turns. Review uses its own color palette for annotations. Keep the workout highlights separate.
- Muscle reds come from `levelColor()` in `BodyViewer.js`. Do not make up a second red scale.
- Headings: Barlow Semi Condensed, 700. Text: Barlow, 400 to 600. Bundle the fonts with the app so they work offline.
- Page title 40 px. Card title 22 px. Text 14 to 16 px. Nothing under 12 px.
- Buttons and checkboxes: touch area at least 44 x 44 px.
- Two tabs at the bottom: Body and Plan. Leave room for the iPhone's safe areas.
- Design for 390 px wide. Check 375 and 430 too.
- No gradients, glow, emoji or decoration.
- Use real buttons, labels and alt text.
