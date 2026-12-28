# The four characters

Every exercise gets one clip per character: 69 exercises x 4 characters = 276 clips. The list is `bodies` in [settings.json](settings.json). `body` is the main one. Pose each exercise on it first.

**Finish all four character models before the first batch of renders.** The poses carry over to a new model. The videos do not. Changing one character later means rendering its 69 clips again.

## What a new model needs

- **Name:** keep `muscle`, `david`, `female` or `gym_girl`. The app and the scripts use these names.
- **Pose:** standing straight, A-pose or T-pose, with a clear gap between the arms and the body. Legs a little apart.
- **Only the body:** no base, no props, nothing in the hands. Fingers a little apart from the thumb and from the legs, so the hand can close on a handle.
- **Hair:** short or tied up. Long loose hair moves stiffly.
- **Size:** at most 300,000 triangles for Meshy's bones. Any height works.
- **Front:** facing forward, which is +z.
- **Detail in the shape.** The script puts the marble look on every character. A normal map is kept. Detail that is only in the color picture is lost.

## The characters now, December 26, 2026

All four are rigged, with finger and thumb bones, and passed the bone check. Hercules and the two women come from the app's statues. Each has 86,000 to 109,000 triangles without the base.

| In the app | Name in the scripts | Note |
|---|---|---|
| Hercules | `muscle` | The main one. Pose on him first. |
| David | `david` | Ben's straight version, made for the clips on December 26, 2026. The statue in the app still leans. Do not export that one. |
| Skinny Strong Girl | `female` | Her fine face, hair and clothing detail is a picture (a normal map). The script keeps it. |
| Muscular Female | `gym_girl` | Her long ponytail moves stiffly with her head. Check it when she lies down. |

If a statue changes in the app, run stage 01 again for that character.
