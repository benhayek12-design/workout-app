# 02_brief - write down the movement

One job: describe one exercise clearly enough that anyone could pose it.

## Inputs
- Working (this run): the exercise IDs Ben picked, or the next ones in `../../_shared/batches.json`
- Working (this run): `../../../exercise-cards/stages/05-animations/output/<exercise-id>.md`, the form from the books. `brief.py` copies it in
- Reference (every run): `../../_templates/brief.md`
- Reference (every run): `../../_shared/look.md`

Do NOT load: all of `exercises.json` or `form-tips.json`. The script takes out the one entry you need.

## Process
1. Check the [catalog handoff](../../../CONTEXT.md#exercise-catalog) for the slug, including its app entry, tips and independent form review. Run `python -I _tools/brief.py <exercise-id>`. It copies the template and fills in the app's name, equipment, steps, common mistake, the form from the books and Ben's own details.
   - If it says "Not checked against the books yet", do [exercise-cards stage 5](../../../exercise-cards/stages/05-animations/CONTEXT.md) first. Go on without it only if Ben says so.
   - If the brief already exists, run it with `--refresh`. A changed form sets the status back to draft.
2. Open the app pictures named in the brief, including a single still for a timed hold. The new clip must show the same movement.
3. Fill in **Start**, **End**, **Angle**, **Equipment in the scene** and **Motion from**. Use plain words, such as "upper arms stay by his sides". The book form wins over the app's pictures. Say how the hands turn, and when. Say which times and stops come from the books, and which are our choice.
4. Check it against the steps and the common mistake. The clip must never show the mistake. Tell Ben if the book form and the app's steps disagree. When a direction is missing in the form sheet, or two of them do not fit, send it back to the form sheet. Never guess.
   Compare the moves in [moves.json](../01_character/moves/moves.json) with this brief too. That list was a first count. Correct it there, and never in an approved brief.
5. Set `status: ready`. From `../../../exercise-cards/`, run `python -B tools/check_briefs.py` and fix what it finds.
6. Have the [other company's AI](../../../AGENTS.md#checks-and-approvals) check it with [ai-check.md](ai-check.md). Fix each mistake, then have it checked again. Stop when every brief passes or has a question for Ben.
7. Tell Ben in a short list: the start, the end, the camera angle, and each difference from the app's pictures.

## Outputs
- `<exercise-id>.md` -> `output/`

## Check
[The AI check](ai-check.md) passes, and the script writes `status: approved` and `approved_by: AI check`. Never write that by hand. Ben answers only the questions that the check could not settle. He can still change any brief, and his word wins. Write his choice in the brief, and the other AI checks the new version.
