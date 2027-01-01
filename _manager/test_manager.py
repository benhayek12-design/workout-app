"""Run with python -B _manager/test_manager.py. All jobs use throwaway projects."""
import sys

sys.dont_write_bytecode = True

import contextlib
import errno
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import core
import pretend
import workers
from core import Manager, Refused, safe
from pretend import ANIM, CHECKS, HERE, build, dump, load, records_at, run, write
from steps import make, order as in_order, output, state
from workers import git_env

FIXTURE = None
SETTINGS = {"poll_seconds": 0.05}
INPUT = "fixture/input.txt"
OUTPUT = "fixture/output.md"
MISSING = "fixture/new.md"
OLD = b"The old output.\n"


def array(value):
    return json.loads(value) if isinstance(value, str) else value


def hashes(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class ProjectTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "project"
        shutil.copytree(FIXTURE, self.root)
        self.records = records_at(self.root)
        batches = load(self.root / ANIM / "batches.json")["batches"]
        self.slugs = [slug for batch in batches for slug in batch["exercises"]]
        self.manager = self.open_manager()
        self.addCleanup(self.stop_workers)

    def open_manager(self, pretend=True, **settings):
        return Manager(self.root, pretend=pretend, settings={**SETTINGS, **settings})

    def stop_workers(self):
        for job in self.manager.status()["jobs"]:
            if job["state"] in core.ACTIVE:
                self.manager.cancel(job["id"])

    def app_job(self, subject="app-test", **changes):
        return {"subject": subject, "step": "app", "goal": "Write a test example.",
                "inputs": [INPUT], "outputs": [OUTPUT], "writer": "codex", "reviewer": "claude",
                "done_when": "The example is ready.", "stop_when": "A file is missing.",
                "needs": [], "after": [], **changes}

    def app(self, subject="app-test", **changes):
        return self.manager.add(self.app_job(subject, **changes))

    def exercise(self, slug, step, **changes):
        work = make(self.records, self.root, slug, step)
        return self.manager.add({**work, "subject": slug, "step": step, "writer": "codex",
                                 "reviewer": "claude", "needs": [], "after": [], **changes})

    def behave(self, **rules):
        dump(self.root / "pretend.json", rules)

    def app_behaves(self, write_words=None, check_words=None, subject="app-test"):
        rules = {}
        if write_words is not None:
            rules[f"{subject}.app.write"] = write_words
        if check_words is not None:
            rules[f"{subject}.app.check"] = check_words
        self.behave(**rules)

    def state(self, job):
        return self.manager.show(job)["state"]

    def expect(self, job, state):
        row = self.manager.show(job)
        self.assertEqual(row["state"], state, row)
        return row

    def wait_for(self, condition, tick=True):
        end = time.monotonic() + 60  # Only for a real hang. Blender can keep this computer very busy.
        while time.monotonic() < end:
            if condition():
                return
            if tick:
                self.manager.tick()
            time.sleep(SETTINGS["poll_seconds"])
        self.fail(f"Timed out waiting for work. {self.manager.status()['jobs']}")

    def approval(self, kind, slug, body):
        version = self.records.pose_version if kind == "pose" else self.records.film_version
        run(self.root, sys.executable, "-B", "_tools/approve.py", kind, slug,
            f"{body}={version(slug, body)}", "--ben-said", "Yes, I looked at this one.")

    def attempts(self, job, role):
        base = self.root / "_manager/.local/work"
        return [p for p in base.glob(f"{job}-*/job.json") if load(p)["role"] == role]

    def cli(self, *args, timeout=60):
        code = "import sys; from pathlib import Path; import manager; "
        code += "manager.ROOT = Path(sys.argv.pop(1)); sys.exit(manager.main())"
        return subprocess.run([sys.executable, "-B", "-c", code, str(self.root), *args], cwd=HERE,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)

    def save_notes_review(self, slug, *options):
        run(self.root / "exercise-cards", sys.executable, "-B", "tools/record_review.py",
            slug, "notes", "--writer", "claude", "--reviewer", "codex",
            "--reviewer-model", "pretend", "--checked", "Read the notes.", *options)

    def child_manager(self, patch=""):
        code = """import os
import sys
import time
from pathlib import Path
from core import Manager

root = Path(sys.argv[1])
""" + patch + "\nManager(root, pretend=True, settings={'poll_seconds': 0.05}).run()"
        process = subprocess.Popen([sys.executable, "-B", "-c", code, str(self.root)], cwd=HERE,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        self.addCleanup(self.stop_child, process)
        return process

    @staticmethod
    def stop_child(process):
        if process.poll() is None:
            process.kill()
        process.communicate(timeout=60)

    def expect_child_exit(self, process, code):
        _, stderr = process.communicate(timeout=60)
        self.assertEqual(process.returncode, code, stderr.decode(errors="replace"))


class ReviewTests(ProjectTest):
    def test_the_writer_cannot_check_its_own_work(self):
        for ai in ("claude", "codex"):
            with self.subTest(ai=ai), self.assertRaises(Refused):
                self.app(writer=ai, reviewer=ai)
        self.assertEqual(self.manager.status()["jobs"], [])

    def test_a_different_name_for_the_same_company_is_refused(self):
        with self.assertRaises(Refused):
            self.app(writer="codex", reviewer="chatgpt")

    def test_the_disconnected_reviewer_waits_and_is_never_swapped(self):
        self.manager = self.open_manager(pretend=False)
        job = self.app(start="check", writer="claude", reviewer="codex")
        self.assertEqual(self.manager.why_not(job), "Codex is not connected yet")
        self.manager.run()
        row = self.expect(job, "to_check")
        self.assertEqual((row["writer"], row["reviewer"]), ("claude", "codex"))
        self.assertFalse(self.attempts(job, "check"))

    def test_write_and_pass_finishes_the_job_and_saves_both_handovers(self):
        job = self.app(request="test pass")
        self.manager.run()
        self.expect(job, "done")
        self.assertNotEqual((self.root / OUTPUT).read_bytes(), OLD)
        history = lines(self.root / "_manager/handovers/app-test.jsonl")
        self.assertEqual(self.manager.history("app-test"), history)
        self.assertEqual([(h["role"], h["ai"], h["model"]) for h in history],
                         [("write", "codex", "pretend"), ("check", "claude", "pretend")])
        for handover in history:
            self.assertEqual((handover["job"], handover["request"]), (job, "test pass"))
            self.assertEqual(handover["files"][OUTPUT], self.records.version(self.root / OUTPUT))

    def test_a_fix_goes_back_to_the_writer_then_passes(self):
        self.app_behaves(check_words=["fix", "pass"])
        job = self.app()
        self.manager.run()
        self.expect(job, "done")
        self.assertEqual(len(self.attempts(job, "write")), 2)
        writes = sorted((load(p) for p in self.attempts(job, "write")), key=lambda data: data["attempt"])
        self.assertTrue(writes[1]["findings"])
        self.assertTrue(all(not load(p)["findings"] for p in self.attempts(job, "check")))

    def test_three_fixes_leave_the_job_stuck(self):
        self.app_behaves(check_words=["fix"])
        job = self.app()
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["rounds"], 3)
        self.assertEqual(len(self.attempts(job, "check")), 3)

    def test_a_checker_question_waits_for_ben_and_saves_his_answer(self):
        self.app_behaves(check_words=["ask", "pass"])
        job = self.app()
        self.manager.run()
        self.expect(job, "ben")
        answer = "Use the short example."
        self.manager.answer(job, answer)
        self.expect(job, "to_fix")
        saved, = lines(self.root / "_manager/decisions.jsonl")
        self.assertEqual((saved["job"], saved["ben_said"]), (job, answer))
        self.assertTrue(saved["question"])
        self.manager.run()
        self.expect(job, "done")
        self.assertTrue(any(answer in json.dumps(load(p)["answers"]) for p in self.attempts(job, "write")))

    def test_a_writer_question_with_no_output_goes_back_to_the_queue(self):
        self.app_behaves(write_words=["ask", "ok"])
        job = self.app(outputs=[MISSING])
        self.manager.run()
        self.expect(job, "ben")
        self.assertFalse((self.root / MISSING).exists())
        self.manager.answer(job, "Yes, make the example.")
        self.expect(job, "queued")
        self.manager.run()
        self.expect(job, "done")

    def test_a_blocked_writer_leaves_the_old_file_alone(self):
        self.app_behaves(write_words=["blocked"])
        job = self.app()
        self.manager.run()
        self.expect(job, "stuck")
        self.assertEqual((self.root / OUTPUT).read_bytes(), OLD)

    def test_a_blocked_checker_cannot_finish_the_job(self):
        self.app_behaves(check_words=["blocked"])
        job = self.app(start="check")
        self.manager.run()
        self.expect(job, "stuck")
        self.assertEqual((self.root / OUTPUT).read_bytes(), OLD)

    def test_a_pass_with_a_fix_is_a_failure(self):
        self.app_behaves(check_words=["mixed", "pass"])
        job = self.app(start="check")
        self.manager.run()
        self.assertEqual(self.expect(job, "done")["failures"], 0)
        self.assertEqual(len(self.attempts(job, "check")), 2)
        self.assertEqual([h["result"] for h in self.manager.history("app-test")], ["failed", "done"])

    def test_a_checker_that_did_not_read_the_files_cannot_pass(self):
        self.app_behaves(check_words=["blind"])
        job = self.app(start="check")
        self.manager.run()
        self.assertIn("could not read or see", self.expect(job, "stuck")["reason"])
        self.assertEqual((self.root / OUTPUT).read_bytes(), OLD)

    def test_a_checker_that_edits_cannot_pass_or_copy_its_edit(self):
        self.app_behaves(check_words=["edits"])
        job = self.app(start="check")
        self.manager.run()
        self.expect(job, "stuck")
        self.assertEqual((self.root / OUTPUT).read_bytes(), OLD)

    def test_handovers_and_answers_hide_paths_addresses_and_keys(self):
        self.app_behaves(write_words=["ask"])
        secrets = [str(self.root), str(Path.home()), "ben@example.invalid",
                   "sk-" + "S" * 32, "ghp_" + "g" * 36, "aB3cD4eF5gH6iJ7kL8mN9oP0qR1sT2uV3wX4yZ5aB6cD7eF8gH9"]
        message = " ".join(secrets)
        job = self.app(outputs=[MISSING], request=message)
        self.manager.run()
        self.manager.answer(job, message + " " + "word " * 120)
        handover, = lines(self.root / "_manager/handovers/app-test.jsonl")
        decision, = lines(self.root / "_manager/decisions.jsonl")
        for safe in (handover["request"], decision["ben_said"]):
            for secret in secrets:
                self.assertNotIn(secret, safe)
            self.assertTrue(safe.startswith(". ~ "))
            self.assertIn("[removed]", safe)
        self.assertLessEqual(len(handover["request"]), 400)
        self.assertTrue(decision["ben_said"].endswith("word " * 120))

    def test_review_and_decision_keep_long_text_but_handovers_stay_short(self):
        slug = self.slugs[0]
        self.behave(**{f"{slug}.notes.check": ["ask"]})
        job = self.exercise(slug, "notes", start="check")
        self.manager.tick()
        row = self.expect(job, "checking")
        self.wait_for(lambda: not workers.alive(row["pid"], row["pid_started"]), tick=False)
        file = Path(row["folder"]) / "result.json"
        result = load(file)
        question = "Which example? " * 300
        checked = "Read the notes. " * 60
        dump(file, dict(result, ask=[question], checked=checked))
        self.manager.tick()
        self.expect(job, "ben")
        _, saved = self.records.review(slug, "notes")
        self.assertEqual(saved["checked"], checked)
        self.assertEqual(saved["ask"], [question[:4000]])
        self.assertEqual(self.manager.history(slug)[0]["question"], question[:400])
        answer = "Use the first example. " * 200
        self.manager.answer(job, answer)
        decision, = lines(self.root / "_manager/decisions.jsonl")
        self.assertEqual(decision["question"], question[:4000])
        self.assertEqual(decision["ben_said"], answer[:4000])
        self.assertEqual(self.manager.show(job)["answers"], [answer])


class FileTests(ProjectTest):
    def test_git_errors_block_jobs_and_only_a_missing_git_entry_is_skipped(self):
        job = self.app()
        git = self.root / ".git"
        moved = self.root.parent / "git-backup"
        git.rename(moved)
        self.assertEqual(self.manager.why_not(job), "")
        write(git, "gitdir: missing-repository\n")
        reason = "Git could not say which files have unsaved work"
        self.assertEqual(self.manager.why_not(job), reason)
        self.assertEqual(self.manager.status()["jobs"][0]["why_not"], reason)
        self.assertEqual(self.manager.tick()["started"], [])
        self.expect(job, "queued")
    def fails_without_copying(self, word):
        if word == "hang":
            self.manager = self.open_manager(max_minutes={"write": 0.005, "check": 15})
        self.app_behaves(write_words=[word])
        job = self.app(outputs=[OUTPUT, MISSING])
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["failures"], 3)
        self.assertEqual(len(self.attempts(job, "write")), 3)
        self.assertEqual((self.root / OUTPUT).read_bytes(), OLD)
        self.assertFalse((self.root / MISSING).exists())

    def test_a_crash_retries_then_sticks_without_copying(self):
        self.fails_without_copying("crash")

    def test_half_an_output_retries_then_sticks_without_copying(self):
        self.fails_without_copying("half")

    def test_an_empty_delivery_retries_then_sticks_without_copying(self):
        self.fails_without_copying("empty")

    def test_broken_json_retries_then_sticks_without_copying(self):
        self.fails_without_copying("broken")

    def test_a_hung_worker_times_out_retries_and_leaves_old_bytes(self):
        self.fails_without_copying("hang")

    def test_somebody_elses_changed_output_is_kept_and_retry_is_refused(self):
        self.app_behaves(write_words=["slow"])
        job = self.app()
        self.assertIn(job, self.manager.tick()["started"])
        write(self.root / OUTPUT, b"Another chat wrote this.\n")
        self.manager.run()
        self.assertIn("Somebody else changed", self.expect(job, "stuck")["reason"])
        self.assertEqual((self.root / OUTPUT).read_bytes(), b"Another chat wrote this.\n")
        with self.assertRaises(Refused):
            self.manager.retry(job)

    def test_a_changed_input_makes_the_writer_try_again_without_a_failure(self):
        self.app_behaves(write_words=["slow", "ok"])
        job = self.app()
        self.assertIn(job, self.manager.tick()["started"])
        write(self.root / INPUT, "Changed while the writer worked.\n")
        self.manager.run()
        self.assertEqual(self.expect(job, "done")["failures"], 0)
        self.assertEqual(len(self.attempts(job, "write")), 2)

    def test_a_changed_file_makes_the_checker_try_again_without_a_failure(self):
        self.app_behaves(check_words=["slow", "pass"])
        job = self.app(start="check")
        self.assertIn(job, self.manager.tick()["started"])
        write(self.root / INPUT, "Changed during the check.\n")
        self.manager.run()
        self.assertEqual(self.expect(job, "done")["failures"], 0)
        self.assertEqual(len(self.attempts(job, "check")), 2)

    def test_an_output_changed_after_delivery_cannot_be_checked(self):
        job = self.app()
        self.manager.tick()
        self.manager.pause()
        self.manager.run()
        self.expect(job, "to_check")
        write(self.root / OUTPUT, "Changed after delivery.\n")
        self.manager.resume()
        self.manager.run()
        self.assertIn("after the AI delivered it", self.expect(job, "stuck")["reason"])
        self.assertFalse(self.attempts(job, "check"))

    def test_a_stopped_job_goes_on_when_its_file_is_right_again(self):
        job = self.app()
        self.manager.tick()
        self.manager.pause()
        self.manager.run()
        self.expect(job, "to_check")
        good = (self.root / OUTPUT).read_bytes()
        write(self.root / OUTPUT, "Changed after delivery.\n")
        self.manager.resume()
        self.manager.run()
        self.expect(job, "stuck")
        with self.assertRaisesRegex(Refused, f"Somebody changed {OUTPUT}"):
            self.manager.retry(job)
        write(self.root / OUTPUT, good)
        self.manager.retry(job)
        self.expect(job, "to_check")
        self.manager.run()
        self.expect(job, "done")

    def test_a_changed_file_with_the_name_of_the_codes_stops_every_job_that_is_not_a_pose(self):
        codes = "fixture/made.json"
        job = self.app(outputs=[OUTPUT, codes])
        self.manager.tick()
        self.manager.pause()
        self.manager.run()
        self.expect(job, "to_check")
        good = (self.root / OUTPUT).read_bytes()
        for name in (OUTPUT, codes):
            write(self.root / name, "Changed after delivery.\n")
        self.manager.resume()
        self.manager.run()
        self.expect(job, "stuck")
        write(self.root / OUTPUT, good)
        with self.assertRaisesRegex(Refused, f"Somebody changed {codes}"):
            self.manager.retry(job)

    def test_a_job_that_stopped_while_it_was_written_goes_on_when_the_file_is_right_again(self):
        self.app_behaves(write_words=["slow", "ok"])
        job = self.app()
        self.assertIn(job, self.manager.tick()["started"])
        write(self.root / OUTPUT, b"Another chat wrote this.\n")
        self.manager.run()
        self.expect(job, "stuck")
        with self.assertRaisesRegex(Refused, f"Somebody changed {OUTPUT}"):
            self.manager.retry(job)
        write(self.root / OUTPUT, OLD)
        self.manager.retry(job)
        self.expect(job, "queued")
        self.manager.run()
        self.expect(job, "done")


