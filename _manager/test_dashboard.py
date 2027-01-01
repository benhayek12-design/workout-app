"""Test the local dashboard with one small throwaway project."""
import contextlib
import http.client
import io
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import dashboard
import pretend
import workers
from core import Manager, Refused, now


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", 0))
            except PermissionError:
                raise unittest.SkipTest("This sandbox does not allow local connections.") from None
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.root = pretend.build(Path(folder.name) / "project", dashboard=True)
        cls.manager = Manager(cls.root, pretend=True)
        cls.project = dashboard.Project(cls.root, cls.manager)
        cls.server = dashboard.Server(cls.project, 0)
        cls.addClassCleanup(cls.server.server_close)
        worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join, 60)
        cls.addClassCleanup(cls.server.shutdown)
        cls.host = cls.server.hosts[0]
        cls.slug = dashboard.steps.batches(cls.root)[0]
        cls.records = cls.project.tracker.records

    def setUp(self):
        self.project.manager_due = 0

    def request(self, path, method="GET", data=None, headers=None, expected=200):
        payload = json.dumps(data).encode() if isinstance(data, dict) else data
        fields = {"Host": self.host, "X-Dashboard-Token": self.project.token}
        if method == "POST":
            fields.update({"Origin": "http://" + self.host, "Content-Type": "application/json"})
        fields.update(headers or {})
        # Write headers explicitly so a missing Host really is missing.
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=60)) as conn:
            conn.putrequest(method, path, skip_host=True)
            if payload is not None:
                fields.setdefault("Content-Length", str(len(payload)))
            for key, value in fields.items():
                if value is not None:
                    conn.putheader(key, value)
            conn.endheaders(payload)
            response = conn.getresponse()
            status, fields, body = response.status, response.headers, response.read()
        self.assertEqual(status, expected)
        self.assertEqual(fields["Cache-Control"], "no-store")
        self.assertEqual(fields["X-Content-Type-Options"], "nosniff")
        self.assertEqual(fields["Referrer-Policy"], "no-referrer")
        self.assertEqual(fields["X-Frame-Options"], "DENY")
        self.assertEqual(fields["Cross-Origin-Resource-Policy"], "same-origin")
        csp = fields["Content-Security-Policy"]
        for clause in ("connect-src 'self' https://api.github.com https://raw.githubusercontent.com",
                       "img-src 'self' blob: data: https://raw.githubusercontent.com",
                       "media-src 'self' blob: data: https://raw.githubusercontent.com",
                       "script-src 'self' 'unsafe-inline'", "style-src 'self' 'unsafe-inline'"):
            self.assertIn(clause, csp)
        for text in (body, str(fields).encode()):
            self.assertFalse(str(self.root).encode() in text or self.root.as_posix().encode() in text,
                             "A response contains a private location")
        if status != 200 or path != "/progress.html":
            self.assertFalse(self.project.token.encode() in body + str(fields).encode(), "A response contains the token")
        return fields, body

    def post(self, data, expected=200, **kwargs):
        _, body = self.request("/api/do", "POST", data, expected=expected, **kwargs)
        reply = json.loads(body)
        self.assertEqual(set(reply), {"ok", "message"})
        self.assertEqual(reply["ok"], expected == 200)
        self.assertTrue(reply["message"])
        return reply

    def live(self, version=""):
        return json.loads(self.request(f"/api/live?v={version}")[1])

    def test_manager_dies_without_changing_any_files(self):
        with subprocess.Popen([sys.executable, "-I", "-c", "import sys; sys.stdin.read()"],
                              stdin=subprocess.PIPE) as process:
            with self.manager.transaction(create=True) as db:
                self.manager._set_meta(db, "run", [process.pid, workers.process_started(process.pid)])
            try:
                with patch.object(self.project.tracker, "collect", wraps=self.project.tracker.collect) as collect:
                    self.project.stamps = None
                    first = self.live()
                    self.assertTrue(first["manager"]["running"])
                    before = dashboard.source_stamps(self.root)
                    process.communicate(timeout=60)
                    self.assertEqual(before, dashboard.source_stamps(self.root))
                    with patch.object(dashboard.time, "monotonic", return_value=self.project.manager_due - 1):
                        self.assertTrue(self.project.collect()["manager"]["running"])
                    self.project.manager_due -= 3
                    second = self.live(first["version"])
                    self.assertFalse(second["manager"]["running"])
                    self.assertNotIn("tracker", second)
                    self.assertEqual(collect.call_count, 1)
            finally:
                with self.manager.transaction() as db:
                    self.manager._set_meta(db, "run", None)

    def test_changed_rules_block_writes_and_require_restart(self):
        for name in ("_tools/records.py", "_tools/approve.py", "exercise-cards/tools/make_tracker.py",
                     "exercise-cards/tools/check_forms.py", "_manager/steps.py"):
            path = self.root / name
            old = path.read_bytes()
            with self.subTest(name=name), patch.object(self.server, "project", dashboard.Project(self.root)):
                project = self.server.project
                project.token = self.project.token
                try:
                    path.write_bytes(old + b"\ndef unfinished(")
                    live = self.live()
                    self.assertTrue(live["restart"])
                    self.assertIsNone(live["manager"])
                    for action in ("refresh", "decide", "pause"):
                        self.assertEqual(self.post({"do": action}, expected=400)["message"], dashboard.RESTART)
                finally:
                    path.write_bytes(old)
                self.assertTrue(project.rules_changed())
        self.project.rules = dashboard.rule_stamps(self.root)

    def test_second_launch_recognizes_only_this_dashboard(self):
        port = self.server.server_port
        with patch.object(dashboard.webbrowser, "open") as opened, contextlib.redirect_stdout(io.StringIO()), \
                patch.object(dashboard.Server, "serve_forever") as served:
            dashboard.serve(self.project, port, True)
            opened.assert_called_once_with("http://" + self.host + "/")
            served.assert_not_called()
            other = dashboard.Project(self.root)
            with patch.object(dashboard, "PORTS", 1), self.assertRaisesRegex(dashboard.PortBusy, "choose another port"):
                dashboard.serve(other, port, True)
            self.assertEqual(opened.call_count, 1)
            dashboard.serve(other, port, True)
            served.assert_called_once()
            self.assertNotEqual(opened.call_args[0][0], "http://" + self.host + "/")

    def test_a_dashboard_with_old_rules_is_not_opened_again(self):
        running, same, changed = (dashboard.Project(self.root) for _ in range(3))
        changed.rules[self.root / "_tools/records.py"] = "a new rule"
        with dashboard.Server(running, 0) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                self.assertTrue(dashboard.already_running(same, server.server_port))
                self.assertFalse(dashboard.already_running(changed, server.server_port))
                running.restart = True  # it refuses every answer now, also when the rules look the same again
                self.assertFalse(dashboard.already_running(same, server.server_port))
            finally:
                server.shutdown()

    def test_the_same_dashboard_on_a_later_port_is_opened(self):
        with dashboard.Server(dashboard.Project(self.root), 0) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with patch.object(dashboard.webbrowser, "open") as opened, contextlib.redirect_stdout(io.StringIO()), \
                        patch.object(dashboard.Server, "serve_forever") as served:
                    dashboard.serve(dashboard.Project(self.root), server.server_port - 2, True)
                opened.assert_called_once_with(f"http://{server.hosts[0]}/")
                served.assert_not_called()
            finally:
                server.shutdown()

    def test_broken_manager_database_still_gives_a_live_report(self):
        db = self.manager.db
        previous = db.read_bytes() if db.is_file() else None
        try:
            pretend.write(db, b"Not a manager database")
            live = self.live()
            self.assertIsNone(live["manager"])
            self.assertIsNone(live["tracker"]["manager"])
            self.assertTrue(live["tracker"]["list"])
        finally:
            if previous is None:
                db.unlink(missing_ok=True)
            else:
                db.write_bytes(previous)

    def test_page_redirect_and_injected_meta_leave_disk_alone(self):
        path = self.root / "progress.html"
        before = path.read_bytes()
        fields, _ = self.request("/", expected=302)
        self.assertEqual(fields["Location"], "/progress.html")
        _, page = self.request("/progress.html", headers={"X-Dashboard-Token": None})
        meta = self.project.token.encode()
        self.assertTrue(b'<head>\n<meta name="dashboard-token" content="' + meta + b'">' in page)
        self.assertTrue(b'<meta name="dashboard-pretend" content="yes">' in page, "The demo marker is missing")
        self.assertTrue(path.read_bytes() == before and meta not in before)
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertTrue(dashboard.Project(self.root).token != self.project.token)
        with patch.object(self.project, "pretend", False):
            self.assertTrue(b'<meta name="dashboard-pretend"' not in self.request("/progress.html")[1],
                            "A normal page shows the demo marker")

    def test_host_token_origin_and_body_refusals(self):
        self.post({"do": "pause"}, expected=403, headers={"Sec-Fetch-Site": "cross-site"})
        for host in (None, "elsewhere.invalid", "127.0.0.1", f"127.0.0.1:{self.server.server_port + 1}"):
            self.request("/progress.html", headers={"Host": host}, expected=403)
            self.post({"do": "pause"}, expected=403, headers={"Host": host})
        self.request("/api/live", headers={"Host": self.server.hosts[1]})
        for token in (None, "wrong", "\xe9"):
            self.request("/api/live", headers={"X-Dashboard-Token": token}, expected=403)
            self.request("/api/anything", headers={"X-Dashboard-Token": token}, expected=403)
            self.post({"do": "pause"}, expected=403, headers={"X-Dashboard-Token": token})
        for origin in (None, "null", "https://" + self.host, "http://elsewhere.invalid", "http://" + self.server.hosts[1]):
            self.post({"do": "pause"}, expected=403, headers={"Origin": origin})
        for content in (None, "text/plain", "application/x-www-form-urlencoded"):
            self.post({"do": "pause"}, expected=415, headers={"Content-Type": content})
        self.post(b" " * (dashboard.LIMIT + 1), expected=413)
        self.post(b'{"do":"pause"}' + b" " * (dashboard.LIMIT - len(b'{"do":"pause"}')))
        self.post({"do": "resume"})
        for body in (b"[]", b"{", b'{"do":"pause","do":"resume"}', b'{"do":NaN}'):
            self.post(body, expected=400)
        self.post({"do": "pause"}, expected=400, headers={"Content-Length": None})
        self.post({"do": "pause"}, expected=400, headers={"Transfer-Encoding": "chunked"})

    def test_files_ranges_and_path_refusals(self):
        video = self.root / "animations/stages/04_render/output/range.mp4"
        pretend.write(video, b"0123456789")
        path = "/animations/stages/04_render/output/range.mp4"
        fields, body = self.request(path)
        self.assertEqual((fields["Content-Type"], fields["Accept-Ranges"], body), ("video/mp4", "bytes", b"0123456789"))
        for value, span, body in (("bytes=2-5", "2-5", b"2345"), ("bytes=8-", "8-9", b"89"),
                                  ("bytes=-3", "7-9", b"789"), ("bytes=7-99", "7-9", b"789")):
            fields, data = self.request(path, headers={"Range": value}, expected=206)
            self.assertEqual((fields["Content-Range"], data), (f"bytes {span}/10", body))
        for value in ("bytes=10-", "bytes=8-2", "bytes=-0", "bytes=0-1,4-5", "wrong"):
            fields, _ = self.request(path, headers={"Range": value}, expected=416)
            self.assertEqual(fields["Content-Range"], "bytes */10")
        for name, mime in (("app/public/preview test.png", "image/png"), ("app/public/picture.jpg", "image/jpeg"),
                           ("app/public/still.webp", "image/webp"), ("app/public/figure.svg", "image/svg+xml"),
                           ("exercise-cards/sources/sample.pdf", "application/pdf")):
            pretend.write(self.root / name, b"fixture")
            self.assertEqual(self.request("/" + name.replace(" ", "%20"))[0]["Content-Type"], mime)
        for name in ("app/public/.hidden.png", "app/public/.hidden/pic.png", "app/public/denied.pdf",
                     "exercise-cards/sources/denied.png", "app/public/script.py", "outside.png"):
            pretend.write(self.root / name, b"private")
        for name in ("/exercise-cards/tracker.json", "/_manager/settings.json", "/app/public/script.py",
                     "/app/public/denied.pdf", "/exercise-cards/sources/denied.png", "/app/public/missing.png",
                     "/app/public/.hidden.png", "/app/public/.hidden/pic.png", "/app/public/../public/picture.jpg",
                     "/app/public/%2ehidden.png", "/app/public/%252e%252e/outside.png", "/app/public/a%2fpicture.jpg",
                     "/app/public\\picture.jpg", "/app/public/%5cpicture.jpg", "/app/public/C:/picture.jpg",
                     "/app/public/picture.jpg%3Astream.png", "/app/public/%00picture.jpg", "//app/public/picture.jpg"):
            with self.subTest(route=name):
                self.request(name, expected=404)
        link = self.root / "app/public/linked.png"
        try:
            link.symlink_to(self.root / "outside.png")
        except (NotImplementedError, OSError):
            with patch.object(dashboard, "check_path", side_effect=Refused("Linked file")):
                self.request("/app/public/linked.png", expected=404)
        else:
            self.addCleanup(link.unlink)
            self.request("/app/public/linked.png", expected=404)
        hard = self.root / "app/public/hard.png"
        try:
            os.link(self.root / "outside.png", hard)
        except OSError:
            pass
        else:
            self.addCleanup(hard.unlink)
            self.request("/app/public/hard.png", expected=404)

    def test_demo_plans_pretend_jobs_and_cleans_up_when_interrupted(self):
        with tempfile.TemporaryDirectory() as folder:
            demo_root = Path(folder) / "demo"

            def build(root, dashboard=False):
                self.assertTrue(dashboard)
                shutil.copytree(self.root, root)

            def interrupted(project, port, open_browser):
                self.assertTrue(project.pretend)
                self.assertEqual(port, 0)
                self.assertFalse(open_browser)
                self.assertTrue(any(j["subject"] == self.slug and j["step"] == "pose"
                                    for j in project.manager.status()["jobs"]))
                self.assertEqual(project.manager.root, demo_root)
                raise KeyboardInterrupt

            with (patch.object(dashboard.tempfile, "mkdtemp", return_value=str(demo_root)),
                  patch.object(dashboard.pretend, "build", side_effect=build),
                  patch.object(dashboard, "load_tracker", return_value=self.project.tracker),
                  patch.object(dashboard, "serve", side_effect=interrupted), self.assertRaises(KeyboardInterrupt)):
                dashboard.demo(0, False)
            self.assertFalse(demo_root.exists())

    def test_demo_cannot_use_a_tracker_or_manager_from_another_project(self):
        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory).resolve()
            with self.assertRaises(Refused):
                dashboard.load_tracker(other)
            with self.assertRaises(Refused):
                dashboard.Project(other, self.manager)

    def test_unknown_commands_and_job_actions(self):
        for action in ("start", "plan", "run", "shell", "write", "unknown"):
            self.post({"do": action}, expected=400)
        self.post({"do": "pause", "id": "../other"}, expected=400)
        self.post({"do": "cancel", "id": "APP-999999"}, expected=400)
        self.post({"do": "answer", "id": "APP-999999", "text": " "}, expected=400)
        self.post({"do": "refresh", "file": "progress.html"}, expected=400)
        self.post({"do": "answer", "id": "APP-999999", "text": self.project.token}, expected=400)
        self.post({"do": "pause"})
        self.post({"do": "resume"})
        subject = "dashboard-job"
        pretend.write(self.root / "fixture/input.txt", "test input")
        job = self.manager.add({"subject": subject, "step": "app", "goal": "Test the dashboard",
                                "inputs": ["fixture/input.txt"], "outputs": ["fixture/output.txt"],
                                "writer": "codex", "reviewer": "claude", "done_when": "It works",
                                "stop_when": "It needs an answer", "request": str(self.root) + " /private/example.txt"})
        self.assertFalse(self.live()["manager"]["paused"])
        for action, paused in (("pause", True), ("resume", False)):
            self.post({"do": action})
            self.assertEqual(self.live()["manager"]["paused"], paused)
        self.post({"do": "pause", "id": job})
        self.assertTrue(self.manager.show(job)["paused"])
        self.post({"do": "resume", "id": job})
        self.assertFalse(self.manager.show(job)["paused"])
        with self.manager.transaction() as db:
            self.manager._save(db, self.manager._job(db, job), state="stuck", failures=3)
        self.post({"do": "retry", "id": job})
        self.assertEqual(self.manager.show(job)["failures"], 0)
        with self.manager.transaction() as db:
            self.manager._save(db, self.manager._job(db, job), state="ben", question="What should it say?")
        self.post({"do": "answer", "id": job, "text": "Here is my answer."})
        self.assertEqual(self.manager.show(job)["answers"], ["Here is my answer."])
        self.post({"do": "cancel", "id": job})
        self.assertEqual(self.manager.show(job)["state"], "cancelled")
        log = self.root / "_manager/handovers" / f"{subject}.jsonl"
        pretend.write(log, json.dumps({"time": now(), "job": job, "role": "write", "model": "pretend", "ai": "codex",
                                       "result": "done", "workspace": "app", "subject": subject, "step": "app",
                                       "summary": ["Test handover."], "files": {"secret": str(self.root)},
                                       "usage": {"input_tokens": 31, "details": {"text": "private"}}}) + "\n")
        live = self.live()
        row = next(row for row in live["manager"]["jobs"] if row["id"] == job)
        self.assertLessEqual(row.keys(), set(dashboard.JOB_FIELDS) | {"why", "log"})
        self.assertTrue("/private/example.txt" not in row["request"], "A private location was shown")
        self.assertEqual(row["outputs"], ["fixture/output.txt"])
        self.assertEqual(row["log"][0]["summary"], ["Test handover."])
        self.assertEqual(row["log"][0]["usage"], {"input_tokens": 31})
        self.assertLessEqual(row["log"][0].keys(), set(dashboard.LOG_FIELDS))
        self.assertTrue(any(e["kind"] == "decision" and e["text"] == "Here is my answer."
                            for e in live["tracker"]["activity"]))

    def test_versions_cache_single_collection_and_refresh_in_the_copy(self):
        with patch.object(self.project.tracker, "collect", wraps=self.project.tracker.collect) as collect:
            self.project.stamps = None
            with ThreadPoolExecutor(max_workers=4) as pool:
                replies = list(pool.map(lambda _: self.live(), range(4), timeout=60))
            self.assertEqual(collect.call_count, 1)
            first = replies[0]
            self.assertTrue(all(item["version"] == first["version"] for item in replies))
            self.assertEqual(first["manager"], first["tracker"]["manager"])
            self.assertNotIn("tracker", self.live(first["version"]))
            self.assertEqual(collect.call_count, 1)
            stage = self.root / "stages/01_body-tab/output/check.md"
            pretend.write(stage, "pass\nA line that stays in the check file.\n")
            changed = self.live(first["version"])
            self.assertNotEqual(changed["version"], first["version"])
            self.assertEqual(collect.call_count, 2)
            self.assertEqual(changed["tracker"]["stages"][0], {"id": "01_body-tab", "line": "pass"})
            self.assertFalse(changed["saved"]["matches"])
            self.post({"do": "refresh"})
            saved = self.live(changed["version"])
            self.assertTrue(saved["saved"]["matches"])
            self.assertTrue(saved["saved"]["made"])
            self.assertEqual(collect.call_count, 2)
            page = (self.root / "progress.html").read_bytes()
            self.assertTrue(self.project.token.encode() not in page)
            self.assertIn((self.root / "exercise-cards/tracker.json").read_bytes().strip(), page)

    def test_pose_decisions_and_prints(self):
        slug, records = self.slug, self.records
        job = self.manager.add({**dashboard.steps.make(records, self.root, slug, "pose"),
                                **self.manager.settings["roles"]["pose"],
                                "subject": slug, "step": "pose", "start": "check"})
        self.manager.run()
        self.assertEqual(self.manager.show(job)["state"], "ben")
        folder = records.POSES / slug
        preview = records.preview(slug, "david")
        original = preview.read_bytes()
        page = (self.root / "progress.html").read_bytes()
        codes = {b: records.pose_version(slug, b) for b in records.bodies()}
        current = next(e for e in self.live()["tracker"]["list"] if e["slug"] == slug)
        self.assertEqual(len(current["shots"]), 4)
        self.assertTrue(all(s["ready"] and s["src"].startswith("animations/stages/") for s in current["shots"]))
        self.assertEqual(current["reviews"]["pose"]["writer"], "Codex (pretend)")
        base = {"do": "decide", "kind": "pose", "slug": slug}
        self.post({**base, "slug": "../" + slug, "yes": codes}, expected=400)
        self.post({**base, "slug": "not-in-the-catalog", "yes": codes}, expected=400)
        self.post({**base, "yes": {"david": "0" * 12}}, expected=400)
        self.post({**base, "yes": {"../david": codes["david"]}}, expected=400)
        refusal = self.post({**base, "yes": {"david": codes["david"]},
                             "no": {"muscle": {"print": codes["muscle"], "why": "  "}}}, expected=400)
        self.assertEqual(refusal["message"], "Write what should change for Hercules.")
        self.assertFalse(records.approved("pose", slug))
        refusal = self.post({**base, "no": {"female": {"print": codes["female"], "why": "See /private/file"}}}, expected=400)
        self.assertIn("file path", refusal["message"])
        pretend.write(preview, original + b"changed")
        try:
            self.post({**base, "yes": {"david": codes["david"]}}, expected=400)
            self.post({**base, "yes": {"david": records.pose_version(slug, "david")}}, expected=400)
            self.assertFalse((folder / "approved.md").exists())
            self.post({**base, "no": {"david": {"print": records.pose_version(slug, "david"), "why": "The wrist is bent"}}})
        finally:
            pretend.write(preview, original)
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(lambda b: self.post({**base, "yes": {b: codes[b]}}), ("david", "female"), timeout=60))
        self.assertTrue(all(reply["ok"] for reply in replies))
        self.assertEqual(records.approved("pose", slug), {"david", "female"})
        self.assertTrue((folder / "approved.md").is_file())
        self.post({**base, "yes": {"muscle": codes["muscle"]},
                   "no": {"female": {"print": codes["female"], "why": "The wrist is bent."}}})
        self.assertEqual(records.approved("pose", slug), {"david", "muscle"})
        data = self.live()["tracker"]
        row = next(e for e in data["list"] if e["slug"] == slug)
        self.assertEqual(row["steps"]["pose"], {"s": "fix", "t": "You asked for a change: Luna"})
        self.assertEqual(row["said"]["pose"]["female"]["why"], "The wrist is bent.")
        self.assertTrue(any(e["text"] == "Pressed Approve in the dashboard for Hercules. "
                                         "Pressed Not approved in the dashboard. Luna: The wrist is bent."
                            for e in data["activity"]))
        self.assertTrue((self.root / "progress.html").read_bytes() == page)
        self.manager.run()
        self.assertEqual(self.manager.show(job)["rounds"], 0)
        self.post({**base, "yes": {"gym_girl": codes["gym_girl"]}})
        self.manager.run()
        job = self.manager.show(job)
        self.assertEqual((job["state"], job["rounds"], job["findings"]), ("ben", 1, ["The wrist is bent."]))
        self.assertNotEqual(preview.read_bytes(), original)
        changed = next(e for e in self.live()["tracker"]["list"] if e["slug"] == slug)
        self.assertFalse(changed["said"]["pose"])
        self.assertTrue(all(s["ready"] and not s["ok"] and s["print"] != codes[s["body"]]
                            for s in changed["shots"]))

    def test_two_servers_share_the_decision_lock(self):
        path = self.root / "_manager/.local/dashboard.lock"
        with dashboard.decision_lock(self.root), contextlib.closing(sqlite3.connect(path, timeout=0)) as other:
            with self.assertRaises(sqlite3.OperationalError):
                other.execute("BEGIN EXCLUSIVE")
        with dashboard.decision_lock(self.root):
            pass

    def test_video_decisions_use_the_current_clip_check(self):
        slug, records = self.slug, self.records
        pretend.room_film(self.root, self.root, slug, ["david"])
        code = records.film_version(slug, "david")
        base = {"do": "decide", "kind": "film", "slug": slug}
        self.post({**base, "yes": {"david": code}}, expected=400)
        pretend.dump(records.REVIEWS / f"{slug}.film.json", {"exercise": slug, "step": "film", "date": now()[:10],
                      "checked": "Checked the pretend video.", "fix": [], "ask": [], "inputs": records.inputs(slug, "film"),
                      "reviewer": {"ai": "codex", "model": "pretend"}, "writer": {"ai": "claude", "model": "pretend"}})
        self.post({**base, "yes": {"david": code}})
        self.assertEqual(records.approved("film", slug), {"david"})
        self.post({**base, "no": {"david": {"print": code, "why": "Please fix the video."}}})
        row = next(e for e in self.live()["tracker"]["list"] if e["slug"] == slug)
        self.assertEqual(row["films"][0]["print"], code)
        self.assertTrue(row["films"][0]["ready"])
        self.assertFalse(row["films"][0]["ok"])
        self.assertEqual(row["steps"]["film"]["t"], "You asked for a change: David")

    def test_snapshot_keeps_open_jobs_and_latest_twenty_closed(self):
        root = self.root
        closed = []
        pretend.write(root / "fixture/closed-input.txt", "input")
        with self.manager.transaction(create=True) as db:
            for number in range(23):
                job = self.manager._validate({
                    "subject": f"closed-job-{number}", "step": "app", "goal": "Test the closed job list",
                    "inputs": ["fixture/closed-input.txt"], "outputs": ["fixture/closed-output.txt"],
                    "writer": "codex", "reviewer": "claude", "done_when": "It works", "stop_when": "It needs help",
                })
                id = self.manager._insert(db, job)
                closed.append(id)
                self.manager._save(db, self.manager._job(db, id), state="cancelled")
            id = self.manager._insert(db, {**job, "subject": "open-job", "needs": [closed[0]]})
        snapshot = self.live()["manager"]
        visible = {row["id"] for row in snapshot["jobs"]}
        self.assertIn(id, visible)
        row = next(row for row in snapshot["jobs"] if row["id"] == id)
        self.assertEqual(row["needs"], [{"id": closed[0], "subject": "closed-job-0",
                                        "step": "app", "state": "cancelled"}])
        self.assertTrue(visible.isdisjoint(closed[:3]))
        self.assertTrue(set(closed[3:]) <= visible)
        self.assertGreaterEqual(snapshot["counts"]["cancelled"], 23)
        self.assertEqual(set(snapshot["connected"]), set(self.manager.settings["workers"]))
        self.assertTrue(all(type(on) is bool for on in snapshot["connected"].values()))

    def test_the_office_only_shows(self):
        page = self.request("/progress.html")[1].decode("utf-8")
        self.assertIn('<a href="#office">Office</a>', page)
        start, end = page.index("const officeWorkers="), page.index("const jobById=")
        office = page[start:end]
        self.assertIn("function renderOffice(data)", office)
        for word in ("action(", "api(", "fetch(", "run(", "'POST'"):
            self.assertNotIn(word, office, "the office shows the work. Only the other pages have buttons that save")


class LocalTests(unittest.TestCase):
    def test_demo_refuses_the_real_project_and_a_folder_without_its_marker(self):
        with self.assertRaises(Refused):
            Manager(dashboard.ROOT, pretend=True)
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(Refused):
                Manager(Path(directory), pretend=True)

    def test_a_broken_database_has_no_public_manager_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fake = type("FakeManager", (), {"db": root / "manager.db", "status": lambda _: self.fail("read bad database")})()
            fake.db.write_bytes(b"broken")
            with patch.object(fake, "reader", side_effect=sqlite3.DatabaseError, create=True):
                self.assertIsNone(dashboard.manager_snapshot(root, fake))

    def test_startup_output_has_only_the_local_url(self):
        fake = type("FakeServer", (), {"hosts": ["127.0.0.1:8765"], "serve_forever": lambda _: None, "server_close": lambda _: None})
        output = io.StringIO()
        with patch.object(dashboard, "Server", return_value=fake()), contextlib.redirect_stdout(output):
            dashboard.serve(object(), 8765, False)
        self.assertEqual(output.getvalue().strip(), "Dashboard: http://127.0.0.1:8765/")


if __name__ == "__main__":
    unittest.main()
