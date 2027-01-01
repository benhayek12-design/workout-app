"""Run with python -B _manager/test_chats.py. Two pretend chats work in throwaway projects."""
import sys

sys.dont_write_bytecode = True

import json
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import test_manager
import workers
from chats import END, START, Board
from core import Refused
from pretend import build, load, produce, room_film, room_pose, run, write
from steps import make, output, questions
from test_manager import INPUT, OUTPUT, OLD, ProjectTest

GUIDE = "_manager/AGENTS.md"
TEST = "fixture/test_it.py"
PAGE = f"# Start here\n\n### Open work\n\nBefore.\n\n{START}\n{END}\n\nAfter.\n"


class ChatTest(ProjectTest):
    def open_manager(self, pretend=True, **settings):
        return Board(self.root, pretend=pretend, settings={**test_manager.SETTINGS, **settings})

    def job(self, subject="chat-job", **changes):
        return self.manager.add({"subject": subject, "step": "manager", "title": "Repair the example",
                                 "goal": "Repair the example.", "inputs": [INPUT], "outputs": [OUTPUT],
                                 "writer": "claude", "reviewer": "codex", "done_when": "It is right.",
                                 "stop_when": "A file is missing.", **changes})

    def refused(self, words, method, *args, **kwargs):
        with self.assertRaises(Refused) as caught:
            method(*args, **kwargs)
        self.assertIn(words, str(caught.exception))
        return str(caught.exception)

    def made(self, id, text="Better.\n", also=None, **report):
        write(self.root / OUTPUT, text)
        return self.manager.hand_in(id, "done", "pretend", also, done=["Changed the example."], **report)

    def checked(self, id, result="pass", **report):
        self.manager.take("codex", id)
        return self.manager.hand_in(id, result, "pretend", checked="Read both files.", **report)


class TakeTests(ChatTest):
    def test_two_chats_never_get_the_same_job(self):
        first, second = self.job("one"), self.job("two", outputs=["fixture/two.md"])
        boards = [self.open_manager() for _ in range(6)]

        def take(board):
            try:
                return board.take("claude")
            except Refused:
                return None
        with ThreadPoolExecutor(6) as pool:
            taken = [id for id in pool.map(take, boards) if id]
        self.assertEqual(sorted(taken), sorted([first, second]))

    def test_two_jobs_for_the_same_file_are_never_open_at_the_same_time(self):
        first, second = self.job("one"), self.job("two")
        self.assertEqual(self.manager.take("claude"), first)
        self.assertIn(f"Job {first} owns {OUTPUT}", self.refused("no free job", self.manager.take, "claude"))
        self.made(first)
        self.assertIn(first, self.refused("no free job", self.manager.take, "claude"), "The check still needs the file")
        self.checked(first)
        self.assertEqual(self.manager.take("claude"), second)

    def test_the_company_that_made_it_never_gets_its_check(self):
        id = self.job()
        self.refused("is for Claude now", self.manager.take, "codex", id)
        self.manager.take("claude", id)
        self.made(id)
        self.refused("is for Codex now", self.manager.take, "claude", id)
        self.assertEqual(self.checked(id), "done")

    def test_a_job_waits_for_the_job_that_it_needs(self):
        first = self.job("one")
        second = self.job("two", outputs=["fixture/two.md"], needs=[first])
        self.refused(f"Job {first} is not done yet", self.manager.take, "claude", second)
        self.manager.take("claude", first)
        self.made(first)
        self.checked(first)
        self.assertEqual(self.manager.take("claude"), second)

    def test_checks_come_first_then_repairs_then_new_jobs_and_a_rank_goes_before_all(self):
        new = self.job("new", outputs=["fixture/new.md"])
        fix = self.job("fix", start="fix", findings=["Wrong word."])
        write(self.root / "fixture/check.md", "Ready.\n")
        run(self.root, "git", "add", "fixture/check.md")
        check = self.job("check", outputs=["fixture/check.md"], start="check", writer="codex", reviewer="claude")
        self.assertEqual([self.manager.take("claude") for _ in range(3)], [check, fix, new])
        for id in (check, fix, new):
            self.manager.give_back(id, "Only a test.")
        first = self.job("first", outputs=["fixture/first.md"], rank=-1)
        self.assertEqual(self.manager.take("claude"), first)

    def test_unsaved_work_of_somebody_else_keeps_the_job_waiting(self):
        id = self.job()
        write(self.root / OUTPUT, "Work of another chat.\n")
        self.refused("Another chat has unsaved work", self.manager.take, "claude", id)

    def test_a_worker_in_the_background_never_takes_a_job_for_a_chat(self):
        id = self.job()
        self.manager.run()
        self.assertEqual(self.state(id), "queued")
        self.assertIn("A Claude chat takes this job", self.manager.why_not(id))

    def test_a_chat_and_a_worker_do_not_share_a_job(self):
        id = self.app(writer="claude", reviewer="codex")
        self.manager.take("claude", id)
        self.manager.run()
        self.assertEqual(self.state(id), "working", "The manager may not collect or restart the job of a chat")
        self.assertEqual(self.made(id), "to_check")
        self.manager.run()
        self.assertEqual(self.state(id), "done")

    def test_pause_stops_new_jobs_for_chats_too(self):
        id = self.job()
        self.manager.pause()
        self.refused("paused", self.manager.take, "claude", id)


