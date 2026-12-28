# The 5 stages

Do the stages in order. Each stage reads the files from the stage before it.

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

## Do these 5 first

Do exercises 17, 24, 32, 52 and 67. Then stop, so that Ben can change the template.
The first 4 are common. Number 67 (Tibialis raise) tests what happens when the books do not help much.

For stage 5, start with number 1 (Incline dumbbell curl). It tests the pinky twist, and the animations folder already has a draft pose for it.
