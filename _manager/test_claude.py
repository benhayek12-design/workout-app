"""Fake Claude Code only. No model, account or network."""
import io
import json
import os
import subprocess
import sys
import time
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import claude_worker as adapter
import codex_worker
import manager
import pretend
import test_codex
import workers
from core import Manager

REAL_PROGRAM = adapter.program
REAL_AGE = adapter.reading_age
FAKE = r'''
import base64, json, os, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path
mode = sys.argv[1]
args = sys.argv[2:]
private = "private@example.invalid"
assert os.environ["DISABLE_AUTOUPDATER"] == "1"
# With this setting the real program repeats an old plan reading.
assert os.environ.get("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC") == (None if args[-1] == "/usage" else "1")
assert not any(k in os.environ for k in ("FAKE_PASSWORD", "ANTHROPIC_API_KEY", "CLAUDE_CONFIG_DIR",
    "ANTHROPIC_BASE_URL", "CLAUDE_CODE_OAUTH_TOKEN", "OPENAI_API_KEY", "PYTHONPATH"))
def send(**data):
    print(json.dumps(data), flush=True)
if args == ["auth", "status"]:
    send(loggedIn=mode != "out", authMethod="apiKey" if mode == "key" else "claude.ai",
         apiProvider="other" if mode == "other" else "firstParty", subscriptionType="pro",
         email=private, organization=private)
    sys.exit()
assert args[0] == "-p"
options = ["--restricted", "--safe-mode", "--setting-sources", "", "--strict-mcp-config"]
if args[-1] == "/usage":
    assert args == ["-p", *options, "--tools", "", "--permission-mode", "dontAsk",
                    "--no-session-persistence", "--no-chrome", "--output-format", "json", "/usage"]
    assert mode not in ("out", "key", "other")
    tomorrow = datetime.now() + timedelta(days=1)
    text = "You are currently using your subscription to power your Claude Code usage\n\n"
    if mode == "no-plan":
        text = ""
    text += "Current session: 6% used"
    if mode not in ("no-reset", "full-no-reset", "overage", "rejected"):
        text += tomorrow.strftime(" · 25m of 5h · resets %b %d, 3:50am (America/Toronto)")
    if mode.startswith("full"):
        text = text.replace("6%", "85%")
    if mode != "no-week":
        text += tomorrow.strftime("\nCurrent week (all models): 69%% used · resets %b %d, %Y, 8am (America/Toronto)")
    if mode in ("model-full", "missing", "range"):
        text += "\nCurrent week (Opus): " + {"model-full":"99%", "missing":"", "range":"101%"}[mode] + " used"
    send(local_command="usage", is_error=False, result=text+"\n"+private)
    sys.exit()
assert args[:-1] == ["-p", "--model", "test-model", "--effort", "high", *options,
    "--tools", "Read,Glob,Grep", "--permission-mode", "dontAsk", "--permission-prompts", "none",
    "--no-session-persistence", "--no-chrome", "--disable-slash-commands", "--settings",
    '{"permissions":{"blockReadsOutsideWorkingDirectories":true}}', "--max-budget-usd", "5",
    "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--json-schema"]
fields = json.loads(args[-1])["required"]
check = "checked" in fields
assert check != ("files" in fields)
assert Path.cwd().name == "project"
task = json.loads(input())
assert not sys.stdin.read() and task["type"] == "user" and task["message"]["role"] == "user"
*images, text = task["message"]["content"]
assert text["type"] == "text" and "Return only this JSON" in text["text"]
assert ("You have no tool to write" in text["text"]) != check
assert len(images) == check
for image in images:
    assert image["type"] == "image" and image["source"]["media_type"] == "image/png"
    assert image["source"]["type"] == "base64" and base64.b64decode(image["source"]["data"]) == Path("sample.png").read_bytes()
init = dict(tools=["Read","Glob","Grep","StructuredOutput"], mcp_servers=[], apiKeySource="none",
            permissionMode="dontAsk", model="test-model")
init.update({"tool":dict(tools=init["tools"]+["Bash"]), "mcp":dict(mcp_servers=[private]),
             "api":dict(apiKeySource="env"), "model":dict(model="other"),
             "mode":dict(permissionMode="bypassPermissions")}.get(mode, {}))
if mode == "early":
    send(type="assistant", message={"content":[]})
send(type="system", subtype="init", **init)
send(type="system", subtype="api_retry", message=private)
send(type="rate_limit_event", rate_limit_info=dict(isUsingOverage=mode=="overage",
     status="rejected" if mode=="rejected" else "allowed", overageStatus="rejected"))
if mode == "hang":
    child = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(60)"])
    Path("pid").write_text(str(child.pid))
    time.sleep(60)
def answer(result):
    usage = dict(input_tokens=4, cache_creation_input_tokens=6214, cache_read_input_tokens=5574,
                 output_tokens=673, output_tokens_details={"thinking_tokens":0}, private=private)
    send(type="result", subtype="success", is_error=mode in ("error", "late-limit"), usage=usage,
         result="You've hit your limit" if mode=="late-limit" else private,
         structured_output=None if mode=="invalid" else result)
if not check:
    good = dict(path="out.md", text="new")
    result = json.loads(Path(__file__).with_suffix(".json").read_text())["write"]
    result["files"] = {"ask": [], "two": [good, dict(path="notes/more-1.md", text="more")], "twice": [good, dict(good, path="OUT.md")],
                       "up": [good, dict(path="../out.md", text="new")], "elsewhere": [good, dict(path="other.md", text="new")],
                       "script": [dict(path="notes/run.py", text="new")], "drive": [dict(path="C:/out.md", text="new")],
                       "hidden": [dict(path="notes/.env.md", text="new")], "zero": [dict(path="out.md", text="a\0b")],
                       "number": [dict(path="out.md", text=7)], "none": None}.get(mode, [good])
    if mode == "lost":
        del result["files"]
    if mode == "ask":
        result.update(result="ask", question="Which one?")
    answer(result)
    sys.exit()
file = next(Path.cwd().glob("*.md"))
path = Path.cwd().as_posix() + "\\" + file.name.upper()
def read(id, name, tool="Read", error=False):
    call = dict(type="tool_use", id=id, name=tool, input={"file_path": name})
    send(type="assistant", message=dict(content=[call]))
    reply = dict(type="tool_result", tool_use_id=id, content={"empty-read":" ", "empty-part":[{"type":"text","text":""}, {"type":"text"}]}.get(mode, private), is_error=error)
    send(type="user", message=dict(content=[reply]))
read("outside", "../prompt.md")
read("search", path, "Grep")
if mode != "unread":
    read("inside", path, error=mode=="failed-read")
if mode == "edit":
    file.write_text("changed")
result = json.loads(Path(__file__).with_suffix(".json").read_text())["check"]
result.update(files_read=[file.name, "../prompt.md", "fake.md"], pictures_seen=["sample.png","fake.png"])
if mode == "unseen":
    result["pictures_seen"] = []
if mode == "bad-list":
    result["pictures_seen"] = "sample.png"
answer(result)
'''


