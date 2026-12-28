# Product rules - what each screen does

## What is available

The Body tab lets users rotate and annotate David, Hercules, Skinny Strong Girl or Muscular Female and tap any of 28 muscle groups. Use all four designs on future screens. The [shared character and muscle guide](characters.md) lists the separate forearm and lower-leg groups. Exercise cards, weekly scoring, plans and history are scheduled for later stages.

## Body tab

- A greyish-white 3D body fills most of the screen. Dragging spins it left and right only.
- Tapping a muscle shows its name, highlights it and turns to its angle on the selected statue. Stage 02 adds a slide-up sheet with the exercises for that muscle.
- The sheet shows the [exercise list](#exercise-list) for the tapped muscle. Tap a row to open its card in the same sheet. A back button returns to the list at the same scroll position. Closing the sheet shows the full statue again.
- While the sheet is open, the statue zooms and moves so the tapped muscle stays visible above it. This works for every muscle, not just the upper body.
- Front and Back buttons turn the body.
- The bottom-left person icon opens the [character picker](../stages/01_body-tab/references/character-picker.png). Tapping a name closes the list and switches statues. Tapping outside closes it without selecting a muscle.
- Default to David. The phone remembers the selected statue for the Body tab, plan previews and history. A change of statue keeps the same muscle selection, plan and log.
- **Review** opens the current angle and temporarily hides the workout highlights. Rotate, move, zoom up to 10× and draw in color. Tap a marked angle to return to it. Undo, redo and clear work on drawings. **Done** returns to muscle selection. Marks stay in memory per statue until reload and never change workout data.
- **Save** creates a PNG of the current marked view with the statue name, angle and zoom. Download or share each view separately. The app sends nothing automatically.
- A switch shows **Exercise** (shades the muscles the open exercise works) or **Week** (shades what was checked off this week).
- It works with no plan chosen.

## Exercise list

Ben picked a list over swiping and over buttons. The Body sheet and the Exercises tab share it.

- **Main exercises** come first: every exercise whose `mainMuscle` is the chosen muscle. Outer quads has none of its own, so it uses the ones for Quads. Hip flexors and Serratus anterior have none, so they show only the second heading.
- **Also works [muscle]** comes next: every other exercise with that muscle in `worked`, highest % first. Leave out a heading that has no rows.
- Each row shows the start picture, the name, the equipment and the % for the chosen muscle. The whole row is one button.

## Exercises tab

The middle tab. It lists all 69 exercises and needs no plan.

- A search bar sits at the top. It matches any part of the exercise name, ignores capitals and updates the list with each letter. Keep its text at 16 px or more so iPhone Safari does not zoom in.
- Two filter buttons sit below it: **All muscles** and **All equipment**. Each opens a sheet of choices. A filter in use turns dark and shows its choice.
- The muscle sheet scrolls and has all 28 muscles in five groups. Arms: Biceps, Brachialis, Triceps, Upper forearms, Inner forearms, Outer forearms. Chest and shoulders: Chest, Serratus anterior, Front shoulders, Side shoulders, Rear shoulders. Back and neck: Traps, Mid back, Lats, Lower back, Neck. Core: Abs, Obliques. Hips and legs: Glutes, Outer hips, Hip flexors, Inner thighs, Quads, Outer quads, Hamstrings, Calves, Shins, Ankles and feet.
- With a muscle chosen, show the exercise list above. With no muscle chosen, group all exercises by main muscle under the same five headings and leave out the %.
- The equipment sheet has Dumbbells, Bench, Cable, Machine, Pull-up bar, Barbell, Dip station and No equipment. Pick one at a time. Show exercises that have it in `equipment`. No equipment shows the ones with an empty list.
- Search and both filters work together. If nothing matches, say so and offer **Show all exercises**, which clears all three.
- Tapping a row opens its card. Back returns to the list with the search, filters and scroll position kept.
- Search and filters reset when the app is reopened. They are separate from the equipment choices in Settings.
- Favorites are not part of this version.

## Exercise card

The same card is used on all three tabs. It shows:

- the [selected character’s clip](../animations/_shared/app-card.md) when available. Otherwise follow the character fallback, then alternate start and end pictures about once a second. For a single still, show it. With Reduce Motion, show static pictures side by side or the single still.
- the name, equipment and description
- each muscle worked, with its % and red shade
- on the Exercises and Plan tabs only: a **How to do it** button. It starts closed. Tapping it shows three steps, then **Common mistake**. Tapping again hides them. The text comes from `data/form-tips.json`. The Body tab card leaves this out to stay short.

## Plan tab

- First open: no plan is selected. Show one button, **Choose a plan**.
- With a plan: the High intensity or High rep switch at the top, then the days, then the exercises.
- Each exercise shows its sets and reps and one checkbox. A warm-up reminder sits above it. The warm-up has no checkbox and is never logged.
- Checking the box logs all sets with today's date and the current mode. Unchecking removes that entry.
- Boxes clear at the start of each week. The log stays.
- Never ask how hard a set was or how many reps were left. Ben rejected that.
- Tapping the exercise name opens its card, with **How to do it**.

## The switch

- It changes sets, reps and set values from then on. Boxes already checked keep the mode they were logged with.
- Each exercise keeps two set numbers, one per mode. The user can edit both.

## Choose a plan

1. List the four ready-made plans and Build my own.
2. Tapping one shades the body to show a full week of it.
3. The user sets the switch and picks a weekday for each day.
4. **Use this plan** saves a copy. Edits never change the original.

**Change plan** is always available. Changing plans never deletes the log.

## Build my own, swaps and equipment

- Build my own: name the plan, add days, add exercises, set the sets. List muscles that get no work.
- Swap: offer exercises with the same main muscle that the user has equipment for.
- Settings: turn equipment on or off. All are on at first.

## Past weeks

One row per week with a small shaded body and sets per muscle.

## Not in version 1

Login, cloud sync, weights lifted, personal records, rest timers, Apple Health.