class SchedulingTests(ProjectTest):
    def test_cancel_retries_the_same_worker_when_stopping_fails(self):
        self.app_behaves(write_words=["hang"])
        job = self.app()
        waiting = self.app("app-waiting")
        self.assertEqual(self.manager.tick()["started"], [job])
        row = self.expect(job, "working")
        self.addCleanup(self.manager.cancel, job)
        identity = row["pid"], row["pid_started"]
        stop = workers.stop

        def fail_once(pid, started):
            if (pid, started) == identity:
                raise OSError("Access denied")
            return stop(pid, started)

        with patch.object(workers, "stop", side_effect=fail_once), self.assertRaises(OSError):
            self.manager.cancel(job)
        row = self.expect(job, "stuck")
        self.assertEqual((row["pid"], row["pid_started"]), identity)
        self.assertIn("could not be stopped", self.manager.status()["jobs"][0]["reason"])
        self.assertIn("owns", self.manager.why_not(waiting))
        with self.assertRaises(Refused):
            self.manager.retry(job)
        self.manager.cancel(job)
        self.assertIsNone(self.expect(job, "cancelled")["pid"])
        self.assertFalse(workers.alive(*identity))
        self.assertEqual(self.manager.why_not(waiting), "")
    def test_a_second_job_for_the_same_file_waits_then_runs(self):
        self.app_behaves(write_words=["slow"], subject="app-first")
        first = self.app("app-first")
        second = self.app("app-second")
        self.assertEqual(self.manager.tick()["started"], [first])
        self.assertTrue(self.manager.why_not(second))
        self.expect(second, "queued")
        self.manager.run()
        self.expect(first, "done")
        self.expect(second, "done")

    def test_at_most_three_workers_run_at_once(self):
        jobs = [self.app(f"app-{i}", outputs=[f"fixture/out-{i}.md"]) for i in range(5)]
        self.behave(**{f"app-{i}.app.write": ["slow"] for i in range(5)})
        first = self.manager.tick()
        self.assertEqual(first["started"], jobs[:3])
        self.assertEqual(first["active"], 3)
        def drained():
            tick = self.manager.tick()
            self.assertLessEqual(tick["active"], 3)
            return not tick["active"]

        self.wait_for(drained, tick=False)
        for job in jobs:
            self.expect(job, "done")

    def test_a_global_pause_lets_running_work_finish_and_resume_starts_more(self):
        first = self.app("app-first")
        second = self.app("app-second", outputs=[MISSING])
        self.manager.pause(second)
        self.manager.tick()
        self.manager.pause()
        self.manager.run()
        self.expect(first, "to_check")
        self.expect(second, "queued")
        self.assertTrue(self.manager.status()["paused"])
        self.manager.resume()
        self.manager.run()
        self.expect(first, "done")
        self.expect(second, "queued")
        self.manager.resume(second)
        self.manager.run()
        self.expect(second, "done")

    def test_cancelling_stops_only_that_worker_and_releases_the_output(self):
        self.app_behaves(write_words=["hang"], subject="app-first")
        first = self.app("app-first")
        second = self.app("app-second")
        other = self.app("app-other", outputs=[MISSING])
        self.assertEqual(self.manager.tick()["started"], [first, other])
        self.manager.cancel(first)
        self.expect(first, "cancelled")
        self.assertEqual((self.root / OUTPUT).read_bytes(), OLD)
        self.manager.run()
        self.expect(second, "done")
        self.expect(other, "done")

    def test_retry_clears_failure_and_round_counts(self):
        self.app_behaves(check_words=["mixed"])
        job = self.app()
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["failures"], 3)
        self.app_behaves(check_words=["pass"])
        self.manager.retry(job)
        row = self.expect(job, "to_check")
        self.assertEqual((row["rounds"], row["failures"]), (0, 0))
        self.manager.run()
        self.expect(job, "done")

    def test_commands_answer_during_a_slow_review_and_cancellation_holds(self):
        job = self.exercise(self.slugs[0], "notes", start="check")
        other = self.open_manager()
        process = self.child_manager("""
record_review = Manager._record_review
def slow(self, job, result):
    (root / "saving-review").touch()
    end = time.monotonic() + 60
    while not (root / "finish-review").is_file():
        if time.monotonic() >= end:
            raise TimeoutError("The test did not release the review")
        time.sleep(0.05)
    return record_review(self, job, result)
Manager._record_review = slow
""")
        self.wait_for(lambda: (self.root / "saving-review").is_file() or process.poll() is not None,
                      tick=False)
        self.assertIsNone(process.poll())
        try:
            for name, args in (("pause", ()), ("resume", ()), ("cancel", (job,))):
                getattr(other, name)(*args)
        finally:
            (self.root / "finish-review").touch()
        self.expect_child_exit(process, 0)
        self.expect(job, "cancelled")

    def test_cancelling_during_the_writer_script_keeps_the_old_output(self):
        job = self.app()
        other = self.open_manager()
        process = self.child_manager("""
import steps

script_check = steps.script_check
def slow(*args, **more):
    (root / "checking-output").touch()
    end = time.monotonic() + 60
    while not (root / "finish-output-check").is_file():
        if time.monotonic() >= end:
            raise TimeoutError("The test did not release the output check")
        time.sleep(0.05)
    return script_check(*args, **more)
steps.script_check = slow
""")
        self.wait_for(lambda: (self.root / "checking-output").is_file() or process.poll() is not None,
                      tick=False)
        self.assertIsNone(process.poll())
        try:
            other.cancel(job)
        finally:
            (self.root / "finish-output-check").touch()
        self.expect_child_exit(process, 0)
        self.expect(job, "cancelled")
        self.assertEqual((self.root / OUTPUT).read_bytes(), OLD)

    def test_a_second_run_is_refused_while_the_first_is_alive(self):
        self.app_behaves(write_words=["hang"])
        job = self.app()
        process = self.child_manager()
        self.wait_for(lambda: self.state(job) == "working", tick=False)
        self.assertIsNone(process.poll())
        with self.assertRaises(Refused):
            self.open_manager().run()
        self.stop_child(process)
        self.manager.cancel(job)

    def test_a_new_manager_finishes_the_worker_left_by_a_killed_manager(self):
        self.app_behaves(write_words=["slow"])
        job = self.app()
        process = self.child_manager()
        self.wait_for(lambda: self.state(job) == "working", tick=False)
        self.assertIsNone(process.poll())
        attempt, = self.attempts(job, "write")
        self.assertFalse(attempt.with_name("result.json").exists())
        self.stop_child(process)
        self.manager = self.open_manager()
        self.manager.run()
        self.assertEqual(self.expect(job, "done")["failures"], 0)
        self.assertEqual(len(self.attempts(job, "write")), 1)


