"""No model calls. Only the final sandbox test uses the installed CLI."""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import codex_worker as adapter
import manager
import pretend
import workers
from core import Manager, Refused, RESULTS

HERE = Path(__file__).resolve().parent
FAKE = r'''
import json, os, subprocess, sys, time
from pathlib import Path
mode = sys.argv[1]
args = sys.argv[2:]
assert not any(k in os.environ for k in ["FAKE_PASSWORD", "OPENAI_API_KEY", "EMAIL", "CODEX_HOME", "PYTHONPATH"])
def send(**data):
    print(json.dumps(data), flush=True)
if args[0] == "app-server":
    for method in ("initialize", "initialized", "account/rateLimits/read"):
        msg = json.loads(input())
        assert msg["method"] == method
        if method == "initialize":
            send(id=msg["id"], result={})
    window = dict(usedPercent=37, resetsAt=int(time.time())+3600, windowDurationMins=300)
    rates = dict(primary=window, secondary=dict(window, usedPercent=70 if mode == "full" else 26))
    if mode == "broken":
        window["usedPercent"] = "0"
    send(id=msg["id"], result=dict(ordinaryUsageAllowed=mode != "denied", rateLimits=rates))
    sys.stdin.read()
    sys.exit()
assert args[0] == "exec" and args[-1] == "-"
assert all(flag in args for flag in ("--strict-config", "--ignore-rules", "--ignore-user-config", "--json",
    "--skip-git-repo-check", "--ephemeral", 'windows.sandbox="elevated"', 'shell_environment_policy.inherit="core"',
    'sandbox_workspace_write.network_access=false', 'web_search="disabled"', "project_doc_max_bytes=0"))
assert os.getcwd() == args[args.index("-C")+1]
assert "Return only this JSON" in sys.stdin.read()
schema = json.loads(Path(args[args.index("--output-schema")+1]).read_bytes())
check = args[args.index("-s")+1] == "read-only"
assert check == ("checked" in schema["required"])
assert args[args.index("-m")+1] == "test-model" and 'model_reasoning_effort="high"' in args
if mode == "quota":
    send(type="turn.failed", error={"message":"You've hit your usage limit. private@example.invalid"})
    sys.exit(1)
if mode == "sandbox":
    send(type="error", message="Windows sandbox failed. private@example.invalid")
    sys.exit(1)
if mode in ("reconnect", "lost"):
    send(type="error", message="Reconnecting... 1/5")
    if mode == "lost":
        sys.exit(1)
if mode == "hang":
    child = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(60)"])
    Path("pid").write_text(str(child.pid))
    time.sleep(60)
result = json.loads(Path(__file__).with_suffix(".json").read_text())["check" if check else "write"]
if check:
    image = Path(args[args.index("-i")+1])
    assert image.suffix == ".png" and image.read_bytes().startswith(b"\x89PNG")
    result.update(files_read=["out.md"], pictures_seen=["sample.png"])
else:
    Path("out.md").write_text("new")
if mode == "outside":
    Path("forbidden").touch()
if mode in ("script", "ignored"):
    Path("app/src").mkdir(parents=True)
    Path("app/src/start.Ps1" if mode == "script" else "app/src/private.md").touch()
if mode == "wrong":
    result["done"] = [42]
Path(args[args.index("-o")+1]).write_text(json.dumps(result))
send(type="item.completed", item={"text":"private@example.invalid"})
send(type="turn.completed", usage={"input_tokens":123,"output_tokens":42,"usedPercent":37})
'''


def wait_for(test):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if test():
            return
        time.sleep(0.05)
    raise AssertionError("Timed out waiting for the worker")


@unittest.skipUnless(os.name == "nt", "Real workers require Windows")
class WorkerTests(unittest.TestCase):
    ai = "codex"
    script_text = FAKE

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.root = base / "root"
        (self.root / "_tools").mkdir(parents=True)
        shutil.copyfile(HERE.parent / "_tools/records.py", self.root / "_tools/records.py")
        self.script = base / "fake.py"
        self.script.write_text(self.script_text, encoding="utf-8")
        self.script.with_suffix(".json").write_text(json.dumps(RESULTS))
        self.mode = "ok"
        self.settings = {"workers": {self.ai: {"model": "test-model", "effort": "high", "connected": True}},
                         "poll_seconds": 0.05, "max_failures": 1, "max_stops": 99}
        self.m = Manager(self.root, settings=self.settings)
        self.program = self.enterContext(patch.object(workers.adapter(self.ai), "program", side_effect=self.fake))
        self.proof = self.enterContext(patch.object(adapter, "sandbox_ok", return_value=True))
        self.addCleanup(self.stop)

    def fake(self):
        return [sys.executable, "-I", "-S", str(self.script), self.mode], adapter.digest(sys.executable)

    def stop(self):
        for job in self.m.status()["jobs"]:
            if job["state"] in {"working", "checking"}:
                self.m.cancel(job["id"])

    def add(self, check=False, **changes):
        if check:
            (self.root / "sample.png").write_bytes(pretend.PNG)
            (self.root / "out.md").write_text("old")
        pretend.commit(self.root)
        job = dict(subject="test", step="app", goal="Example", done_when="Ready", stop_when="Blocked",
                   inputs=["sample.png"] if check else [], outputs=["out.md"],
                   start="check" if check else "write", writer="claude" if check else "codex",
                   reviewer="codex" if check else "claude")
        return self.m.add(job | changes)

    def child(self, job, state="working"):
        row = self.m.show(job)
        self.assertEqual(row["state"], state, row)
        file = Path(row["folder"]) / "project/pid"
        wait_for(lambda: file.is_file() and file.stat().st_size)
        pid = int(file.read_text())
        stamp = workers.process_started(pid)
        self.assertIsNotNone(stamp)
        return pid, stamp


