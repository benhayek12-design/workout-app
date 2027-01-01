"""Run with python -B _manager/test_delegate.py. A pretend Codex program answers, so no model is called and nothing is used up."""
import sys

sys.dont_write_bytecode = True

import json
import os
import re
import subprocess
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

NUMBER = "01a2d267-e6a7-7af0-ab3a-c403de44{:04d}"


def pretend_codex():
    """The line-by-line protocol of codex app-server. scenario.json says what each turn does."""
    rules, log = json.loads(Path("fixture/scenario.json").read_text(encoding="utf-8")), Path(os.environ["TEMP"]).parent / "asked.jsonl"
    # When the manager sends an answer back, the same chat goes on in a new program.
    thread, turns = "", log.read_text(encoding="utf-8").count('"method": "turn/start"') if log.exists() else 0

    def say(**message):
        print(json.dumps(message), flush=True)

    for line in sys.stdin:
        message = json.loads(line)
        with log.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({**message, "here": os.getcwd(), "args": sys.argv[2:]}) + "\n")
        method, params, number = message.get("method"), message.get("params", {}), message.get("id")
        if method == "initialize":
            say(id=number, result={})
        elif method == "thread/start":
            thread = NUMBER.format(rules.get("number", 1))
            say(id=number, result={"thread": {"id": thread}})
        elif method == "thread/resume":
            if rules.get("forgot"):
                say(id=number, error={"code": 1, "message": "no such thread"})
                continue
            thread = params["threadId"]
            say(id=number, result={"thread": {"id": thread}})
        elif method == "thread/name/set":
            say(id=number, result={})
        elif method == "turn/start":
            say(id=number, result={"turn": {"id": f"turn-{turns}"}})
            turn = rules["turns"][turns]
            turns += 1
            if turn.get("die"):
                sys.exit(1)
            if turn.get("wait"):
                continue
            if turn.get("right"):
                say(id="r1", method="item/commandExecution/requestApproval", params={"threadId": thread})
            if turn.get("film"):
                import pretend
                pretend.room_film(Path.cwd(), Path.cwd(), turn["film"], pretend.records_at(Path.cwd()).bodies())
            if turn.get("goes_on"):   # a command of the chat that still runs after the answer
                def scribble():
                    while True:
                        with open("fixture/beat.txt", "a") as stream:
                            stream.write("x")
                        time.sleep(0.01)
                threading.Thread(target=scribble, daemon=True).start()
                time.sleep(0.1)
            for name, text in turn.get("write", {}).items():
                Path(name).write_text(text, encoding="utf-8")
            say(method="thread/tokenUsage/updated", params={"threadId": thread, "tokenUsage": {"total": {
                "inputTokens": 1000 * turns, "cachedInputTokens": 400 * turns, "outputTokens": 50 * turns}}})
            say(method="item/completed", params={"threadId": "a-helper", "item": {"type": "agentMessage", "text": "not this"}})
            answer = turn.get("answer", "")
            say(method="item/completed", params={"threadId": thread, "item": {
                "type": "agentMessage", "text": answer if isinstance(answer, str) else json.dumps(answer)}})
            say(method="turn/completed", params={"threadId": thread, "turn": {
                "id": f"turn-{turns - 1}", "status": turn.get("status", "completed"), "error": turn.get("error")}})


if sys.argv[1:2] == ["pretend-codex"]:
    pretend_codex()
    sys.exit()

import codex_worker
SANDBOX_OK = codex_worker.sandbox_ok   # the real one. The tests below use a pretend one
import delegate
import test_chats
import usage
import workers
from core import Refused
from pretend import produce, room_pose, run, write
from steps import make, output
from test_chats import ChatTest, StepTests
from test_manager import INPUT, OUTPUT, lines

DONE = {"result": "done", "done": ["Changed the example."], "sources": [], "checks": ["Read it again."], "findings": [], "question": "",
        "remaining": [], "also": []}
PASS = {"result": "pass", "checked": "Read both files.", "fix": [], "ask": [], "files_read": [], "pictures_seen": []}
GOOD = {"write": {OUTPUT: "Better.\n"}, "answer": DONE}


