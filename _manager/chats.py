"""Jobs for chats that Ben opens: take one, hand it in, and the public list with one card for each open job.

The list itself is the one in core.py. A worker in the background and a chat use the same jobs, the same checks and
the same locks. A chat works in the project folder and not in a copy, so this file compares the files before and after.
"""
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

if __package__:
    from . import steps, workers
    from .core import (ACTIVE, AIS, ANSWERED, ANSWERS, AWAY, CLOSED, CODES, GONE, LAST_TRY, OUTCOMES, READY, Manager, Refused, blank, dump,
                       first_change, includes, now, protected_for_chats, read_json, role, safe, worker_ai)
else:
    import steps
    import workers
    from core import (ACTIVE, AIS, ANSWERED, ANSWERS, AWAY, CLOSED, CODES, GONE, LAST_TRY, OUTCOMES, READY, Manager, Refused, blank, dump,
                      first_change, includes, now, protected_for_chats, read_json, role, safe, worker_ai)

START, END = "<!-- jobs:start -->", "<!-- jobs:end -->"
PAGES = "_manager/jobs"
MOST = 8000  # tokens of reading for one job
PICTURES = {".png", ".jpg", ".jpeg", ".webp"}
TEXT = {".md", ".txt", ".csv", ".json", ".jsonl", ".py", ".ts", ".tsx", ".css", ".html", ".js", ".mjs", ".yml", ".cmd"}
NOTES = ("START-HERE.md", "HISTORY.md")  # every chat may write what is true now
PUBLIC = ("number", "id", "subject", "step", "workspace", "stage", "title", "goal", "inputs", "support", "outputs", "writer",
          "reviewer", "done_when", "stop_when", "start", "needs", "after", "characters", "request", "tests", "next", "look",
          "question", "rank", "state", "reason", "rounds", "findings", "answers", "delivered", "report", "writer_model", "worker_role",
          "attempt", "starts", "stops", "return_state", "updated")


