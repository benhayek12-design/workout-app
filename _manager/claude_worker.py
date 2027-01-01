"""Claude on Windows, with tools that only read. As a writer it returns the text of its files, and this program writes
them into the private copy. The manager supplies the task after commit."""
import base64
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

if __package__:
    from . import codex_worker as common
else:
    # Isolated Python leaves the wrapper's own directory off the search path.
    if __name__ == "__main__":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    import codex_worker as common

EXTRA_ENV = {"DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
# With the second setting /usage repeats an old saved reading, so the plan question goes without it.
USAGE_ENV = {"DISABLE_AUTOUPDATER": "1"}
MAX_READING_AGE = 600
OPTIONS = ["--restricted", "--safe-mode", "--setting-sources", "", "--strict-mcp-config"]
TOOLS = ("Read", "Glob", "Grep")
MAX_BUDGET_USD = 5  # On a plan this caps the estimated size of a job. There is no charge.
MOST_TEXT = 400_000  # letters in one file. A form sheet has about 2,500
PROBLEMS = {"sandbox": "Claude could not confirm the required read-only settings",
            "timeout": common.PROBLEMS["timeout"],
            "failed": "Claude failed or did not complete the job",
            "invalid": "Claude did not return a valid result",
            "program": "The verified Claude program changed or could not start",
            "picture": common.PROBLEMS["picture"]}


def program():
    if os.name != "nt":
        raise ValueError("Real Claude jobs require Windows")
    exe = Path(os.environ["LOCALAPPDATA"]) / ("Microsoft/WinGet/Packages/"
        "Anthropic.ClaudeCode_Microsoft.Winget.Source_8wekyb3d8bbwe/claude.exe")
    if not exe.is_absolute() or exe.resolve() != exe or exe.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Unsafe Claude installation path")
    with common.pinned(exe) as version:
        if not common.signed(exe, version, ("Anthropic, PBC",)):
            raise ValueError("Windows could not verify the Anthropic signature on Claude")
    return [str(exe)], version


def query(binary, args, extra_env=EXTRA_ENV):
    prefix, version = binary
    with common.launch([*prefix, *args], version, common.system32(), extra_env=extra_env) as process:
        try:
            output, _ = process.communicate(timeout=common.PATIENCE)
        except subprocess.TimeoutExpired:
            process.kill()
            raise
        if process.returncode:
            raise ValueError
        return json.loads(output)


def reading_age():
    """Without a connection Claude repeats its last saved reading. Take only the time when it was saved."""
    data = json.loads((Path(os.environ["USERPROFILE"]) / ".claude.json").read_text(encoding="utf-8"))
    return time.time() - (data.get("cachedUsageUtilization") or {}).get("fetchedAtMs", 0) / 1000


def reset_time(line):
    match = re.search(r"\bresets ([A-Za-z]{3} \d{1,2}), (?:(\d{4}), )?(\d{1,2})(:\d\d)?([ap]m)\b", line)
    if not match:
        return None
    day, year, hour, minutes, period = match.groups()
    now = datetime.now()
    if not year:
        year = now.year + (now.month == 12 and day.startswith("Jan"))
    try:
        reset = datetime.strptime(f"{day} {year} {hour}{minutes or ':00'}{period}", "%b %d %Y %I:%M%p")
        return int(reset.timestamp()) if reset > now else None
    except (ValueError, OverflowError, OSError):
        return None


def read_usage(data, limit):
    if data.get("local_command") != "usage" or data.get("is_error") is not False:
        raise ValueError
    lines = [line.strip() for line in data["result"].splitlines()]
    if "You are currently using your subscription to power your Claude Code usage" not in lines:
        return {"reason": "Claude could not confirm subscription usage"}
    required = {"Current session", "Current week (all models)"}
    windows = []
    for line in lines:
        if not line.startswith("Current "):
            continue
        name, _, rest = line.partition(":")
        required.discard(name)
        match = re.match(r"\s*(\d{1,3})% used\b", rest)
        used = int(match[1]) if match else None
        if used is not None and used > 100:
            used = None
        windows.append([used, reset_time(rest)])
    plan = {"reason": "", "windows": windows}
    if required or any(used is None for used, _ in windows):
        plan["reason"] = "Could not read the Claude plan percentages"
        plan["until"] = time.time() + 1800
    elif blocked := [reset for used, reset in windows if used >= limit]:
        plan["reason"] = "Claude reached the plan limit"
        plan["until"] = time.time() + 1800 if None in blocked else max(blocked)
    return plan


def plan(limit):
    """Discard account details and all usage text, including errors."""
    try:
        binary = program()
    except subprocess.TimeoutExpired:
        return None, common.busy("Claude")
    except (OSError, KeyError, ValueError, subprocess.SubprocessError):
        return None, {"reason": "Could not verify the Claude program and Anthropic signature"}
    try:
        auth = query(binary, ["auth", "status"])
        if (auth.get("loggedIn") is not True or auth.get("authMethod") != "claude.ai"
                or auth.get("apiProvider") != "firstParty"):
            return None, {"reason": "Claude needs a first-party claude.ai sign-in"}
        for _ in range(2):
            # Look at the age first. Then even a repeated answer is fresh. An old one is renewed by the first question.
            fresh = -60 < reading_age() < MAX_READING_AGE
            usage = query(binary, ["-p", *OPTIONS, "--tools", "", "--permission-mode", "dontAsk",
                                   "--no-session-persistence", "--no-chrome", "--output-format", "json", "/usage"],
                          USAGE_ENV)
            if fresh:
                return binary, read_usage(usage, limit)
        return None, {"reason": "Claude gave only an old plan reading", "until": time.time() + 300}
    except subprocess.TimeoutExpired:
        return None, common.busy("Claude")
    except (AttributeError, KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError):
        return None, {"reason": "Could not read the Claude sign-in or plan usage"}


def command(prefix, folder, role, config):
    if role not in ("check", "write"):
        raise ValueError("Claude checks or writes. Nothing else")
    model, effort = config["model"], config["effort"]
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", model)
            or effort not in ("low", "medium", "high", "max")):
        raise ValueError("Invalid Claude model or effort")
    return [*prefix, "-p", "--model", model, "--effort", effort, *OPTIONS,
            "--tools", ",".join(TOOLS), "--permission-mode", "dontAsk", "--permission-prompts", "none",
            "--no-session-persistence", "--no-chrome", "--disable-slash-commands",
            "--settings", '{"permissions":{"blockReadsOutsideWorkingDirectories":true}}',
            "--max-budget-usd", str(MAX_BUDGET_USD), "--input-format", "stream-json",
            "--output-format", "stream-json", "--verbose", "--json-schema",
            (folder / "schema.json").read_text(encoding="utf-8")]


