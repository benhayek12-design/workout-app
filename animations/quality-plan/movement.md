# Middle poses and signs of life • jobs 10 and 11

December 31, 2026 · Ben asked for both jobs. Not started. The manager gives each job to one chat. Claude wrote this plan after it read the code and the four Hammer curl videos. The sizes below are first tries, not facts from the books.

## Why

The Hammer curl is correct, but only the elbows move. Nothing else shows that the body is alive. And a movement has only two poses, start and end. Every joint starts and stops at the same time. That is right for a curl. It is wrong for the barbell deadlift, where the knees straighten before the hips.

## Rules for both jobs

- One chat at a time in `animations/_tools/render_clip.py`. Do job 10 first. Check that no other job, such as job 3, has this file.
- Read [how a movement is written](../_shared/motion-format.md) and the `film()` part of `render_clip.py` first.
- Both settings are optional. A `motion.json` without them must give the same pictures as now. Compare the six exercises that are posed.
- Test in a new test folder. Do not change the `motion.json`, previews or videos of the posed exercises. A change there ends Ben's approval.
- The form sheet wins. No swinging, no moving elbows and no shoulders toward the ears where it says so.
- Do not commit GLB, FBX or BLEND files.
- Codex makes it and Claude checks it. Ben decides about the look.

## Job 10 • Middle poses

**Job 10 has another answer by now.** The film script already takes moments between the start and the end: [how to write one](../_shared/motion-format.md). So use that, and read this part only for its reasons. Nobody compared the two point by point yet.

Add an optional list, `middle`, to `motion.json`. Each pose in it says when it happens, from 0 (start) to 1 (end).

```json
"middle": [ { "at": 0.45, "pose": { "Hips": [40, 0, 0], "LeftLeg": [15, 0, 0] } } ]
```

1. The body moves through a middle pose without a stop or a jump in speed. It still eases in and out at the start and the end.
2. The way down uses the same path back. Leave room for a different way down later.
3. `only`, `move`, `hands`, `palms` and `turn_out` also work in a middle pose.
4. `--check` looks at the whole movement, not only at 0, 25, 50, 75 and 100%. A rough test of the barbell deadlift went 3.6 cm into the legs at 38%, and the tool missed it. See [the notes for posing](../stages/03_animate/notes/CONTEXT.md).
5. `--preview` and `--large` also show each middle pose. The previews of exercises without one stay the same.
6. Add the new setting to `motion-format.md`.

**Test:** a rough barbell deadlift on Hercules, from its [approved brief](../stages/02_brief/output/barbell-deadlift.md). It tests the tool only. It is not the final pose, and it does not need the hip fixes of jobs 1 and 3.

**Done when**

- The knees straighten first and then the hips, and the bar stays close to the legs and never goes into them.
- No joint jumps or stops at the middle pose.
- The six posed exercises give the same pictures as before.
- Claude checked it. After that, the five deadlifts in job 4 can use it. The clean and press needs it too, later.

## Job 11 • Signs of life

Add an optional setting, `life`, to `motion.json`. It is off when it is not there. It has two parts, and each can be used alone.

**Breathing.** The chest and the upper belly get a little bigger and smaller. The spine, shoulders and arms do not move.

- Breathe out on the effort and in on the way back. Tie it to the position in the movement. Then the way up and the way down can still share pictures, and the loop has no jump.
- First try: 3 to 5 mm at the front of the chest.
- Leave it off for heavy lifts where people hold their breath, and for holds such as the plank, until Ben decides.

**Working muscle.** The front of the upper arm gets fuller as the elbow bends, and flat again when the arm is straight.

- Start with the biceps area only. First try: 3 to 5 mm at the fullest place. Fade it out before the elbow and the shoulder.
- Look up how professionals do it, such as shape keys that follow a joint angle, and name the source.
- The marble pattern must stay on the skin, as in [the elbow fix](../stages/01_character/joint-check.md).

**Test:** a copy of the Hammer curl on all four characters. Make one video with `life` and put it next to the video of now, at the size of the phone screen.

**Done when**

- At normal speed the body looks alive, but nobody would call it swinging.
- The upper arms still stay at the sides, and every line of the [Hammer curl form check](../stages/03_animate/output/hammer-curl/form-check.md) is still true.
- No skin goes through itself. The new parts add no jump over 1.6 mm from one picture to the next.
- Claude checked it, and Ben picked one: with `life`, without it, or smaller.

Only after his yes: use it in new exercises. The Hammer curl gets it only if he asks, because its four videos then need new checks and approvals.