class RecoveryTests(ProjectTest):
    def test_a_new_manager_checks_the_files_delivered_before_a_crash(self):
        slug = self.slugs[-1]
        job = self.exercise(slug, "form")
        process = self.child_manager("""
deliver = Manager._deliver
def crash(self, job, project, changes):
    deliver(self, job, project, changes)
    os._exit(9)
Manager._deliver = crash
""")
        self.expect_child_exit(process, 9)
        name = output(slug, "form")
        delivered = (self.root / name).read_bytes()
        self.manager = self.open_manager()
        self.manager.run()
        self.expect(job, "done")
        self.assertEqual((self.root / name).read_bytes(), delivered)
        self.assertEqual(self.records.review(slug, "form")[0], "pass")
        self.assertFalse((self.root / CHECKS / "review-history" / f"{slug}.form.jsonl").exists())
        self.assertEqual([h["role"] for h in self.manager.history(slug)], ["write", "check"])

    def test_a_new_manager_does_not_save_a_check_twice(self):
        slug = self.slugs[0]
        job = self.exercise(slug, "notes", start="check")
        review = self.root / CHECKS / "reviews" / f"{slug}.notes.json"
        history = self.root / CHECKS / "review-history" / f"{slug}.notes.jsonl"
        old_review = load(review)
        process = self.child_manager("""
record_review = Manager._record_review
def crash(self, job, result):
    record_review(self, job, result)
    os._exit(9)
Manager._record_review = crash
""")
        self.expect_child_exit(process, 9)
        self.assertEqual(lines(history), [old_review])
        saved = load(review)
        self.assertNotEqual(saved, old_review)
        self.manager = self.open_manager()
        self.manager.run()
        self.expect(job, "done")
        self.assertEqual(self.records.review(slug, "notes"), ("pass", saved))
        self.assertEqual(lines(history), [old_review])

    def test_a_new_manager_never_replaces_a_newer_check(self):
        slug = self.slugs[0]
        job = self.exercise(slug, "notes", start="check")
        process = self.child_manager("""
record_review = Manager._record_review
def crash(self, job, result):
    record_review(self, job, result)
    os._exit(9)
Manager._record_review = crash
""")
        self.expect_child_exit(process, 9)
        self.assertEqual(self.records.review(slug, "notes")[0], "pass")
        self.save_notes_review(slug, "--fix", "The newer check found a mistake.")
        newer = self.records.review(slug, "notes")
        self.manager = self.open_manager()
        self.manager.run()
        self.assertIn("could not be saved", self.expect(job, "stuck")["reason"])
        self.assertEqual(self.records.review(slug, "notes"), newer)
        self.assertEqual(newer[0], "fix")

    def test_a_crash_while_a_save_starts_never_replaces_a_newer_check(self):
        slug = self.slugs[0]
        job = self.exercise(slug, "notes", start="check")
        process = self.child_manager("""
import workers
save = Manager._save
def crash(self, db, job, **changes):
    if changes.get("review_process"):  # the save runs, but the database does not know it yet
        while workers.alive(*changes["review_process"]):
            time.sleep(0.05)
        os._exit(9)
    save(self, db, job, **changes)
Manager._save = crash
""")
        self.expect_child_exit(process, 9)
        self.assertEqual(self.records.review(slug, "notes")[0], "pass")
        self.save_notes_review(slug, "--fix", "The newer check found a mistake.")
        newer = self.records.review(slug, "notes")
        self.manager = self.open_manager()
        self.manager.run()
        self.assertIn("could not be saved", self.expect(job, "stuck")["reason"])
        self.assertEqual(self.records.review(slug, "notes"), newer)
        self.assertEqual(newer[0], "fix")

    def test_a_crash_just_before_a_save_starts_loses_nothing(self):
        slug = self.slugs[0]
        job = self.exercise(slug, "notes", start="check")
        history = self.root / CHECKS / "review-history" / f"{slug}.notes.jsonl"
        old_review = load(self.root / CHECKS / "reviews" / f"{slug}.notes.json")
        process = self.child_manager("""
import subprocess
class Crash(subprocess.Popen):
    def __init__(self, command, *args, **kwargs):
        if any("record_review.py" in str(part) for part in command):
            os._exit(9)
        super().__init__(command, *args, **kwargs)
subprocess.Popen = Crash
""")
        self.expect_child_exit(process, 9)
        self.assertEqual(load(self.root / CHECKS / "reviews" / f"{slug}.notes.json"), old_review)
        self.manager = self.open_manager()
        self.manager.run()
        self.expect(job, "done")
        self.assertEqual(self.records.review(slug, "notes")[0], "pass")
        self.assertEqual(lines(history), [old_review])

    def test_a_preview_deleted_just_before_the_save_gets_no_passing_check(self):
        slug, real, seen = self.slugs[0], self.manager._record_review, []
        self.manager.plan([slug], "pose", characters=["female", "david"])

        def save(job, result):
            if job["step"] == "pose":
                seen.append(result["result"])
                self.records.preview(slug, "david").unlink()
            return real(job, result)
        with patch.object(self.manager, "_record_review", save):
            self.manager.run()
        self.assertEqual(seen, ["pass"])
        self.assertNotEqual(self.records.review(slug, "pose")[0], "pass")

    def test_each_writer_can_start_its_own_check_in_its_private_copy(self):
        for step, script in (("card", "check_cards"), ("form", "check_forms"), ("brief", "check_briefs")):
            with self.subTest(step=step), tempfile.TemporaryDirectory() as folder:
                for name in make(self.records, self.root, self.slugs[0], step)["support"]:
                    (Path(folder) / name).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(self.root / name, Path(folder) / name)
                run(Path(folder) / "exercise-cards", sys.executable, "-B", "-c",
                    f"import sys; sys.path.insert(0, 'tools'); import {script}")

    def test_three_crashes_in_separate_rounds_do_not_stop_a_job(self):
        self.app_behaves(write_words=["crash", "ok"], check_words=["fix", "crash", "fix", "crash", "pass"])
        job = self.app()
        self.manager.run()
        row = self.expect(job, "done")
        self.assertEqual((row["failures"], row["rounds"]), (0, 2))
        self.assertEqual(sum(h["result"] == "failed" for h in self.manager.history("app-test")), 3)

    def test_a_delivery_resets_failures_before_the_check(self):
        self.manager = self.open_manager(max_failures=2)
        self.app_behaves(write_words=["crash", "ok"], check_words=["crash", "pass"])
        job = self.app()
        self.manager.run()
        self.assertEqual(self.expect(job, "done")["failures"], 0)

    def test_safe_hides_other_home_paths_and_preserves_long_names(self):
        for prefix, suffix in (("/c/Users/AnotherPerson", "/a.txt"),
                               ("/mnt/c/Users/AnotherPerson", "/b.txt"),
                               (r"C:\Users\AnotherPerson", r"\c.txt"),
                               ("/home/another-person", "/d.txt"),
                               ("/Users/AnotherPerson", "/e.txt")):
            with self.subTest(prefix=prefix):
                self.assertEqual(safe(prefix + suffix, self.root), "~" + suffix)
        for name in ("seated-dumbbell-overhead-triceps-extension",
                     "seated-dumbbell-overhead-triceps-extension-2026.md",
                     "fixture/seated-dumbbell-overhead-triceps-extension-2026"):
            with self.subTest(name=name):
                self.assertEqual(safe(name, self.root), name)

    def interrupt_delivery(self):
        job = self.app(outputs=[OUTPUT, MISSING])
        process = self.child_manager("""
deliver = Manager._deliver
def crash(self, job, project, changes):
    deliver(self, job, project, [name for name in changes if name == "fixture/output.md"])
    os._exit(9)
Manager._deliver = crash
""")
        self.expect_child_exit(process, 9)
        attempt, = self.attempts(job, "write")
        project = attempt.parent / "project"
        delivered = (project / OUTPUT).read_bytes()
        self.assertNotEqual(delivered, OLD)
        self.assertEqual((self.root / OUTPUT).read_bytes(), delivered)
        self.assertFalse((self.root / MISSING).exists())
        return job, project

    def deliver_with(self, replace):
        """Two outputs. fixture/new.md goes first, then fixture/output.md.
        The test groups are threads of one program, so a patch acts only in this project."""
        job, real = self.app(outputs=[OUTPUT, MISSING]), os.replace

        def here(source, target):
            return (replace if self.root in Path(target).parents else lambda real, *names: real(*names))(real, source, Path(target))
        with patch.object(core.os, "replace", here), \
                patch.object(core, "COPY_SECONDS", 0.3):
            self.manager.run()
        return job

    def test_a_file_that_is_busy_for_a_moment_is_copied_later(self):
        tries = []

        def replace(real, source, target):
            if target == self.root / OUTPUT:
                tries.append(1)
                if len(tries) < 3:
                    raise PermissionError(errno.EACCES, "busy")
            return real(source, target)
        self.expect(self.deliver_with(replace), "done")
        self.assertEqual(len(tries), 3)
        self.assertNotEqual((self.root / OUTPUT).read_bytes(), OLD)

    def test_a_file_that_stays_busy_puts_the_first_file_back(self):
        def replace(real, source, target):
            if target == self.root / OUTPUT:
                raise PermissionError(errno.EACCES, "busy")
            return real(source, target)
        self.assertIn("Could not copy", self.expect(self.deliver_with(replace), "stuck")["reason"])
        self.assertEqual((self.root / OUTPUT).read_bytes(), OLD)
        self.assertFalse((self.root / MISSING).exists())

    def test_an_edit_during_the_wait_is_kept(self):
        for name in (MISSING, OUTPUT):
            with self.subTest(name=name):
                (self.root / MISSING).unlink(missing_ok=True)
                write(self.root / OUTPUT, OLD)
                other = b"Somebody else wrote this during the wait.\n"

                def replace(real, source, target):
                    if target == self.root / OUTPUT:
                        write(self.root / name, other)
                        raise PermissionError(errno.EACCES, "busy")
                    return real(source, target)
                job = self.deliver_with(replace)
                row = self.expect(job, "stuck")
                self.assertIn(name, row["reason"])
                self.assertTrue(row["output_conflict"])
                self.assertEqual((self.root / name).read_bytes(), other)
                self.manager.cancel(job)

    def test_an_edit_of_a_delivered_file_is_not_taken_for_the_work_of_the_ai(self):
        other = b"Somebody else wrote this between two files.\n"

        def replace(real, source, target):
            real(source, target)
            if target == self.root / OUTPUT:
                write(self.root / MISSING, other)
        row = self.expect(self.deliver_with(replace), "stuck")
        self.assertIn(MISSING, row["reason"])
        self.assertEqual((self.root / MISSING).read_bytes(), other)
        self.assertEqual((self.root / OUTPUT).read_bytes(), OLD)

    def test_an_edit_of_an_unchanged_output_is_not_taken_for_the_work_of_the_ai(self):
        other, extra = b"Somebody else wrote this in the same folder.\n", "fixture/extra/note.md"
        write(self.root / extra, OLD)
        run(self.root, "git", "add", extra)
        run(self.root, "git", "-c", "user.name=Pretend Test", "-c", "user.email=pretend@example.invalid",
            "commit", "-q", "--no-gpg-sign", "-m", "Add a note")
        real, job = os.replace, self.app(outputs=[OUTPUT, "fixture/extra/"])

        def replace(source, target):
            real(source, target)
            if Path(target) == self.root / OUTPUT:  # only in this project
                write(self.root / extra, other)
        with patch.object(core.os, "replace", replace):
            self.manager.run()
        self.assertIn(extra, self.expect(job, "stuck")["reason"])
        self.assertEqual((self.root / extra).read_bytes(), other)

    def test_an_edit_right_after_the_comparison_is_not_taken_for_the_work_of_the_ai(self):
        other, real, job = b"Somebody else wrote this just now.\n", self.manager._deliver, self.app(outputs=[OUTPUT, MISSING])

        def deliver(*args):
            real(*args)
            write(self.root / MISSING, other)
        with patch.object(self.manager, "_deliver", deliver):
            self.manager.run()
        self.assertIn("after the AI delivered it", self.expect(job, "stuck")["reason"])
        self.assertEqual((self.root / MISSING).read_bytes(), other)
        self.assertFalse(self.attempts(job, "check"))

    def test_a_file_that_changes_while_the_save_starts_does_not_get_the_check(self):
        slug, real, saves = self.slugs[0], subprocess.Popen, []
        job, note = self.exercise(slug, "notes", start="check"), self.root / output(slug, "notes")
        review = self.records.REVIEWS / f"{slug}.notes.json"
        before = review.read_bytes()

        def popen(command, *args, **kwargs):
            if self.root / "exercise-cards" == kwargs.get("cwd") and any(str(part).endswith("record_review.py") for part in command):
                saves.append(1)
                write(note, note.read_bytes() + b"\nOne more line.\n")
            return real(command, *args, **kwargs)
        with patch.object(core.subprocess, "Popen", popen):
            self.manager.run()
        self.assertEqual(len(saves), 1)
        self.assertIn("changed", self.expect(job, "stuck")["reason"])
        self.assertEqual(self.records.review(slug, "notes")[0], "old")
        self.assertEqual(review.read_bytes(), before)

    def test_a_check_is_saved_without_its_private_log(self):
        job, real = self.exercise(self.slugs[0], "notes", start="check"), Path.open

        def no_log(path, *args, **kwargs):
            if path.name == "save.txt" and self.root in path.parents:
                raise PermissionError(errno.EACCES, "no log")
            return real(path, *args, **kwargs)
        with patch.object(Path, "open", no_log):
            self.manager.run()
        self.expect(job, "done")

    def test_checks_saved_at_the_same_moment_are_all_kept(self):
        slug, words = self.slugs[0], ["one", "two", "three"]
        command = [sys.executable, "-B", "tools/record_review.py", slug, "notes", "--writer", "claude", "--reviewer", "codex",
                   "--reviewer-model", "pretend", "--checked"]
        started = [subprocess.Popen([*command, word], cwd=self.root / "exercise-cards", stdout=subprocess.DEVNULL) for word in words]
        self.assertEqual([process.wait(60) for process in started], [0, 0, 0])
        history = list(self.records.json_lines(self.records.REVIEWS.parent / f"review-history/{slug}.notes.jsonl"))
        saved = [entry["checked"] for entry in history] + [self.records.review(slug, "notes")[1]["checked"]]
        self.assertEqual(sorted(saved), sorted(["Pretend fixture", *words]))

    def test_a_failed_save_keeps_its_reason_private(self):
        job = self.exercise(self.slugs[0], "notes", start="check")
        write(self.root / "exercise-cards/tools/record_review.py", "import sys\nsys.exit('The disk is full')\n")
        self.manager.run()
        row = self.expect(job, "stuck")
        self.assertIn("could not be saved", row["reason"])
        self.assertNotIn(".local", row["reason"])
        self.assertIn("The disk is full", (Path(row["folder"]) / "save.txt").read_text(encoding="utf-8"))

    def test_recovery_copies_the_rest_of_a_partial_delivery(self):
        job, project = self.interrupt_delivery()
        self.manager = self.open_manager()
        self.manager.run()
        self.expect(job, "done")
        for name in (OUTPUT, MISSING):
            self.assertEqual((self.root / name).read_bytes(), (project / name).read_bytes())

    def test_recovery_refuses_a_third_version_in_a_partial_delivery(self):
        job, _ = self.interrupt_delivery()
        other = b"Somebody else wrote this after the crash.\n"
        write(self.root / OUTPUT, other)
        self.manager = self.open_manager()
        self.manager.run()
        self.assertIn(OUTPUT, self.expect(job, "stuck")["reason"])
        self.assertEqual((self.root / OUTPUT).read_bytes(), other)
        self.assertFalse((self.root / MISSING).exists())
        self.assertFalse(self.attempts(job, "check"))


