# The 5 stages

[Project map](../CONTEXT.md) · [Instructions](AGENTS.md) · [69-exercise catalog](shared/exercises.csv) · [Progress](../progress.html#exercises)

Follow these stages per exercise. Match each CSV slug to the app ID and the animation folder name. Run `python -B tools/status.py` here before resuming. It reports current files without changing approvals.

| Stage | Job | Who does it | Result |
|---|---|---|---|
| [01-index](stages/01-index/CONTEXT.md) | Find the pages for each exercise | script, then a quick check | `page-map.csv` |
| [02-notes](stages/02-notes/CONTEXT.md) | Read those pages and write short notes | AI | one notes file per exercise |
| [03-cards](stages/03-cards/CONTEXT.md) | Turn the notes into a card | AI | one card per exercise |
| [04-check](stages/04-check/CONTEXT.md) | Find errors and questions | script, another AI, then Ben for questions | `check.md`, `questions.md`, `progress.md` |
| [05-animations](stages/05-animations/CONTEXT.md) | Give the book form to the animations, before they are posed | AI, then Ben | one form sheet per exercise |

## Which stage is next

1. No `stages/01-index/output/page-map.csv`: do stage 1. It runs once for all the books.
2. An exercise has no notes: do stage 2 for it.
3. An exercise has notes but no card: do stage 3 for it.
4. A batch of cards is done: do stage 4.
5. A card is approved: do stage 5 for it. This is the last stage.

## Where we are now

December 28, 2026. Stages 1 to 4 are done for all 69 exercises, with no open questions. Ben asked for the card text to be sent, and all of it is in the app data. If a card changes later, send that card again, but only when he asks.

**Stage 5 has started.** Sixteen form sheets are ready and checked: Hammer curl, Cross-body hammer curl, Barbell curl, Reverse curl, Lateral raise, Overhead extension, Dumbbell shrug, Barbell shrug, Goblet squat, Barbell squat, Front squat, Romanian deadlift, Barbell Romanian deadlift, Straight-leg deadlift, Dumbbell deadlift and Barbell deadlift. See [the list](stages/05-animations/output/check.md). For the next ones, follow the order in [batches.json](../animations/_shared/batches.json). Incline dumbbell curl already has [a brief](../animations/stages/02_brief/output/incline-curl.md), but it still needs its form sheet.

A pass on the files checked does not prove that all 69 are done. Card approval opens two separate paths.

- **Text for App 02.** Only on Ben’s request, export a card to an existing app entry. For a missing entry use the [app data handoff](../CONTEXT.md#exercise-catalog).
- **Movement for Animation 02.** Finish the [form sheet](stages/05-animations/CONTEXT.md) and its independent review. Continue with the [brief](../animations/stages/02_brief/CONTEXT.md). Another AI [checks the brief](../animations/stages/02_brief/ai-check.md), and a script approves it. Ben approves the pose and the video separately.