class TakenTest(ChatTest):
    def setUp(self):
        super().setUp()
        self.id = self.job()
        self.manager.take("claude", self.id)


class HandInTests(TakenTest):
    def test_a_job_that_nobody_took_cannot_be_handed_in(self):
        other = self.job("other", outputs=["fixture/other.md"])
        self.refused("Take it first", self.manager.hand_in, other, "done", "pretend", done=["Nothing."])

    def test_a_missing_file_or_an_empty_report_is_refused(self):
        self.refused("Say what you did", self.manager.hand_in, self.id, "done", "pretend")
        (self.root / OUTPUT).unlink()
        self.refused("not there yet", self.manager.hand_in, self.id, "done", "pretend", done=["Deleted it."])
        self.assertEqual(self.state(self.id), "working")

    def test_a_change_outside_the_job_needs_a_reason(self):
        write(self.root / INPUT, "Changed input.\n")
        self.assertIn(INPUT, self.refused("not part of this job", self.made, self.id))
        self.assertEqual(self.made(self.id, also={INPUT: "The old input had a wrong word."}), "to_check")
        report = self.manager.history("chat-job")[-1]
        self.assertIn(f"Also changed: {INPUT}, The old input had a wrong word.", report["remaining"])

    def test_the_checker_reads_what_the_writer_says(self):
        write(self.root / INPUT, "Changed input.\n")
        self.made(self.id, also={INPUT: "The old input had a wrong word."}, checks=["I read it twice."], findings=["The last line."])
        said = ("Changed the example.", "I read it twice.", "The last line.", "The old input had a wrong word.")
        card = self.manager.card(self.id)
        for text in said:
            self.assertIn(text, card)
        line = next(line for line in card.splitlines() if line.startswith("git diff HEAD -- "))
        self.assertIn(INPUT, line, "a file outside the job is part of what the checker looks at")
        self.assertIn("**You may change** nothing. You only report.", card)
        self.checked(self.id, "fix", fix=["The word is still wrong."])
        for text in said:
            self.assertNotIn(text, self.manager.card(self.id))

    def test_the_checker_sees_a_file_that_is_gone(self):
        gone = ["fixture/other.txt", "fixture/second.txt"]
        for name in gone:
            write(self.root / name, "Nobody needs this.\n")
        run(self.root, "git", "add", *gone)
        run(self.root, "git", "-c", "user.name=Pretend", "-c", "user.email=pretend@example.invalid", "commit", "-qm", "Two more files")
        self.manager.give_back(self.id, "A new photo of the folder.")
        self.manager.take("claude", self.id)
        (self.root / gone[0]).unlink()
        run(self.root, "git", "rm", "-q", gone[1])   # Git does not list this one any more
        self.made(self.id, also={name: "Nobody needs it." for name in gone})
        line = next(line for line in self.manager.card(self.id).splitlines() if line.startswith("git diff HEAD -- "))
        for name in gone:
            self.assertIn(f" {name}", line)

    def test_a_committed_change_outside_the_job_is_seen_too(self):
        write(self.root / INPUT, "Changed input.\n")
        run(self.root, "git", "add", INPUT)
        run(self.root, "git", "-c", "user.name=Pretend", "-c", "user.email=pretend@example.invalid", "commit", "-qm", "Hide it")
        self.assertIn(INPUT, self.refused("not part of this job", self.made, self.id))

    def test_an_approval_that_ben_did_not_give_is_always_refused(self):
        path = output(self.slugs[0], "pose") + "approved.md"
        write(self.root / path, "approved: muscle, 2026-12-31\n\n- muscle: 0123456789ab\n")
        self.assertIn(path, self.refused("not part of this job", self.made, self.id, also={path: "Ben said yes."}))

    def test_an_answer_that_ben_gives_in_the_meantime_does_not_block_the_job(self):
        slug = self.slugs[0]
        self.manager.plan([slug], "pose")
        self.manager.run()
        self.approval("pose", slug, "muscle")
        self.assertEqual(self.made(self.id), "to_check")

    def test_the_files_of_another_job_are_not_strangers(self):
        other = self.job("other", outputs=["fixture/other.md"])
        self.manager.take("claude", other)
        write(self.root / "fixture/other.md", "Half done.\n")
        self.assertEqual(self.made(self.id), "to_check")
        self.assertEqual(self.manager.hand_in(other, "done", "pretend", done=["Wrote it."]), "to_check")

    def test_a_failing_test_keeps_the_job_with_the_writer(self):
        self.manager.give_back(self.id, "Start again with a test.")
        self.manager.cancel(self.id)
        write(self.root / TEST, "import sys\nfrom pathlib import Path\nsys.exit('Still old' if 'old' in Path('fixture/output.md').read_text() else 0)\n")
        run(self.root, "git", "add", TEST)
        id = self.job("with-test", tests=[TEST])
        self.manager.take("claude", id)
        self.assertIn("Still old", self.refused("tests do not pass", self.made, id, "The old one.\n"))
        self.assertEqual(self.state(id), "working")
        self.assertEqual(self.made(id, "The new one.\n"), "to_check")
        self.assertIn(f"The manager ran {TEST}: pass", self.manager.history("with-test")[-1]["checks"])