class ExerciseTests(ProjectTest):
    def decline(self, kind, slug, body):
        version = self.records.pose_version if kind == "pose" else self.records.film_version
        run(self.root, sys.executable, "-B", "_tools/approve.py", kind, slug, "--no",
            f"{body}={version(slug, body)}: The wrist is bent", "--ben-said", "The wrist is bent")

    def test_pose_waits_for_all_answers_then_rechecks_a_new_version(self):
        slug = self.slugs[0]
        job, = self.manager.plan([slug], "pose", characters=["female", "david"])["added"]
        self.manager.run()
        self.decline("pose", slug, "female")
        self.manager.run()
        self.assertEqual(self.expect(job, "ben")["rounds"], 0)
        self.approval("pose", slug, "david")
        self.manager.pause()
        self.manager.tick()
        row = self.expect(job, "to_fix")
        self.assertEqual((row["rounds"], row["findings"]), (1, ["The wrist is bent"]))
        self.manager.resume()
        self.manager.run()
        self.assertEqual(self.expect(job, "ben")["rounds"], 1)
        self.assertFalse(self.records.declined("pose", slug))
        self.assertFalse(self.records.approved("pose", slug))
        self.assertEqual(self.records.review(slug, "pose")[0], "pass")
        self.assertEqual(load(max(self.attempts(job, "write")))["findings"], row["findings"])

    def test_a_no_to_a_video_corrects_the_pose_first_until_the_round_limit(self):
        slug = self.slugs[0]
        self.manager.settings["max_rounds"] = 2
        pose, film = self.manager.plan([slug], "film", characters=["female"])["added"]
        self.manager.run()
        self.approval("pose", slug, "female")
        self.manager.run()
        self.expect(film, "ben")
        first = self.records.film_version(slug, "female")
        self.decline("film", slug, "female")
        self.manager.run()
        self.expect(pose, "done")
        row = self.expect(film, "queued")
        again = row["needs"][-1]
        self.assertNotEqual(again, pose)
        self.assertEqual(self.manager.why_not(film), f"Job {again} waits for Ben")
        correction = self.expect(again, "ben")
        self.assertEqual((correction["step"], correction["characters"]), ("pose", ["female"]))
        self.assertEqual(load(self.attempts(again, "write")[0])["findings"], ["The wrist is bent"])
        self.approval("pose", slug, "female")
        self.manager.run()
        self.assertEqual(self.expect(film, "ben")["rounds"], 1)
        self.assertNotEqual(self.records.film_version(slug, "female"), first)
        self.decline("film", slug, "female")
        self.manager.run()
        self.assertEqual(self.expect(film, "stuck")["rounds"], 2)
        self.assertEqual([job["step"] for job in self.manager.status()["jobs"]], ["pose", "film", "pose"])

    def test_no_at_the_round_limit_does_not_start_another_writer(self):
        slug = self.slugs[0]
        self.manager.settings["max_rounds"] = 1
        job, = self.manager.plan([slug], "pose", characters=["female"])["added"]
        self.manager.run()
        self.decline("pose", slug, "female")
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["rounds"], 1)
        self.assertEqual(len(self.attempts(job, "write")), 1)

    def test_a_declined_version_gives_the_new_job_bens_findings(self):
        slug = self.slugs[0]
        def drafts(step):
            self.decline(step, slug, "female")
            self.assertEqual(state(self.records, self.root, slug, step), "fix")
            with self.manager.reader() as db:
                chain, = self.manager._drafts(db, [slug], step, "codex", ["female"], "", False)[0]
            return [(job["step"], job["start"], job["findings"]) for job in chain]

        pretend.seed_pose(self.root, slug)
        self.assertEqual(drafts("pose"), [("pose", "fix", ["The wrist is bent"])])
        self.approval("pose", slug, "female")
        pretend.room_film(self.root, self.root, slug, ["female"])
        self.assertEqual(drafts("film"), [("pose", "fix", ["The wrist is bent"]), ("film", "write", [])])

    def test_check_only_job_runs_the_real_stage_script_before_saving(self):
        slug = self.slugs[0]
        card = self.root / output(slug, "card")
        write(card, pretend.document(self.root, slug, "card", wrong=True))
        job = self.exercise(slug, "card", start="check")
        self.manager.tick()
        self.manager.pause()

        script_check = self.manager._script_check

        def check(job, folder, answered=False):
            self.assertEqual(folder, self.root)
            with contextlib.closing(sqlite3.connect(self.manager.db, timeout=0)) as db:
                db.execute("BEGIN IMMEDIATE")
            return script_check(job, folder, answered=answered)

        with patch.object(self.manager, "_script_check", side_effect=check):
            self.wait_for(lambda: self.state(job) != "checking")
        row = self.expect(job, "to_fix")
        self.assertEqual(row["rounds"], 1)
        self.assertTrue(row["findings"])
        self.assertEqual(self.manager.history(slug)[-1]["findings"], row["findings"])
        self.assertNotEqual(self.records.review(slug, "card")[0], "pass")

    def test_add_refuses_to_relabel_known_writers(self):
        slug = self.slugs[0]
        self.save_notes_review(slug)
        with self.assertRaisesRegex(Refused, "was written by Claude, not by Codex"):
            self.exercise(slug, "notes", start="check")
        job = self.app(start="check")
        self.manager.cancel(job)
        for start in ("write", "check", "fix"):
            with self.assertRaisesRegex(Refused, "was written by Codex, not by Claude"):
                self.app(start=start, writer="claude", reviewer="codex")
        self.app(start="check")
    def plan_again(self, slug, step, **options):
        try:
            return self.manager.plan([slug], step, again=True, **options)
        except TypeError as exc:
            self.fail(str(exc))

    def test_cli_rechecks_only_the_finished_step_using_its_recorded_writer(self):
        slug = self.slugs[0]
        self.save_notes_review(slug)
        result = self.cli("plan", "--until", "notes", "--exercises", slug, "--again")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(self.manager.status()["jobs"]), 1)
        job = self.manager.status()["jobs"][0]
        self.assertEqual((job["step"], job["state"], job["writer"], job["reviewer"]),
                         ("notes", "to_check", "claude", "codex"))

    def test_again_leaves_earlier_steps_done_and_does_not_guess_the_writer(self):
        slug = self.slugs[0]
        plan = self.plan_again(slug, "form")
        self.assertEqual(plan["added"], [])
        self.assertIn("I do not know which AI wrote", " ".join(plan["notes"]))
        jobs = self.plan_again(slug, "form", writer="codex")["added"]
        self.assertEqual(len(jobs), 1)
        row = self.expect(jobs[0], "to_check")
        self.assertEqual((row["step"], row["writer"], row["reviewer"]), ("form", "codex", "claude"))
        self.assertEqual([job["id"] for job in self.manager.status()["jobs"]], jobs)

    def test_again_refuses_pose_and_film(self):
        for step in ("pose", "film"):
            with self.subTest(step=step):
                with self.assertRaises(Refused) as refusal:
                    self.plan_again(self.slugs[0], step)
                self.assertTrue(str(refusal.exception).strip())
        self.assertEqual(self.manager.status()["jobs"], [])

    def test_until_brief_uses_real_checks_and_scripts_and_makes_no_pose(self):
        slug = self.slugs[-1]
        self.behave(**{f"{slug}.brief.write": ["wrong", "ok"]})
        planned = self.manager.plan([slug], "brief")["added"]
        self.assertEqual([self.manager.show(job)["step"] for job in planned], ["form", "brief"])
        self.manager.run()
        for job in planned:
            self.expect(job, "done")
        self.assertEqual(self.manager.show(planned[-1])["rounds"], 1)
        self.assertFalse((self.records.POSES / slug).exists())
        self.assertEqual(self.records.brief_problem(slug), "")
        self.assertIn("approved_by: AI check", self.records.read(self.records.BRIEFS / f"{slug}.md"))
        state, check = self.records.review(slug, "brief")
        self.assertEqual(state, "pass")
        self.assertEqual(check["writer"], {"ai": "claude", "model": "pretend"})
        self.assertEqual(check["reviewer"], {"ai": "codex", "model": "pretend"})
        run(self.root / "exercise-cards", sys.executable, "-B", "tools/make_tracker.py")
        status = run(self.root / "exercise-cards", sys.executable, "-B", "tools/status.py")
        self.assertIn("dashboard match local inputs", status)

    def test_two_can_write_at_once_but_only_one_is_in_the_film_room(self):
        slugs, filming = self.slugs[:2], []
        self.behave(**{f"{slug}.pose.film": ["slow"] for slug in slugs})
        jobs = self.manager.plan(slugs, "pose")["added"]
        self.assertEqual(self.manager.tick()["started"], jobs)

        def ready():
            states = [self.state(job) for job in jobs]
            filming.append(states.count("filming"))
            return states == ["ben", "ben"]
        self.wait_for(ready)
        self.assertEqual(max(filming), 1)

    def test_a_pose_waits_until_its_body_move_is_ready_and_closes_again_when_it_fails(self):
        path = self.root / pretend.MOVES
        ready = path.read_text(encoding="utf-8")
        slug = next(s for s in self.slugs if not self.records.brief_problem(s))
        broken = json.loads(ready)
        key = broken["exercises"][slug]["moves"][0]
        broken["moves"][key]["david"] = "fix"
        problem = f"the body move “{broken['moves'][key]['name']}” is not ready for David"
        dump(path, broken)
        job = self.exercise(slug, "pose")
        self.assertNotIn(slug, self.manager.next_exercises("pose", 99))
        self.manager.run()
        self.expect(job, "queued")
        self.assertEqual(self.manager.why_not(job), problem)
        write(path, ready)
        self.manager.run()
        self.expect(job, "ben")
        dump(path, broken)
        self.assertIn(problem, self.manager.records.can_render(slug, ["david"]))

    def test_poses_follow_the_groups_of_the_body_moves(self):
        path = self.root / pretend.MOVES
        data = load(path)
        last, first = self.slugs[0], self.slugs[-1]
        data["exercises"][last]["group"], data["exercises"][first]["group"] = 7, -1
        dump(path, data)
        order = self.manager.next_exercises("pose", 99)
        self.assertEqual((order[0], order[-1]), (first, last))
        texts = in_order(self.records, self.root, "brief")
        self.assertEqual((texts[0], texts[-1]), (first, last), "Texts come in the same order as the poses that need them")

    def test_a_pose_waits_for_ben_and_only_the_approved_character_is_filmed(self):
        slug = self.slugs[0]
        pose, = self.manager.plan([slug], "pose", characters=["female"])["added"]
        self.manager.run()
        self.expect(pose, "ben")
        self.assertEqual(self.records.review(slug, "pose")[0], "pass")
        self.assertEqual(self.records.approved("pose", slug), set())
        female = self.exercise(slug, "film", characters=["female"])
        self.assertIn("Ben has not approved the pose of Luna", self.manager.why_not(female))
        self.manager.run()
        self.expect(female, "queued")
        self.assertFalse(self.attempts(female, "write"))
        self.assertFalse((self.records.FILMS / slug).exists())
        self.approval("pose", slug, "female")
        self.manager.run()
        self.expect(pose, "done")
        self.expect(female, "ben")
        self.assertEqual({p.stem for p in (self.records.FILMS / slug).glob("*.mp4")}, {"female"})
        self.approval("film", slug, "female")
        self.manager.run()
        self.expect(female, "done")
        david = self.exercise(slug, "film", characters=["david"])
        self.assertIn("Ben has not approved the pose of David", self.manager.why_not(david))
        self.manager.run()
        self.expect(david, "queued")
        self.assertFalse(self.attempts(david, "write"))