def counts(usage):
    received, sent = usage["input_tokens"], usage["output_tokens"]
    cached = usage.get("cache_read_input_tokens", 0)
    created = usage.get("cache_creation_input_tokens", 0)
    thinking = usage.get("output_tokens_details", {}).get("thinking_tokens")
    if any(type(n) is not int or n < 0 for n in (received, created, cached, sent)):
        raise ValueError
    result = {"input_tokens": received + created + cached, "cached_input_tokens": cached, "output_tokens": sent}
    if type(thinking) is int and thinking >= 0:
        result["reasoning_output_tokens"] = thinking
    return result


def opened(project, name):
    try:
        path = Path(os.path.abspath(project / name))
        if path.is_relative_to(project):
            path = path.resolve(strict=True)
            if path.is_relative_to(project) and path.is_file():
                return path.relative_to(project).as_posix()
    except (OSError, ValueError):
        pass
    return None


def events(stream, model, project):
    ready = False
    pending, files = {}, set()
    result = None
    for line in stream:
        event = json.loads(line)
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            tools = event.get("tools")
            if (not isinstance(tools, list) or any(t not in (*TOOLS, "StructuredOutput") for t in tools)
                    or event.get("mcp_servers") != [] or event.get("apiKeySource") != "none"
                    or event.get("permissionMode") != "dontAsk" or event.get("model") != model):
                common.stop("sandbox")
            ready = True
        elif kind == "rate_limit_event":
            info = event["rate_limit_info"]
            if info.get("isUsingOverage") or info.get("status") == "rejected":
                common.stop("limit")
        elif kind in ("assistant", "user", "result") and not ready:
            common.stop("sandbox")
        elif kind == "assistant":
            for call in event["message"]["content"]:
                if call.get("type") == "tool_use" and call.get("name") == "Read":
                    pending[call["id"]] = call["input"]["file_path"]
        elif kind == "user":
            for reply in event["message"]["content"]:
                if reply.get("type") == "tool_result":
                    name = pending.pop(reply["tool_use_id"], None)
                    content = reply.get("content") or []
                    parts = [content] if isinstance(content, str) else [
                        part.get("text", "") if part.get("type") == "text" else "-" for part in content]
                    if (name and "".join(parts).strip() and reply.get("is_error", False) is False
                            and (path := opened(project, name))):
                        files.add(path)
        elif kind == "result":
            if event.get("subtype") != "success" or event.get("is_error") is not False:
                # Do not guess the reason from the text. Before a new try the manager reads the real plan.
                common.stop("failed")
            result = event
    return result, files