class CodexTests(WorkerTests):
    def test_write_clean_environment_private_status_and_claude_wait(self):
        job = self.add()
        with patch.dict(os.environ, dict.fromkeys(["OPENAI_API_KEY", "FAKE_PASSWORD", "EMAIL", "PYTHONPATH",
                                                  "CODEX_HOME"], "private@example.invalid")):
            self.m.run()
        row = self.m.show(job)
        self.assertEqual(row["state"], "to_check", row)
        self.assertEqual(self.m.why_not(job), "Claude is not connected yet")
        self.assertEqual(row["usage"], {"input_tokens": 123, "output_tokens": 42})
        self.assertEqual((self.root / "out.md").read_text(), "new")
        for data in (self.m.history("test"), self.m.status(), (Path(row["folder"]) / "log.txt").read_text()):
            self.assertNotIn("private@", str(data))
            self.assertNotIn("usedPercent", str(data))
            self.assertNotIn("windows", str(data))
        with redirect_stdout(io.StringIO()) as out:
            manager.print_status(self.m.status(private=True))
        self.assertIn("37% used", out.getvalue())
        self.assertIn("Resets", out.getvalue())

    def test_read_only_with_png(self):
        job = self.add(check=True)
        self.m.run()
        self.assertEqual(self.m.show(job)["state"], "done", self.m.show(job))

    def test_wrong_result_charges_retries_and_stops_at_daily_cap(self):
        self.mode = "wrong"
        self.m.settings["max_failures"] = 3
        self.m.settings["limits"]["codex"]["jobs_per_day"] = 2
        job = self.add()
        self.m.run()
        self.m.run()
        self.assertEqual(self.m.show(job)["failures"], 2)
        self.assertIn("midnight", self.m.why_not(job))
        self.assertEqual(self.program.call_count, 2)
        self.proof.assert_called_once_with(self.fake())
        self.assertFalse((self.root / "out.md").exists())

    def test_a_short_connection_loss_does_not_end_the_job(self):
        self.mode = "lost"
        job = self.add()
        self.m.run()
        self.assertEqual(self.m.show(job)["reason"], adapter.PROBLEMS["failed"])
        self.mode = "reconnect"
        self.m.retry(job)
        self.m.run()
        self.assertEqual(self.m.show(job)["state"], "to_check", self.m.show(job))

    def test_forbidden_write(self):
        self.mode = "outside"
        job = self.add()
        self.m.run()
        self.assertIn("forbidden", self.m.show(job)["reason"])
        self.assertFalse((self.root / "out.md").exists())

    def test_plan_denied_full_or_unreadable(self):
        job = self.add()
        for self.mode, reason in (("denied", "not allowed"), ("full", "plan limit"), ("broken", "Could not read")):
            self.m.run()
            self.assertIn(reason, self.m.why_not(job))
            self.assertEqual(self.m.show(job)["attempt"], 0)
            plan = self.m.status(private=True)["codex"]
            self.assertEqual(plan["started_today"], 0)
            self.assertEqual("until" in plan, self.mode == "full")
            if self.mode == "full":  # it waits for the reset, and does not ask before
                self.assertAlmostEqual(plan["until"] - time.time(), 3600, delta=5)
                asked = self.program.call_count
                self.m.run()
                self.assertEqual(self.program.call_count, asked)
                with self.m.transaction() as db:
                    self.m._set_meta(db, "codex_plan", dict(self.m._meta(db, "codex_plan"), until=0))
        used, reset = self.m.status(private=True)["codex"]["windows"][0]
        self.assertIsNone(used)
        self.assertGreater(reset, time.time())

    def test_bad_signature_and_config_cannot_select_another_program(self):
        self.m.settings["workers"]["codex"]["program"] = str(self.script)
        self.program.side_effect = ValueError("Windows could not verify the OpenAI signature on Codex")
        job = self.add()
        self.m.run()
        self.assertIn("signature", self.m.why_not(job))
        self.assertEqual(self.m.show(job)["attempt"], 0)

    def test_a_busy_computer_is_no_bad_signature(self):
        self.program.side_effect = subprocess.TimeoutExpired("powershell", adapter.PATIENCE)
        job = self.add()
        self.m.run()
        self.assertIn("too busy", self.m.why_not(job))
        self.assertEqual(self.m.show(job)["attempt"], 0, "Nothing starts before the check has an answer")
        plan = self.m.status(private=True)["codex"]
        self.assertAlmostEqual(plan["until"] - time.time(), adapter.PATIENCE, delta=5)

    def test_private_files_refused_before_copy(self):
        for name in ("auth.json", "foo/AUTH.JSON", ".codex/config.toml"):
            with self.assertRaises(Refused):
                self.m.add(dict(subject="private", step="app", goal="Example", done_when="Done", stop_when="Stop",
                                inputs=[name], outputs=["out.md"], writer="codex", reviewer="claude"))
        self.program.assert_not_called()

    def test_git_ignored_files_never_reach_the_copy(self):
        job = self.add(inputs=["data/"], support=["helper.key"])
        (self.root / "data").mkdir()
        (self.root / "data/.env.local").write_text("secret")
        (self.root / "helper.key").write_text("secret")
        for rule in ("data/.env*", "*.key", "out.md"):
            with self.subTest(rule=rule):
                (self.root / ".gitignore").write_text(rule + "\n")
                self.m.run()
                self.assertIn("Git ignores", self.m.show(job)["reason"])
                self.assertFalse(list((self.m.local / "work").iterdir()))
                self.m.retry(job)
        self.program.assert_not_called()

    def test_missing_git_blocks_real_jobs(self):
        job = self.add()
        (self.root / ".git").rename(self.root.parent / "missing")
        self.m.run()
        self.assertIn("Git", self.m.why_not(job))
        self.program.assert_not_called()

    def test_folder_cannot_deliver_scripts_or_ignored_files(self):
        job = self.add(outputs=["out.md", "app/src/"])
        (self.root / ".gitignore").write_text("app/src/private.md\n")
        for self.mode in ("script", "ignored"):
            self.m.run()
            self.assertEqual(self.m.show(job)["state"], "stuck")
            self.assertIn("Ps1" if self.mode == "script" else "Git ignores", self.m.show(job)["reason"])
            self.assertFalse((self.root / "out.md").exists())
            self.assertFalse((self.root / "app").exists())
            self.m.retry(job)

    def test_failed_proof_blocks_run_without_charging_a_job(self):
        job = self.add()
        self.proof.return_value = False
        self.m.run()
        self.proof.assert_called_once_with(self.fake())
        self.assertIn("sandbox", self.m.status()["jobs"][0]["why_not"])
        self.assertEqual(self.m.status(private=True)["codex"]["started_today"], 0)
        self.assertEqual(self.m.show(job)["attempt"], 0)
        self.proof.return_value = True
        self.m.run()
        self.assertEqual(self.proof.call_count, 2)
        self.assertEqual(self.m.show(job)["state"], "to_check")

    def test_plan_runs_out_mid_job_no_retry_after_restart(self):
        self.mode = "quota"
        job = self.add()
        self.m.run()
        self.m = Manager(self.root, settings=self.settings)
        self.m.run()
        self.assertIn("used up", self.m.why_not(job))
        self.assertEqual(self.m.show(job)["failures"], 0)
        self.assertEqual(self.m.show(job)["attempt"], 1)
        self.assertFalse(self.m.history("test"))

    def test_sandbox_failure_never_falls_back(self):
        self.mode = "sandbox"
        job = self.add()
        self.m.run()
        self.assertIn("sandbox", self.m.show(job)["reason"])
        self.assertEqual(self.m.show(job)["state"], "stuck")

    def test_marker_blocks_real_even_when_connected(self):
        (self.root / "THROWAWAY").touch()
        job = self.add()
        self.m.run()
        self.assertIn("Pretend", self.m.why_not(job))
        self.program.assert_not_called()

    def test_wrapper_deadline_kills_descendants_without_manager(self):
        self.mode = "hang"
        self.m.settings["max_minutes"]["write"] = 0.06
        job = self.add()
        self.m.tick()
        child = self.child(job)
        wait_for(lambda: not workers.alive(*child))
        self.m.run()
        self.assertIn("time", self.m.show(job)["reason"])

    def test_single_manager_crash_restart_pause_and_cancel(self):
        self.mode = "hang"
        job = self.add()
        code = f"""
import codex_worker, core
codex_worker.program = lambda: {self.fake()!r}
codex_worker.sandbox_ok = lambda binary: True
core.Manager({str(self.root)!r}, settings={self.settings!r}).run()
"""
        proc = subprocess.Popen([sys.executable, "-B", "-c", code], cwd=HERE)
        try:
            wait_for(lambda: self.m.show(job)["state"] == "working")
            child = self.child(job)
            with self.assertRaisesRegex(Refused, "already running"):
                self.m.run()
            with self.assertRaisesRegex(Refused, "already running"):
                self.m.tick()
        finally:
            proc.kill()
            proc.wait()
        self.m.pause()
        self.m.run(limit=1)
        self.assertEqual(self.m.show(job)["attempt"], 1)
        self.assertTrue(workers.alive(*child))
        self.m.cancel(job)
        wait_for(lambda: not workers.alive(*child))
        self.assertEqual(self.m.show(job)["state"], "cancelled")

    def test_lost_manager_before_commit_cannot_authorize_a_turn(self):
        job = self.add()
        original = workers.start
        def crash(*args):
            pid, stamp = original(*args)
            workers.CHILDREN[pid].stdin.close()
            wait_for(lambda: not workers.alive(pid, stamp))
            raise RuntimeError("simulated crash")
        with patch.object(workers, "start", crash), self.assertRaises(RuntimeError):
            self.m.run()
        self.assertEqual(self.m.show(job)["attempt"], 0)
        self.assertFalse(list(self.m.local.rglob("out.md")))
        self.m.run()
        self.assertEqual(self.m.status(private=True)["codex"]["started_today"], 1)