class RoomTests(ProjectTest):
    """The film room is Blender. It is no AI, so a second try of it costs no second start of an AI."""

    def setUp(self):
        super().setUp()
        self.slug = self.slugs[0]
        self.pose = self.records.POSES / self.slug

    def film_words(self, *words, check=("ok",), write=("ok",), step="pose"):
        self.behave(**{f"{self.slug}.{step}.film": list(words), f"{self.slug}.{step}.check": list(check),
                       f"{self.slug}.pose.write": list(write)})

    def plan(self, until="pose", **options):
        return self.manager.plan([self.slug], until, **options)["added"]

    def happened(self, job):
        return [(row["role"], row["result"]) for row in self.manager.history(self.slug) if row["job"] == job]

    def test_a_crash_or_half_a_report_repeats_only_the_filming(self):
        self.film_words("crash", "broken", "ok")
        job, = self.plan()
        self.manager.run()
        row = self.expect(job, "ben")
        self.assertEqual(self.happened(job), [("write", "to_film"), ("film", "failed"), ("film", "failed"), ("film", "to_check"), ("check", "ben")])
        self.assertEqual((len(self.attempts(job, "write")), row["failures"]), (1, 0))

    def test_a_video_that_is_filmed_again_and_again_waits_for_ben(self):
        self.manager.settings["max_starts"] = 2
        self.film_words("ok")
        self.plan()
        self.manager.run()
        for body in self.records.bodies():
            self.approval("pose", self.slug, body)
        job = next(id for id in self.manager.plan([self.slug], "film")["added"])
        self.film_words("ok", step="film")
        real, page = core.first_change, "animations/stages/04_render/CONTEXT.md"
        with patch.object(core, "first_change", side_effect=lambda old, new: page if page in old else real(old, new)):
            self.manager.run()
        row = self.expect(job, "stuck")
        self.assertEqual((row["starts"], [role for role, _ in self.happened(job)]), (2, ["film", "film"]))
        self.assertIn("changed while the film room worked", row["reason"])

    def test_a_look_is_no_way_around_the_limit(self):
        self.film_words("ok")
        job, = self.plan()
        self.manager.run()
        self.assertEqual(self.expect(job, "ben")["starts"], 0, "checked work only waits for his look")
        with self.manager.transaction() as db:
            self.manager._save(db, self.manager._job(db, job), rounds=3)
        self.manager.cancel(job)
        again, = self.plan()
        row = self.expect(again, "stuck")
        self.assertEqual((row["start"], row["rounds"], row["return_state"]), ("look", 3, "ben"))
        self.manager.retry(again, "Show it to me.")
        self.expect(again, "ben")

    def test_a_pose_from_the_last_start_still_gets_its_pictures_and_its_check(self):
        self.manager.settings["max_starts"] = 1
        self.film_words("ok")
        job, = self.plan()
        self.manager.run()
        self.assertEqual(self.happened(job), [("write", "to_film"), ("film", "to_check"), ("check", "ben")])

    def test_three_broken_visits_stop_the_job_and_retry_goes_on_with_the_same_text(self):
        self.film_words("stopped", "stopped", "stopped", "ok")
        job, = self.plan()
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["reason"], "Blender stopped. Error in the script")
        self.assertFalse(self.pose.exists())
        self.manager.retry(job)
        self.expect(job, "to_film")
        self.manager.run()
        self.expect(job, "ben")
        self.assertEqual(len(self.attempts(job, "write")), 1)

    def test_without_blender_the_job_stops_with_the_reason_and_nothing_is_lost(self):
        self.film_words("missing", "ok")
        job, = self.plan()
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["reason"], "Blender 5.3 is missing")
        self.manager.retry(job)
        self.manager.run()
        self.expect(job, "ben")
        self.assertEqual(len(self.attempts(job, "write")), 1)

    def test_a_number_over_its_limit_goes_back_and_the_writer_goes_on_with_its_last_text(self):
        self.film_words("wrong", "ok")
        self.manager.settings["max_rounds"] = 1
        job, = self.plan()
        self.manager.run()
        self.assertFalse(self.pose.exists(), "nothing half-done reaches the project")
        self.assertEqual(self.expect(job, "stuck")["findings"], ["Luna: A foot slides on the floor: 9.0, left at 2.0 s. Limit 1 mm"])
        self.manager.retry(job, "Yes, once more.")
        self.expect(job, "to_fix")
        self.manager.run()
        self.expect(job, "ben")
        first, second = (load(p.parent / "project" / self.pose.relative_to(self.root) / "motion.json")["poses"]["end"]["LeftForeArm"][0]
                         for p in sorted(self.attempts(job, "write")))
        self.assertEqual(second, first - 1, "the second try started from the first one")

    def test_a_text_with_a_mistake_never_gets_to_the_film_room(self):
        self.film_words("ok", write=("wrong", "ok"))
        job, = self.plan()
        self.manager.run()
        self.expect(job, "ben")
        self.assertEqual([step for step, _ in self.happened(job)], ["write", "write", "film", "check"])
        self.assertIn("LeftElbow", self.manager.history(self.slug)[0]["findings"][0])

    def test_a_file_that_the_film_room_may_not_make_copies_nothing(self):
        self.film_words("outside")
        job, = self.plan()
        self.manager.run()
        self.assertIn("app/public/clips/new.mp4", self.expect(job, "stuck")["reason"])
        self.assertFalse(self.pose.exists())
        self.assertFalse((self.root / "app/public/clips").exists())

    def test_a_visit_that_takes_too_long_is_stopped_and_repeated(self):
        self.film_words("hang", "ok")
        self.manager.settings["max_minutes"]["film"] = 0.03
        job, = self.plan()
        self.wait_for(lambda: self.manager.show(job)["failures"] == 1)
        self.assertEqual(self.manager.history(self.slug)[-1]["summary"], "The film room ran out of time")
        self.manager.settings["max_minutes"]["film"] = 1
        self.manager.run()
        self.expect(job, "ben")

    def test_a_pose_that_waits_for_ben_is_in_the_list_and_his_answer_moves_it(self):
        self.film_words("ok")
        self.plan()
        self.manager.run()
        for path in (self.root / "_manager/.local").glob("manager.db*"):
            path.unlink()  # the list knows nothing about this pose, like the ones that were made before the manager
        self.manager = self.open_manager()
        pose, film = self.plan("film")
        self.assertEqual(self.expect(pose, "ben")["reason"], "Look at the pose in Approvals")
        self.assertEqual(self.manager.why_not(film), f"Job {pose} waits for Ben")
        self.manager.run()
        self.assertEqual(self.happened(film), [])
        for body in self.records.bodies():
            self.approval("pose", self.slug, body)
        self.manager.run()
        self.expect(pose, "done")
        self.expect(film, "ben")

    def test_a_pose_that_was_made_before_the_manager_is_protected_while_it_waits_for_ben(self):
        self.film_words("ok")
        self.plan()
        self.manager.run()
        for path in (self.root / "_manager/.local").glob("manager.db*"):
            path.unlink()
        self.manager = self.open_manager()
        pose, = self.plan()
        self.assertEqual((self.expect(pose, "ben")["attempt"], self.expect(pose, "ben")["start"]), (0, "look"))
        picture, brief = f"{self.pose.relative_to(self.root).as_posix()}/preview.png", f"animations/stages/02_brief/output/{self.slug}.md"
        for subject, name in (("new-picture", picture), ("new-brief", brief)):
            self.assertEqual(self.manager.why_not(self.app(subject, outputs=[name])), f"Job {pose} owns {name}")

    def test_new_codes_from_the_comparison_do_not_stop_a_pose_that_waits_for_ben(self):
        self.film_words("ok")
        self.plan()
        self.manager.run()
        for path in (self.root / "_manager/.local").glob("manager.db*"):
            path.unlink()
        self.manager = self.open_manager()
        job, = self.plan()
        codes, motion = self.pose / "made.json", self.pose / "motion.json"
        old, good = codes.read_text(encoding="utf-8"), motion.read_bytes()
        write(codes, old.replace('"filmed": "', '"filmed": "0', 1))  # compare.py --save does this after a changed script
        self.assertNotEqual(codes.read_text(encoding="utf-8"), old)
        self.manager.tick()
        self.expect(job, "ben")
        write(motion, good + b"\n")  # a changed movement still stops it
        self.manager.tick()
        self.assertIn("motion.json", self.expect(job, "stuck")["reason"])
        write(motion, good)
        self.manager.retry(job)
        self.assertEqual(self.expect(job, "ben")["reason"], "Look at the pose in Approvals")

    def test_a_pose_that_waits_for_ben_keeps_what_its_check_is_about_and_frees_the_pages_of_its_writer(self):
        self.film_words("ok")
        job, = self.plan()
        self.manager.tick()
        page, brief = "animations/_shared/motion-format.md", f"animations/stages/02_brief/output/{self.slug}.md"
        self.assertTrue({page, brief} <= set(self.expect(job, "working")["inputs"]))
        new_page, new_brief = self.app("app-page", outputs=[page]), self.app("app-brief", outputs=[brief])
        for id, name in ((new_page, page), (new_brief, brief)):
            self.assertEqual(self.manager.why_not(id), f"Job {job} owns {name}", "the writer reads it now")
        self.manager.pause(new_page)
        self.manager.run()
        self.expect(job, "ben")
        self.assertEqual(self.manager.why_not(new_brief), f"Job {job} owns {brief}")
        self.manager.resume(new_page)
        self.assertEqual(self.manager.why_not(new_page), "")

    def test_his_no_to_a_pose_from_before_the_manager_starts_its_correction(self):
        self.film_words("ok")
        self.plan()
        self.manager.run()
        for path in (self.root / "_manager/.local").glob("manager.db*"):
            path.unlink()
        self.manager = self.open_manager()
        pose, film = self.plan("film", characters=["david"])
        run(self.root, sys.executable, "-B", "_tools/approve.py", "pose", self.slug, "--no",
            f"david={self.records.pose_version(self.slug, 'david')}: The wrist is bent", "--ben-said", "The wrist is bent")
        self.manager.tick()
        row = self.manager.show(pose)
        self.assertEqual((row["rounds"], row["findings"]), (1, ["The wrist is bent"]))
        self.manager.run()
        self.assertEqual(self.happened(pose)[-3:], [("write", "to_film"), ("film", "to_check"), ("check", "ben")])
        self.assertIn(pose, self.manager.why_not(film))

    def test_a_new_manager_finishes_the_visit_of_a_killed_manager(self):
        self.film_words("slow")
        job, = self.plan()
        process = self.child_manager()
        self.wait_for(lambda: self.state(job) == "filming" or process.poll() is not None, tick=False)
        process.kill()
        self.manager = self.open_manager()
        self.manager.run()
        self.expect(job, "ben")
        self.assertEqual(len(self.attempts(job, "write")), 1)

    def test_a_lost_private_copy_is_written_again(self):
        job, = self.plan()
        self.wait_for(lambda: self.state(job) == "to_film" or self.state(job) == "filming")
        self.manager.pause()
        self.wait_for(lambda: self.state(job) != "filming")
        if self.state(job) == "to_film":
            shutil.rmtree(self.manager.show(job)["folder"])
        self.manager.resume()
        self.manager.run()
        self.expect(job, "ben")

    def test_a_brief_that_changed_meanwhile_sends_the_job_back_to_the_writer(self):
        self.film_words("slow", "ok")
        job, = self.plan()
        self.wait_for(lambda: self.state(job) == "filming")
        page = self.root / "animations/stages/03_animate/CONTEXT.md"
        write(page, page.read_text(encoding="utf-8") + "\nOne more rule.\n")
        self.manager.run()
        self.expect(job, "ben")
        self.assertEqual(self.happened(job)[:3], [("write", "to_film"), ("film", "queued"), ("write", "to_film")])

    def test_new_pictures_replace_the_old_ones(self):
        write(self.pose / "motion.json", '{"about": "old", "poses": {"start": {}, "end": {"LeftForeArm": [-90, 0, 0]}}}')
        for body in self.records.bodies():
            write(self.records.preview(self.slug, body), pretend.PNG)
        self.assertEqual(len(list(self.pose.glob("*.png"))), 4)
        run(self.root, "git", "add", "-A", "animations")
        run(self.root, "git", "-c", "user.name=Pretend Test", "-c", "user.email=pretend@example.invalid", "commit", "-q", "--no-gpg-sign", "-m", "old")
        job = self.exercise(self.slug, "pose", start="fix", findings=["The arm looks twisted"])
        self.manager.run()
        self.expect(job, "ben")
        self.assertEqual((len(list(self.pose.glob("*.png"))), len(list(self.pose.glob("*.webp"))), len(list(self.pose.glob("*.mp4")))), (0, 4, 4))
        kept = [p.name for p in (self.root / "_manager/.local/work").glob("*/before/**/*.png")]
        self.assertEqual(len(kept), 4, "the old pictures stay in the private folder")

    def test_a_pose_that_was_filmed_before_its_job_was_planned_can_be_checked(self):
        for body in self.records.bodies():
            write(self.records.preview(self.slug, body), pretend.PNG)
        run(self.root, "git", "add", "-A", "animations")
        run(self.root, "git", "-c", "user.name=Pretend Test", "-c", "user.email=pretend@example.invalid", "commit", "-q", "--no-gpg-sign", "-m", "old")
        write(self.pose / "motion.json", '{"about": "new", "poses": {"start": {}, "end": {"LeftForeArm": [-90, 0, 0]}}}')
        pretend.room_pose(self.root, self.root, self.slug)  # a chat started the film room itself
        self.assertFalse(list(self.pose.glob("*.png")))
        job, = self.plan(writer="claude")
        self.expect(job, "to_check")
        self.assertEqual(self.manager.why_not(job), "")
        self.manager.run()
        self.expect(job, "ben")

    def test_the_checker_answers_every_question_or_the_check_does_not_count(self):
        self.film_words("ok", check=("silent", "no but pass", "no", "ok"))
        job, = self.plan()
        self.manager.run()
        self.assertEqual(self.expect(job, "ben")["rounds"], 1)
        self.assertEqual(self.happened(job), [("write", "to_film"), ("film", "to_check"), ("check", "failed"), ("check", "failed"),
                                              ("check", "to_fix"), ("write", "to_film"), ("film", "to_check"), ("check", "ben")])
        page = self.records.read(self.pose / "form-check.md")
        self.assertTrue(page.startswith("pass"))
        self.assertNotIn("| ? ", page)

    def test_a_no_of_the_checker_is_written_down_for_the_right_character(self):
        self.film_words("ok", check=("no",))
        self.manager.settings["max_rounds"] = 1
        job, = self.plan()
        self.manager.run()
        self.expect(job, "stuck")
        page = self.records.read(self.pose / "form-check.md")
        self.assertTrue(page.startswith("fail: 1 to do"), page)
        first = next(line for line in page.splitlines() if line.startswith("| Shows"))
        self.assertTrue(first.endswith("| no | yes | yes | yes |"), first)

    def test_the_checker_gets_sheets_of_exactly_these_videos(self):
        job, = self.plan()
        self.manager.run()
        details = load(self.attempts(job, "check")[0])
        sheets = [name for name in details["pictures"] if "/sheets/" in name]
        self.assertEqual(sorted(Path(name).name for name in sheets),
                         sorted(f"{b}-{self.records.version(self.records.moving(self.slug, b))}-1.png" for b in self.records.bodies()))
        self.assertEqual(len(details["questions"]), 2)
        prompt = (self.attempts(job, "check")[0].parent / "prompt.md").read_text(encoding="utf-8")
        self.assertIn("1. Shows: The prop is steady.", prompt)
        self.assertFalse(list(self.root.glob("animations/stages/*/sheets")), "sheets stay in the private copy")

    def test_the_writer_gets_no_body_and_no_script_of_the_film_room(self):
        job, = self.plan()
        self.manager.run()
        copy = self.attempts(job, "write")[0].parent / "project"
        names = {p.name for p in copy.rglob("*") if p.is_file()}
        self.assertFalse({name for name in names if name.endswith(".glb")} | names & {"film.py", "stance.json", "room.py"})
        self.assertIn("moves.json", names)

    def test_a_finished_video_keeps_its_clear_copy_outside_git(self):
        pose, film = self.plan("film", characters=["female"])
        self.manager.run()
        self.approval("pose", self.slug, "female")
        self.manager.run()
        self.expect(film, "ben")
        self.assertEqual([row["ai"] for row in self.manager.history(self.slug) if row["job"] == film], ["room", "claude"])
        self.assertTrue((self.root / f"animations/stages/04_render/clear/{self.slug}/female.mkv").is_file())
        self.assertFalse(list(self.records.FILMS.rglob("*.mkv")))

    def test_it_waits_for_ben_and_goes_on_until_nothing_is_left(self):
        pose, film = self.plan("film", characters=["female"])
        self.manager.settings["look_again_seconds"] = 0.05
        kinds, hope = iter(["pose", "film"]), self.manager._hope

        def answer_while_it_waits():
            if kind := next(kinds, None):
                self.approval(kind, self.slug, "female")
            return hope()
        with patch.object(self.manager, "_hope", answer_while_it_waits):
            self.manager.run(keep=True)
        self.expect(pose, "done")
        self.expect(film, "done")

    def test_it_ends_when_only_stopped_jobs_are_left(self):
        self.film_words("missing")
        self.manager.settings["look_again_seconds"] = 0.05
        pose, film = self.plan("film", characters=["female"])
        self.manager.run(keep=True)
        self.expect(pose, "stuck")
        self.expect(film, "queued")