class RoundTests(TakenTest):
    def test_a_fault_goes_back_and_three_rounds_stop_the_job(self):
        for number in (1, 2, 3):
            self.made(self.id, f"Try {number}.\n")
            state = self.checked(self.id, "fix", fix=[f"Fault {number}."])
            self.assertEqual(state, "stuck" if number == 3 else "to_fix")
            if number < 3:
                self.assertIn(f"Fault {number}.", self.manager.card(self.id))
                self.manager.take("claude", self.id)
        self.assertIn("| Ben | stopped: still wrong after 3 checks |", self.table())

    def test_the_starts_of_chats_count_and_only_ben_lets_the_job_go_on(self):
        self.manager = self.open_manager(max_starts=4)
        self.made(self.id, "One.\n")
        self.checked(self.id, "fix", fix=["Wrong."])
        for _ in range(2):   # take it and give it back: that is how a chat could go round and round
            self.manager.take("claude", self.id)
            self.manager.give_back(self.id, "I do not find it.")
        self.assertEqual(self.manager.show(self.id)["starts"], 4)
        self.assertEqual(self.state(self.id), "stuck")
        self.refused("no free job", self.manager.take, "claude")
        self.refused("only Ben", self.manager.retry, self.id)
        self.assertIn("| Ben | stopped: this work was started 4 times", self.table())
        self.manager.retry(self.id, "Try it with the book.")
        self.assertEqual(self.manager.take("claude"), self.id)

    def test_the_card_of_the_last_try_sends_the_chat_to_the_professionals(self):
        for number in (1, 2):
            self.made(self.id, f"Try {number}.\n")
            self.checked(self.id, "fix", fix=["Still wrong."])
            self.assertEqual("This is the last try" in self.manager.card(self.id), number == 2)
            self.manager.take("claude", self.id)
        self.assertIn("how professionals solve it", self.manager.card(self.id))

    def test_the_brake_stops_workers_but_a_chat_can_still_repair_the_cause(self):
        with self.manager.transaction() as db:
            self.manager._set_meta(db, "stopped", ["A-1", "A-2", "A-3"])
        self.manager.give_back(self.id, "Only a test.")
        self.assertEqual(self.manager.take("claude"), self.id)

    def test_a_start_from_a_chat_counts_and_stops_at_the_limit_of_the_day(self):
        self.manager.settings["limits"] = {"codex": {"stop_at_percent": 70, "jobs_per_day": 2}}
        plan = {"reason": "", "windows": []}
        with patch.object(workers, "adapter") as adapter:
            adapter.return_value.plan.side_effect = lambda most: ("codex", plan)
            self.refused("what this start is for", self.manager.book, "codex", " ")
            self.assertEqual([self.manager.book("codex", "A check."), self.manager.book("codex", "A check.")], [(1, 2), (2, 2)])
            self.refused("had its 2 starts for today", self.manager.book, "codex", "One more.")
            self.manager.settings["limits"]["codex"]["jobs_per_day"] = 9
            plan["reason"] = "Codex reached the plan limit"
            self.refused("reached the plan limit", self.manager.book, "codex", "One more.")

    def table(self):
        write(self.root / "START-HERE.md", PAGE)
        self.manager.publish()
        return (self.root / "START-HERE.md").read_text(encoding="utf-8")

    def test_a_repair_that_changes_nothing_is_refused(self):
        self.made(self.id)
        self.checked(self.id, "fix", fix=["Wrong word."])
        self.manager.take("claude", self.id)
        self.refused("None of the files", self.manager.hand_in, self.id, "done", "pretend", done=["Looked at it."])

    def test_a_check_must_fit_its_result_and_may_change_nothing(self):
        self.made(self.id)
        self.manager.take("codex", self.id)
        self.refused("does not fit", self.manager.hand_in, self.id, "pass", "pretend", checked="Read it.", fix=["But this."])
        self.refused("does not fit", self.manager.hand_in, self.id, "fix", "pretend", checked="Read it.")
        self.refused("Say what you compared", self.manager.hand_in, self.id, "pass", "pretend")
        write(self.root / OUTPUT, "The checker repaired it.\n")
        self.assertIn(OUTPUT, self.refused("not part of this job", self.manager.hand_in, self.id, "pass", "pretend", checked="Read it."))

    def test_a_question_waits_for_ben_and_his_answer_is_on_the_card(self):
        write(self.root / OUTPUT, "Half done.\n")
        self.assertEqual(self.manager.hand_in(self.id, "ask", "pretend", question="Red or blue?"), "ben")
        self.manager.answer(self.id, "Blue.")
        self.assertIn("Blue.", self.manager.card(self.id))
        self.assertEqual(self.manager.take("claude"), self.id, "Its own half-done file may not block it")

    def test_a_job_that_is_given_back_is_free_with_the_reason(self):
        write(self.root / OUTPUT, "Half done.\n")
        self.manager.give_back(self.id, "The usage limit is near.")
        self.assertIn("The usage limit is near.", self.manager.show(self.id)["reason"])
        self.assertEqual(self.manager.take("claude"), self.id)

    def test_a_job_that_is_given_back_holds_a_file_only_while_its_half_done_work_is_in_there(self):
        other = self.job("other", inputs=[OUTPUT], outputs=["fixture/other.md"])
        before = (self.root / OUTPUT).read_bytes()
        write(self.root / OUTPUT, "Half done.\n")
        self.manager.give_back(self.id, "The usage limit is near.")
        self.assertIn(f"Job {self.id} owns {OUTPUT}", self.refused("no free job", self.manager.take, "claude", other))
        write(self.root / OUTPUT, before)
        self.assertEqual(self.manager.take("claude", other), other)

    def test_a_file_that_a_job_took_away_is_remembered_when_it_is_given_back(self):
        (self.root / OUTPUT).unlink()
        self.manager.give_back(self.id, "The usage limit is near.")
        self.assertEqual(self.manager.take("claude"), self.id, "Its own missing file may not block it")

    def test_a_new_job_cannot_take_over_the_half_done_files_of_another_one(self):
        write(self.root / OUTPUT, "Half done.\n")
        self.manager.give_back(self.id, "The usage limit is near.")
        for start in ("fix", "check"):
            self.assertIn(self.id, self.refused("unfinished work", self.job, "another-one", start=start))
        self.manager.cancel(self.id)
        self.job("another-one", start="fix")

    def test_a_new_job_cannot_take_over_a_file_that_another_one_took_away(self):
        kept, gone = "fixture/folder/kept.md", "fixture/folder/gone.md"
        self.manager.give_back(self.id, "Another day.")
        for name in (kept, gone):
            write(self.root / name, "As it was.\n")
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "-c", "user.name=Pretend", "-c", "user.email=pretend@example.invalid", "commit", "-qm", "A folder")
        owner = self.job("owner", outputs=["fixture/folder/"])
        self.manager.take("claude", owner)
        (self.root / gone).unlink()
        self.manager.give_back(owner, "The usage limit is near.")
        self.assertIn(f"{gone} is unfinished work of {owner}", self.refused("unfinished work", self.job, "another-one", outputs=["fixture/folder/"], start="fix"))

    def test_a_failed_test_shows_its_fault_also_when_it_prints_more_after_it(self):
        write(self.root / "fixture/bad_test.py", "import sys\nprint('FAIL: test_of_the_arm')\nprint('-----')\nprint('a long way\\n' * 40 + 'The arm is too long\\n')\nprint('fine\\n' * 40)\nsys.exit(1)\n")
        self.manager.give_back(self.id, "Another day.")
        id = self.job("tested", outputs=["fixture/tested.md"], tests=["fixture/bad_test.py"])
        self.manager.take("claude", id)
        write(self.root / "fixture/tested.md", "New.\n")
        said = self.refused("do not pass", self.manager.hand_in, id, "done", "pretend", {"fixture/bad_test.py": "A test."}, done=["Changed it."])
        self.assertIn("The arm is too long", said)

    def test_one_half_done_file_of_a_job_that_was_given_back_does_not_hold_its_other_files(self):
        first, second = "fixture/first.md", "fixture/second.md"
        self.manager.give_back(self.id, "Another day.")
        for name in (first, second):
            write(self.root / name, "As it was.\n")
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "-c", "user.name=Pretend", "-c", "user.email=pretend@example.invalid", "commit", "-qm", "Two pages")
        two = self.job("two", outputs=[first, second])
        self.manager.take("claude", two)
        write(self.root / first, "Half done.\n")
        self.manager.give_back(two, "The usage limit is near.")
        on_first, on_second = self.job("on-first", outputs=[first]), self.job("on-second", outputs=[second])
        self.assertIn(f"Job {two} owns {first}", self.refused("no free job", self.manager.take, "claude", on_first))
        self.assertEqual(self.manager.take("claude", on_second), on_second)

    def test_a_job_that_needs_a_fix_holds_only_its_unsaved_work(self):
        page, old = "fixture/page.md", "fixture/old.md"
        for name in (page, old):
            write(self.root / name, "As it was.\n")
        run(self.root, "git", "add", "-A")
        run(self.root, "git", "-c", "user.name=Pretend", "-c", "user.email=pretend@example.invalid", "commit", "-qm", "Two pages again")
        self.manager.give_back(self.id, "Another day.")
        nobody = self.job("nobody", outputs=[old], inputs=[page], start="fix", findings=["An old fault."])
        on_page, on_old = self.job("on-page", outputs=[page]), self.job("on-old", outputs=[old])
        self.assertEqual(self.state(nobody), "to_fix")
        for id in (on_page, on_old):  # nobody ever took the other job
            self.manager.take("claude", id)
            self.manager.give_back(id, "Only a look.")
        self.manager.take("claude", nobody)
        write(self.root / old, "Wrong.\n")
        self.manager.hand_in(nobody, "done", "pretend", done=["Changed it."])
        self.assertIn(f"Job {nobody} owns {page}", self.refused("no free job", self.manager.take, "claude", on_page))
        self.assertEqual(self.checked(nobody, "fix", fix=["It is still wrong."]), "to_fix")
        self.assertIn(f"Job {nobody} owns {old}", self.refused("no free job", self.manager.take, "claude", on_old))
        self.assertEqual(self.manager.take("claude", on_page), on_page)