@unittest.skipUnless(os.name == "nt", "The Windows sandbox proof needs Windows")
class ProofTests(unittest.TestCase):
    def test_proof_needs_a_different_user_and_no_write(self):
        with patch.object(subprocess, "check_output", return_value=b'"host","S-1-5-100"\r\n'), \
                patch.object(adapter, "launch") as launch:
            process = launch.return_value.__enter__.return_value
            process.returncode = 0
            binary = (["verified.exe"], "version")
            process.communicate.return_value = (b"S-1-5-100\r\n", None)
            self.assertFalse(adapter.sandbox_ok(binary))
            process.communicate.return_value = (b"S-1-5-101\r\n", None)
            self.assertTrue(adapter.sandbox_ok(binary))
            args, version, folder = launch.call_args.args
            self.assertEqual((args[:2], version), (["verified.exe", "sandbox"], "version"))
            self.assertIn('windows.sandbox="elevated"', args)
            self.assertEqual(args[args.index("-P")+1], ":read-only")
            self.assertEqual(args[args.index("-C")+1], str(folder))

            def wrote_file(timeout):
                (launch.call_args.args[2] / "write-test").touch()
                return b"S-1-5-101\r\n", None
            process.communicate.side_effect = wrote_file
            self.assertFalse(adapter.sandbox_ok(binary))