class BoundaryTests(ProjectTest):
    def test_a_file_saved_again_with_the_same_words_is_not_unsaved_work(self):
        """Windows line endings: Git needs the setting of the computer to see that nothing changed."""
        home = self.root.parent / "home"
        write(home / ".gitconfig", "[core]\n\tautocrlf = true\n")
        run(self.root, "git", "config", "--unset", "core.autocrlf")
        path = self.root / OUTPUT
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        with patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home)}):
            subprocess.run(["git", "add", OUTPUT], cwd=self.root, env=git_env(throwaway=False), check=True, capture_output=True)
            os.utime(path, (1, 1))
            self.assertEqual(self.open_manager(pretend=False)._git_changes(), [])

    def test_add_refuses_bad_paths_and_every_protected_output(self):
        paths = ("/absolute", "C:/drive", r"file\backslash", "../escape", "fixture/../escape",
                 ".git/config", "_manager/no.txt", "_tools/no.py", "progress.html",
                 ".GitHub/workflows/job.md", "animations/_tools/no.md", "exercise-cards/TOOLS/no.md",
                 "exercise-cards/tools/check_cards.py", "src/TOOLS/", "src/_manager/no.md",
                 *(f"fixture/start.{ext}" for ext in ("PY", "cmd", "bat", "ps1", "exe", "dll",
                                                      "pyw", "pyd", "js", "vbs", "lnk", "msi", "sh")),
                 "exercise-cards/tracker.json", f"{CHECKS}/no.md",
                 "animations/stages/approval-history.jsonl", "fixture/approved.md", "app/public/clips/no.mp4")
        for path in paths:
            with self.subTest(path=path), self.assertRaises(Refused):
                self.app(outputs=[path])
        with self.assertRaises(Refused):
            self.app(inputs=["../escape"])
        self.assertEqual(self.manager.status()["jobs"], [])
        self.app(outputs=[f"app/src/example.{ext}" for ext in ("ts", "tsx", "css", "md")])

    def test_checks_read_proposed_data_without_running_worker_code(self):
        slug = self.slugs[0]
        folder = self.root / "attempt"
        project = folder / "project"
        marker = folder / "ran"
        for path in ("exercise-cards/tools/check_cards.py", "_tools/records.py"):
            write(project / path, f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
        write(project / output(slug, "card"), "Invalid draft.\n")
        problems = self.manager._script_check(dict(step="card", subject=slug), folder)
        self.assertTrue(problems[0].startswith("the block between the --- lines is missing"), problems)
        write(project / ANIM / "settings.json", (self.root / ANIM / "settings.json").read_bytes())
        problems = self.manager._script_check(dict(step="pose", subject=slug), folder)
        self.assertIn("pictures are missing", problems[0])
        self.assertFalse(marker.exists())

    def rejected_edit(self, word):
        self.app_behaves(write_words=[word])
        job = self.app()
        before = hashes(self.root / "fixture")
        self.manager.run()
        self.expect(job, "stuck")
        self.assertEqual(hashes(self.root / "fixture"), before)
        self.assertEqual(len(self.attempts(job, "write")), 1)

    def test_writing_outside_the_outputs_copies_nothing(self):
        self.rejected_edit("outside")

    def test_deleting_an_output_copies_nothing(self):
        self.rejected_edit("delete")

    def test_a_writer_cannot_approve_its_own_work(self):
        self.rejected_edit("approve")

    def test_unsaved_work_from_another_chat_keeps_the_writer_waiting(self):
        write(self.root / OUTPUT, "Somebody else's unsaved work.\n")
        job = self.app()
        self.assertIn(f"Another chat has unsaved work in {OUTPUT}", self.manager.why_not(job))
        self.manager.run()
        self.expect(job, "queued")
        self.assertFalse(self.attempts(job, "write"))
        self.assertEqual((self.root / OUTPUT).read_text(encoding="utf-8"), "Somebody else's unsaved work.\n")

    def test_add_refuses_duplicate_jobs_and_unknown_fields_or_dependencies(self):
        for changes in ({"needs": ["APP-9999"]}, {"after": ["APP-9999"]}, {"extra": True}):
            with self.subTest(changes=changes), self.assertRaises(Refused):
                self.app(**changes)
        self.app()
        with self.assertRaises(Refused):
            self.app()

    def test_the_sixth_pose_waits_for_all_five_in_the_first_group(self):
        jobs = self.manager.plan(self.slugs, "pose")["added"]
        poses = [self.manager.show(job) for job in jobs if self.manager.show(job)["step"] == "pose"]
        self.assertEqual(len(poses), 6)
        self.assertTrue(all(not array(p["after"]) for p in poses[:5]))
        self.assertEqual(set(array(poses[5]["after"])), {p["id"] for p in poses[:5]})

    def test_planning_never_guesses_who_wrote_a_file(self):
        slug = self.slugs[0]
        (self.root / CHECKS / "reviews" / f"{slug}.notes.json").unlink()
        plan = self.manager.plan([slug], "notes")
        self.assertEqual(plan["added"], [])
        self.assertIn("I do not know which AI wrote", " ".join(plan["notes"]))
        job, = self.manager.plan([slug], "notes", writer="claude")["added"]
        row = self.expect(job, "to_check")
        self.assertEqual((row["writer"], row["reviewer"]), ("claude", "codex"))

    def test_plan_refuses_bad_exercises_or_steps_without_adding_partial_work(self):
        slug = self.slugs[0]
        for slugs, until in (([slug, "../outside"], "pose"), ([slug, "_tools/records.py"], "pose"), ([slug], "bad")):
            with self.subTest(slugs=slugs, until=until), self.assertRaises(Refused):
                self.manager.plan(slugs, until)
        self.assertEqual(self.manager.status()["jobs"], [])

    def test_plan_does_not_add_another_open_job_for_the_same_step(self):
        slug = self.slugs[-1]
        form, = self.manager.plan([slug], "form")["added"]
        plan = self.manager.plan([slug], "brief")
        self.assertIn(f"{slug} form already has the open job {form}", plan["notes"])
        self.assertEqual(len(plan["added"]), 1)
        brief = self.manager.show(plan["added"][0])
        self.assertEqual(brief["step"], "brief")
        self.assertEqual(array(brief["needs"]), [form])
        self.assertEqual({row["id"] for row in self.manager.status()["jobs"]}, {form, brief["id"]})

    def test_status_and_show_leave_every_file_unchanged_with_a_database(self):
        job = self.app()
        before = hashes(self.root)
        self.assertEqual(self.manager.status()["jobs"][0]["id"], job)
        self.assertEqual(self.manager.show(job)["id"], job)
        self.assertEqual(hashes(self.root), before)

    def test_status_and_show_do_not_create_a_database(self):
        before = hashes(self.root)
        self.assertFalse((self.root / "_manager/.local").exists())
        self.assertEqual(self.manager.status()["jobs"], [])
        with contextlib.suppress(Refused):
            self.manager.show("APP-9999")
        self.assertEqual(hashes(self.root), before)
        self.assertFalse((self.root / "_manager/.local").exists())

    def test_pretend_requires_a_marker_and_refuses_its_own_project_even_with_one(self):
        (self.root / "THROWAWAY").unlink()
        with self.assertRaises(Refused):
            self.open_manager()
        write(self.root / "THROWAWAY", "Test marker.\n")
        for name in ("core.py", "steps.py", "workers.py", "manager.py", "pretend.py"):
            shutil.copyfile(HERE / name, self.root / "_manager" / name)
        code = """from pathlib import Path
from core import Manager, Refused
try:
    Manager(Path.cwd().parent, pretend=True)
except Refused:
    raise SystemExit(0)
raise SystemExit('Pretend work was allowed in the manager project.')
"""
        run(self.root / "_manager", sys.executable, "-B", "-c", code)


class CommandLineTests(ProjectTest):
    def test_status_uses_words_for_the_next_steps(self):
        make_slug, check_slug, fix_slug, ask_slug = self.slugs[:4]
        (self.root / output(make_slug, "notes")).unlink()
        (self.root / CHECKS / "reviews" / f"{check_slug}.notes.json").unlink()
        self.save_notes_review(fix_slug, "--fix", "Correct the notes.")
        self.save_notes_review(ask_slug, "--ask", "Which example should I use?")
        result = self.cli("status")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for slug, words in ((make_slug, "to make"), (check_slug, "needs the check by the other AI"),
                            (fix_slug, "needs a correction"), (ask_slug, "waits for Ben")):
            with self.subTest(slug=slug):
                self.assertTrue(any(slug in line and "notes" in line and words in line
                                    for line in result.stdout.splitlines()), result.stdout)

    def test_status_says_how_many_jobs_finished_today_and_when_all_are_finished(self):
        first = self.app()
        second = self.app("app-second", outputs=[MISSING])
        self.manager.pause(second)
        self.manager.run()
        self.expect(first, "done")
        result = self.cli("status")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        count = next((line for line in result.stdout.splitlines() if "today" in line.lower()), "")
        self.assertRegex(count, r"\b1\b")
        self.assertNotIn("All jobs are finished.", result.stdout)
        self.manager.cancel(second)
        result = self.cli("status")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("All jobs are finished.", result.stdout)

    def assert_database_error(self):
        result = self.cli("status")
        message = (result.stdout + result.stderr).strip()
        self.assertEqual(result.returncode, 1, message)
        self.assertEqual(len(message.splitlines()), 1, message)
        self.assertNotIn("Traceback", message)

    def test_a_broken_database_prints_one_line_and_exits_one(self):
        self.app()
        path = self.root / "_manager/.local/manager.db"
        self.addCleanup(path.write_bytes, path.read_bytes())
        path.write_bytes(b"This is not a database.\n")
        self.assert_database_error()

    def test_a_locked_database_prints_one_line_and_exits_one(self):
        self.app()
        with contextlib.closing(sqlite3.connect(self.root / "_manager/.local/manager.db")) as db:
            db.execute("BEGIN EXCLUSIVE")
            self.assert_database_error()


class DemoTests(unittest.TestCase):
    def test_throwaway_git_is_isolated_and_build_requires_a_clean_safe_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            config = base / "gitconfig"
            write(config, "[core]\n\tbare = true\n")
            env = {"GIT_DIR": str(FIXTURE / ".git"), "GIT_WORK_TREE": str(FIXTURE),
                   "GIT_INDEX_FILE": str(base / "wrong-index"), "GIT_CONFIG_GLOBAL": str(config),
                   "GIT_CONFIG_SYSTEM": str(config), "GIT_CONFIG_NOSYSTEM": "0"}
            slug = pretend.load(FIXTURE / ANIM / "batches.json")["batches"][0]["exercises"][0]
            with patch.dict(os.environ, env):
                project = build(base / "project", [slug])
                self.assertFalse((base / "wrong-index").exists())
                self.assertEqual(run(project, "git", "status", "--porcelain", "-uall"), "")
                write(project / "new.md", "Unsaved work.\n")
                self.assertEqual(Manager(project, pretend=True)._git_changes(), ["new.md"])
            with self.assertRaises(ValueError):
                build(project, [slug])
            with self.assertRaises(ValueError):
                build(HERE / "throwaway-must-be-refused", [slug])

            commit = pretend.commit

            def dirty_commit(root):
                commit(root)
                write(root / "new.md", "Unsaved work.\n")

            with patch.object(pretend, "commit", side_effect=dirty_commit):
                with self.assertRaisesRegex(RuntimeError, "unsaved work"):
                    build(base / "dirty", [slug])

    def test_demo_cleans_up_its_temporary_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, "TEMP": folder, "TMP": folder, "TMPDIR": folder}
            result = subprocess.run([sys.executable, "-B", str(HERE / "manager.py"), "demo"],
                                    cwd=HERE, env=env, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=180)
            with self.subTest(check="exit"):
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            with self.subTest(check="cleanup"):
                self.assertEqual(list(Path(folder).iterdir()), [])


