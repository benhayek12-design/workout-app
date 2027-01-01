"""How many tokens each chat and each job used, by day.

Claude Code and Codex write every answer with its token counts on this computer. This reads only those counts, the time
and the title of the chat, never what anybody wrote. It remembers how far it read, so the next look takes a moment.
The result stays in _manager/.local/usage.json. Each job also gets its own counts in _manager/handovers/.
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path

KINDS = ("new", "again", "out")   # read for the first time, read again from the memory of the chat, written
# Opus 5.6 and GPT-6.3 Astra have the same steps, so one number fits both. Looked up on January 1, 2027:
# https://platform.claude.com/docs/en/about-claude/pricing and https://help.openai.com/en/articles/20001106-codex-rate-card
WEIGHTS = {"new": 1, "again": 0.05, "out": 5}
HEAD = 300_000   # so many letters at the beginning of a Codex chat show whether it is about this project
CHAT = {"claude": "CLAUDE_CODE_SESSION_ID", "codex": "CODEX_THREAD_ID"}   # each program tells its commands which chat they are in


def weigh(counts):
    return round(sum(counts.get(kind, 0) * weight for kind, weight in WEIGHTS.items()))


def add(total, counts, sign=1):
    for kind in KINDS:
        total[kind] = total.get(kind, 0) + sign * counts.get(kind, 0)
    return total


def from_report(usage):
    """The counts that a worker or a chat handed in. Both AIs use the same three names there."""
    again = usage.get("cached_input_tokens", usage.get("cache_read_input_tokens", 0))
    return {"new": max(0, usage.get("input_tokens", 0) - again), "again": again, "out": usage.get("output_tokens", 0)}


def to_report(counts):
    return {"input_tokens": counts["new"] + counts["again"], "cached_input_tokens": counts["again"],
            "output_tokens": counts["out"]} if any(counts.values()) else {}


def local_day(stamp):
    return f"{datetime.fromisoformat(stamp.replace('Z', '+00:00')).astimezone():%Y-%m-%d}"


class Ledger:
    def __init__(self, root, home=None):
        self.root, self.home = Path(root).resolve(), Path(home or Path.home())
        self.path = self.root / "_manager/.local/usage.json"
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}
        self.names = {}
        for key in ("files", "chats", "week"):
            self.data.setdefault(key, {})

    def update(self):
        before = json.dumps(self.data, sort_keys=True)
        self._codex_names()
        for ai, files in (("claude", self._claude_files()), ("codex", self._codex_files())):
            for path in files:
                try:
                    self._read(ai, path)
                except OSError:
                    continue   # the chat writes right now. The next look gets it
        if json.dumps(self.data, sort_keys=True) != before and self.path.parent.is_dir():
            temp = self.path.with_suffix(f".{os.getpid()}.tmp")
            temp.write_text(json.dumps(self.data), encoding="utf-8")
            try:
                os.replace(temp, self.path)
            except OSError:
                temp.unlink(missing_ok=True)   # another program reads it. Nothing is lost: the chats are still there
        return self

    def _claude_files(self):
        """Claude Code names the folder after the project. Chats inside a folder of the project count too."""
        name = re.sub(r"[^A-Za-z0-9]", "-", str(self.root))
        return [path for folder in (self.home / ".claude/projects").glob(name + "*")
                if folder.name == name or folder.name.startswith(name + "-") for path in folder.rglob("*.jsonl")]

    def _codex_files(self):
        return sorted((self.home / ".codex/sessions").glob("*/*/*/rollout-*.jsonl"))

    def _codex_names(self):
        try:
            lines = (self.home / ".codex/session_index.jsonl").read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return
        self.names = {}
        for line in lines:
            try:
                entry = json.loads(line)
                self.names[entry["id"]] = entry["thread_name"]
            except (ValueError, KeyError, TypeError):
                continue
        for id, chat in self.data["chats"].items():
            if chat["ai"] == "codex" and not chat["title"]:   # the name can come after the first words
                chat["title"] = self.names.get(id, "")[:120]

    def _read(self, ai, path):
        key = str(path.relative_to(self.home)).replace("\\", "/")
        state = self.data["files"].get(key) or {"at": 0, "chat": "", "last": {}}
        size, other = path.stat().st_size, state.get("other")   # other: it was not about this project when it was this long
        if size <= state["at"] or other is not None and (other >= HEAD or other == size):
            return
        with path.open("rb") as stream:
            if ai == "codex" and not state.get("chat"):
                state = {"at": 0, "chat": "", "last": {}}
                if not self._codex_start(stream.readline(), stream.read(HEAD), state):
                    self.data["files"][key] = {"at": 0, "other": size}
                    return
                stream.seek(0)
                stream.readline()
                state["at"] = stream.tell()
            stream.seek(state["at"])
            for line in stream:
                if not line.endswith(b"\n"):
                    break   # half a line. The rest comes later
                state["at"] += len(line)
                if b'"usage"' in line or b"-title" in line or b'"token_count"' in line:
                    try:
                        getattr(self, "_line_" + ai)(json.loads(line), state)
                    except (ValueError, KeyError, TypeError, AttributeError):
                        continue
        self.data["files"][key] = state

    def _chat(self, ai, id):
        return self.data["chats"].setdefault(id, {"ai": ai, "title": "", "days": {}})

    def _count(self, chat, stamp, counts, sign=1):
        add(chat["days"].setdefault(local_day(stamp), {}), counts, sign)
        chat["last"] = max(chat.get("last", ""), stamp)
        chat["first"] = min(chat.get("first", stamp), stamp)

    def _line_claude(self, entry, state):
        if entry.get("type") in ("custom-title", "ai-title"):
            title = entry.get("customTitle") or entry.get("aiTitle")
            chat = self._chat("claude", entry["sessionId"])
            if title and (entry["type"] == "custom-title" or not chat.get("named")):
                chat.update(title=title[:120], named=entry["type"] == "custom-title")
            return
        message = entry.get("message")
        if entry.get("type") != "assistant" or not message.get("usage") or not entry.get("timestamp"):
            return
        usage = message["usage"]
        counts = {"new": usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0),
                  "again": usage.get("cache_read_input_tokens", 0), "out": usage.get("output_tokens", 0)}
        chat, last = self._chat("claude", entry["sessionId"]), state["last"]
        if last.get("id") == message["id"]:   # one answer stands on several lines. Only its last count is right
            self._count(chat, last["time"], last["counts"], -1)
        self._count(chat, entry["timestamp"], counts)
        state["last"] = {"id": message["id"], "time": entry["timestamp"], "counts": counts}

    def _codex_start(self, line, head, state):
        """Is this a chat of this project? The app often starts a chat in a folder of its own, so the name of our folder
        near the beginning counts too. A helper of a chat counts for that chat."""
        try:
            about = json.loads(line)["payload"]
            chat, folder = about.get("session_id") or about["id"], str(self.root).lower()
            named = head.decode("utf-8", errors="replace").lower().replace("\\\\", "\\")
            if not (Path(about["cwd"]).is_relative_to(self.root) or chat in self.data["chats"] or folder in named):
                return False
            state.update(chat=chat, start=about["timestamp"])
        except (ValueError, KeyError, TypeError):
            return False
        chat = self._chat("codex", chat)
        chat["title"] = chat["title"] or self.names.get(state["chat"], "")[:120]
        return True

    def _line_codex(self, entry, state):
        about = entry["payload"]
        if about.get("type") != "token_count":
            return
        for window in ("primary", "secondary"):
            reading = (about.get("rate_limits") or {}).get(window)
            if reading and reading.get("window_minutes") == 10080:
                self.week("codex", reading["used_percent"], entry["timestamp"])
        usage = about.get("info") and about["info"].get("total_token_usage")
        if not usage or usage == state["last"]:
            return
        last, state["last"] = state["last"], usage
        if entry["timestamp"] < state["start"]:   # a helper begins with a copy of older lines
            return
        part = {key: usage[key] - last.get(key, 0) for key in ("input_tokens", "cached_input_tokens", "output_tokens")}
        if not last or min(part.values()) < 0:
            part = about["info"]["last_token_usage"]
        self._count(self._chat("codex", state["chat"]), entry["timestamp"], from_report(part))

    def week(self, ai, used, stamp):
        """The newest reading of each day: how full the week of this plan is."""
        days, day = self.data["week"].setdefault(ai, {}), local_day(stamp)
        if stamp >= days.get(day, {}).get("time", ""):
            days[day] = {"used": used, "time": stamp}

    def total(self, chat):
        """Everything that this chat used until now."""
        total = dict.fromkeys(KINDS, 0)
        for counts in self.data["chats"].get(chat, {}).get("days", {}).values():
            add(total, counts)
        return total


def here(ai):
    """The chat in which this command runs, or "". A Claude chat that takes a job for Codex is not a Codex chat."""
    return os.environ.get(CHAT[ai], "")


def report(manager):
    """Three lists for people: by day, by job and by chat. The reports say which job, the programs say which chat."""
    ledger = Ledger(manager.root).update()
    days, jobs = {}, {}
    def count(day, ai, counts):
        add(days.setdefault(day, {}).setdefault(ai, dict.fromkeys(KINDS, 0)), counts)

    for path in sorted((manager.root / "_manager/handovers").glob("*.jsonl")):
        for entry in manager.records.json_lines(path):
            if entry["ai"] not in CHAT or entry["role"] == "film":
                continue
            row = jobs.setdefault(entry["job"], {"job": entry["job"], "subject": entry["subject"], "step": entry["step"], "parts": 0,
                                                 "measured": 0, "last": "", "ais": {}})
            counts = from_report(entry["usage"])
            row["parts"] += 1
            row["last"] = max(row["last"], entry["time"])
            if any(counts.values()):
                row["measured"] += 1
                add(row["ais"].setdefault(entry["ai"], dict.fromkeys(KINDS, 0)), counts)
                if not entry.get("chat"):   # a worker in the background leaves no chat behind, so its report is the only place
                    count(entry["time"][:10], entry["ai"], counts)
    chats = []
    for id, chat in ledger.data["chats"].items():
        for day, counts in chat["days"].items():
            count(day, chat["ai"], counts)
        if chat["days"]:
            counts = ledger.total(id)
            chats.append({"chat": id, "ai": chat["ai"], "title": chat["title"] or f"{chat['ai'].title()} chat", "first": chat["first"],
                          "last": chat["last"], **counts, "units": weigh(counts)})
    for row in jobs.values():
        row["units"] = sum(weigh(counts) for counts in row["ais"].values())
        row["ais"] = {ai: dict(counts, units=weigh(counts)) for ai, counts in row["ais"].items()}
    return {"days": [{"day": day, **{ai: dict(counts, units=weigh(counts)) for ai, counts in sorted(days[day].items())}} for day in sorted(days)],
            "jobs": sorted(jobs.values(), key=lambda row: row["last"], reverse=True),
            "chats": sorted(chats, key=lambda row: row["last"], reverse=True),
            "week": {ai: [{"day": day, "used": week[day]["used"]} for day in sorted(week)] for ai, week in ledger.data["week"].items()}}