@unittest.skipUnless(os.name == "nt", "The Codex sandbox test needs Windows")
class SandboxTest(unittest.TestCase):
    def test_stop_also_stops_the_sandbox_command(self):
        try:
            prefix, version = adapter.program()
        except ValueError as exc:
            if str(exc) == "Codex is not installed":
                self.skipTest(str(exc))
            raise
        self.assertTrue(adapter.sandbox_ok((prefix, version)), "The read-only Windows sandbox proof failed")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            project = folder / "project"
            project.mkdir()
            (folder / "prompt.md").touch()
            beat = project / "beat"
            ps = adapter.system32() / "WindowsPowerShell/v1.0/powershell.exe"
            command = [*prefix, "sandbox", *adapter.OPTIONS[1:], "-c", 'sandbox_mode="workspace-write"',
                       "--", str(ps), "-NoProfile", "-NonInteractive", "-Command",
                       "1..600 | ForEach-Object { Add-Content -LiteralPath beat -Value x; Start-Sleep -Milliseconds 100 } #"]
            pid, stamp = workers.start("codex", "", folder, False, 30)
            try:
                workers.release(pid, [command, version, "", [], []])
                try:
                    wait_for(lambda: (beat.is_file() and beat.stat().st_size > 8) or not workers.alive(pid, stamp))
                except AssertionError:
                    self.fail("The elevated Windows sandbox did not start a command within 20 seconds")
                self.assertTrue(beat.is_file() and workers.alive(pid, stamp), "The elevated sandbox command did not start")
            finally:
                workers.stop(pid, stamp)
            time.sleep(0.3)
            before = beat.stat().st_size
            time.sleep(0.7)
            self.assertEqual(before, beat.stat().st_size)


if __name__ == "__main__":
    unittest.main(verbosity=2)