class GuardTests(ProjectTest):
    """Work that fails again and again costs starts and brings nothing. So it stops, and only Ben lets it go on."""

    def stop_after(self, starts, words=("fix",) * 9, **job):
        self.manager = self.open_manager(max_starts=starts, max_rounds=9)
        self.app_behaves(check_words=list(words))
        id = self.app(**job)
        self.manager.run()
        return id

    def test_the_real_limits_are_there(self):
        settings = load(HERE / "settings.json")
        self.assertEqual({ai: settings["limits"][ai]["jobs_per_day"] for ai in core.AIS}, {"claude": 50, "codex": 50})
        self.assertGreater(settings["max_starts"], 2 * settings["max_rounds"], "Three full rounds must fit, and a few crashes")
        self.assertGreaterEqual(settings["max_stops"], 2)
        self.assertNotIn("max_stopped", settings, "A stopped job never stops the others. Ben chose this")

    def test_work_that_was_started_too_often_stops_and_waits_for_ben(self):
        job = self.stop_after(4)
        row = self.expect(job, "stuck")
        self.assertEqual((row["starts"], row["rounds"]), (4, 2))
        self.assertIn("this work was started 4 times", row["reason"])
        self.assertEqual(self.manager.tick()["started"], [])

    def test_finished_work_still_gets_its_check(self):
        job = self.stop_after(3, ["fix", "pass"])
        self.expect(job, "done")
        self.assertEqual(len(self.attempts(job, "write")) + len(self.attempts(job, "check")), 4)

    def test_only_bens_words_let_it_go_on(self):
        job = self.stop_after(4)
        for words in (None, "", "  "):
            with self.assertRaisesRegex(Refused, "only Ben"):
                self.manager.retry(job, words)
        self.app_behaves(check_words=["pass"])
        self.manager.retry(job, "Yes, try the other way.")
        self.assertEqual(self.expect(job, "to_fix")["starts"], 0)
        self.assertEqual(lines(self.root / "_manager/decisions.jsonl")[-1]["ben_said"], "Yes, try the other way.")
        self.manager.run()
        self.expect(job, "done")

    def test_three_rounds_need_bens_words_too(self):
        self.app_behaves(check_words=["fix"])
        job = self.app()
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["rounds"], 3)
        with self.assertRaisesRegex(Refused, "only Ben"):
            self.manager.retry(job)
        self.assertIn("only Ben", self.cli("retry", job).stderr)
        self.assertEqual(self.cli("retry", job, "--ben-said", "Once more.").returncode, 0)
        self.expect(job, "to_fix")

    def test_a_new_number_is_no_way_around_the_limit(self):
        job = self.stop_after(4)
        self.manager.cancel(job)
        again = self.app(start="fix", findings=["Still wrong."])
        row = self.expect(again, "stuck")
        self.assertEqual(row["starts"], 4)
        with self.assertRaisesRegex(Refused, "only Ben"):
            self.manager.retry(again)
        self.manager.retry(again, "Go on.")
        self.expect(again, "to_fix")

    def test_finished_work_begins_at_zero_again(self):
        job = self.stop_after(4, ["pass"])
        self.assertEqual(self.expect(job, "done")["starts"], 0)
        again = self.manager.show(self.app(start="check"))
        self.assertEqual([again[key] for key in core.COUNTS], [0, 0, 0])

    def test_a_retry_after_a_crash_keeps_the_count(self):
        self.manager = self.open_manager(max_starts=5)
        self.app_behaves(write_words=["crash"])
        job = self.app()
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["starts"], 3)
        self.manager.retry(job)
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["starts"], 5)
        with self.assertRaisesRegex(Refused, "only Ben"):
            self.manager.retry(job)

    def test_the_last_try_tells_the_writer_to_find_another_way(self):
        self.app_behaves(check_words=["fix"])
        job = self.app()
        self.manager.run()
        told = [core.LAST_TRY in load(p)["findings"] for p in sorted(self.attempts(job, "write"), key=lambda p: load(p)["attempt"])]
        self.assertEqual(told, [False, False, True])

    def test_failed_checks_go_along_to_a_new_number(self):
        self.app_behaves(check_words=["fix"])
        job = self.app()
        self.manager.run()
        self.manager.cancel(job)
        again = self.app(start="fix", findings=["Still wrong."])
        self.assertEqual(self.expect(again, "stuck")["rounds"], 3)
        self.assertIn(f"{job} was the same work", self.manager.show(again)["reason"])
        with self.assertRaisesRegex(Refused, "only Ben"):
            self.manager.retry(again)

    def test_a_job_that_stops_three_times_waits_for_ben(self):
        self.app_behaves(write_words=["blocked"])
        job = self.app()
        for number in (1, 2, 3):
            self.manager.run()
            self.assertEqual(self.expect(job, "stuck")["stops"], number)
            if number < 3:
                self.manager.retry(job)
        with self.assertRaisesRegex(Refused, "only Ben"):
            self.manager.retry(job)

    def test_a_used_up_plan_gives_no_start_beyond_the_limit(self):
        job = self.app()
        with self.manager.transaction() as db:
            row = self.manager._job(db, job)
            self.manager._save(db, row, state="working", worker_role="write", starts=9)
            self.manager._save(db, row, state="queued", reason="Codex reported the plan is used up")
        row = self.expect(job, "stuck")
        self.assertEqual(row["return_state"], "queued")
        self.assertIn("The last reason: Codex reported the plan is used up", row["reason"])

    def test_a_question_is_not_finished_work(self):
        self.app_behaves(write_words=["ask"])
        job = self.app()
        self.manager.run()
        self.assertEqual(self.expect(job, "ben")["starts"], 1, "The count goes on until the work is finished")

    def stopped(self, *names, words=("blocked",)):
        self.behave(**{f"{name}.app.write": list(words) for name in names})
        for name in names:
            write(self.root / f"fixture/{name}.md", "Old.\n")
        run(self.root, "git", "add", "fixture")
        run(self.root, "git", "-c", "user.name=Pretend Test", "-c", "user.email=pretend@example.invalid", "commit", "-q", "--no-gpg-sign", "-m", "More")
        ids = [self.app(name, outputs=[f"fixture/{name}.md"]) for name in names]
        self.manager.run()
        return ids

    def test_stopped_jobs_never_stop_the_others(self):
        ids = self.stopped("one", "two", "three", "four")
        for id in ids:
            self.expect(id, "stuck")
        free = self.app("app-test")
        waits = self.app("five", outputs=["fixture/five.md"], needs=[ids[0]])
        self.assertEqual(self.manager.why_not(free), "")
        self.assertIn(ids[0], self.manager.why_not(waits))
        self.manager.run()
        self.expect(free, "done")
        self.expect(waits, "queued")
        self.assertEqual(self.manager.tick()["started"], [], "A stopped job does not start again by itself")
        self.assertFalse(self.manager._hope(), "Only stopped jobs, and jobs that need them, are left. So a manager that keeps going ends")

    def test_a_manager_that_keeps_going_ends_when_everything_left_needs_a_stopped_job(self):
        first = self.stopped("one")[0]
        second = self.app("two", outputs=["fixture/two.md"], needs=[first])
        self.app("three", outputs=["fixture/three.md"], needs=[second])
        self.assertFalse(self.manager._hope())

    def test_a_stopped_job_holds_only_its_own_unfinished_files(self):
        first = self.stopped("one")[0]
        same, read = self.app("two", outputs=["fixture/one.md"]), self.app("three", outputs=[INPUT])
        self.assertEqual((self.manager.why_not(same), self.manager.why_not(read)), ("", ""), "It changed nothing, so it holds nothing")
        write(self.root / "fixture/one.md", "Half done.\n")
        with self.manager.transaction() as db:
            self.manager._remember(db, self.manager._job(db, first), {"fixture/one.md": self.manager.records.version(self.root / "fixture/one.md")})
        self.assertEqual(self.manager.why_not(same), f"Job {first} owns fixture/one.md")
        self.assertEqual(self.manager.why_not(read), "")
        self.manager.cancel(read)
        self.app("four", outputs=["fixture/four.md"], needs=[same])
        self.assertFalse(self.manager._hope(), "Only a person can free that file, and the last job needs the one that waits for it")

    def test_a_manager_that_keeps_going_ends_for_every_kind_of_waiting(self):
        first = self.stopped("one")[0]
        write(self.root / "fixture/two.md", "Finished.\n")
        second = self.app("two", outputs=["fixture/two.md"], needs=[first], start="check")
        self.app("three", outputs=["fixture/three.md"], after=[second])
        self.app("four", outputs=["fixture/two.md"])
        self.assertFalse(self.manager._hope(), "One waits with after, one waits for a finished file")
        self.app("five", outputs=["fixture/five.md"], after=[first])
        self.assertTrue(self.manager._hope(), "A stopped job is enough for after, so this one can start")

    def test_a_manager_that_keeps_going_waits_for_the_end_of_a_cancel(self):
        job = self.app()
        self.app("two")
        with self.manager.transaction() as db:
            row = self.manager._job(db, job)
            self.manager._save(db, row, state="working", worker_role="write")
            self.manager._save(db, row, state="stuck", cancel_pending=True, reason="Stopping the worker")
        self.assertTrue(self.manager._hope(), "The file is free in a moment")

    def test_finished_work_keeps_its_files_when_its_check_stops(self):
        self.app_behaves(check_words=["crash"])
        job = self.app()
        self.manager.run()
        self.assertEqual(self.expect(job, "stuck")["return_state"], "to_check")
        self.assertEqual(self.manager.why_not(self.app("two")), f"Job {job} owns {OUTPUT}")
        self.assertEqual(self.manager.why_not(self.app("three", outputs=[INPUT])), "")

    def test_only_the_job_that_failed_three_times_stops(self):
        self.stopped("one", words=("crash",))
        self.expect(self.app("app-test"), "queued")
        self.manager.run()
        rows = {row["subject"]: self.manager.show(row["id"]) for row in self.manager.status()["jobs"]}
        self.assertEqual((rows["one"]["state"], rows["one"]["failures"]), ("stuck", 3))
        self.assertEqual(rows["app-test"]["state"], "done")

    def test_a_job_that_ben_cancels_does_not_count_as_stopped(self):
        self.app_behaves(write_words=["hang"])
        job = self.app()
        self.wait_for(lambda: self.state(job) == "working")
        self.manager.cancel(job)
        self.assertEqual(self.expect(job, "cancelled")["stops"], 0)


def run_suite(case):
    import io

    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(case))
    return result, stream.getvalue()


def main():
    global FIXTURE
    screen = sys.stdout  # two tests at once may each put their own stream there, and leave a closed one behind
    with tempfile.TemporaryDirectory() as folder:
        FIXTURE = build(Path(folder) / "template")
        write(FIXTURE / INPUT, "Read this pretend input.\n")
        write(FIXTURE / OUTPUT, OLD)
        run(FIXTURE, "git", "add", "fixture")
        run(FIXTURE, "git", "-c", "user.name=Pretend Test", "-c", "user.email=pretend@example.invalid",
            "commit", "-q", "--no-gpg-sign", "-m", "Add manager test inputs")
        cases = (DemoTests, ExerciseTests, RoomTests, CommandLineTests, FileTests, RecoveryTests, ReviewTests,
                 SchedulingTests, BoundaryTests, GuardTests)
        with ThreadPoolExecutor(max_workers=len(cases)) as pool:
            results = list(pool.map(run_suite, cases))
    for _, output in results:
        print(output, end="", file=screen)
    return int(not all(result.wasSuccessful() for result, _ in results))


if __name__ == "__main__":
    sys.exit(main())