class LookTests(ChatTest):
    QUESTION = "Does the test page look right?"

    def setUp(self):
        super().setUp()
        self.id = self.job(look=self.QUESTION)
        self.manager.take("claude", self.id)
        self.made(self.id)

    def test_ben_looks_only_after_the_check_and_his_yes_finishes_it(self):
        self.refused("not waiting", self.manager.answer, self.id, "Good.", True)
        self.assertEqual(self.checked(self.id), "ben")
        self.refused("a yes or a no", self.manager.answer, self.id, "Good.")
        self.manager.answer(self.id, "Good.", True)
        self.assertEqual(self.state(self.id), "done")
        saved = json.loads((self.root / "_manager/decisions.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual((saved["yes"], saved["ben_said"], saved["question"]), (True, "Good.", self.QUESTION))

    def test_his_no_goes_back_to_the_writer_with_his_words(self):
        self.checked(self.id)
        self.manager.answer(self.id, "The arm looks strange.", False)
        self.assertEqual(self.state(self.id), "to_fix")
        self.assertIn("- The arm looks strange.", self.manager.card(self.id))
        self.assertEqual(self.manager.take("claude"), self.id)

    def test_his_yes_does_not_count_for_a_file_that_changed_after_the_check(self):
        self.checked(self.id)
        write(self.root / OUTPUT, "Changed after the check.\n")
        self.refused("not waiting", self.manager.answer, self.id, "Good.", True)
        self.assertEqual(self.state(self.id), "to_check")
        self.assertFalse((self.root / "_manager/decisions.jsonl").exists())


class StepTests(ChatTest):
    def test_a_chat_checks_a_brief_and_the_official_record_is_saved(self):
        slug = self.slugs[0]
        path = output(slug, "brief")
        write(self.root / path, (self.root / path).read_text(encoding="utf-8") + "\nOne more line.\n")
        run(self.root, "git", "add", path)
        id = self.manager.add({**make(self.records, self.root, slug, "brief"), "subject": slug, "step": "brief",
                               "writer": "claude", "reviewer": "codex", "start": "check"})
        self.manager.take("codex", id)
        self.assertEqual(self.manager.hand_in(id, "pass", "pretend", checked="Read the brief and the form sheet."), "done")
        self.assertEqual(self.records.review(slug, "brief")[0], "pass")
        self.assertEqual(self.records.brief_problem(slug), "")

    def test_a_brief_with_a_mistake_is_not_accepted_from_a_chat(self):
        slug = self.slugs[0]
        id = self.manager.add({**make(self.records, self.root, slug, "brief"), "subject": slug, "step": "brief",
                               "writer": "claude", "reviewer": "codex"})
        self.manager.take("claude", id)
        write(self.root / output(slug, "brief"), "---\nstatus: ready\n---\nThis is no brief.\n")
        self.refused("tests do not pass", self.manager.hand_in, id, "done", "pretend", done=["Wrote it."])

    def answers(self, slug, no=()):
        """One answer for each question of the form check. no: (question, body) that is wrong."""
        return [{"question": n, **{b: "no" if (n, b) in no else "yes" for b in self.records.bodies()}}
                for n in range(1, len(questions(self.root, slug)) + 1)]

    def test_chats_pose_film_and_check_with_the_same_rules_as_the_workers(self):
        slug = self.slugs[0]
        id, = self.manager.plan([slug], "pose")["added"]
        self.manager.take("codex", id)
        self.assertIn(f"room.py {slug}\n", self.manager.card(id))
        note = f"animations/stages/03_animate/notes/{slug}.md"  # who poses may write down what he learned, without a reason
        self.assertIn(note, self.manager.card(id))
        write(self.root / note, "# What I learned\n")
        produce(self.root, self.manager.show(id), False)
        self.refused("so run room.py", self.manager.hand_in, id, "done", "pretend", done=["Wrote the movement."])
        room_pose(self.root, self.root, slug)
        self.assertEqual(self.manager.hand_in(id, "done", "pretend", done=["Posed and filmed it."]), "to_check")

        self.manager.take("claude", id)
        card = self.manager.card(id)
        self.assertIn(f"sheets.py {slug} --pose", card)
        self.assertIn("1. " + questions(self.root, slug)[0], card)
        look = dict(checked="Looked at the pictures of all four.")
        self.refused("answered 0 of the", self.manager.hand_in, id, "pass", "pretend", **look)
        self.refused("one answer in the form check is no", self.manager.hand_in, id, "pass", "pretend",
                     answers=self.answers(slug, [(1, "david")]), **look)
        self.assertEqual(self.manager.hand_in(id, "fix", "pretend", answers=self.answers(slug, [(1, "david")]),
                                              fix=["David: the elbow is too wide."], **look), "to_fix")
        self.assertTrue(self.records.read(self.records.POSES / slug / "form-check.md").startswith("fail: 1 to do"))

        self.manager.take("codex", id)
        write(self.records.POSES / slug / "motion.json",
              self.records.read(self.records.POSES / slug / "motion.json").replace("48", "50", 1))
        room_pose(self.root, self.root, slug)
        self.assertEqual(self.manager.hand_in(id, "done", "pretend", done=["Moved his elbow in."]), "to_check")
        self.manager.take("claude", id)
        self.assertEqual(self.manager.hand_in(id, "pass", "pretend", answers=self.answers(slug), **look), "ben")
        self.assertEqual(self.records.review(slug, "pose")[0], "pass")
        self.assertEqual(self.records.approval_problems("pose", slug, "david"), [], "Now only Ben can say yes")


class ListTests(ChatTest):
    def test_the_table_and_the_cards_show_the_open_jobs(self):
        write(self.root / "START-HERE.md", PAGE)
        first = self.job("one", next="The second job.")
        second = self.job("two", title="Write the second page", outputs=["fixture/two.md"], needs=[first])
        text = (self.root / "START-HERE.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Start here\n\n### Open work\n\nBefore.") and text.endswith("After.\n"))
        self.assertIn(f"| **Repair the example** | Claude | open | [{first}](_manager/jobs/{first}.md) |", text)
        self.assertIn(f"| **Write the second page** | Claude | waits: “Repair the example” is not done yet |", text)
        card = (self.root / f"_manager/jobs/{first}.md").read_text(encoding="utf-8")
        for number in range(1, 11):
            self.assertIn(f"\n{number}. **", card)
        self.assertIn(f"(../../{INPUT})", card)
        self.assertIn("The second job.", card)
        self.assertIn("`fixture/two.md`, which is new", (self.root / f"_manager/jobs/{second}.md").read_text(encoding="utf-8"))
        self.manager.cancel(second)
        self.assertFalse((self.root / f"_manager/jobs/{second}.md").exists())

    def test_work_on_one_exercise_is_one_row_in_the_table(self):
        write(self.root / "START-HERE.md", PAGE)
        slug = self.slugs[0]
        pose, film = self.manager.plan([slug], "film", writer="claude")["added"]
        self.manager.publish()
        rows = [line for line in (self.root / "START-HERE.md").read_text(encoding="utf-8").splitlines() if "ANIM-" in line]
        self.assertEqual(len(rows), 1, rows)
        self.assertIn(f", then [videos](_manager/jobs/{film}.md) | Claude | ", rows[0])
        self.assertTrue(rows[0].endswith(f"[{pose}](_manager/jobs/{pose}.md) |"), rows[0])
        self.assertTrue((self.root / f"_manager/jobs/{film}.md").is_file())
        self.assertEqual({self.manager.show(id)["writer"] for id in (pose, film)}, {"claude"}, "--writer is for new work too")

    def test_a_plan_until_the_app_ends_with_one_job_for_the_videos(self):
        slug = self.slugs[0]
        pose, film, last = self.manager.plan([slug], "install")["added"]
        job = self.manager.show(last)
        self.assertEqual((job["step"], job["needs"], job["writer"]), ("install", [film], "claude"))
        self.assertIn("app/public/clips/clips.json", job["outputs"])
        self.assertEqual(self.manager.plan([slug], "install")["added"], [], "The same job never comes twice")

    def test_a_chat_that_finds_no_job_hears_how_to_add_one(self):
        self.refused("plan --until brief --next 3", self.manager.take, "claude")

    def test_a_lost_private_folder_gets_the_open_jobs_back(self):
        first = self.job("one")
        second = self.job("two", outputs=["fixture/two.md"])
        third = self.job("three", outputs=["fixture/three.md"])
        self.manager.cancel(third)
        self.manager.take("claude", first)
        self.made(first)
        for path in (self.root / "_manager/.local").iterdir():
            if path.is_file():
                path.unlink()
        self.manager = self.open_manager()
        self.assertEqual(self.manager.take("codex"), first)
        self.assertEqual(self.manager.take("claude"), second)
        self.assertEqual(self.job("four", outputs=["fixture/four.md"]).split("-")[1], "0004", "An old number never comes back")

    def lose(self):
        for path in (self.root / "_manager/.local").iterdir():
            if path.is_file():
                path.unlink()
        self.manager = self.open_manager()

    def test_a_lost_private_folder_keeps_the_limits(self):
        write(self.root / "fixture/two.md", "Old.\n")
        working, checked = self.job("one"), self.job("two", outputs=["fixture/two.md"])
        with self.manager.transaction() as db:
            self.manager._save(db, self.manager._job(db, working), starts=8)
            self.manager._save(db, self.manager._job(db, checked), state="stuck", return_state="to_check", rounds=1)
        self.manager.take("claude", working)
        self.lose()
        self.manager.resume()
        row = self.manager.show(working)
        self.assertEqual((row["state"], row["return_state"], row["starts"]), ("stuck", "queued", 9))
        self.refused("only Ben", self.manager.retry, working)
        self.manager.retry(checked)
        self.assertEqual(self.state(checked), "to_check", "a stopped check goes on as a check")

    def test_a_lost_private_folder_keeps_the_counts_of_cancelled_work(self):
        gone = self.job("one")
        self.job("other", outputs=["fixture/other.md"])
        with self.manager.transaction() as db:
            self.manager._save(db, self.manager._job(db, gone), state="stuck", return_state="to_fix", rounds=3)
        self.manager.cancel(gone)
        self.lose()
        again = self.job("one")
        self.assertEqual((self.state(again), self.manager.show(again)["rounds"]), ("stuck", 3))
        self.refused("only Ben", self.manager.retry, again)
        self.manager.retry(again, "Go on.")
        self.manager.take("claude", again)
        self.made(again)
        self.checked(again)
        self.assertEqual(load(self.root / "_manager/jobs/list.json")["failed"], {}, "finished work has no old faults")

    def test_a_job_that_stops_with_the_lost_folder_counts_for_the_brake(self):
        id = self.job("one")
        with self.manager.transaction() as db:
            self.manager._set_meta(db, "stopped", ["A-1", "A-2"])
            self.manager._save(db, self.manager._job(db, id), starts=8)
        self.manager.take("claude", id)
        self.assertEqual(self.manager.status()["brake"], "")
        self.lose()
        self.manager.pause()
        self.assertIn(f"A-1, A-2, {id}", self.manager.status()["brake"])

    def test_a_lost_private_folder_keeps_the_brake(self):
        self.job("one")
        with self.manager.transaction() as db:
            self.manager._set_meta(db, "stopped", ["A-1", "A-2", "A-3"])
        self.manager.publish()
        self.lose()
        self.manager.pause()
        self.assertIn("The brake is on", self.manager.status()["brake"])

    def test_a_lost_private_folder_never_empties_the_public_list(self):
        id = self.job()
        self.lose()
        self.manager.settings["limits"] = {"codex": {"stop_at_percent": 70, "jobs_per_day": 2}}
        with patch.object(workers, "adapter") as adapter:
            adapter.return_value.plan.return_value = ("codex", {"reason": "", "windows": []})
            self.manager.book("codex", "A check.")
        self.manager.resume()
        self.assertEqual([job["id"] for job in load(self.root / "_manager/jobs/list.json")["jobs"]], [id])

    def test_a_job_that_needs_a_finished_or_a_cancelled_one_comes_back_too(self):
        done, gone = self.job("one"), self.job("two", outputs=["fixture/two.md"])
        free = self.job("three", outputs=["fixture/three.md"], needs=[done], after=[gone])
        waits = self.job("four", outputs=["fixture/four.md"], needs=[gone])
        self.manager.take("claude", done)
        self.made(done)
        self.assertEqual(self.checked(done), "done")
        self.manager.cancel(gone)
        for path in (self.root / "_manager/.local").iterdir():
            if path.is_file():
                path.unlink()
        self.manager = self.open_manager()
        self.assertEqual(self.manager.take("claude"), free, "Its needed job is done, so nothing holds it")
        self.refused(f"{waits} waits. Job {gone} is cancelled", self.manager.take, "claude", waits)

    def test_the_score_counts_the_first_try_the_checks_and_what_ben_found_later(self):
        good = self.job("good")
        self.manager.take("claude", good)
        self.made(good)
        self.checked(good)
        bad = self.job("bad", outputs=["fixture/bad.md"], look="Is it good?")
        for text in ("One.\n", "Two.\n"):
            self.manager.take("claude", bad)
            write(self.root / "fixture/bad.md", text)
            self.manager.hand_in(bad, "done", "pretend", done=["Changed it."])
            self.checked(bad, "fix" if text == "One.\n" else "pass", fix=["The first line.", "The last line."] if text == "One.\n" else [])
        self.manager.answer(bad, "No.", False)
        self.job("open", outputs=["fixture/open.md"])
        score = self.manager.score()
        made, checked = score["made"]["claude", "manager"], score["checked"]["codex", "manager"]
        self.assertEqual([made[key] for key in ("jobs", "at_once", "checks", "ben_no", "counted")], [2, 1, 3, 1, 0])
        self.assertEqual([checked[key] for key in ("jobs", "faults", "ben_no")], [2, 2, 1])
        shown = self.cli("score")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertRegex(shown.stdout, r"Claude +manager +2 +1 +1\.5 +1 +not known")
        self.assertEqual(json.loads(self.cli("score", "--json").stdout)["checked"][0]["faults"], 2)

    def test_the_score_leaves_out_questions_and_counts_a_fault_in_a_video(self):
        row = {"role": "check", "ai": "claude", "step": "film", "findings": [], "question": "", "usage": {}}
        write(self.root / "_manager/handovers/barbell-curl.jsonl", "".join(json.dumps(dict(row, **change)) + "\n" for change in (
            {"job": "A", "result": "ben", "question": "Red or blue?"}, {"job": "A", "result": "queued", "findings": ["The arm."]},
            {"job": "A", "result": "to_check", "findings": ["The files changed during this check."]}, {"job": "A", "result": "ben"}, {"job": "B", "result": "ben", "question": "Blue?"})))
        made = self.manager.score()["made"]["codex", "film"]
        self.assertEqual([made[key] for key in ("jobs", "at_once", "checks", "faults")], [1, 0, 2, 1])

    def test_a_no_to_a_pose_counts_for_the_ai_that_made_it(self):
        entry = {"date": "2026-12-30", "kind": "pose", "exercise": "barbell-curl", "approved": {}, "not_approved": {"david": {"version": "1", "why": "No."}},
                 "check": {"writer": "codex", "reviewer": "claude"}}
        old = {key: value for key, value in entry.items() if key != "check"}
        write(self.root / "animations/stages/approval-history.jsonl", "".join(json.dumps(line) + "\n" for line in (entry, dict(entry, not_approved={}), old, dict(entry, check={}))))
        score = self.manager.score()
        self.assertEqual(score["made"]["codex", "pose"]["ben_no"], 1)
        self.assertEqual(list(score["checked"]), [("claude", "pose")])

    def test_a_job_with_too_much_reading_is_refused(self):
        write(self.root / "fixture/long.md", "Many words. " * 4000)
        self.refused("The most is 8,000", self.job, inputs=["fixture/long.md"])
        self.job(support=["fixture/long.md"])

    def test_private_things_do_not_reach_the_public_list(self):
        id = self.job(goal=f"Read {self.root}/secret.txt and write to someone@example.com.")
        for path in (f"_manager/jobs/{id}.md", "_manager/jobs/list.json"):
            text = (self.root / path).read_text(encoding="utf-8")
            self.assertNotIn("someone@example.com", text)
            self.assertNotIn(self.root.as_posix(), text)

    def test_chat_jobs_may_change_scripts_but_never_answers_or_checks(self):
        self.job("script", outputs=["animations/_tools/check_form.py", "_manager/core.py"])
        for path in ("exercise-cards/tracker.json", "exercise-cards/stages/04-check/reviews/x.json", "_manager/jobs/list.json",
                     "animations/stages/approval-history.jsonl", "animations/stages/03_animate/output/x/approved.md", ".git/config"):
            with self.subTest(path=path):
                self.refused("Protected output", self.job, "bad", outputs=[path])

    def test_a_test_must_be_a_python_file_of_the_project(self):
        for test in ("missing.py", "../outside.py", "fixture/input.txt", f"{TEST}; del x"):
            with self.subTest(test=test), self.assertRaises(Refused):
                self.job(tests=[test])


class CommandTests(ChatTest):
    def test_a_chat_can_do_a_whole_job_with_the_commands(self):
        id = self.job()
        shown = self.cli("take", "--ai", "claude")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn(f"# {id} · Repair the example", shown.stdout)
        write(self.root / OUTPUT, "Better.\n")
        done = self.cli("hand-in", id, "--model", "pretend", "--result", "done", "--did", "Repaired it.", "--unsure", "The second line.")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Now the other company checks it", done.stdout)
        self.assertEqual(self.manager.history("chat-job")[-1]["findings"], ["The second line."])
        self.assertEqual(self.cli("take", "--ai", "codex").returncode, 0)
        done = self.cli("hand-in", id, "--model", "pretend", "--result", "pass", "--checked", "Read it.")
        self.assertIn("done", done.stdout)
        self.assertIn("There is no other free job for Codex", done.stdout)
        self.assertIn("**Nobody** is next: done", self.cli("card", id).stdout)
        nothing = self.cli("take", "--ai", "claude")
        self.assertEqual((nothing.returncode, nothing.stdout), (1, ""))
        self.assertIn("There is no free job for Claude", nothing.stderr)


def main():
    with tempfile.TemporaryDirectory() as folder:
        test_manager.FIXTURE = fixture = build(Path(folder) / "template")
        write(fixture / INPUT, "Read this pretend input.\n")
        write(fixture / OUTPUT, OLD)
        write(fixture / GUIDE, "# The manager\n\nA pretend page.\n")
        run(fixture, "git", "add", "fixture", GUIDE)
        run(fixture, "git", "-c", "user.name=Pretend Test", "-c", "user.email=pretend@example.invalid",
            "commit", "-q", "--no-gpg-sign", "-m", "Add test inputs")
        cases = (TakeTests, HandInTests, RoundTests, LookTests, StepTests, ListTests, CommandTests)
        with ThreadPoolExecutor(len(cases)) as pool:
            results = list(pool.map(test_manager.run_suite, cases))
    for _, text in results:
        print(text, end="")
    return int(not all(result.wasSuccessful() for result, _ in results))


if __name__ == "__main__":
    sys.exit(main())