class Board(Manager):
    """The manager with the jobs of the chats."""

    # ---------- the list ----------

    def _open(self):
        """Make the database. A new computer, or a lost private folder, gets the open jobs back from the public list."""
        saved = self.root / PAGES / "list.json"
        with self.transaction(create=True) as db:
            if db.execute("SELECT 1 FROM jobs").fetchone() or not saved.is_file():
                return
            data = read_json(saved)
            for entry in data["jobs"]:
                job = {"base": {}, "failures": 0, "attempt": 0, "starts": 0, "pid": None, "pid_started": None, "folder": "",
                       "started": "", "usage": {}, "paused": False, **entry}
                del job["number"]
                db.execute("INSERT INTO jobs VALUES (?, ?, ?)", (entry["number"], job["id"], dump(job)))
                if job["delivered"]:
                    self._remember(db, job, job["delivered"])
            self._set_meta(db, "next_number", data["next_number"])
            for key, empty in (("stopped", []), ("failed", {})):
                self._set_meta(db, key, data.get(key, empty))

    def publish(self):
        """Write the open jobs for everybody: one card each, the list, and the table in START-HERE.md."""
        with self.records.one_at_a_time():  # read inside the lock, so a slower chat never writes an older list
            self._write_pages()

    def _write_pages(self):
        with self.reader() as db:
            if db is None:
                return
            numbers = dict(db.execute("SELECT id, number FROM jobs"))
            jobs = {job["id"]: job for job in self._jobs(db)}
            following = max([number + 1 for number in numbers.values()] + [self._meta(db, "next_number", 1)])
            stopped, failed = self._meta(db, "stopped", []), self._failed(db, jobs.values())
            changes = self._git_changes()
            why = {id: self._why(db, job, jobs, changes, chat=True) if job["state"] in READY else "" for id, job in jobs.items()}
        order = sorted((id for id, job in jobs.items() if job["state"] not in CLOSED), key=lambda id: jobs[id]["rank"])
        saved = []
        for id in order:
            entry = safe({key: jobs[id][key] for key in PUBLIC if key in jobs[id]}, self.root, 4000)
            if entry["state"] in ACTIVE:  # another computer does not know this chat or this worker
                entry["state"] = jobs[id].get("return_state", "queued")
            if entry["state"] == "to_film":  # and it does not have the private copy of the writer
                entry["state"] = jobs[id].get("wrote_from", "queued")
            if entry["state"] != jobs[id]["state"] and self._too_often(jobs[id], entry["state"]):  # no free start there either
                entry.update(return_state=entry["state"], state="stuck", reason=self._often(jobs[id]))
                stopped = list(dict.fromkeys([*stopped, id]))
            for key, over in (("needs", {"done"}), ("after", CLOSED)):  # a lost private folder never gets closed jobs back
                entry[key] = [other for other in jobs[id][key] if jobs.get(other, AWAY)["state"] not in over]
            saved.append(dict(entry, number=numbers[id]))
        pages = {f"{PAGES}/{id}.md": self._card(jobs[id], jobs, why[id]) for id in order}
        pages[f"{PAGES}/list.json"] = json.dumps(
            {"about": "The open jobs. The manager writes this file. Never edit it by hand.", "next_number": following, "stopped": stopped, "failed": failed,
             "jobs": saved}, ensure_ascii=False, indent=1) + "\n"
        for name, text in pages.items():
            self._replace(self.root / name, text)
        for path in (self.root / PAGES).glob("*.md"):
            if f"{PAGES}/{path.name}" not in pages:
                self.records.when_free(path.unlink)
        start = self.root / "START-HERE.md"
        text = self.records.read(start)
        if START in text and END in text:
            table = "\n".join(self._table([jobs[id] for id in order], why))
            before, rest = text.split(START, 1)
            self._replace(start, f"{before}{START}\n{table}\n{END}{rest.split(END, 1)[1]}")

    def _replace(self, path, text):
        if self.records.read(path) == text:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        self.records.when_free(lambda: path.write_text(text, encoding="utf-8", newline="\n"))

    def _title(self, job):
        if job["title"] or job["step"] not in steps.NEEDS:
            return job["title"] or job["goal"].rstrip(".")
        return f"{steps.names(self.root).get(job['subject'], job['subject'])}: {steps.NEEDS[job['step']]['name']}"

    def _state(self, job, why):
        """Who is next, and the state in words."""
        state, ai = job["state"], AIS[worker_ai(job)]
        if state in {"to_film", "filming"}:
            return "the film room", "makes the pictures" if state == "filming" else f"waits: {why}" if why else "ready for the pictures"
        if state in ACTIVE:
            since = datetime.fromisoformat(job["started"])
            old = "" if time.time() - since.timestamp() < 86400 else ". **Older than a day, so ask Ben**"
            who = "chat" if job.get("chat") else "worker"
            return AIS[job["reviewer" if state == "checking" else "writer"]], f"{'checking' if state == 'checking' else 'working'}: a {who} since {since:%B %d, %H:%M}{old}"
        if state == "ben":
            return "Ben", job["question"] or job["reason"]
        if state == "stuck":
            return "Ben" if self._needs_ben(job) else "the manager", f"stopped: {job['reason']}"
        if state in CLOSED:
            return "Nobody", "done" if state == "done" else "cancelled"
        words = {"queued": "open", "to_check": "ready to check", "to_fix": "needs a fix"}[state]
        return ai, f"waits: {why}" if why else words

    def _table(self, order, why):
        """One row for each piece of work. What follows by itself on the same subject stands in the row of its first job."""
        jobs = {job["id"]: job for job in order}
        before = {id: next((need for need in job["needs"] if need in jobs and jobs[need]["subject"] == job["subject"]), "")
                  for id, job in jobs.items()}
        follow = {}
        for id in jobs:
            first = id
            while before[first]:
                first = before[first]
            if first != id:
                name = {**steps.NEEDS, **steps.KINDS}.get(jobs[id]["step"], {"name": "app"})["name"]
                follow.setdefault(first, []).append(f", then [{name}]({PAGES}/{id}.md)")
        # A person does not know what ANIM-0002 is, so the table says its name.
        plain = lambda text: re.sub(r"Job ([A-Z]+-\d+)(?= )", lambda m: f"“{self._title(jobs[m[1]])}”" if m[1] in jobs else m[0],
                                    text).replace(". the ", ", the ")
        now_open, later = [], []
        for job in order:
            if before[job["id"]]:
                continue
            who, words = self._state(job, plain(why[job["id"]]))
            row = (f"| **{self._title(job)}**{''.join(follow.get(job['id'], []))} | {who} | {words} "
                   f"| [{job['id']}]({PAGES}/{job['id']}.md) |")
            (later if words.startswith("waits: ") else now_open).append(row.replace("\n", " "))
        head = ["| Job | Next | State | Card |", "|---|---|---|---|"]
        lines = ["", *head, *now_open, ""] if now_open else ["", "There is no open job right now.", ""]
        if later:
            lines += ["**These wait for another job, or for a yes:**", "", *head, *later, ""]
        return lines

    # ---------- the card ----------

    def reading(self, job):
        """(files to read, pictures to look at, tokens). About four letters are one token."""
        current = role(job)
        names = self._files(job["inputs"])
        if current == "check" or job["state"] in {"to_fix", "working"} and job["delivered"]:
            names = list(dict.fromkeys(self._outputs(job) + names))
        pictures = [name for name in names if Path(name).suffix.lower() in PICTURES]
        texts = [name for name in names if Path(name).suffix.lower() in TEXT and (self.root / name).is_file()]
        letters = sum(len(self.records.read(self.root / name)) for name in texts)
        return [name for name in names if name not in pictures], pictures, letters // 4

    def _base(self, job):
        """What this job is about, as it is now. The checker of a pose answers form-check.md, so that one may change."""
        files = self._versions(job["inputs"]) | self._delivery(job)
        return {name: code for name, code in files.items() if job["step"] != "pose" or Path(name).name not in {ANSWERED, CODES}}

    def _film_lines(self, job, current):
        """What a chat needs for a pose or a video: the film room, the sheets and the questions."""
        slug, pose = job["subject"], job["step"] == "pose"
        if current != "check":
            return ["## The film room", "", ("Write `motion.json`. Then this makes everything else: it measures, films and prepares the form "
                    "check, in about 6 minutes. Look at the pictures yourself before you hand in." if pose else
                    "Nothing is written by hand here. This films the approved pose and checks the videos, in about 8 minutes."),
                    "", "```", f"python -B animations/_tools/room.py {slug}{'' if pose else ' --film'}", "```", ""]
        lines = ["## What to look at", "", "You cannot play a video from here, so make sheets with its pictures, and look at each one. "
                 f"{'`numbers.md`' if pose else 'The check page of each video'} says what a script measured.", "", "```",
                 f"python -B animations/_tools/sheets.py {slug}{' --pose' if pose else ''}", "```", ""]
        if pose:
            asked = steps.questions(self.root, slug)
            names = ", ".join(self.records.NAMES[b] for b in self.records.bodies())
            lines += ["## Answer each question", "", f"From the pictures only, in the order {names}. "
                      f"Hand in one `--answer` for each: `--answer \"1: {' '.join(['yes'] * len(self.records.bodies()))}\"`. "
                      "A no belongs into `--fix` too.", "", *(f"{n}. {text}" for n, text in enumerate(asked, 1)), ""]
        return lines

    def _note(self, job):
        """Who poses an exercise may also write in its note. Nobody checks that page, so it is no output."""
        return [steps.NOTE.format(slug=job["subject"])] if job["step"] == "pose" and role(job) == "write" else []

    def _changes(self, job, texts):
        """How a checker sees only what changed. The files of the job can be long, and most of it was checked before."""
        also = list((job.get("report") or {}).get("also", {}))
        listed = [self._git(*ask, "-z", "--", *job["outputs"], *also) for ask in (["ls-files"], ["ls-tree", "-r", "--name-only", "HEAD"])]
        known = [name for name in "\0".join(listed).split("\0") if name]   # a deleted file is still in the last save
        old = [rule for rule in dict.fromkeys([*job["outputs"], *also]) if any(includes(rule, name) for name in known)]
        return ["   See first what changed. A file that is not in this list is new, so read all of it:", "", "```",
                "git diff HEAD -- " + " ".join(f'"{name}"' if " " in name else name for name in old), "```", ""] if old else []

    def _outputs(self, job):
        return self._files(job["outputs"], outputs=True, chat=job["step"] in steps.KINDS)

    def _card(self, job, jobs, why=""):
        current = role(job)
        who, words = self._state(job, why)
        link = lambda name: (f"[{name}](../../{name.replace(' ', '%20')})" if (self.root / name).exists()
                             else f"`{name}`, which is new")
        shown = lambda names: "\n".join(f"   - {link(name)}" for name in names) or "   - nothing"
        try:
            texts, pictures, tokens = self.reading(job)
        except (OSError, Refused):
            texts, pictures, tokens = job["inputs"], [], 0
        other = AIS[job["reviewer"]]
        needs = [f"{id}, {jobs[id]['state']}" for id in job["needs"] + job["after"] if id in jobs]
        closed = [job["id"] for job in jobs.values() if job["state"] in CLOSED]
        needs = [text for text in needs if text.split(",")[0] not in closed]
        tests = "\n".join(f"   - `python -B {test}`" for test in job["tests"])
        lines = [f"# {job['id']} · {self._title(job)}", "",
                 f"The manager writes this card. Never edit it by hand. **{who}** is next: {words}.", "",
                 f"1. **Goal.** {job['goal']}",
                 f"2. **Read** only this, about {tokens:,} tokens:", shown(texts)]
        if pictures:
            lines += ["   Look at these pictures:", shown(pictures)]
        if job["support"]:
            lines += ["   Open these only when you need them:", shown(job["support"])]
        if current == "check" and job["step"] not in steps.NEEDS:
            lines += self._changes(job, texts)
        lines += ["3. **You may change** " + ("nothing. You only report." if current == "check" else "only this:\n" + shown([*job["outputs"], *self._note(job)])),
                  f"4. **Waits for:** {'; '.join(needs) or why or 'nothing'}.",
                  f"5. **What comes out:** {'your report' if current == 'check' else 'the files of point 3'}{', for ' + ', '.join(self.records.NAMES.get(b, b) for b in job['characters']) if job['characters'] else ''}.",
                  f"6. **How it is checked:** {other} reads the files and answers point by point."
                  + (f" The manager runs these tests when you hand it in:\n{tests}" if tests else ""),
                  f"7. **Who checks:** {other}. {AIS[job['writer']]} makes it. Nobody swaps.",
                  "8. **If it fails:** the card comes back with the faults. After three rounds, or nine starts, it stops, and Ben hears it. See [the rescue page](../rescue.md).",
                  f"9. **Done when:** {job['done_when']}",
                  f"10. **What comes next:** {job['next'] or ('Ben looks at it.' if job['look'] or job['step'] in {'pose', 'film'} else 'the next free job in the list.')}", ""]
        if job["stop_when"]:
            lines += [f"**Stop and ask when:** {job['stop_when']}", ""]
        if job["state"] not in CLOSED:
            lines += [f"**Time.** A worker in the background stops after {self.settings['max_minutes'][current]} minutes. A chat that cannot finish today gives the job back and says how far it got.", ""]
        if job["step"] in {"pose", "film"} and job["state"] in READY | ACTIVE and not why:
            lines += self._film_lines(job, current)
        if job["findings"] and job["state"] in {"to_fix", "working", "stuck"}:
            lines += ["## Correct these faults first", "", *(f"- {text}" for text in job["findings"]), ""]
            if self._last_try(job):
                lines += [f"**{LAST_TRY}** [The rescue page](../rescue.md) says how: look up how professionals solve it, and name "
                          "the page with `--source`.", ""]
        if current == "check" and (report := job.get("report")):
            said = [("Did", report["done"]), ("Tested", report["checks"]), ("Not sure about", report["findings"])]
            lines += [f"## What {AIS[job['writer']]} says about it", "", "Believe the files, not this. Look first at what it is not sure about.", "",
                      *(f"- **{word}:** {' '.join(texts)}" for word, texts in said if texts),
                      *(f"- **Changed too:** {link(name)}. {reason}" for name, reason in report["also"].items()), ""]
        if job["answers"]:
            lines += ["## Ben said", "", *(f"- {text}" for text in job["answers"]), ""]
        if job["state"] in READY and not why or job["state"] in ACTIVE:
            command = f"python -B _manager/manager.py hand-in {job['id']}"
            give = (f'{command} --model "your model" --result pass --checked "what you compared"'
                    if current == "check" else
                    f'{command} --model "your model" --result done --did "what changed" --tested "what you tested" --unsure "what you are not sure about"')
            lines += ["## Take it, and hand it in", "", "From the main folder:", "", "```",
                      f"python -B _manager/manager.py take {job['id']} --ai {worker_ai(job)}", give, "```", ""]
            lines += (["You only report. Change no file. For a fault use `--result fix --fix \"the place, what is wrong, what it must say\"`, once for each fault. For a question that only Ben can answer use `--result ask --ask \"the question\"`."]
                      if current == "check" else
                      ["For a question that only Ben can answer use `--result ask --question \"the question\"`. If you cannot go on, use `give-back` with `--why`. Never approve anything, and never push."])
            lines += [""]
        return safe("\n".join(lines), self.root, 20000).rstrip() + "\n"

    def card(self, id):
        with self.reader() as db:
            job = self._job(db, id)
            jobs = {row["id"]: row for row in self._jobs(db)}
            why = self._why(db, job, jobs, self._git_changes(), chat=True) if job["state"] in READY else ""
        return self._card(job, jobs, why)

    # ---------- what changed in the folder ----------

    def _git(self, *args, given=None):
        done = subprocess.run(["git", "--no-optional-locks", *args], cwd=self.root, env=workers.git_env(self.pretend),
                              input=given, capture_output=True, timeout=60)
        if done.returncode:
            raise Refused("Git could not compare the files")
        return done.stdout.decode("utf-8", errors="surrogateescape")

    def _codes(self, names):
        """Git's own code for each file as it is now. Line endings do not count."""
        there = [name for name in names if (self.root / name).is_file()]
        codes = self._git("hash-object", "--stdin-paths", given=("\n".join(there) + "\n").encode()).split() if there else []
        return dict(zip(there, codes, strict=True))

    def _photo(self):
        """The files of the project as they are now: the last save in Git, and every file that differs from it."""
        changes = self._git_changes()
        if changes is None:
            raise Refused("Git could not say which files have unsaved work")
        return {"commit": self._git("rev-parse", "HEAD").strip(), "files": self._codes(changes), "changed": changes}

    def _changed_since(self, photo):
        """Every file whose content is not the same any more as when the chat took the job."""
        after = self._photo()
        names = {*photo["changed"], *after["changed"]}
        if photo["commit"] != after["commit"]:
            names |= {*self._git("diff", "--name-only", "-z", "--no-renames", photo["commit"], after["commit"]).split("\0")} - {""}
        committed = {}
        for line in self._git("ls-tree", "-r", "-z", photo["commit"]).split("\0"):
            if line:
                details, name = line.split("\t", 1)
                committed[name] = details.split()[2]
        codes = self._codes(sorted(names))
        before = lambda name: photo["files"].get(name, "") if name in photo["changed"] else committed.get(name, "")
        return sorted(name for name in names if before(name) != codes.get(name, ""))

    # ---------- how well each AI does each kind of job ----------

    def score(self):
        """Counts from the reports, the checks and Ben's answers. {(AI, step): numbers} for the maker and for the checker.
        Only a check that said pass or fault counts, and no question to Ben. A chat does not know its tokens, so they only
        count for workers in the background."""
        jobs, made, checked = {}, {}, {}
        for path in sorted((self.root / "_manager/handovers").glob("*.jsonl")):
            for entry in self.records.json_lines(path):
                jobs.setdefault(entry["job"], []).append(entry)

        def row(table, ai, step):
            return table.setdefault((ai, step), dict.fromkeys(("jobs", "at_once", "checks", "faults", "ben_no", "tokens", "counted"), 0))

        def spent(entry):
            return sum(entry["usage"].get(key, 0) for key in ("input_tokens", "output_tokens"))

        def other(ai):
            return next(name for name in AIS if name != ai)

        for entries in jobs.values():
            looks = [entry for entry in entries if entry["role"] == "check" and not entry["question"]
                     and entry["result"] != "to_check"  # the files changed during this check, so it says nothing
                     and (entry["findings"] or entry["result"] in ("done", "ben"))]
            if not looks:
                continue
            step, checker = looks[0]["step"], looks[0]["ai"]
            maker = next((entry["ai"] for entry in entries if entry["role"] == "write"), other(checker))
            for table, ai, kind in ((made, maker, "write"), (checked, checker, "check")):
                line, tokens = row(table, ai, step), [spent(entry) for entry in entries if entry["role"] == kind]
                line["jobs"] += 1
                line["at_once"] += not looks[0]["findings"]
                line["checks"] += len(looks)
                line["faults"] += sum(len(entry["findings"]) for entry in looks)
                line["tokens"] += sum(tokens)
                line["counted"] += any(tokens)
        for entry in self.records.json_lines(self.root / "_manager/decisions.jsonl"):
            if entry.get("yes") is False and (entries := jobs.get(entry["job"])):
                checker = next((old["ai"] for old in entries if old["role"] == "check"), "")
                if checker:
                    row(made, other(checker), entry["step"])["ben_no"] += 1
                    row(checked, checker, entry["step"])["ben_no"] += 1
        for entry in self.records.json_lines(self.root / "animations/stages/approval-history.jsonl"):
            check = entry.get("check") or {}  # approve.py writes it since January 1, 2027. Before that, nobody knows whose work it was
            if entry["not_approved"] and {check.get("writer"), check.get("reviewer")} == set(AIS):
                row(made, check["writer"], entry["kind"])["ben_no"] += 1
                row(checked, check["reviewer"], entry["kind"])["ben_no"] += 1
        return {"made": made, "checked": checked}

    # ---------- take, hand in, give back ----------

    def _next(self, db, ai, changes, id=None):
        """(the next free job for this company, why the others are not free). Checks come first, then repairs."""
        jobs = {job["id"]: job for job in self._jobs(db)}
        if id is not None and id not in jobs:
            raise Refused(f"There is no job {id}")
        first, reasons = {"to_check": 0, "to_fix": 1, "queued": 2}, []
        for job in sorted((jobs[id],) if id else jobs.values(), key=lambda job: (job["rank"], first.get(job["state"], 3))):
            if job["state"] not in READY:
                reasons += [f"{job['id']} is {job['state']}. {job['reason']}".strip()] if id else []
            elif worker_ai(job) != ai:
                reasons += [f"{job['id']} is for {AIS[worker_ai(job)]} now"] if id else []
            elif why := self._why(db, job, jobs, changes, chat=True):
                reasons.append(f"{job['id']} waits. {why}")
            else:
                return job, reasons
        return None, reasons

    def free(self, ai):
        """The name of the next free job for this company, or ""."""
        with self.reader() as db:
            job = self._next(db, ai, self._git_changes())[0]
        return job["id"] if job else ""

    def take(self, ai, id=None):
        """Give one job to a chat of this company. Two chats never get the same job or the same file."""
        self._open()
        self._look_again([])
        photo = self._photo()
        with self.transaction() as db:
            chosen, reasons = self._next(db, ai, photo["changed"], id)
            if chosen is None:
                more = [] if id else ["", "The texts of the next exercises can always be made. Add some, then take again:",
                                      "python -B _manager/manager.py plan --until brief --next 3"]
                raise Refused("\n".join([f"There is no free job for {AIS[ai]} right now.", *reasons, *more]))
            current = "check" if role(chosen) == "check" else "write"  # a chat can start the film room itself
            self._save(db, chosen, state="checking" if current == "check" else "working", return_state=chosen["state"],
                       worker_role=current, worker_model="", attempt=chosen["attempt"] + 1, starts=chosen.get("starts", 0) + 1, chat={"ai": ai, "photo": photo},
                       pid=None, pid_started=None, folder="", started=now(), started_at=time.time(), reason="",
                       base=self._base(chosen))
            taken = chosen["id"]
        self.publish()
        return taken

    def _mine(self, id):
        with self.reader() as db:
            job = self._job(db, id)
            others = [row for row in self._jobs(db) if row["id"] != id and row["state"] in ACTIVE and row.get("chat")]
        if job["state"] not in ACTIVE or not job.get("chat"):
            raise Refused(f"No chat works on {id}. Take it first")
        return job, others

    def _strangers(self, job, others, also):
        """Changed files that belong to no job. {name: why} in also is what the chat says about them."""
        changed = self._changed_since(job["chat"]["photo"])
        mine = [*job["outputs"], *self._note(job)] if job["worker_role"] == "write" else []
        taken = [rule for other in others if other["worker_role"] == "write" for rule in other["outputs"]]
        with self.reader() as db:
            known = [name for name in changed if self._written(db, name, self.records.version(self.root / name) or GONE)]
        loose = [name for name in changed if name not in known and not self._from_ben(name)
                 and not any(includes(rule, name) for rule in (*mine, *taken, *ANSWERS, *NOTES))]
        return changed, [name for name in loose if name not in also or protected_for_chats(name)]

    def _from_ben(self, name):
        """Is this approved.md exactly what the approval script writes for Ben's last answers? Only that one counts."""
        found = re.fullmatch(r"animations/stages/(03_animate|04_render)/output/([a-z0-9-]+)/approved\.md", name)
        if not found:
            return False
        kind, slug = {"03_animate": "pose", "04_render": "film"}[found[1]], found[2]
        saved = {}
        for entry in self.records.json_lines(self.root / "animations/stages/approval-history.jsonl"):
            if entry.get("kind") == kind and entry.get("exercise") == slug:
                saved.update(entry.get("approved", {}))
                for body in entry.get("not_approved", {}):
                    saved.pop(body, None)
        given = {body: entry["version"] for body, entry in self.records.approval(kind, slug).items()}
        return all(saved.get(body) == code for body, code in given.items())

    def hand_in(self, id, result, model, also=None, **report):
        """The result of a chat. The manager looks at the files itself, and runs the tests of the job."""
        job, others = self._mine(id)
        current = job["worker_role"]
        possible = sorted(OUTCOMES[current] - {"blocked"})
        if result not in possible:
            raise Refused(f"For this job the result is one of: {', '.join(possible)}. If you cannot go on, use give-back")
        if not model.strip():
            raise Refused("Say which model you are")
        also = also or {}
        empty = blank(current, job["step"])
        full = {**empty, **{key: value for key, value in report.items() if value}, "result": result, "model": model}
        if unknown := set(full) - set(empty):
            raise Refused(f"This does not belong to a {current} job: {sorted(unknown)[0]}")
        changed, strangers = self._strangers(job, others, also)
        if strangers:
            raise Refused("\n".join(["These files changed, but they are not part of this job:", *(f"  {name}" for name in strangers),
                                     "Undo your change, or say why with --also \"FILE=why\". The checker reads that. "
                                     "If you did not change them, another chat did. Then say that."]))
        if also:
            full["remaining" if current == "write" else "checked"] = (
                full["remaining"] + [f"Also changed: {name}, {why}" for name, why in also.items()] if current == "write"
                else f"{full['checked']} Also changed: {', '.join(also)}")
        if current == "write":
            self._hand_in_work(job, full, changed, also)
        else:
            self._hand_in_check(job, full)
        self.publish()
        return self.show(id)["state"]

    def _hand_in_work(self, job, result, changed, also):
        if result["result"] == "ask":
            if not result["question"].strip():
                raise Refused("Write the question for Ben")
            self._keep(job)
            self._settle(job, self._finish, result, "ben", result["question"], question=result["question"], chat=None)
            return
        for name in job["outputs"]:
            if self._missing(name, output=True, chat=job["step"] in steps.KINDS):
                raise Refused(f"This is not there yet: {name}")
        if not result["done"]:
            raise Refused("Say what you did with --did")
        if job["return_state"] == "to_fix" and not any(includes(rule, name) for name in changed for rule in job["outputs"]):
            raise Refused("None of the files that you may change did change. So the faults are still there")
        problems = self._tests(job) + (
            steps.script_check(job["step"], job["subject"], self.root, self.root, job["characters"])
            if job["step"] in steps.NEEDS else [])
        if problems:
            raise Refused("\n".join(["The tests do not pass, so it is not handed in:", *(f"  {text}" for text in problems)]))
        if job["tests"]:
            result = dict(result, checks=result["checks"] + [f"The manager ran {test}: pass" for test in job["tests"]])
        delivered = self._delivery(job)
        gone = [name for name in changed if not (self.root / name).is_file() and any(includes(rule, name) for rule in job["outputs"])]
        with self._current(job) as (db, current):
            if current is None:
                raise Refused("This job changed in the meantime. Look at its card again")
            self._finish(db, current, result, "to_check", delivered=delivered, writer_model=result["model"],
                         return_state="to_check", question="", failures=0, chat=None,
                         report={key: result[key] for key in ("done", "checks", "findings")} | {"also": also})
            self._remember(db, current, delivered | dict.fromkeys(gone, GONE)
                           | {name: self.records.version(self.root / name) or GONE for name in also})

    def _tests(self, job):
        """Run the tests of this job at the same time. What a chat says about its tests is no proof."""
        def one(test):
            try:
                done = subprocess.run([sys.executable, "-B", *test.split(" ")], cwd=self.root, capture_output=True,
                                      text=True, encoding="utf-8", errors="replace", timeout=900)
            except (OSError, subprocess.SubprocessError) as exc:
                return f"{test} could not run: {type(exc).__name__}"
            lines = (done.stdout + done.stderr).strip().splitlines()
            bad = [n for n, line in enumerate(lines) if line.startswith(("FAIL:", "ERROR:"))]  # a test may print more after its faults
            ends = [next((m for m in range(n + 3, len(lines)) if not lines[m].strip() or lines[m].startswith("=====")), len(lines)) for n in bad[:3]]
            tail = "\n    ".join(line for n, end in zip(bad, ends) for line in lines[n:n + 2] + lines[max(n + 2, end - 20):end]) if bad else "\n    ".join(lines[-12:])
            return f"{test} failed.\n    {tail}" if done.returncode else ""
        with ThreadPoolExecutor(4) as pool:
            return [text for text in pool.map(one, job["tests"]) if text]

    def _hand_in_check(self, job, result):
        outcome = result["result"]
        if (outcome == "pass" and (result["fix"] or result["ask"]) or outcome == "fix" and not result["fix"]
                or outcome == "ask" and not result["ask"]):
            raise Refused("The result does not fit the faults or the questions")
        if not result["checked"].strip():
            raise Refused("Say what you compared with --checked")
        moved = first_change(job["base"], self._base(job))
        if moved:
            self._settle(job, self._finish, result, "to_check", f"{moved} changed during the check, so check again", chat=None)
            return
        if job["step"] == "pose" and outcome != "ask":
            if wrong := self._answer_form(job, result):
                raise Refused(wrong)
            if outcome == "pass" and (problems := self._script_check(job, self.root, answered=True)):
                raise Refused(problems[0])
        if job["step"] in steps.NEEDS and (problem := self._save_review(job, result)):
            raise Refused(f"The check is not saved yet. {problem}")
        with self._current(job) as (db, current):
            if current is None:
                raise Refused("This job changed in the meantime. Look at its card again")
            current["chat"] = None
            if outcome == "pass" and job["look"]:
                self._finish(db, current, result, "ben", job["look"], question=job["look"], failures=0)
            else:
                self._finish_check(db, current, result, True)

    def _save_review(self, job, result):
        """Save the official record, for the exact files that the checker saw. Say why when it did not work."""
        seen = self.records.inputs(job["subject"], job["step"])
        if moved := next((name for name, code in seen.items() if job["base"].get(name, code) != code), ""):
            return f"{moved} changed during the check"
        command = [sys.executable, "-B", "tools/record_review.py", job["subject"], job["step"], "--writer", job["writer"],
                   "--reviewer", job["reviewer"], "--writer-model", job["writer_model"] or "unknown",
                   "--reviewer-model", safe(result["model"], self.root, 4000), "--checked", safe(result["checked"], self.root, 4000),
                   "--versions", json.dumps(seen)]
        for key in ("fix", "ask"):
            for text in result[key]:
                command += [f"--{key}", safe(text, self.root, 4000)]
        done = subprocess.run(command, cwd=self.root / "exercise-cards", capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=300)
        if done.returncode:
            return (done.stderr or done.stdout).strip()[-600:] or "The script that saves it stopped"
        return "" if self.records.review(job["subject"], job["step"])[0] == result["result"] else "The saved check says something else"

    def _keep(self, job):
        """The half-done files belong to this company, so its next chat can go on with them. A file that this chat did not
        change stays the work of whoever wrote it."""
        changed = self._changed_since(job["chat"]["photo"])
        with self._current(job) as (db, current):
            if current is not None:
                made = self._delivery(current)
                gone = [name for name in changed if not (self.root / name).is_file() and any(includes(rule, name) for rule in current["outputs"])]
                self._remember(db, dict(current, writer_model="unknown"),
                               {name: made[name] for name in changed if name in made} | dict.fromkeys(gone, GONE))

    def give_back(self, id, why):
        """A chat cannot go on, or it is gone. The job is free again, with the reason on its card."""
        if not why.strip():
            raise Refused("Say why")
        job, _ = self._mine(id)
        if job["worker_role"] == "write":
            self._keep(job)
        result = {**blank(job["worker_role"], job["step"]), "model": "unknown"}
        result["remaining" if job["worker_role"] == "write" else "checked"] = [why] if job["worker_role"] == "write" else why
        self._settle(job, self._finish, result, job["return_state"], f"Given back: {why}", chat=None)
        self.publish()

    # ---------- every change also writes the public list ----------

    def add(self, job):
        self._open()
        job = self._validate(job)
        if job["step"] in steps.KINDS:
            tokens = self.reading(dict(job, state="queued", delivered={}))[2]
            if tokens > MOST:
                raise Refused(f"This job needs about {tokens:,} tokens of reading. The most is {MOST:,}. Split the job, "
                              "or move files that are only looked up to support")
        id = super().add(job)
        self.publish()
        return id

    def plan(self, slugs, until, writer=None, characters=None, **kwargs):
        """The jobs of each exercise up to this step. "install" also adds the last one: the videos go into the app."""
        self._open()
        result = super().plan(slugs, "film" if until == "install" else until, writer, characters, **kwargs)
        for slug in dict.fromkeys(slugs) if until == "install" else ():
            with self.reader() as db:
                mine = {job["step"]: job["id"] for job in self._jobs(db) if job["subject"] == slug and job["state"] not in CLOSED}
            filmed = steps.state(self.records, self.root, slug, "film", characters) == "done"
            if "install" not in mine and ("film" in mine or filmed):
                job = dict(steps.install(self.records, self.root, slug, writer or "claude"), needs=[mine["film"]] if "film" in mine else [])
                result["added"].append(super().add(job))
        self.publish()
        return result

    def next_exercises(self, until, *args, **kwargs):
        return super().next_exercises("film" if until == "install" else until, *args, **kwargs)

    def _tick(self):
        done = super()._tick()
        if done["started"] or done["finished"]:
            self.publish()
        return done

    def run(self, *args, **kwargs):
        try:
            return super().run(*args, **kwargs)
        finally:
            self.publish()

    def answer(self, *args, **kwargs):
        super().answer(*args, **kwargs)
        self.publish()

    def cancel(self, id):
        super().cancel(id)
        self.publish()

    def book(self, ai, why):
        self._open()  # an empty list must never take the place of the public one
        return super().book(ai, why)

    def retry(self, id, ben_said=None):
        super().retry(id, ben_said)
        self.publish()

    def _pause(self, id, paused):
        self._open()
        super()._pause(id, paused)
        self.publish()
