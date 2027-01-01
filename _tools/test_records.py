"""Run python -B _tools/test_records.py from the main folder. It works in a temporary folder and changes no real file."""
import contextlib
import errno
import io
import json
import mmap
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "exercise-cards/tools"))
import approve  # noqa: E402
import auto_approve  # noqa: E402
import record_review  # noqa: E402
import records  # noqa: E402
import send_to_app  # noqa: E402
from common import split_card  # noqa: E402

ALL = ["muscle", "david", "female", "gym_girl"]
CLAUDE, CODEX = {"ai": "claude", "model": "a"}, {"ai": "codex", "model": "b"}


class RecordTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = root = Path(folder.name)
        places = {"NOTES": "notes", "CARDS": "cards", "FORMS": "forms", "REVIEWS": "checks/reviews", "BRIEFS": "briefs",
                  "POSES": "stages/a/poses", "FILMS": "stages/a/films", "RIGS": "rigs"}
        for name, place in places.items():
            (root / place).mkdir(parents=True)
            self.patch(name, root / place)
        self.patch("ROOT", root)
        self.patch("EARLIER", root / "earlier.json")
        self.patch("SETTINGS", root / "settings.json")
        self.patch("MOVES", root / "moves.json")
        self.patch("TOOLS", root / "tools")
        self.patch("BY_STILLS", ("x",))
        self.move("pass")
        self.write("settings.json", json.dumps({"body": "muscle", "bodies": ALL}))
        for place in ("notes", "cards", "forms"):
            self.write(f"{place}/x.md", f"---\nstatus: ready\n---\n{place}\n")
        self.write("briefs/x.md", "---\nstatus: approved\napproved_by: AI check\n---\nHe bends.\n")
        self.write("stages/a/poses/x/motion.json", '{"a": 1}\n')
        for b in ALL:
            self.write(f"rigs/{b}/rigged.glb", b)
            self.write(f"stages/a/poses/x/{'preview' if b == 'muscle' else 'preview-' + b}.png", b)

    def patch(self, name, value):
        p = patch.object(records, name, value)
        p.start()
        self.addCleanup(p.stop)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())

    def move(self, state, david=None, needs=("bend",), skill="missing", also=()):
        """x needs one move that every body can do like this, and maybe a skill of the film script."""
        self.write("moves.json", json.dumps({
            "moves": {"bend": {"name": "Deep bend", **dict.fromkeys(ALL, state), "david": david or state}},
            "film_script": {"special grip": skill}, "exercises": {"x": {"group": 1, "moves": list(needs), "also": list(also)}}}))

    def check(self, step, writer=CLAUDE, reviewer=CODEX, fix=(), ask=()):
        record_review.save("x", step, {"writer": writer, "reviewer": reviewer, "checked": "all", "fix": list(fix), "ask": list(ask)})

    def result(self, step, body=None):
        return records.review("x", step, body)[0]

    def answers(self):
        self.write("stages/a/poses/x/form-check.md", "pass\n\nVersions: " + ", ".join(f"{b} {records.pose_version('x', b)}" for b in ALL) + "\n")

    def ready_to_film(self):
        for step in ("form", "brief", "pose"):
            self.check(step)
        self.answers()

    def yes(self, kind, *who):
        now = {"pose": records.pose_version, "film": records.film_version}[kind]
        return approve.decide(kind, "x", {b: now("x", b) for b in who}, {}, "yes", "2026-12-29")

    def film(self, *who):
        for b in who:
            self.write(f"stages/a/films/x/{b}.mp4", "video " + b)
            self.write(f"stages/a/films/x/{b}.webp", "still " + b)
            self.write(f"stages/a/films/x/check-{b}.md", f"pass\n\nversion: {records.film_version('x', b)}\n")

    def room(self, *who, over=""):
        """The film room made the previews of x: WebP pictures, moving previews and the numbers."""
        self.patch("BY_STILLS", ())
        for name in (*records.SCRIPTS, "raised", "hips", "hair"):
            self.write(f"tools/{name}.py", name)
        self.write("animations/_shared/stance.json", "{}")
        self.numbers(over)
        for b in who or ALL:
            self.write(f"animations/_shared/joints/{b}.json", "{}")
            (records.POSES / "x" / f"{'preview' if b == 'muscle' else 'preview-' + b}.png").unlink(missing_ok=True)
            records.preview("x", b, new=True).write_bytes(f"picture {b}".encode())
            records.moving("x", b).write_bytes(f"moving {b}".encode())
            records.save_made("x", b, filmed=True, measured=True)

    def numbers(self, over=""):
        values = ["**3.1**, left at 2.1 s" if b == over else "0.4" for b in ALL]
        self.write("stages/a/poses/x/numbers.md", f"{'fail: 1 over the limit' if over else 'pass'}\n\n# x: numbers\n\n"
                   f"| Number | Limit | {' | '.join(ALL)} |\n|---|---|---|---|---|---|\n"
                   f"| The feet slide | 1 mm | {' | '.join(values)} |\n")

    # ---------- who may check ----------

    def test_only_a_different_company_counts(self):
        self.check("notes")
        self.assertEqual(self.result("notes"), "pass")
        for writer, reviewer in ((CLAUDE, CLAUDE), (CODEX, CODEX), (CLAUDE, {"ai": "claude", "model": "another one"}),
                                 ({}, CODEX), (CLAUDE, {}), (CODEX, {"ai": "local", "model": "c"})):
            self.check("notes", writer, reviewer)
            self.assertEqual(self.result("notes"), "same")

    def test_the_command_refuses_the_same_company(self):
        tool = HERE.parent / "exercise-cards/tools/record_review.py"
        for reviewer, words in (("claude", "cannot check it"), ("local", "invalid choice")):
            run = subprocess.run([sys.executable, "-B", str(tool), "hammer-curl", "notes", "--writer", "claude", "--reviewer", reviewer,
                                  "--reviewer-model", "m", "--checked", "test"], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(words, run.stderr)

    def test_an_old_check_without_names_counts_only_when_it_is_on_the_list(self):
        old = {"fingerprint": records.fingerprint("x", "card"), "fix": [], "ask": []}
        self.write("checks/reviews/x.card.json", json.dumps(old))
        self.assertEqual(self.result("card"), "same")
        self.write("earlier.json", json.dumps({"reviews": {"x.card": old["fingerprint"]}}))
        self.assertEqual(self.result("card"), "pass")
        self.write("notes/x.md", "new")
        self.assertEqual(self.result("card"), "old")

    def test_the_check_before_goes_to_the_history(self):
        self.check("notes", fix=["wrong"])
        self.check("notes")
        saved = (self.root / "checks/review-history/x.notes.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(s)["fix"] for s in saved], [["wrong"]])

    # ---------- a change after a check ----------

    def test_a_changed_file_makes_its_checks_old(self):
        for step, name in (("card", "notes/x.md"), ("form", "cards/x.md"), ("brief", "forms/x.md"), ("pose", "briefs/x.md"),
                           ("pose", "stages/a/poses/x/motion.json"), ("pose", "stages/a/poses/x/preview-david.png")):
            self.check(step)
            self.assertEqual(self.result(step), "pass")
            self.write(name, "changed for " + step + name)
            self.assertEqual(self.result(step), "old", name)

    def test_an_approval_line_and_line_endings_are_not_a_change(self):
        self.check("brief")
        self.write("briefs/x.md", "---\r\nstatus: ready\r\n---\r\nHe bends.\r\n")
        self.assertEqual(self.result("brief"), "pass")

    def test_files_with_the_same_name_stay_apart(self):
        self.assertEqual(len(records.inputs("x", "form")), 3)

    def test_a_missing_file_does_not_pass(self):
        (self.root / "forms/x.md").unlink()
        self.check("brief")
        self.assertEqual(self.result("brief"), "old")

    # ---------- briefs ----------

    def test_a_brief_needs_both_checks_that_still_fit(self):
        self.assertTrue(records.brief_problem("x"))
        self.check("form")
        self.check("brief", fix=["contradicts the form sheet"])
        self.assertTrue(records.brief_problem("x"))
        self.check("brief")
        self.assertEqual(records.brief_problem("x"), "")
        self.write("briefs/x.md", "---\nstatus: approved\napproved_by: AI check\n---\nHe bends low.\n")
        self.assertTrue(records.brief_problem("x"))

    def test_a_brief_from_ben_counts_until_it_changes(self):
        self.write("briefs/x.md", "---\nstatus: approved\n---\nHe bends.\n")
        self.assertTrue(records.brief_problem("x"))
        self.write("earlier.json", json.dumps({"briefs": {"x": records.version(self.root / "briefs/x.md")}}))
        self.assertEqual(records.brief_problem("x"), "")
        self.write("briefs/x.md", "---\nstatus: approved\n---\nHe bends low.\n")
        self.assertTrue(records.brief_problem("x"))

    # ---------- filming ----------

    def test_a_body_move_with_a_known_fault_stops_the_exercise(self):
        self.assertEqual(records.moves_problem("x"), "")
        self.move("pass", david="fix")
        self.assertEqual(records.moves_problem("x"), "the body move “Deep bend” is not ready for David")
        self.assertIn(records.moves_problem("x"), records.pose_problems("x"))
        self.move("untested")
        self.assertEqual(records.moves_problem("x"), "the body move “Deep bend” is not ready")
        self.move("untested", needs=())
        self.assertEqual(records.moves_problem("x"), "")

    def test_a_move_that_waits_for_ben_stops_only_a_new_pose(self):
        self.move("ben")
        self.assertEqual(records.moves_problem("x"), "", "Ben says yes to the move with this pose")
        (self.root / "stages/a/poses/x/motion.json").unlink()
        self.assertIn("not ready", records.moves_problem("x"))

    def test_a_missing_skill_or_an_exercise_that_is_not_in_the_list_waits(self):
        self.move("pass", also=["special grip"])
        self.assertIn("cannot do “special grip” yet", records.moves_problem("x"))
        self.move("pass", also=["special grip"], skill="ready")
        self.assertEqual(records.moves_problem("x"), "")
        self.assertIn("is not in moves.json", records.moves_problem("exercise-70"))

    def test_nothing_is_filmed_without_ben(self):
        self.ready_to_film()
        self.assertEqual(len(records.can_render("x", ALL)), 4)
        self.yes("pose", *ALL)
        self.assertEqual(records.can_render("x", ALL), [])

    def test_readiness_uses_checks_and_accepts_a_version_before_ben_answers(self):
        self.assertTrue(records.approval_problems("pose", "x", "david"))
        self.ready_to_film()
        self.assertEqual(records.approval_problems("pose", "x", "david"), [])
        (self.root / "rigs/david/rigged.glb").unlink()
        self.assertTrue(records.approval_problems("pose", "x", "david"))
        self.film("david", "female")
        self.check("film")
        self.assertEqual(records.approval_problems("film", "x", "david"), [])
        self.write("stages/a/films/x/female.mp4", "changed")
        self.assertTrue(records.approval_problems("film", "x", "female"))
        self.assertEqual(records.approval_problems("film", "x", "david"), [])

    def test_only_the_approved_character_is_filmed(self):
        self.ready_to_film()
        self.yes("pose", "female")
        self.assertEqual(records.can_render("x", ["female"]), [])
        self.assertEqual(records.can_render("x", ["david"]), ["Ben has not approved the pose of David"])
        self.assertEqual(self.yes("pose", "david").keys(), {"female", "david"})

    def test_a_changed_picture_needs_new_answers_a_new_check_and_ben(self):
        self.ready_to_film()
        self.yes("pose", *ALL)
        self.write("stages/a/poses/x/preview-david.png", "new")
        stop = " ".join(records.can_render("x", ["david"]))
        for words in ("changed after the form check: David", "independent pose check is old", "changed after Ben approved it"):
            self.assertIn(words, stop)
        self.check("pose")
        self.answers()
        self.assertEqual(records.can_render("x", ["david"]), ["the pose of David changed after Ben approved it"])
        self.assertEqual(records.can_render("x", ["female"]), [])

    def test_a_changed_body_needs_ben_again(self):
        self.ready_to_film()
        self.yes("pose", *ALL)
        self.write("rigs/david/rigged.glb", "new")
        self.assertIn("body of David", " ".join(records.can_render("x", ["david"])))

    def test_a_hand_written_approval_does_not_count(self):
        self.ready_to_film()
        self.write("stages/a/poses/x/approved.md", "approved: muscle david female gym_girl, 2026-12-29\n")
        self.assertEqual(len(records.can_render("x", ALL)), 4)

    # ---------- the app ----------

    # ---------- the film room ----------

    def test_a_pose_from_the_film_room_can_pass_every_rule(self):
        self.room()
        self.ready_to_film()
        for body in ALL:
            self.assertEqual(records.approval_problems("pose", "x", body), [])
        self.yes("pose", "david")
        self.assertEqual(records.can_render("x", ["david"]), [])
        self.assertEqual({Path(name).name for name in records.inputs("x", "pose")},
                         {"motion.json", "x.md", "numbers.md", "preview.webp", *(f"preview-{b}.webp" for b in ALL[1:]),
                          *(f"moving-{b}.mp4" for b in ALL)})

    def test_every_part_of_the_film_room_is_needed(self):
        self.room()
        self.ready_to_film()
        self.assertEqual(records.pose_problems("x"), [])
        for name, words in (("numbers.md", "numbers.md is missing"), ("moving-female.mp4", "moving preview of Luna is missing"),
                            ("made.json", "was not made by the film room"), ("preview-female.webp", "pose of Luna is missing")):
            path = records.POSES / "x" / name
            kept = path.read_bytes()
            path.unlink()
            self.assertIn(words, " ".join(records.approval_problems("pose", "x", "female")), name)
            path.write_bytes(kept)
            self.assertEqual(records.approval_problems("pose", "x", "female"), [])

    def test_a_number_over_its_limit_stops_the_pose_and_says_whose_it_is(self):
        self.room(over="female")
        self.ready_to_film()
        self.assertEqual(records.pose_problems("x"), ["numbers.md does not say pass"])
        self.assertEqual(records.over_the_limit(records.POSES / "x/numbers.md"),
                         ["Luna: The feet slide: 3.1, left at 2.1 s. Limit 1 mm"])

    def test_a_changed_script_or_body_makes_the_numbers_and_the_preview_old(self):
        self.room()
        self.ready_to_film()
        for name, whose in (("tools/film.py", "Hercules, David, Luna, Athena"), ("animations/_shared/stance.json", "Hercules, David, Luna, Athena"),
                            ("animations/_shared/joints/david.json", "David"), ("rigs/female/rigged.glb", "Luna")):
            kept = (self.root / name).read_bytes()
            self.write(name, "changed")
            self.assertEqual(records.numbers_problem("x"), f"the numbers are old: {whose}. Run room.py", name)
            for body in ALL:
                self.assertEqual("changed after the preview" in records.look_problem("x", body), records.NAMES[body] in whose, (name, body))
            (self.root / name).write_bytes(kept)
        self.assertEqual(records.pose_problems("x"), [])
        for name in ("tools/raised.py", "tools/hips.py", "tools/hair.py"):  # this movement uses none of them
            self.write(name, "changed")
        self.assertEqual(records.numbers_problem("x"), "")

    def test_the_special_scripts_count_only_for_the_movements_that_use_them(self):
        self.room()
        for text, script, whose in (('{"raised": true}', "raised", ALL),
                                    ('{"poses": {"end": {"LeftUpLeg": [1, 0, 0]}}}', "hips", ["muscle", "david"]),
                                    ('{"only": {"female": {"poses": {"end": {"Hair": [0, 9, 0]}}}}}', "hair", ["female"]),
                                    ('{"only": {"david": {"poses": {"end": {"LeftLeg": [1, 0, 0]}}}}}', "hips", ["david"])):
            self.write("stages/a/poses/x/motion.json", text)
            before = {b: records.recipe("x", b) for b in ALL}
            self.write(f"tools/{script}.py", "changed for " + text)
            self.assertEqual([b for b in ALL if records.recipe("x", b) != before[b]], whose, text)

    def test_a_picture_that_somebody_replaced_by_hand_is_noticed(self):
        self.room()
        self.write("stages/a/poses/x/preview-david.webp", "painted by hand")
        self.assertEqual(records.look_problem("x", "david"), "the preview of David was changed without the film room")
        self.assertEqual(records.look_problem("x", "female"), "")

    def test_the_moving_preview_belongs_to_the_check_and_to_bens_yes(self):
        self.room()
        self.ready_to_film()
        self.yes("pose", *ALL)
        self.write("stages/a/poses/x/moving-david.mp4", "another movement")
        self.assertEqual(self.result("pose"), "old")
        self.assertEqual(records.approved("pose", "x"), set(ALL) - {"david"})
        self.assertIn("David", records.form_check_problem("x"))

    def test_an_older_pose_needs_no_film_room_until_it_is_made_again(self):
        self.ready_to_film()
        self.assertEqual(records.approval_problems("pose", "x", "david"), [])
        self.numbers()  # somebody measured the old pose. That does not make its check old
        self.assertEqual(self.result("pose"), "pass")
        records.moving("x", "david").write_bytes(b"new")
        self.assertTrue(records.by_room("x"))
        self.assertEqual(self.result("pose"), "old")
        self.assertEqual(records.look_problem("x", "female"), "the preview of Luna was not made by the film room")

    def test_four_programs_that_write_at_once_lose_nothing(self):
        self.room()
        (records.POSES / "x/made.json").unlink()
        group = [threading.Thread(target=records.save_made, args=("x", b, True, True)) for b in ALL]
        for one in group:
            one.start()
        for one in group:
            one.join()
        self.assertEqual({b: sorted(entry) for b, entry in records.made("x").items()}, dict.fromkeys(ALL, ["filmed", "measured", "picture"]))

    # ---------- videos ----------

    def test_a_video_needs_the_script_the_other_ai_and_ben(self):
        self.film("david")
        self.assertEqual(len(records.can_install("x", ["david"])), 2)
        self.check("film")
        self.assertEqual(records.can_install("x", ["david"]), ["Ben has not approved the video of David"])
        self.yes("film", "david")
        self.assertEqual(records.can_install("x", ["david"]), [])
        self.write("stages/a/films/x/david.mp4", "a new background")
        stop = " ".join(records.can_install("x", ["david"]))
        for words in ("changed after check_clip.py", "independent check of David's video is old", "changed after Ben approved it"):
            self.assertIn(words, stop)

    def test_a_new_video_of_one_character_leaves_the_others_alone(self):
        self.film("david", "female")
        self.check("film")
        self.yes("film", "david", "female")
        self.write("stages/a/films/x/david.mp4", "new")
        self.assertEqual(records.can_install("x", ["female"]), [])
        self.assertEqual(self.result("film", "david"), "old")

    # ---------- what Ben said ----------

    def test_a_code_of_an_older_picture_is_refused(self):
        code = records.pose_version("x", "david")
        self.write("stages/a/poses/x/preview-david.png", "new")
        with self.assertRaises(SystemExit) as stop:
            approve.decide("pose", "x", {"david": code}, {}, "yes")
        self.assertIn("changed after Ben looked", str(stop.exception))
        self.assertFalse((self.root / "stages/a/poses/x/approved.md").exists())

    def test_ben_can_take_an_approval_back_and_the_history_stays(self):
        self.check("pose")
        self.yes("pose", *ALL)
        approve.decide("pose", "x", {}, {"david": (records.pose_version("x", "david"), "the wrist")}, "no")
        self.assertEqual(records.approved("pose", "x"), {"muscle", "female", "gym_girl"})
        history = [json.loads(s) for s in (self.root / "stages" / approve.HISTORY).read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(history), 2)
        self.assertEqual(history[1]["not_approved"]["david"]["why"], "the wrist")
        self.assertEqual(set(history[1]["check"].values()), {"claude", "codex"}, "Who made it and who passed it")
        self.assertIn("david", history[1]["before"])

    def test_half_a_line_from_a_crash_does_not_swallow_an_approval(self):
        path = self.root / "stages" / approve.HISTORY
        path.write_text('{"date": "2026-12-3', encoding="utf-8")
        self.yes("pose", "david")
        self.assertEqual([list(entry["approved"]) for entry in records.json_lines(path)], [["david"]])

    def test_names_from_the_dashboard_work(self):
        self.assertEqual([approve.who(n) for n in ("Hercules", "luna", "gym_girl")], ["muscle", "female", "gym_girl"])
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            approve.who("Zeus")

    def test_latest_decision_for_each_current_version_wins(self):
        picture = records.preview("x", "female")
        original = picture.read_bytes()
        code = records.pose_version("x", "female")
        approve.decide("pose", "x", {}, {"female": (code, "First reason")}, "no", "2026-12-28")
        approve.decide("pose", "x", {}, {"female": (code, "Second reason")}, "no", "2026-12-29")
        expected = {"female": {"date": "2026-12-29", "why": "Second reason"}}
        self.assertEqual(records.declined("pose", "x"), expected)
        picture.write_bytes(b"a newer preview")
        self.assertEqual(records.declined("pose", "x"), {})
        self.yes("pose", "female")
        picture.write_bytes(original)
        self.assertEqual(records.declined("pose", "x"), expected)
        self.yes("pose", "female")
        self.assertEqual(records.declined("pose", "x"), {})

    def test_a_newer_no_wins_even_if_the_old_approval_file_remains(self):
        approved = self.root / "stages/a/poses/x/approved.md"
        self.yes("pose", "female")
        before = approved.read_bytes()
        code = records.pose_version("x", "female")
        approve.decide("pose", "x", {}, {"female": (code, "Bend more")}, "no")
        approved.write_bytes(before)
        self.assertNotIn("female", records.approved("pose", "x"))

    def test_a_file_that_another_program_reads_is_saved_a_moment_later(self):
        path = self.root / "busy.txt"
        path.write_bytes(b"old" * 1000)
        with path.open("rb") as file:
            seen = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)  # Git reads files like this
        if sys.platform == "win32":
            with self.assertRaises(OSError):
                path.write_bytes(b"new")
        timer = threading.Timer(0.3, seen.close)
        timer.start()
        self.addCleanup(timer.join)
        records.when_free(lambda: path.write_bytes(b"new"))
        self.assertEqual(path.read_bytes(), b"new")

    def test_a_busy_file_is_tried_again_and_gives_its_answer(self):
        answers = [OSError(errno.EINVAL, "busy"), OSError(errno.EACCES, "busy"), "saved"]

        def action():
            answer = answers.pop(0)
            if isinstance(answer, OSError):
                raise answer
            return answer
        self.assertEqual(records.when_free(action), "saved")
        self.assertFalse(answers)

    def test_waiting_never_overwrites_the_change_of_somebody_else(self):
        for before, theirs in ((b"old", b"theirs"), (None, b"theirs"), (b"old", None)):
            path = self.root / "shared.txt"
            path.unlink(missing_ok=True)
            if before is not None:
                path.write_bytes(before)
            tries = []

            def action():
                tries.append(1)
                if len(tries) > 1:
                    path.write_bytes(b"ours")
                    return
                path.unlink(missing_ok=True) if theirs is None else path.write_bytes(theirs)
                raise OSError(errno.EACCES, "busy")
            with self.subTest(before=before, theirs=theirs), self.assertRaises(OSError) as caught:
                records.when_free(action, watch=path)
            self.assertEqual(caught.exception.errno, errno.EBUSY)
            self.assertEqual(path.read_bytes() if path.is_file() else None, theirs)

    def test_a_change_since_reading_is_kept_too(self):
        path = self.root / "shared.txt"
        path.write_bytes(b"old")
        seen = records.stamp(path)
        path.write_bytes(b"theirs")
        with self.assertRaises(OSError) as caught:
            records.when_free(lambda: path.write_bytes(b"ours"), watch=path, seen=seen)
        self.assertEqual((caught.exception.errno, path.read_bytes()), (errno.EBUSY, b"theirs"))

    def test_only_one_program_saves_at_a_time(self):
        code = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import records\n"
                "records.ROOT = Path(sys.argv[2])\n"
                "try:\n    with records.one_at_a_time(0.2): print('saved')\n"
                "except OSError as exc: print(exc.errno)")
        other = lambda: subprocess.run([sys.executable, "-B", "-c", code, str(HERE), str(self.root)],
                                       capture_output=True, text=True, check=True).stdout.strip()
        with records.one_at_a_time():
            with records.one_at_a_time():  # the same program may go on
                pass
            self.assertEqual(other(), str(errno.EBUSY))
        self.assertEqual(other(), "saved")

    def test_a_check_is_not_saved_for_files_that_the_checker_never_saw(self):
        seen = records.inputs("x", "notes")
        result = {"writer": CLAUDE, "reviewer": CODEX, "checked": "all", "fix": [], "ask": []}
        record_review.save("x", "notes", result, seen)
        self.assertEqual(records.review("x", "notes")[0], "pass")
        before = (self.root / "checks/reviews/x.notes.json").read_bytes()
        self.write("notes/x.md", "---\nstatus: ready\n---\nsomething else\n")
        with self.assertRaises(SystemExit) as caught:
            record_review.save("x", "notes", result, seen)
        self.assertIn("changed after the check", str(caught.exception))
        self.assertEqual((self.root / "checks/reviews/x.notes.json").read_bytes(), before)
        self.assertEqual(records.review("x", "notes")[0], "old")

    def test_a_busy_review_file_puts_the_old_check_in_the_history_once(self):
        result = {"writer": CLAUDE, "reviewer": CODEX, "checked": "first", "fix": [], "ask": []}
        record_review.save("x", "notes", result)
        real, tries = Path.write_text, []

        def busy(path, *args, **kwargs):
            tries.append(1)
            if len(tries) < 3:
                raise PermissionError(errno.EACCES, "busy")
            return real(path, *args, **kwargs)
        with patch.object(Path, "write_text", busy):
            record_review.save("x", "notes", {**result, "checked": "second"})
        history = list(records.json_lines(self.root / "checks/review-history/x.notes.jsonl"))
        self.assertEqual([entry["checked"] for entry in history], ["first"])
        self.assertEqual(records.review("x", "notes")[1]["checked"], "second")

    def test_an_approval_stops_when_a_check_gets_old_during_the_wait(self):
        path = self.root / "cards/x.md"
        path.write_text("---\nstatus: draft\n---\ncard\n", encoding="utf-8")
        for answers, status in (([True, False], "draft"), ([True, True], "approved")):
            with self.subTest(answers=answers), contextlib.redirect_stdout(io.StringIO()):
                auto_approve.settle(path, "X", lambda: answers.pop(0), "draft")
                self.assertIn(f"status: {status}\n", path.read_text(encoding="utf-8"))

    def test_an_edit_during_the_last_look_at_the_checks_is_kept(self):
        path, looks = self.root / "cards/x.md", []
        path.write_text("---\nstatus: approved\napproved_by: AI check\n---\ncard\n", encoding="utf-8")

        def passed():
            looks.append(1)
            if len(looks) == 2:
                path.write_bytes(b"---\nstatus: draft\n---\nSomebody else wrote this.\n")
            return False
        with contextlib.redirect_stdout(io.StringIO()) as said:
            auto_approve.settle(path, "X", passed, "draft")
        self.assertIn("not changed", said.getvalue())
        self.assertIn(b"Somebody else wrote this.", path.read_bytes())

    def test_an_automatic_card_approval_counts_only_with_two_checks_that_still_fit(self):
        self.write("cards/x.md", "---\nstatus: approved\napproved_by: AI check\n---\ncard\n")
        self.assertFalse(records.card_approved("x"))
        for step in ("notes", "card"):
            record_review.save("x", step, {"writer": CLAUDE, "reviewer": CODEX, "checked": "all", "fix": [], "ask": []})
        self.assertTrue(records.card_approved("x"))
        self.write("notes/x.md", "---\nstatus: ready\n---\nsomething else\n")
        self.assertFalse(records.card_approved("x"))
        self.write("cards/x.md", "---\nstatus: approved\n---\nBen said yes to this one.\n")
        self.assertTrue(records.card_approved("x"))

    def test_spaces_never_turn_an_automatic_approval_into_one_from_ben(self):
        for line in ("approved_by: AI check", "approved_by:  AI check", "approved_by:AI check", "approved_by:\tAI check ",
                     " approved_by: AI check", "approved_by : AI check", "approved_by: ai check", "approved_by:"):
            with self.subTest(line=line):
                self.write("cards/x.md", f"---\nstatus: approved\n{line}\n---\ncard\n")
                self.assertFalse(records.card_approved("x"))
                brief = f"---\nstatus: approved\n{line}\n---\nbrief\n"
                self.write("briefs/x.md", brief)
                with patch.object(records, "earlier", return_value={"x": records.version(self.root / "briefs/x.md")}):
                    self.assertTrue(records.brief_problem("x"))

    def test_a_header_in_an_unusual_form_approves_nothing(self):
        path = self.root / "cards/x.md"
        self.write("cards/x.md", "---\nid: 3\nstatus: approved\n---\ncard\n")
        self.assertTrue(records.card_approved("x"))  # Ben's own approval, in the normal form
        for lines in (" status: approved", "status : approved", "status:approved", "status:  approved", "status:\tapproved",
                      "status: approved ", "Status: approved", "status: draft\nstatus: approved", "status: approved\nBen said yes"):
            for marker in ("", "\napproved_by: AI check"):
                with self.subTest(lines=lines, marker=marker), contextlib.redirect_stdout(io.StringIO()):
                    text = f"---\nid: 3\n{lines}{marker}\n---\ncard\n"
                    self.write("cards/x.md", text)
                    self.write("briefs/x.md", text)
                    auto_approve.settle(path, "X", lambda: False, "draft")
                    self.assertFalse(records.card_approved("x"))
                    self.assertEqual(split_card(text), ({}, "card\n"))
                    with patch.object(records, "earlier", return_value={"x": records.version(self.root / "briefs/x.md")}):
                        self.assertTrue(records.brief_problem("x"))

    def test_a_card_with_only_a_header_is_not_approved(self):
        self.write("cards/x.md", "---\nid: 3\nstatus: approved\n---")
        self.assertFalse(records.card_approved("x"))

    def test_only_a_card_that_is_approved_now_goes_to_the_app(self):
        self.write("cards/x.md", "---\nid: 3\nstatus: approved\napproved_by: AI check\n---\n## Steps\n1. Go.\n")
        with patch.object(send_to_app, "CARDS", self.root / "cards"), patch.object(sys, "argv", ["send_to_app.py", "x"]), \
                patch.object(send_to_app, "find_exercise", return_value={"slug": "x", "name": "X"}), \
                patch.object(send_to_app, "check_card", return_value=([], "approved")), \
                patch.object(send_to_app, "change") as change, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                send_to_app.main()
            change.assert_not_called()
            self.check("notes")
            self.check("card")
            send_to_app.main()
            self.assertEqual(change.call_count, 2)

    def test_both_readers_of_a_header_agree(self):
        for text in ("---\na: 1\n---", "---\na: 1\n---\n", "---\na: 1\n--- \nx\n", "---\nid: 3\nname: Curl: heavy\nsearch_terms:\n---\nx\n", "---\na: 1\na: 2\n---\nx\n", "---\n a: 1\n---\nx\n", "no header\n"):
            with self.subTest(text=text):
                self.assertEqual(split_card(text)[0], records.header(text))
        self.assertEqual(records.header("---\nid: 3\nname: Curl: heavy\nsearch_terms:\n---\nx\n"),
                         {"id": "3", "name": "Curl: heavy", "search_terms": ""})

    def test_a_save_that_fails_and_runs_again_leaves_one_line_in_the_history(self):
        result, waits = {"writer": CLAUDE, "reviewer": CODEX, "fix": [], "ask": []}, []
        record_review.save("x", "notes", {**result, "checked": "first"})
        with patch.object(records.time, "monotonic", lambda: sum(waits)), patch.object(records.time, "sleep", waits.append), \
                patch.object(Path, "write_text", side_effect=PermissionError(errno.EACCES, "busy")), self.assertRaises(OSError):
            record_review.save("x", "notes", {**result, "checked": "second"})
        record_review.save("x", "notes", {**result, "checked": "second"})
        history = list(records.json_lines(self.root / "checks/review-history/x.notes.jsonl"))
        self.assertEqual([entry["checked"] for entry in history], ["first"])
        self.assertEqual(records.review("x", "notes")[1]["checked"], "second")

    def test_half_a_line_from_a_crash_does_not_spoil_the_next_line(self):
        self.check("notes")
        first = records.review("x", "notes")[1]
        path = self.root / "checks/review-history/x.notes.jsonl"
        path.parent.mkdir()
        for half in (b'{"exercise": "x", "st', '{"checked": "caf\u00e9'.encode()[:-1]):  # the second one stops inside a letter
            with self.subTest(half=half):
                path.write_bytes(half)
                (self.root / "checks/reviews/x.notes.json").write_text(json.dumps(first))
                self.check("notes", fix=["wrong"])
                self.assertEqual(list(records.json_lines(path)), [first])

    def test_two_equal_checks_both_stay_in_the_history(self):
        self.check("notes")
        self.check("notes")
        self.check("notes", fix=["wrong"])
        history = list(records.json_lines(self.root / "checks/review-history/x.notes.jsonl"))
        self.assertEqual([entry["fix"] for entry in history], [[], []])
        self.assertEqual(records.review("x", "notes")[1]["fix"], ["wrong"])

    def test_waiting_for_a_file_ends_and_other_errors_come_at_once(self):
        waits = []
        with patch.object(records.time, "monotonic", lambda: sum(waits)), patch.object(records.time, "sleep", waits.append), \
                self.assertRaises(OSError):
            records.when_free(lambda: (_ for _ in ()).throw(OSError(errno.EACCES, "busy")), 5)
        self.assertAlmostEqual(sum(waits), 5)
        for code, seconds, least, most in ((errno.EACCES, 0.1, 2, 20), (errno.EINVAL, 0.1, 2, 20), (errno.ENOSPC, 5, 1, 1)):
            tries = []

            def action():
                tries.append(1)
                raise OSError(code, "no")
            with self.subTest(code=code), self.assertRaises(OSError) as caught:
                records.when_free(action, seconds)
            self.assertEqual(caught.exception.errno, code)
            self.assertTrue(least <= len(tries) <= most, len(tries))

    def test_public_text_hides_private_diagnostics(self):
        for text in ("Path:/private/secret", r"File:C:\private\secret", "Bearer secret",
                     "token=secret", "this wording is copied from a book: 'secret'"):
            self.assertNotIn("secret", records.public_text(text, self.root))
        url = "https://example.invalid/one/two"
        self.assertEqual(records.public_text(url, self.root), url)


class RealFolderTests(unittest.TestCase):
    """These read the real project. They change nothing."""

    def test_the_earlier_checks_and_approvals_are_still_there(self):
        for name, code in records.earlier("reviews").items():
            slug, step = name.rsplit(".", 1)
            history = records.CHECKS / "review-history" / f"{name}.jsonl"
            kept = [json.loads(records.read(records.REVIEWS / f"{name}.json"))] + list(records.json_lines(history))
            self.assertIn(code, [r.get("fingerprint") for r in kept], name)
        self.assertEqual(len(records.earlier("reviews")), 165)

    def test_hammer_curl_keeps_its_first_approvals(self):
        """A new background makes new videos, and those need a new yes. The record of the first yes stays."""
        for kind in ("pose", "film"):
            self.assertEqual(set(records.earlier("approvals")[f"{kind}/hammer-curl"]), set(records.bodies()))
        first = records.earlier("approvals")["film/hammer-curl"]
        same = {b for b in records.bodies() if records.film_version("hammer-curl", b) == first[b]}
        self.assertLessEqual(same, records.approved("film", "hammer-curl"))


if __name__ == "__main__":
    unittest.main()