class ClaudeTests(test_codex.WorkerTests):
    ai = "claude"
    script_text = FAKE

    def setUp(self):
        super().setUp()
        self.age = self.enterContext(patch.object(adapter, "reading_age", return_value=5))

    def check(self, **changes):
        return self.add(check=True, writer="codex", reviewer="claude", **changes)

    def test_clean_arguments_pictures_reads_and_token_counts(self):
        job = self.check()
        keys = ["FAKE_PASSWORD", "ANTHROPIC_API_KEY", "CLAUDE_CONFIG_DIR", "ANTHROPIC_BASE_URL",
                "CLAUDE_CODE_OAUTH_TOKEN", "OPENAI_API_KEY", "PYTHONPATH"]
        with patch.dict(os.environ, dict.fromkeys(keys, "private@example.invalid")):
            self.m.run()
        row = self.m.show(job)
        self.assertEqual(row["state"], "done", row)
        self.proof.assert_not_called()
        result = json.loads((Path(row["folder"]) / "result.json").read_bytes())
        self.assertEqual(result["files_read"], ["out.md"])
        self.assertEqual(result["pictures_seen"], ["sample.png"])
        self.assertEqual(row["usage"], {"input_tokens": 11792, "cached_input_tokens": 5574,
                                        "output_tokens": 673, "reasoning_output_tokens": 0})
        self.assertEqual(adapter.counts({"input_tokens": 3, "output_tokens": 2}),
                         {"input_tokens": 3, "cached_input_tokens": 0, "output_tokens": 2})
        self.assertNotIn("windows", str(self.m.status()))
        for file in (self.root / "_manager").rglob("*"):
            if file.is_file():
                self.assertNotIn(b"private@", file.read_bytes(), file)

    def test_plan_and_reset_times(self):
        tomorrow = datetime.now() + timedelta(days=1)
        binary, plan = adapter.plan(85)
        self.assertEqual(binary, self.fake())
        self.assertEqual(plan, {"reason": "", "windows": [
            [6, int(tomorrow.replace(hour=3, minute=50, second=0).timestamp())],
            [69, int(tomorrow.replace(hour=8, minute=0, second=0).timestamp())]]})
        self.mode = "no-reset"
        _, plan = adapter.plan(85)
        self.assertEqual(plan["reason"], "")
        self.assertEqual(plan["windows"][0], [6, None])
        for self.mode in ("full", "full-no-reset", "model-full"):
            _, plan = adapter.plan(85)
            self.assertIn("plan limit", plan["reason"])
            if self.mode == "full":
                self.assertEqual(plan["until"], plan["windows"][0][1])
            else:
                self.assertAlmostEqual(plan["until"] - time.time(), 1800, delta=5)

    def test_plan_refusals_keep_account_and_statistics_private(self):
        for self.mode in ("out", "key", "other", "no-plan", "missing", "no-week", "range"):
            with self.subTest(mode=self.mode):
                _, plan = adapter.plan(85)
                self.assertIn("Claude", plan["reason"])
                self.assertNotIn("private", str(plan))
                if self.mode in ("out", "key", "other"):
                    self.assertIn("sign-in", plan["reason"])

    def test_a_busy_computer_is_no_bad_answer(self):
        job = self.check()
        slow = subprocess.TimeoutExpired("claude", adapter.common.PATIENCE)
        for name in ("program", "query"):
            with self.subTest(name), patch.object(adapter, name, side_effect=slow):
                self.m.run()
                self.assertIn("too busy", self.m.why_not(job))
                self.assertEqual(self.m.show(job)["attempt"], 0, "Nothing starts before the check has an answer")
            with self.m.transaction() as db:
                self.m._set_meta(db, "claude_plan", {})

    def test_an_old_reading_never_starts_a_job(self):
        job = self.check()
        for age in (adapter.MAX_READING_AGE, -3600):
            self.age.return_value = age
            self.m.run()
            self.assertIn("old plan reading", self.m.why_not(job))
            self.assertEqual(self.m.show(job)["attempt"], 0)
            plan = self.m.status(private=True)["claude"]
            self.assertAlmostEqual(plan["until"] - time.time(), 300, delta=5)
            self.assertEqual(plan["started_today"], 0)
            with self.m.transaction() as db:
                self.m._set_meta(db, "claude_plan", {})
        # The saved reading can become fresh during a question. Only the next answer counts then.
        ask, asked = adapter.query, []

        def query(binary, args, *extra):
            reply = ask(binary, args, *extra)
            if args[-1] == "/usage":
                asked.append(self.age.return_value)
                self.age.return_value = 5
            return reply

        self.age.return_value = 9999
        with patch.object(adapter, "query", query):
            self.assertEqual(adapter.plan(85)[1]["reason"], "")
            self.assertEqual(asked, [9999, 5])
            self.assertEqual(adapter.plan(85)[1]["reason"], "")
            self.assertEqual(asked, [9999, 5, 5])
        self.age.side_effect = ValueError("private@example.invalid")
        _, plan = adapter.plan(85)
        self.assertEqual(plan, {"reason": "Could not read the Claude sign-in or plan usage"})
        with patch.dict(os.environ, USERPROFILE=str(self.root)):
            (self.root / ".claude.json").write_text(json.dumps(
                {"cachedUsageUtilization": {"fetchedAtMs": (time.time() - 90) * 1000}}))
            self.assertAlmostEqual(REAL_AGE(), 90, delta=5)
            (self.root / ".claude.json").write_text("{}")
            self.assertGreater(REAL_AGE(), adapter.MAX_READING_AGE)

    def test_bad_signature_and_exact_path(self):
        self.program.side_effect = REAL_PROGRAM
        with patch.object(codex_worker, "pinned") as pin, patch.object(codex_worker, "signed", return_value=False) as signed, \
                patch.object(codex_worker, "launch") as launch:
            binary, plan = adapter.plan(85)
            self.assertIsNone(binary)
            self.assertIn("signature", plan["reason"])
            exe = Path(os.environ["LOCALAPPDATA"]) / ("Microsoft/WinGet/Packages/"
                "Anthropic.ClaudeCode_Microsoft.Winget.Source_8wekyb3d8bbwe/claude.exe")
            pin.assert_called_once_with(exe)
            signed.assert_called_once_with(exe, pin.return_value.__enter__.return_value, ("Anthropic, PBC",))
            launch.assert_not_called()

    def test_bad_init_or_early_answer_stops_at_once(self):
        self.m.settings["max_failures"] = 3
        job = self.check()
        for self.mode in ("tool", "mcp", "api", "model", "mode", "early"):
            with self.subTest(mode=self.mode):
                self.m.run()
                row = self.m.show(job)
                self.assertEqual((row["state"], row["failures"]), ("stuck", 0))
                self.assertEqual(row["reason"], adapter.PROBLEMS["sandbox"])
                self.assertEqual((Path(row["folder"]) / "problem").read_text(), "sandbox")
                self.m.retry(job)

    def test_read_proof_edit_and_invalid_results(self):
        self.m.settings["max_starts"] = 99  # one job for many examples
        job = self.check()
        for self.mode, reason in (("unread", "read or see out.md"), ("failed-read", "read or see out.md"),
                                  ("empty-read", "read or see out.md"), ("empty-part", "read or see out.md"),
                                  ("unseen", "read or see sample.png"), ("edit", "checker changed out.md"),
                                  ("invalid", adapter.PROBLEMS["invalid"]), ("bad-list", adapter.PROBLEMS["invalid"]),
                                  ("error", adapter.PROBLEMS["failed"])):
            with self.subTest(mode=self.mode):
                self.m.run()
                row = self.m.show(job)
                self.assertEqual(row["state"], "stuck")
                self.assertIn(reason, row["reason"])
                self.assertEqual((self.root / "out.md").read_text(), "old")
                self.m.retry(job)

    def test_overage_and_rejection_wait_across_restarts(self):
        job = self.check()
        for self.mode in ("overage", "rejected"):
            self.m.run()
            self.m = Manager(self.root, settings=self.settings)
            self.m.run()
            row = self.m.show(job)
            self.assertEqual((row["state"], row["failures"]), ("to_check", 0))
            self.assertIn("Claude reported", self.m.why_not(job))
            plan = self.m.status(private=True)["claude"]
            self.assertAlmostEqual(plan["until"] - time.time(), 1800, delta=5)
            self.assertFalse(self.m.history("test"))
            with self.m.transaction() as db:
                self.m._set_meta(db, "claude_plan", dict(plan, until=0))
        self.assertEqual(self.program.call_count, 2)

    def test_limit_only_in_the_last_message_costs_one_try_and_then_waits(self):
        self.m.settings["max_failures"] = 3
        job = self.check()
        self.mode = "late-limit"
        self.m.tick()
        self.mode = "full"
        self.m.run()
        row = self.m.show(job)
        self.assertEqual((row["state"], row["failures"], row["attempt"]), ("to_check", 1, 1), row)
        self.assertIn("plan limit", self.m.why_not(job))
        self.assertNotIn("private@", str(row))

    def write(self, **changes):
        return self.add(writer="claude", reviewer="codex", **changes)

    def test_claude_returns_its_files_and_the_wrapper_writes_them(self):
        job = self.write()
        self.m.run()
        row = self.m.show(job)
        self.assertEqual(row["state"], "to_check", row)
        self.assertEqual(self.m.why_not(job), "Codex is not connected yet")
        self.assertEqual((self.root / "out.md").read_bytes(), b"new")
        self.assertEqual(row["writer_model"], "test-model")
        self.assertNotIn("files", json.loads((Path(row["folder"]) / "result.json").read_bytes()))
        self.assertEqual(self.m.status(private=True)["claude"]["started_today"], 1)

    def test_a_job_with_a_folder_can_get_several_files(self):
        self.mode = "two"
        job = self.write(outputs=["out.md", "notes/"])
        self.m.run()
        self.assertEqual(self.m.show(job)["state"], "to_check", self.m.show(job))
        self.assertEqual((self.root / "notes/more-1.md").read_bytes(), b"more")

    def test_a_question_of_claude_needs_no_file(self):
        self.mode = "ask"
        job = self.write()
        self.m.run()
        row = self.m.show(job)
        self.assertEqual((row["state"], row["question"]), ("ben", "Which one?"))
        self.assertFalse((self.root / "out.md").exists())

    def test_the_wrapper_never_writes_a_file_outside_the_job(self):
        self.m.settings["max_starts"] = 99  # one job for many examples
        job = self.write(outputs=["out.md", "notes/"])
        for self.mode in ("twice", "up", "elsewhere", "script", "drive", "hidden", "zero", "number", "none", "lost"):
            with self.subTest(mode=self.mode):
                self.m.run()
                row = self.m.show(job)
                self.assertEqual((row["state"], row["reason"]), ("stuck", adapter.PROBLEMS["invalid"]))
                self.assertFalse((self.root / "out.md").exists())
                self.assertEqual([p.name for p in Path(row["folder"]).rglob("*") if p.is_file() and p.suffix in (".md", ".py")], ["prompt.md"])
                self.m.retry(job)

    def test_claude_writes_then_codex_checks_the_same_job(self):
        self.connect_codex()
        (self.root / "sample.png").write_bytes(pretend.PNG)
        self.mode = "ok"
        job = self.write(inputs=["sample.png"])
        self.m.run()
        self.assertEqual(self.m.show(job)["state"], "done", self.m.show(job))
        self.assertEqual([(row["ai"], row["role"]) for row in self.m.history("test")], [("claude", "write"), ("codex", "check")])

    def test_it_waits_for_the_plan_to_reset_and_goes_on_alone(self):
        self.m.settings["look_again_seconds"] = 0.05
        self.mode = "full"
        job = self.write()
        hope, seen = self.m._hope, []

        def reset():  # in real life the clock does this
            seen.append(self.m.why_not(job))
            self.mode = "ok"
            with self.m.transaction() as db:
                self.m._set_meta(db, "claude_plan", dict(self.m._meta(db, "claude_plan"), until=0))
            return hope()
        with patch.object(self.m, "_hope", reset):
            self.m.run(keep=True)
        self.assertIn("Claude reached the plan limit", seen[0])
        self.assertEqual(self.m.show(job)["state"], "to_check", self.m.show(job))

    def connect_codex(self):
        script = self.script.with_name("codex.py")
        script.write_text(test_codex.FAKE)
        script.with_suffix(".json").write_bytes(self.script.with_suffix(".json").read_bytes())
        self.m.settings["workers"]["codex"] = dict(self.m.settings["workers"]["claude"])
        self.enterContext(patch.object(codex_worker, "program", return_value=(
            [sys.executable, "-I", "-S", str(script), "ok"], codex_worker.digest(sys.executable))))

    def test_codex_writes_then_claude_checks_the_same_job(self):
        self.connect_codex()
        (self.root / "sample.png").write_bytes(pretend.PNG)
        job = self.add(inputs=["sample.png"])
        self.m.run()
        self.assertEqual(self.m.show(job)["state"], "done", self.m.show(job))
        self.assertEqual([(row["ai"], row["role"]) for row in self.m.history("test")],
                         [("codex", "write"), ("claude", "check")])

    def both(self):
        self.connect_codex()
        (self.root / "other.md").write_text("old")
        claude = self.check(outputs=["other.md"])
        codex = self.m.add(dict(subject="second", step="app", goal="Example", done_when="Ready", stop_when="Stop",
                                inputs=["sample.png"], outputs=["out.md"], start="check", writer="claude", reviewer="codex"))
        return claude, codex

    def test_blocked_claude_does_not_stop_codex(self):
        self.mode = "full-no-reset"
        claude, codex = self.both()
        self.m.run()
        self.assertIn("Claude reached", self.m.why_not(claude))
        self.assertEqual(self.m.show(codex)["state"], "done")
        status = self.m.status(private=True)
        self.assertEqual(status["claude"]["started_today"], 0)
        self.assertEqual(status["codex"]["started_today"], 1)
        with redirect_stdout(io.StringIO()) as out:
            manager.print_status(status)
        for name in ("Claude", "Codex"):
            self.assertIn(f"Last {name} reading", out.getvalue())

    def test_daily_limits_are_separate(self):
        claude, codex = self.both()
        for limits in self.m.settings["limits"].values():
            limits["jobs_per_day"] = 1
        self.m.settings["max_workers"] = 1
        self.m.run()
        for job in (claude, codex):
            self.assertEqual(self.m.show(job)["state"], "done")
        for ai in ("codex", "claude"):
            self.assertEqual(self.m.status(private=True)[ai]["started_today"], 1)

    def test_killing_wrapper_stops_children(self):
        self.mode = "hang"
        job = self.check()
        self.m.tick()
        child = self.child(job, "checking")
        self.m.cancel(job)
        test_codex.wait_for(lambda: not workers.alive(*child))

    def test_deadline_stops_children_without_manager(self):
        self.mode = "hang"
        self.m.settings["max_minutes"]["check"] = 0.06
        job = self.check()
        self.m.tick()
        child = self.child(job, "checking")
        test_codex.wait_for(lambda: not workers.alive(*child))
        self.m.run()
        self.assertIn("time", self.m.show(job)["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