def save_files(project, files, allowed):
    """Write what Claude returned. Only text, and only to the places that the job may change."""
    if not isinstance(files, list) or len({f["path"].lower() for f in files}) != len(files):
        raise ValueError
    for file in files:
        name, text = file["path"], file["text"]
        if (not isinstance(text, str) or len(text) > MOST_TEXT or "\0" in text
                or not any(name == rule or rule.endswith("/") and name.startswith(rule) for rule in allowed)
                or not re.fullmatch(r"(?:[A-Za-z0-9_][A-Za-z0-9_-]*/)*[A-Za-z0-9_][A-Za-z0-9_-]*\.(?:md|txt|csv|json|ts|tsx|css)", name)):
            raise ValueError
    for file in files:
        path = project / file["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.parent.resolve() != path.parent or path.is_symlink() or path.is_junction():
            raise ValueError
        path.write_text(file["text"], encoding="utf-8", newline="\n")


def run():
    args, version, model, pictures, allowed = common.request()
    folder = Path.cwd()
    content = []
    try:
        for index, name in enumerate(pictures):
            data = common.picture(folder, name, index).read_bytes()
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                                        "data": base64.b64encode(data).decode("ascii")}})
    except (OSError, ValueError, subprocess.SubprocessError):
        common.stop("picture")
    content.append({"type": "text", "text": Path("prompt.md").read_text(encoding="utf-8")})
    message = {"type": "user", "message": {"role": "user", "content": content}}
    project = folder / "project"
    try:
        process = common.launch(args, version, project, extra_env=EXTRA_ENV)
    except (OSError, ValueError):
        common.stop("program")
    try:
        with process.stdin:
            process.stdin.write(json.dumps(message).encode() + b"\n")
    except BrokenPipeError:
        pass  # The program may already have sent a refusal.
    event, files = events(process.stdout, model, project)
    if process.wait() or event is None:
        common.stop("failed")
    try:
        usage = counts(event["usage"])
        result = event["structured_output"]
        if not isinstance(result, dict) or result.get("usage") != {} or not isinstance(result.get("model"), str):
            raise ValueError
        if allowed:  # a writer
            save_files(project, result.pop("files"), allowed)
        else:
            for key, evidence in (("files_read", files), ("pictures_seen", pictures)):
                claimed = result[key]
                if not isinstance(claimed, list) or not all(isinstance(name, str) for name in claimed):
                    raise ValueError
                result[key] = sorted(set(claimed).intersection(evidence))
        result.update(model=model, usage=usage)
        Path("usage.json").write_text(json.dumps(usage), encoding="utf-8")
        Path("result.tmp").write_text(json.dumps(result, allow_nan=False), encoding="utf-8")
        os.replace("result.tmp", "result.json")
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        common.stop("invalid")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        common.stop("failed")