class DelegateTest(ChatTest):
    def setUp(self):
        super().setUp()
        program = [sys.executable, "-B", str(Path(__file__).resolve()), "pretend-codex"]
        for name, value in {"program": lambda: (program, codex_worker.digest(program[0])), "sandbox_ok": lambda binary: True,
                            "contain": lambda: None, "plan": lambda limit: (program, {"reason": ""})}.items():
            patcher = patch.object(codex_worker, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        # These tests can run inside a real chat. Its number has no business here.
        patcher = patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in usage.CHAT.values():
            os.environ.pop(name, None)
        self.said = []

    def scenario(self, *turns, **rules):
        write(self.root / "fixture/scenario.json", json.dumps({"turns": turns, **rules}))

    def codex_job(self, subject="chat-job", **changes):
        return self.job(subject, **{"writer": "codex", "reviewer": "claude", **changes})

    def open(self, id):
        return delegate.open_chat(self.manager, id, say=self.said.append)

    def asked(self, id, attempt=1, method=None):
        rows = lines(self.root / f"_manager/.local/chats/{id}-{attempt}/asked.jsonl")
        return [row for row in rows if not method or row.get("method") == method]

    def stand_in(self):
        """A process that could have opened a chat. Never this one: the end of a test stops what still works."""
        child = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
        self.addCleanup(lambda: (child.kill(), child.wait(), child.stdin.close()))
        return child.pid, workers.process_started(child.pid)

    def starts(self):
        with self.manager.reader() as db:
            return next((json.loads(value) for key, value in db.execute("SELECT key, value FROM meta") if key.startswith("codex_day_")), 0)


class OpenTests(DelegateTest):
    def test_a_job_goes_to_a_chat_and_back_and_then_to_the_check_of_the_other_company(self):
        id = self.codex_job()
        self.scenario(GOOD)
        self.assertEqual(self.open(id), "to_check")
        report = self.manager.history("chat-job")[-1]
        self.assertEqual((report["ai"], report["model"], report["chat"]), ("codex", "gpt-6.3-astra", NUMBER.format(1)))
        self.assertEqual(report["usage"], {"input_tokens": 1000, "cached_input_tokens": 400, "output_tokens": 50})
        self.assertEqual(self.starts(), 1)
        self.assertIn("codex://threads/" + NUMBER.format(1), self.said[0])
        self.manager.take("claude", id)
        self.assertEqual(self.manager.hand_in(id, "pass", "pretend", checked="Read both files."), "done")

    def test_the_chat_starts_in_the_main_folder_and_the_question_only_says_where_to_start(self):
        id = self.codex_job()
        self.scenario(GOOD)
        self.open(id)
        start, turn = self.asked(id, method="thread/start")[0], self.asked(id, method="turn/start")[0]
        self.assertEqual((Path(start["params"]["cwd"]), Path(start["here"])), (self.root, self.root))
        self.assertEqual((start["params"]["sandbox"], start["params"]["ephemeral"]), ("workspace-write", False))
        text = turn["params"]["input"][0]["text"]
        self.assertIn(f"_manager/jobs/{id}.md", text)
        self.assertLess(len(text), 250)
        settings = " ".join(start["args"])
        self.assertNotIn("project_doc_max_bytes", settings, "The chat has to read AGENTS.md by itself")
        self.assertNotIn("writable_roots", settings, "No folder is locked or opened for a chat")
        self.assertIn(id, self.asked(id, method="thread/name/set")[0]["params"]["name"])

    def test_a_checker_only_reads_and_its_fault_goes_back_to_the_writer(self):
        id = self.job()
        self.manager.take("claude", id)
        self.made(id)
        self.scenario({"answer": {**PASS, "result": "fix", "fix": ["Line 1 is wrong."]}})
        self.assertEqual(self.open(id), "to_fix")
        self.assertEqual(self.asked(id, 2, "thread/start")[0]["params"]["sandbox"], "read-only")
        self.assertNotIn("also", self.asked(id, 2, "turn/start")[0]["params"]["outputSchema"]["properties"])
        self.assertEqual(self.manager.show(id)["findings"], ["Line 1 is wrong."])
        self.assertEqual(self.manager.history("chat-job")[-1]["chat"], NUMBER.format(1))

    def test_a_wrong_answer_goes_back_to_the_same_chat_and_all_its_tokens_count(self):
        id = self.codex_job()
        self.scenario({"answer": "I am done."}, {"write": {OUTPUT: "Better.\n", "fixture/input.txt": "Oops.\n"}, "answer": DONE},
                      {"answer": {**DONE, "also": [{"file": "fixture/input.txt", "why": "It had a mistake"}]}})
        self.assertEqual(self.open(id), "to_check")
        turns = self.asked(id, method="turn/start")
        self.assertEqual(len(turns), 3)
        self.assertIn("fixture/input.txt", turns[2]["params"]["input"][0]["text"])
        self.assertEqual(self.manager.show(id)["report"]["also"], {"fixture/input.txt": "It had a mistake"})
        self.assertEqual(self.manager.history("chat-job")[-1]["usage"]["input_tokens"], 3000)

    def test_a_right_that_it_does_not_have_is_refused_and_it_goes_on(self):
        id = self.codex_job()
        self.scenario({**GOOD, "right": True})
        self.assertEqual(self.open(id), "to_check")
        self.assertTrue([row for row in self.asked(id) if row.get("id") == "r1" and "error" in row])

    def test_a_question_goes_to_ben_and_after_his_answer_the_same_chat_goes_on(self):
        id = self.codex_job()
        self.scenario({"answer": {**DONE, "result": "ask", "question": "Red or blue?"}})
        self.assertEqual(self.open(id), "ben")
        self.manager.answer(id, "Blue.")
        self.scenario(GOOD)
        self.assertEqual(self.open(id), "to_check")
        self.assertEqual(self.asked(id, 2, "thread/resume")[0]["params"]["threadId"], NUMBER.format(1))


class ReviewTests(DelegateTest):
    """The five faults that ChatGPT found on January 1, 2027."""

    def posed(self, slug, until, writer):
        """A pose that is made and waits for its check. The id of the pose job, and of the video job when there is one."""
        ids = self.manager.plan([slug], until, writer)["added"]
        pose = next(id for id in ids if self.manager.show(id)["step"] == "pose")
        self.manager.take(writer, pose)
        produce(self.root, self.manager.show(pose), False)
        room_pose(self.root, self.root, slug)
        self.assertEqual(self.manager.hand_in(pose, "done", "pretend", done=["Posed it."]), "to_check")
        return pose, next((id for id in ids if self.manager.show(id)["step"] == "film"), "")

    def test_an_approved_pose_shows_its_video_in_the_list_and_a_chat_can_film_it(self):
        slug = self.slugs[0]
        pose, film = self.posed(slug, "film", "codex")
        self.manager.take("claude", pose)
        self.manager.hand_in(pose, "pass", "pretend", checked="Looked at all.", answers=StepTests.answers(self, slug))
        self.assertEqual(delegate.open_items(self.manager)["ready"], [])
        for body in self.records.bodies():
            self.approval("pose", slug, body)
        self.assertEqual([row["id"] for row in delegate.open_items(self.manager)["ready"]], [film], "Nobody took a job since Ben's yes")
        self.assertEqual(self.state(pose), "done")
        self.scenario({"film": slug, "answer": DONE})
        self.assertEqual(self.open(film), "to_check")
        self.assertIn("also", self.asked(film, method="turn/start")[0]["params"]["outputSchema"]["properties"])

    def test_open_also_looks_first_if_ben_approved_the_pose(self):
        slug = self.slugs[0]
        pose, film = self.posed(slug, "film", "codex")
        self.manager.take("claude", pose)
        self.manager.hand_in(pose, "pass", "pretend", checked="Looked at all.", answers=StepTests.answers(self, slug))
        for body in self.records.bodies():
            self.approval("pose", slug, body)
        self.scenario({"film": slug, "answer": DONE})
        self.assertEqual(self.open(film), "to_check")

    def test_starts_at_the_same_moment_never_pass_the_limit(self):
        ids = [self.codex_job(f"job-{n}", step="app", outputs=[f"fixture/{n}.md"]) for n in range(4)]
        boards, gate = [self.open_manager(max_workers=1) for _ in ids], threading.Barrier(len(ids))
        me = self.stand_in()

        def start(board, id):
            delegate.may_open(board, id)   # every one of them sees a free place
            gate.wait(60)
            try:
                return board.take("codex", id, opened=me)
            except Refused as exc:
                return str(exc)
        with ThreadPoolExecutor(len(ids)) as pool:
            ends = list(pool.map(start, boards, ids))
        self.assertEqual(sum(end in ids for end in ends), 1, ends)
        self.assertEqual(sum("opened chats work already" in end for end in ends), 3, ends)
        self.manager.give_back(next(end for end in ends if end in ids), "Only a test.")

    def test_a_late_look_never_takes_the_job_from_the_next_chat(self):
        id = self.codex_job()
        self.manager.take("codex", id, opened=(4, 1))   # its program is gone
        other, asked = self.open_manager(), []

        def replaced(pid, started):
            """Between the look and the giving back, another chat gets the job."""
            if self.manager.show(id)["attempt"] == 1 and not asked:
                asked.append(pid)
                other.give_back(id, "The first look was faster.")
                other.take("codex", id)
            return False
        with patch.object(workers, "alive", replaced):
            delegate.lost(self.manager)
        job = self.manager.show(id)
        self.assertEqual((job["state"], job["attempt"]), ("working", 2))
        for late in (lambda: self.manager.hand_in(id, "done", "pretend", attempt=1, done=["Late."]),
                     lambda: self.manager.chat_is(id, "x", {}, 1)):
            self.refused("Another chat works", late)

    def test_a_pass_needs_every_file_and_every_picture_and_a_fault_does_not(self):
        slug = self.slugs[0]
        pose, _ = self.posed(slug, "pose", "claude")
        answers = StepTests.answers(self, slug)
        attempt = self.manager.show(pose)["attempt"] + 1
        before = dict(self.manager.show(pose), state="checking", base=self.manager._base(self.manager.show(pose)))
        files, pictures = delegate.needed(self.manager, before)
        self.assertTrue(any(name.endswith("motion.json") for name in files))
        self.assertEqual(sum("/sheets/" in name for name in pictures), len(self.records.bodies()), "One sheet for each moving preview")
        self.assertEqual(sum(name.endswith(".webp") for name in pictures), len(self.records.bodies()))
        whole = {**PASS, "answers": answers, "files_read": files, "pictures_seen": pictures}
        self.scenario({"answer": {**PASS, "answers": answers}}, {"answer": {**whole, "pictures_seen": pictures[1:]}}, {"answer": whole})
        with patch.object(codex_worker, "picture", lambda folder, name, index: folder / "project" / name):   # a pretend picture is no WebP
            self.assertEqual(self.open(pose), "ben")
        turns = [row["params"]["input"] for row in self.asked(pose, attempt, "turn/start")]
        self.assertEqual(sum(item["type"] == "localImage" for item in turns[0]), len(pictures))
        for name in files + pictures:
            self.assertIn(name, turns[1][0]["text"])
        self.assertNotIn(files[0], turns[2][0]["text"])
        self.assertIn(pictures[0], turns[2][0]["text"])

    def test_three_passes_with_empty_lists_never_end_a_check(self):
        id = self.job()
        self.manager.take("claude", id)
        self.made(id)
        self.scenario(*[{"answer": PASS}] * 3)
        self.refused("files_read: " + OUTPUT, self.open, id)
        self.assertEqual(self.state(id), "to_check")


class StartTests(DelegateTest):
    """The second check, January 1, 2027. A start keeps its own number from the first moment to the last, and the list, open and
    take ask the same questions."""

    def next_chat(self, id):
        """Somebody gives the job back and another chat takes it, while the first one is still busy. Once only."""
        other, done = self.open_manager(), []

        def replace():
            if not done:
                done.append(True)
                other.give_back(id, "It took too long.")
                other.take("codex", id)
        return replace

    def belongs_to_the_next(self, id, subject):
        job = self.manager.show(id)
        self.assertEqual((job["state"], job["attempt"], job["chat"]["id"]), ("working", 2, ""), job["reason"])
        self.assertEqual([row["result"] for row in self.manager.history(subject)], ["queued"], "Only the first giving back is saved")

    def test_a_start_that_was_replaced_never_gets_the_number_of_the_next_one(self):
        """At each point between taking and handing in. Nothing of the late chat may reach the job of the next one."""
        points = {"right after taking": (self.manager, "publish"), "before the number of the chat is saved": (self.manager, "tokens"),
                  "right after the number is saved": (self.manager, "chat_is"), "before the question": (delegate, "needed"), "before the hand-in": (delegate, "hand_in"), "during the tests": (self.manager, "_tests"),
                  "before the giving back": (self.manager, "_keep")}
        for name, (place, method) in points.items():
            with self.subTest(name):
                subject = name.replace(" ", "-")   # a new job for the same work would keep the starts of the old one
                id = self.codex_job(subject)
                with self.manager.transaction() as db:   # an older chat of this job goes on, so its tokens are read too
                    self.manager._save(db, self.manager._job(db, id), unfinished=NUMBER.format(7))
                self.scenario(GOOD if method != "_keep" else {"die": True})
                replace, real = self.next_chat(id), getattr(place, method)

                def then(*args, **kwargs):
                    answer = real(*args, **kwargs) if method == "chat_is" else None
                    if self.manager.show(id)["state"] == "working":
                        replace()
                    return answer or real(*args, **kwargs)
                with patch.object(place, method, then):
                    self.refused("ended without a result", self.open, id)
                self.belongs_to_the_next(id, subject)
                self.manager.cancel(id)
                write(self.root / OUTPUT, test_chats.OLD)

    def test_a_late_step_says_so_and_never_does_nothing_in_silence(self):
        id = self.codex_job()
        late = self.manager.claim("codex", id)
        self.manager.give_back(id, "Once more.")
        self.manager.take("codex", id)
        for step in (lambda: self.manager._close(late, "queued", {"usage": {}}), lambda: self.manager.chat_is(id, "x", {}, late["attempt"]),
                     lambda: self.manager.give_back(id, "Late.", attempt=late["attempt"])):
            with self.assertRaises(Refused):
                step()
        self.assertEqual(self.manager.show(id)["attempt"], 2)

    def test_a_late_checker_changes_no_saved_check(self):
        id = self.job()
        self.manager.take("claude", id)
        self.made(id)
        late = self.manager.claim("codex", id)
        self.manager.give_back(id, "Once more.")
        self.manager.take("codex", id)
        with patch.object(self.manager, "_answer_form") as form, patch.object(self.manager, "_save_review") as saved:
            for step in ("pose", "brief"):
                self.refused("changed in the meantime", self.manager._hand_in_check, dict(late, step=step), {
                    "result": "pass", "checked": "Read it.", "fix": [], "ask": []})
        self.assertFalse(form.called or saved.called)

    def test_a_claude_chat_cannot_hand_in_the_job_of_another_claude_chat(self):
        id = self.job()
        os.environ["CLAUDE_CODE_SESSION_ID"] = "the-first"
        self.manager.take("claude", id)
        self.manager.give_back(id, "Gone.")
        os.environ["CLAUDE_CODE_SESSION_ID"] = "the-second"
        self.manager.take("claude", id)
        os.environ["CLAUDE_CODE_SESSION_ID"] = "the-first"
        self.refused("Another chat took", self.made, id)
        os.environ["CLAUDE_CODE_SESSION_ID"] = "the-second"
        self.assertEqual(self.made(id), "to_check")

    def test_a_file_changed_outside_the_job_belongs_to_the_check_in_every_round(self):
        extra = "fixture/extra.md"   # no input and no output of the job
        id = self.job()
        self.manager.take("claude", id)
        write(self.root / extra, "A new page.\n")
        self.made(id, also={extra: "The example needs it."})
        listed = {**PASS, "files_read": [test_chats.GUIDE, INPUT, OUTPUT]}
        self.scenario({"answer": listed}, {"answer": {**PASS, "result": "fix", "fix": ["A word is wrong."]}})
        self.assertEqual(self.open(id), "to_fix")
        self.assertIn(f"files_read: {extra}", self.asked(id, 2, "turn/start")[1]["params"]["input"][0]["text"])

        self.manager.take("claude", id)
        self.made(id, "Best.\n")   # this round did not touch the other file
        self.scenario({"answer": listed, "write": {extra: "Somebody else was here.\n"}}, number=2)
        self.manager.claim("codex", id)
        self.assertIn(extra, self.manager.show(id)["base"], "It still belongs to the job")
        write(self.root / extra, "Somebody changed it during the check.\n")
        self.assertEqual(self.manager.hand_in(id, "pass", "pretend", {extra: "Not me"}, checked="Read all."), "to_check")
        self.assertIn(f"{extra} changed during the check", self.manager.show(id)["reason"])

        self.scenario({"answer": {**listed, "files_read": [test_chats.GUIDE, INPUT, OUTPUT, extra]}}, number=3)
        self.assertEqual(self.open(id), "done")

    def test_the_list_offers_only_what_open_accepts(self):
        """With a full house, with a full day, with a script in work, and with free places."""
        codex = [self.codex_job(f"job-{n}", outputs=[f"fixture/{n}.md"]) for n in range(3)]
        claude = self.job("for-claude", outputs=["fixture/claude.md"])
        me = self.stand_in()

        def same(ready, **settings):
            self.manager = self.open_manager(**settings)
            self.assertEqual([row["id"] for row in delegate.open_items(self.manager)["ready"]], ready)
            for id in [*codex, claude]:
                if id in ready:
                    delegate.may_open(self.manager, id)
                else:
                    with self.assertRaises(Refused):
                        delegate.may_open(self.manager, id)
        same([*codex, claude])
        self.manager.claim("codex", codex[0], opened=me)
        same([claude], max_workers=1)
        self.assertIn("opened chats work already", next(iter(delegate.open_items(self.manager)["waiting"])))
        same([claude])   # a free place, but both would change scripts
        self.manager.give_back(codex[0], "Only a test.")
        same([*codex, claude])
        limits = {"codex": {"stop_at_percent": 70, "jobs_per_day": 2}, "claude": {"stop_at_percent": 85, "jobs_per_day": 2}}
        self.manager = self.open_manager(limits=limits)
        self.scenario(GOOD)
        last = self.codex_job("last-start")
        self.assertEqual(self.open(last), "to_check", "The last start of the day is still a start")
        same([last, claude], limits=limits)

    def test_a_lost_private_list_comes_back_before_the_list_and_before_open(self):
        codex, claude = self.codex_job("one"), self.job("two", outputs=["fixture/two.md"])
        self.manager.publish()
        self.scenario(GOOD)

        def lose():
            (self.root / "_manager/.local/manager.db").unlink()
        lose()
        shown = self.cli("items")
        self.assertIn(f"[{codex}]", shown.stdout, shown.stderr)
        lose()
        shown = self.cli("open", claude)
        self.assertIn(f"Take {claude}.", shown.stdout, shown.stderr)
        lose()
        self.assertEqual(self.open(codex), "to_check")

    def test_open_shows_no_start_for_a_claude_job_that_is_not_free(self):
        id = self.job()
        self.manager.take("claude", id)
        shown = self.cli("open", id)
        self.assertEqual((shown.returncode, shown.stdout), (1, ""))
        self.assertIn(f"{id} is working", shown.stderr)


class FreeTests(DelegateTest):
    """The third check, January 1, 2027. Who lost a job writes nothing any more, loses nothing, and costs nothing."""

    def quiet_at_the_end(self, *turns):
        """Open a chat whose command goes on writing. When its job gets free, nothing may write any more."""
        id, seen, real = self.codex_job(f"job-{len(turns)}-{turns[0].get('status', 'ok')}"), [], self.manager._finish
        size = lambda: (self.root / "fixture/beat.txt").stat().st_size

        def finish(*args, **kwargs):   # every way out of a job goes through here
            before = size()
            time.sleep(0.3)
            seen.append(size() - before)
            return real(*args, **kwargs)
        self.scenario(*turns)
        with patch.object(self.manager, "_finish", finish):
            try:
                self.open(id)
            except Refused:
                pass
        self.assertEqual(seen, [0], "It wrote after its job was free")
        self.manager.cancel(id)
        (self.root / "fixture/beat.txt").unlink()
        write(self.root / OUTPUT, test_chats.OLD)

    def test_the_chat_ends_before_its_job_is_free(self):
        said = {**DONE, "also": [{"file": "fixture/beat.txt", "why": "A log"}]}
        self.quiet_at_the_end({"goes_on": True, "status": "interrupted"})
        self.quiet_at_the_end({**GOOD, "answer": said, "goes_on": True})
        self.quiet_at_the_end({"goes_on": True, "answer": "no"}, {**GOOD, "answer": said, "goes_on": True})

    def test_give_back_and_cancel_by_hand_stop_the_chat_first(self):
        for name in ("give_back", "cancel"):
            id, program, chat = self.codex_job(name), self.stand_in(), self.stand_in()
            attempt = self.manager.claim("codex", id, opened=program)["attempt"]
            self.manager.chat_is(id, NUMBER.format(1), {}, attempt, chat)
            self.refused("hands it in itself", self.manager.hand_in, id, "done", "pretend", done=["Not mine."])
            with patch.object(workers, "stop", side_effect=OSError("The worker did not stop")):
                with self.assertRaises(OSError):
                    getattr(self.manager, name)(*([id, "By hand."] if name == "give_back" else [id]))
            self.assertEqual(self.state(id), "working", "It still writes, so the job is not free")
            alive, save = [], self.manager._save

            def saving(db, job, **changes):
                if changes.get("state") not in (None, "working"):
                    alive.append(workers.alive(*program) or workers.alive(*chat))
                return save(db, job, **changes)
            with patch.object(self.manager, "_save", saving):
                getattr(self.manager, name)(*([id, "By hand."] if name == "give_back" else [id]))
            self.assertEqual(set(alive), {False})
            self.manager.cancel(id)

    def test_nobody_can_take_a_job_away_while_its_official_check_is_saved(self):
        slug, other, ends = self.slugs[0], self.open_manager(), []
        path = output(slug, "brief")
        write(self.root / path, (self.root / path).read_text(encoding="utf-8") + "\nOne more line.\n")
        run(self.root, "git", "add", path)
        id = self.manager.add({**make(self.records, self.root, slug, "brief"), "subject": slug, "step": "brief",
                               "writer": "claude", "reviewer": "codex", "start": "check"})
        self.manager.claim("codex", id)

        def replace():
            try:
                ends.append(other.give_back(id, "It took too long."))
            except Refused as exc:
                ends.append(str(exc))
        late, real = threading.Thread(target=replace), self.manager._save_review

        def saving(*args):
            late.start()
            late.join(1)   # time enough to take the job away, when that is possible
            return real(*args)
        with patch.object(self.manager, "_save_review", saving):
            self.assertEqual(self.manager.hand_in(id, "pass", "pretend", checked="Read it."), "done")
        late.join(30)
        self.assertIn("changed in the meantime", ends[0])
        self.assertEqual((self.state(id), self.records.review(slug, "brief")[0]), ("done", "pass"))

    def test_a_form_check_with_a_fault_stays_the_work_of_this_job(self):
        slug = self.slugs[0]
        pose, _ = ReviewTests.posed(self, slug, "pose", "claude")
        self.manager.claim("codex", pose)
        answers = StepTests.answers(self, slug, [(1, "david")])
        with patch.object(self.manager, "_save_review", return_value="The disk is full"):
            self.refused("The disk is full", self.manager.hand_in, pose, "fix", "pretend", checked="Looked.", fix=["Too wide."], answers=answers)
        self.assertEqual(self.state(pose), "checking")
        self.assertEqual(self.manager.hand_in(pose, "fix", "pretend", checked="Looked.", fix=["Too wide."], answers=answers), "to_fix")

    def test_a_change_outside_the_job_survives_a_question_and_a_stop(self):
        extra = {name: f"fixture/{name}.md" for name in ("asked", "blocked", "by-hand")}
        id = self.codex_job()
        outside = lambda name: {"write": {extra[name]: "New.\n"}, "answer": {
            **DONE, "result": "ask" if name == "asked" else "blocked", "question": "Red or blue?", "findings": ["No such file"],
            "also": [{"file": extra[name], "why": "The example needs it"}]}}
        self.scenario(outside("asked"))
        self.assertEqual(self.open(id), "ben")
        self.manager.answer(id, "Blue.")
        self.scenario(outside("blocked"))
        self.refused("could not go on", self.open, id)
        self.manager.take("codex", id)
        write(self.root / extra["by-hand"], "New.\n")
        shown = self.cli("give-back", id, "--why", "Lunch.", "--also", f"{extra['by-hand']}=The example needs it")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.scenario(GOOD)
        self.assertEqual(self.open(id), "to_check")
        self.assertEqual(set(self.manager.show(id)["report"]["also"]), set(extra.values()))
        self.assertLessEqual(set(extra.values()), set(self.manager.claim("claude", id)["base"]), "The checker has to read them")

    def test_only_a_start_that_works_is_counted(self):
        ids = [self.codex_job(f"job-{n}", step="app", outputs=[f"fixture/{n}.md"]) for n in range(4)]
        self.manager.claim("codex", ids[0], opened=self.stand_in())
        self.assertEqual(self.starts(), 1)
        self.manager = self.open_manager(max_workers=1)
        with patch.object(delegate, "may_open", lambda board, id: "codex"):   # the last place went away after this first look
            self.refused("opened chats work already", self.open, ids[1])
        self.assertEqual(self.starts(), 1, "A refused start costs nothing")

    def test_starts_at_the_same_moment_never_pass_the_limit_of_the_day(self):
        ids = [self.codex_job(f"job-{n}", step="app", outputs=[f"fixture/{n}.md"]) for n in range(4)]
        limits = {"codex": {"stop_at_percent": 70, "jobs_per_day": 2}, "claude": {"stop_at_percent": 85, "jobs_per_day": 2}}
        gate, me = threading.Barrier(len(ids)), self.stand_in()

        def start(id):
            board = self.open_manager(limits=limits, max_workers=9)
            gate.wait(60)
            try:
                return bool(board.claim("codex", id, opened=me))
            except Refused as exc:
                return str(exc)
        with ThreadPoolExecutor(len(ids)) as pool:
            ends = list(pool.map(start, ids))
        self.assertEqual((ends.count(True), self.starts()), (2, 2), ends)
        self.assertEqual(sum("starts for today" in str(end) for end in ends), 2)


class LastTests(DelegateTest):
    """The extra check, January 1, 2027, and one fault that the manager chat found."""

    def test_give_back_and_cancel_never_stop_a_program_that_saves_a_check(self):
        for name in ("give_back", "cancel"):
            with self.subTest(name):
                write(self.root / f"fixture/{name}.md", "Made.\n")
                run(self.root, "git", "add", f"fixture/{name}.md")
                id, program = self.job(name, outputs=[f"fixture/{name}.md"], start="check"), self.stand_in()
                job, other, ends = self.manager.claim("codex", id, opened=program), self.open_manager(), []

                def replace():
                    try:
                        ends.append(getattr(other, name)(*([id, "By hand."] if name == "give_back" else [id])))
                    except Refused as exc:
                        ends.append(str(exc))
                late, alive = threading.Thread(target=replace), []

                def saving(*args):   # the program is in the middle of the official check
                    late.start()
                    late.join(1)
                    alive.append(workers.alive(*program))
                    return ""
                with patch.object(self.manager, "_official", saving):
                    self.manager._hand_in_check(job, {**PASS, "usage": {}, "model": "pretend", "answers": []})
                late.join(30)
                self.assertEqual((alive, self.state(id)), ([True], "done"))
                self.assertIn("changed in the meantime", ends[0])

    def test_no_job_takes_a_file_that_another_job_changed_outside_its_own(self):
        extra = "fixture/extra.md"
        write(self.root / extra, "Old.\n")
        run(self.root, "git", "add", extra)
        run(self.root, "git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "extra")
        first, second = self.job("first"), self.job("second", outputs=[extra])
        self.manager.take("claude", first)
        write(self.root / extra, "New.\n")
        self.made(first, also={extra: "The example needs it."})
        words = f"{first} owns {extra}"
        self.refused(words, self.manager.take, "claude", second)   # the first one waits for its check
        self.manager.claim("codex", first)
        self.refused(words, self.manager.take, "claude", second)
        self.manager.hand_in(first, "fix", "pretend", checked="Read all.", fix=["A word is wrong."])
        self.refused(words, self.manager.take, "claude", second)
        self.manager.take("claude", first)
        self.made(first, "Best.\n")
        self.manager.take("codex", first)
        self.assertEqual(self.manager.hand_in(first, "pass", "pretend", checked="Read all."), "done")
        self.assertEqual(self.manager.take("claude", second), second, "Now it is free")

    def test_no_writer_reads_an_extra_file_before_its_check_but_two_checks_go_on(self):
        extra = "fixture/extra.md"
        write(self.root / extra, "Old.\n")
        write(self.root / "fixture/two.md", "Made.\n")
        run(self.root, "git", "add", extra, "fixture/two.md")
        first = self.job("first")
        reader = self.job("reader", inputs=[INPUT, extra], outputs=["fixture/reader.md"])
        check = self.job("check", inputs=[INPUT, extra], outputs=["fixture/two.md"], start="check")
        words = f"{first} owns {extra}"
        self.manager.take("claude", first)
        write(self.root / extra, "New.\n")
        self.made(first, also={extra: "The example needs it."})
        self.refused(words, self.manager.take, "claude", reader)   # it waits for its check
        self.manager.take("codex", first)
        self.manager.take("codex", check)   # both checks at the same time
        self.manager.hand_in(first, "fix", "pretend", checked="Read all.", fix=["A word is wrong."])
        self.refused(words, self.manager.take, "claude", reader)   # it needs a fix
        self.manager.take("claude", first)
        self.refused(words, self.manager.take, "claude", reader)   # somebody works on it
        self.made(first, "Best.\n")
        self.manager.take("codex", first)
        self.manager.hand_in(first, "pass", "pretend", checked="Read all.")
        self.assertEqual(self.manager.take("claude", reader), reader)

    def test_an_extra_file_is_free_while_ben_looks_and_held_again_after_his_no(self):
        extra = "fixture/extra.md"
        write(self.root / extra, "Old.\n")
        run(self.root, "git", "add", extra)
        first, second = self.job("first", look="Is it good?"), self.job("second", outputs=[extra])
        words, ready = f"{first} owns {extra}", lambda: [row["id"] for row in delegate.open_items(self.manager)["ready"]]
        self.manager.take("claude", first)
        write(self.root / extra, "New.\n")
        self.made(first, also={extra: "The example needs it."})
        self.manager.take("codex", first)
        self.manager.hand_in(first, "ask", "pretend", checked="Read all.", ask=["Red or blue?"])
        self.assertEqual(self.state(first), "ben")
        self.refused(words, self.manager.take, "claude", second)   # a question of the checker is no pass
        self.manager.answer(first, "Blue.")
        self.manager.take("claude", first)
        self.made(first, "Blue.\n")
        self.manager.take("codex", first)
        self.assertEqual(self.manager.hand_in(first, "pass", "pretend", checked="Read all."), "ben")
        self.assertEqual(ready(), [second], "Ben only has to look")
        self.manager.answer(first, "The arm looks strange.", False)
        self.refused(words, self.manager.take, "claude", second)
        self.assertEqual(ready(), [first])

    def test_a_repair_only_in_an_extra_file_counts(self):
        older, newer = "fixture/older.md", "fixture/newer.md"
        id = self.job()
        self.manager.take("claude", id)
        write(self.root / older, "New.\n")
        self.made(id, also={older: "The example needs it."})
        for name in (older, newer):   # declared in an earlier round, and for the first time
            self.manager.take("codex", id)
            self.manager.hand_in(id, "fix", "pretend", checked="Read all.", fix=[f"{name} is wrong."])
            self.manager.take("claude", id)
            repair = lambda: self.manager.hand_in(id, "done", "pretend", {name: "The fault was there."}, done=["Repaired it."])
            self.refused("None of the files", repair)   # only to say it is no repair
            write(self.root / name, f"Repaired {name}.\n")
            self.assertEqual(repair(), "to_check")
        self.assertEqual(set(self.manager.show(id)["report"]["also"]), {older, newer})

    def test_the_card_says_why_the_last_chat_stopped_also_after_taking(self):
        id, words = self.job(), "**What happened last:** Given back: The file was too long"
        private = str(self.root / "secret.txt")

        def stops(ai):
            self.manager.take(ai, id)
            self.manager.give_back(id, f"The file was too long. See {private}")
            self.assertIn(words, self.manager.card(id))
            self.manager.take(ai, id)
            card = (self.root / f"_manager/jobs/{id}.md").read_text(encoding="utf-8")   # a chat takes the job first, and then reads
            self.assertIn(words, card)
            self.assertNotIn(private, card)
        stops("claude")
        self.made(id)
        self.assertNotIn("What happened last", self.manager.card(id), "Finished work has no old reason")
        stops("codex")
        self.manager.hand_in(id, "fix", "pretend", checked="Read all.", fix=["A word is wrong."])
        self.assertNotIn("What happened last", self.manager.card(id), "The fault stands there already")
        stops("claude")

    def test_after_three_crashes_in_a_row_there_is_no_fourth_start(self):
        def gone(id):   # the program that opened the chat is gone, as after a restart of the computer
            self.manager.take("codex", id, opened=(4, 1))
            delegate.lost(self.manager)

        def dies(id):
            self.scenario({"die": True})
            self.refused("ended without a result", self.open, id)

        def by_hand(id):
            self.manager.take("codex", id, opened=(4, 1))
            self.manager.give_back(id, "It is gone.")
        for name, crashes in {"gone": [gone] * 3, "dies": [dies] * 3, "mixed": [gone, dies, by_hand]}.items():
            with self.subTest(name):
                id = self.codex_job(name)
                for crash in crashes:
                    self.assertEqual(self.state(id), "queued")
                    crash(id)
                self.assertEqual(self.state(id), "stuck")
                self.assertIn("3 times in a row", self.manager.show(id)["reason"])
                self.scenario(GOOD)
                before = self.starts()
                self.refused("3 times in a row", self.open, id)
                self.assertEqual(self.starts(), before)
                self.assertIn(id, [row["id"] for row in delegate.open_items(self.manager)["ben"]], "Ben sees it")
                self.manager.retry(id)
                self.assertEqual(self.open(id), "to_check")
                self.manager.cancel(id)
                write(self.root / OUTPUT, test_chats.OLD)

    def test_a_full_plan_or_a_blocked_chat_is_no_crash(self):
        id = self.codex_job()
        for turn in ({"status": "failed", "error": {"message": "usage limit reached"}}, {"answer": {**DONE, "result": "blocked", "findings": ["No file"]}}) * 2:
            self.scenario(turn)
            self.refused("ended without a result", self.open, id)
        self.assertEqual((self.state(id), self.manager.show(id)["failures"]), ("queued", 0))

    def test_a_change_that_nobody_explained_goes_to_the_next_check_after_a_crash(self):
        extra, other = "fixture/extra.md", "fixture/other.md"
        id, beside = self.codex_job(), self.job("beside", outputs=[other])
        self.manager.take("claude", beside)
        self.manager.take("codex", id, opened=(4, 1))
        write(self.root / extra, "New.\n")
        write(self.root / other, "The work of another chat.\n")
        write(self.root / OUTPUT, "Half.\n")
        delegate.lost(self.manager)
        self.assertEqual(list(self.manager.show(id)["report"]["also"]), [extra])
        self.assertIn(extra, self.manager.card(id), "The next writer sees it")
        self.scenario(GOOD)
        self.assertEqual(self.open(id), "to_check")
        self.assertIn(extra, self.manager.card(id))
        self.assertIn(extra, self.manager.claim("claude", id)["base"], "The checker has to read it")

    def test_two_tests_of_the_sandbox_never_run_at_the_same_moment(self):
        inside, most, tests = [], [], []

        def test(binary):
            inside.append(1)
            most.append(len(inside))
            time.sleep(0.5)
            inside.pop()
            tests.append(binary)
            return binary != "bad"
        with patch.object(codex_worker, "_sandbox_ok", test), ThreadPoolExecutor(3) as pool:
            ends = list(pool.map(SANDBOX_OK, ["good", "bad", "good"]))
        self.assertEqual((ends, max(most), len(tests)), ([True, False, True], 1, 3), "Each start has its own test, and a bad one stays bad")


class StopTests(DelegateTest):
    def free_again(self, id, words):
        job = self.manager.show(id)
        self.assertEqual((job["state"], job["chat"], job["pid"]), ("queued", None, None))
        self.assertIn(words, job["reason"])

    def test_a_chat_that_stops_gives_its_job_back_and_goes_on_later(self):
        id = self.codex_job()
        self.scenario({"die": True})
        self.refused("ended without a result", self.open, id)
        self.free_again(id, "The Codex program stopped")
        self.scenario(GOOD)
        self.assertEqual(self.open(id), "to_check")
        self.assertTrue(self.asked(id, 2, "thread/resume"))
        self.assertEqual(self.manager.show(id)["unfinished"], "", "The next correction gets a fresh chat")

    def test_an_old_chat_that_is_gone_makes_room_for_a_new_one(self):
        id = self.codex_job()
        self.scenario({"die": True})
        self.refused("ended", self.open, id)
        self.scenario(GOOD, forgot=True, number=2)
        self.assertEqual(self.open(id), "to_check")
        self.assertEqual(self.manager.history("chat-job")[-1]["chat"], NUMBER.format(2))

    def test_every_other_end_gives_the_job_back_with_the_reason(self):
        ends = {"The ChatGPT plan is used up": {"status": "failed", "error": {"message": "usage limit reached"}},
                "It could not go on: No such file": {"answer": {**DONE, "result": "blocked", "findings": ["No such file"]}},
                "Codex did not finish": {"status": "interrupted"}}
        for number, (words, turn) in enumerate(ends.items()):
            id = self.codex_job(f"end-{number}")
            self.scenario(turn)
            self.refused(words, self.open, id)
            self.free_again(id, words)
            self.manager.cancel(id)

    def test_after_three_answers_that_do_not_fit_the_job_is_free_again(self):
        id = self.codex_job()
        self.scenario(*[{"answer": "no"}] * 3)
        self.refused("could not take the work", self.open, id)
        self.free_again(id, "not the JSON")

    def test_the_time_ends_a_chat_that_hangs(self):
        id = self.codex_job()
        self.manager = self.open_manager(chat_minutes={"write": 0.03, "check": 0.03})
        self.scenario({"wait": True})
        self.refused("The time is over", self.open, id)
        self.free_again(id, "The time is over")

    def test_when_the_program_that_opened_it_is_gone_the_next_look_frees_the_job(self):
        id = self.codex_job()
        child = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
        self.manager.take("codex", id, opened=(child.pid, workers.process_started(child.pid)))
        delegate.lost(self.manager)
        self.assertEqual(self.state(id), "working")
        child.communicate(b"\n")
        self.assertEqual([row["id"] for row in delegate.open_items(self.manager)["ready"]], [id])
        self.assertIn("stopped in the middle", self.manager.show(id)["reason"])

    def test_cancel_stops_the_program_that_opened_the_chat(self):
        id = self.codex_job()
        child = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
        self.addCleanup(child.stdin.close)
        self.manager.take("codex", id, opened=(child.pid, workers.process_started(child.pid)))
        self.manager.cancel(id)
        self.assertEqual(self.state(id), "cancelled")
        self.assertIsNotNone(child.wait(5))

    def test_a_job_that_may_not_start_costs_nothing(self):
        self.scenario(GOOD)
        self.refused("is for Claude now", self.open, self.job("one"))
        first = self.codex_job("two", outputs=["fixture/two.md"])
        self.refused(f"Job {first} is not done yet", self.open, self.codex_job("three", outputs=["fixture/three.md"], needs=[first]))
        self.assertEqual(self.starts(), 0)
        with patch.object(codex_worker, "plan", lambda limit: (None, {"reason": "Codex reached the plan limit"})):
            self.refused("plan limit", self.open, first)
        self.assertEqual(self.state(first), "queued")


class ListTests(DelegateTest):
    def test_ben_sees_numbers_for_what_can_start_and_the_rest_apart(self):
        ready = self.codex_job("one", title="Repair the squat")
        self.job("two", title="Film the squat", outputs=["fixture/two.md"], needs=[ready])
        asks = self.job("three", title="Pick a colour", outputs=["fixture/three.md"], start="ask", question="Red or blue?")
        items = delegate.open_items(self.manager)
        self.assertEqual([(row["number"], row["id"], row["ai"], row["opens"]) for row in items["ready"]], [(1, ready, "codex", ["Film the squat"])])
        self.assertEqual([(row["id"], row["what"]) for row in items["ben"]], [(asks, "Red or blue?")])
        self.assertEqual(items["waiting"], {"“Repair the squat” is not done yet": 1})
        shown = self.cli("items")
        self.assertIn("1. Repair the squat. ChatGPT makes it. Then this can go on: Film the squat.", shown.stdout, shown.stderr)

    def test_a_claude_job_tells_the_manager_chat_what_to_open(self):
        id = self.job()
        shown = self.cli("open", id)
        about = json.loads(shown.stdout.split("\n", 1)[1])
        self.assertEqual(about["prompt"], f"Take {id}. Follow _manager/job-card.md.")
        self.assertEqual((about["context"], about["use_worktree"]), ("fresh", False))
        self.assertGreaterEqual(len(about["background"]), 80)
        self.assertLess(len(about["title"]), 60)
        self.assertEqual(self.state(id), "queued", "The new chat takes the job itself")


class UsageTests(DelegateTest):
    CHAT = "53582504-03ee-4d8b-91db-6b66867a60b9"

    def setUp(self):
        super().setUp()
        self.manager.home = self.root.parent / "home"
        self.file = self.manager.home / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.root.resolve())) / f"{self.CHAT}.jsonl"
        self.file.parent.mkdir(parents=True)

    def words(self, id, new, again, out):
        with self.file.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"type": "assistant", "sessionId": self.CHAT, "timestamp": "2027-01-01T12:00:00Z", "message": {
                "id": id, "usage": {"input_tokens": new, "cache_read_input_tokens": again, "output_tokens": out}}}) + "\n")

    def test_a_claude_chat_writes_its_number_and_only_the_tokens_of_this_job(self):
        id = self.job()
        self.words("m1", 500, 0, 10)
        os.environ["CLAUDE_CODE_SESSION_ID"] = self.CHAT
        self.manager.take("claude", id)
        self.words("m2", 100, 900, 7)
        self.words("m2", 100, 900, 20)   # the same answer, longer
        self.made(id)
        report = self.manager.history("chat-job")[-1]
        self.assertEqual(report["chat"], self.CHAT)
        self.assertEqual(report["usage"], {"input_tokens": 1000, "cached_input_tokens": 900, "output_tokens": 20})
        day = usage.report(self.manager)["days"][0]["claude"]
        self.assertEqual((day["new"], day["again"], day["out"]), (600, 900, 30), "The chat counts once, not again through its report")

    def test_a_claude_chat_that_takes_a_codex_job_by_hand_is_not_called_a_codex_chat(self):
        os.environ["CLAUDE_CODE_SESSION_ID"] = self.CHAT
        id = self.codex_job()
        self.manager.take("codex", id)
        self.made(id)
        report = self.manager.history("chat-job")[-1]
        self.assertEqual((report.get("chat"), report["usage"]), (None, {}))


GROUPS = {case.__name__: case for case in (OpenTests, ReviewTests, StartTests, FreeTests, LastTests, StopTests, ListTests, UsageTests)}


def main(names):
    """Each group runs in a process of its own, because the tests change things that a whole process shares."""
    if names:
        return test_chats.main([GROUPS[name] for name in names], together=1)
    with ThreadPoolExecutor(len(GROUPS)) as pool:
        ends = list(pool.map(lambda name: subprocess.run([sys.executable, "-B", __file__, name], capture_output=True, text=True,
                                                         encoding="utf-8", errors="replace"), GROUPS))
    for end in ends:
        print(end.stdout + end.stderr, end="")
    return int(any(end.returncode for end in ends))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
