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

- There are two bodies. The user picks one with the David and Muscle buttons at the bottom left of the Body tab. David is the first one shown.
- David is Michelangelo's statue, the whole statue, on its rock base. The groin is smooth, the sling and tree stump are gone, and both arms hang down. Ben asked for that.
- Muscle is a statue of Hercules, very muscular, standing upright on a plain platform. His club, lion skin, rock and apples are gone, because Ben wanted only the body. His left arm hangs down and his right hand rests behind his back. The groin is smooth.
- Do not use a smooth or plain face on either body. Ben rejected that.
- Muscle reds come from `levelColor()` in `BodyViewer.js`. Do not make up a second red scale.
- Headings: Barlow Semi Condensed, 700. Text: Barlow, 400 to 600. Bundle the fonts with the app so they work offline.
- Page title 40 px. Card title 22 px. Text 14 to 16 px. Nothing under 12 px.
- Buttons and checkboxes: touch area at least 44 x 44 px.
- Two tabs at the bottom: Body and Plan. Leave room for the iPhone's safe areas.
- Design for 390 px wide. Check 375 and 430 too.
- No gradients, glow, emoji or decoration.
- Use real buttons, labels and alt text.
