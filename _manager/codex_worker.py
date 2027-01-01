"""Windows Codex adapter. The wrapper receives one launch over a private pipe after commit."""
import ctypes
import hashlib
import json
import math
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import closing, contextmanager
from functools import lru_cache
from pathlib import Path

DISABLED = """apps plugins remote_plugin browser_use browser_use_external in_app_browser
computer_use hooks memories multi_agent multi_agent_v2 image_generation skill_mcp_dependency_install
daemon_auto_start unbounded_connection_retries""".split()
CONFIG = ['windows.sandbox="elevated"', 'approval_policy="never"', 'web_search="disabled"',
          'mcp_servers={}', 'project_doc_max_bytes=0', 'shell_environment_policy.inherit="core"',
          'sandbox_workspace_write.network_access=false', 'sandbox_workspace_write.exclude_tmpdir_env_var=true',
          'sandbox_workspace_write.exclude_slash_tmp=true', 'check_for_update_on_startup=false',
          'allow_login_shell=false', 'features.skip_host_skill_discovery=true']
OPTIONS = ["--strict-config", *[a for name in DISABLED for a in ("--disable", name)],
           *[a for setting in CONFIG for a in ("-c", setting)]]
PATIENCE = 120   # seconds for one check of a program. While the film room works, one signature alone takes about 25
PROBLEMS = {"sandbox": "Codex could not use the required Windows sandbox",
            "timeout": "The worker ran out of time",
            "failed": "Codex failed or did not complete the turn",
            "invalid": "Codex did not return a valid result",
            "program": "The verified Codex program changed or could not start",
            "picture": "A check picture could not be prepared as PNG"}


def environment():
    # No inherited PATH, shell profiles, Python options, chat state or credentials.
    env = {k: os.environ[k] for k in ("USERPROFILE", "LOCALAPPDATA", "APPDATA")}
    system = system32()
    env["SystemRoot"] = str(system.parent)
    temp = str(Path(env["LOCALAPPDATA"]) / "Temp")
    return dict(env, WINDIR=env["SystemRoot"], TEMP=temp, TMP=temp, COMSPEC=str(system / "cmd.exe"),
                PATH=os.pathsep.join(map(str, (system, system / "WindowsPowerShell/v1.0"))))


def system32():
    path = ctypes.create_unicode_buffer(32768)
    if not 0 < ctypes.windll.kernel32.GetSystemDirectoryW(path, len(path)) < len(path):
        raise OSError("Could not locate the Windows system directory")
    return Path(path.value)


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@contextmanager
def pinned(path):
    """Deny replacement or writing between verification and CreateProcess."""
    from ctypes import wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = (w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE)
    kernel.CreateFileW.restype = w.HANDLE
    handle = kernel.CreateFileW(str(path), 0x80000000, 1, None, 3, 0, None)
    if handle == w.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield digest(path)
    finally:
        kernel.CloseHandle(w.HANDLE(handle))


def busy(name):
    """A check that got no answer in time. It is not a no, so the manager looks again soon. Nothing starts before a yes."""
    return {"reason": f"The computer was too busy to check the {name} program", "until": time.time() + PATIENCE}


@lru_cache(maxsize=8)
def signed(path, version, signers=("OpenAI OpCo, LLC", "OpenAI, L.L.C.", "OpenAI, Inc.")):
    script = r"""
$ErrorActionPreference = 'Stop'
$s = Get-AuthenticodeSignature -LiteralPath $env:VERIFY_FILE
if ($s.Status -ne 'Valid') { exit 1 }
$name = $s.SignerCertificate.GetNameInfo('SimpleName', $false)
if ($name -notin $env:VERIFY_SIGNERS.Split('|')) { exit 1 }
exit 0
"""
    powershell = system32() / "WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run([powershell, "-NoProfile", "-NonInteractive", "-Command", script],
                            env=dict(environment(), VERIFY_FILE=str(path), VERIFY_SIGNERS="|".join(signers)),
                            cwd=system32(),
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            timeout=PATIENCE, creationflags=subprocess.CREATE_NO_WINDOW)
    return result.returncode == 0


def program():
    if os.name != "nt":
        raise ValueError("Real Codex jobs require Windows")
    base = Path(os.environ["LOCALAPPDATA"]) / "OpenAI/Codex/bin"
    exe = max(base.glob("*/codex.exe"), key=lambda p: p.stat().st_mtime_ns, default=None)
    if exe is None:
        raise ValueError("Codex is not installed")
    if not exe.is_absolute() or exe.resolve() != exe or exe.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Unsafe Codex installation path")
    with pinned(exe) as version:
        if not signed(exe, version):
            raise ValueError("Windows could not verify the OpenAI signature on Codex")
    return [str(exe)], version


def launch(command, version, cwd, stderr=subprocess.DEVNULL, extra_env=None):
    with pinned(command[0]) as actual:
        if actual != version:
            raise ValueError("The verified program changed")
        return subprocess.Popen(command, cwd=cwd, env=environment() | (extra_env or {}), stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=stderr,
                                creationflags=subprocess.CREATE_NO_WINDOW)


def sandbox_ok(binary):
    """Two tests at the same moment disturb each other, and one of them fails. So the second waits, and then runs its own test.
    The lock ends by itself after a crash."""
    try:
        with closing(sqlite3.connect(Path(tempfile.gettempdir()) / "codex-sandbox-test.lock", timeout=4 * PATIENCE)) as lock:
            lock.execute("BEGIN EXCLUSIVE")
            return _sandbox_ok(binary)
    except sqlite3.Error:
        return False


def _sandbox_ok(binary):
    """No model. Require a different Windows SID and an actual access denial in our test folder."""
    prefix, version = binary
    script = r"""
$ErrorActionPreference = 'Stop'
$dir = $PWD.Path
if ([IO.File]::ReadAllText((Join-Path $dir 'probe')) -ne 'ready') { exit 1 }
try {
    [IO.File]::WriteAllText((Join-Path $dir 'write-test'), 'x')
    exit 1
} catch [UnauthorizedAccessException] {
    [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    exit 0
}
"""
    try:
        system = system32()
        user = subprocess.check_output([system / "whoami.exe", "/user", "/fo", "csv", "/nh"],
                                       cwd=system, env=environment(), stderr=subprocess.DEVNULL,
                                       timeout=PATIENCE, creationflags=subprocess.CREATE_NO_WINDOW)
        sid = re.search(rb'"(S-1-[0-9-]+)"\s*$', user)
        if not sid:
            return False
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            (folder / "probe").write_text("ready", encoding="ascii")
            ps = system / "WindowsPowerShell/v1.0/powershell.exe"
            # --strict-config belongs to exec/app-server, not sandbox.
            args = [*prefix, "sandbox", *OPTIONS[1:], "-P", ":read-only", "-C", str(folder),
                    "--", str(ps), "-NoProfile", "-NonInteractive", "-Command", script]
            with launch(args, version, folder) as process:
                try:
                    output, _ = process.communicate(timeout=PATIENCE)
                except subprocess.TimeoutExpired:
                    process.kill()
                    return False
                other = output.strip()
                return (process.returncode == 0 and re.fullmatch(rb"S-1-\d+(?:-\d+)+", other) is not None
                        and other != sid[1] and not (folder / "write-test").exists())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return False


def read_plan(program):
    prefix, version = program
    process = launch([*prefix, "app-server", "--stdio", *OPTIONS], version, system32())
    timer = threading.Timer(PATIENCE, process.kill)
    timer.start()
    try:
        def send(method, params, number=None):
            message = {"method": method, "params": params}
            if number is not None:
                message["id"] = number
            process.stdin.write(json.dumps(message).encode() + b"\n")
            process.stdin.flush()
            if number is not None:
                for line in process.stdout:
                    reply = json.loads(line)
                    if reply.get("id") == number:
                        return reply["result"]
                raise ValueError("No response")

        send("initialize", {"clientInfo": {"name": "workout_manager", "version": "1"}}, 1)
        send("initialized", {})
        return send("account/rateLimits/read", {}, 2)
    finally:
        timer.cancel()
        process.kill()
        process.wait()
        process.stdin.close()
        process.stdout.close()


def plan(limit):
    """Keep only percentages and reset times. Never log an account response."""
    try:
        binary = program()
    except ValueError as exc:
        return None, {"reason": str(exc)}
    except subprocess.TimeoutExpired:
        return None, busy("Codex")
    except (OSError, KeyError, subprocess.SubprocessError):
        return None, {"reason": "Could not verify the installed Codex program"}
    try:
        data = read_plan(binary)
        rates = data["rateLimits"]
        windows = []
        for key in ("primary", "secondary"):
            window = rates.get(key)
            if key == "secondary" and window is None:
                continue
            if not isinstance(window, dict):
                window = {}
            used, reset = window.get("usedPercent"), window.get("resetsAt")
            if type(used) not in (int, float) or not 0 <= used <= 100:
                used = None
            if type(reset) is not int or not time.time() < reset < 32503680000:
                reset = None
            windows.append([used, reset])
        reason = ""
        if data.get("ordinaryUsageAllowed") is not True or rates.get("rateLimitReachedType") or rates.get("spendControlReached"):
            reason = "Ordinary Codex usage is not allowed"
        elif any(None in window for window in windows):
            reason = "Could not read the Codex plan limit or reset time"
        elif resets := [reset for used, reset in windows if used >= limit]:
            return binary, {"reason": "Codex reached the plan limit", "windows": windows, "until": max(resets)}
        return binary, {"reason": reason, "windows": windows}
    except (AttributeError, KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError):
        return None, {"reason": "Could not read the Codex plan limit or reset time"}


def command(prefix, folder, role, config):
    model, effort = config["model"], config["effort"]
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", model)
            or effort not in ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")):
        raise ValueError("Invalid Codex model or effort")
    return [*prefix, "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules",
            "--skip-git-repo-check", *OPTIONS, "-C", str(folder / "project"), "-m", model,
            "-c", f'model_reasoning_effort="{effort}"', "-s", "read-only" if role == "check" else "workspace-write",
            "--output-schema", str(folder / "schema.json"), "-o", str(folder / "last.json")]


def contain():
    """The wrapper alone owns this non-inheritable handle. Windows closes it on any exit."""
    from ctypes import wintypes as w
    class Limits(ctypes.Structure):
        _fields_ = [("times", ctypes.c_int64 * 2), ("flags", w.DWORD),
                    ("working_set", ctypes.c_size_t * 2), ("active", w.DWORD),
                    ("affinity", ctypes.c_size_t), ("priority", w.DWORD), ("scheduling", w.DWORD),
                    ("io", ctypes.c_uint64 * 6), ("memory", ctypes.c_size_t * 4)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = w.HANDLE
    job = w.HANDLE(kernel.CreateJobObjectW(None, None))
    limits = Limits(flags=0x2000)
    if (not job or not kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits))
            or not kernel.AssignProcessToJobObject(job, w.HANDLE(-1))):
        raise ctypes.WinError(ctypes.get_last_error())


def picture(folder, name, index):
    source = folder / "project" / name
    if source.suffix.lower() == ".png":
        with source.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError
        return source
    # The installed Windows image codec cannot read WebP. Pin Ben's existing WinGet build.
    ffmpeg = Path(os.environ["LOCALAPPDATA"]) / ("Microsoft/WinGet/Packages/"
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.1-full_build/bin/ffmpeg.exe")
    with pinned(ffmpeg) as version:
        if version != "3ab4a9c404504ebff6662d6a48661db952f88ee7fb7d5949a711cad7a763b2cf":
            raise ValueError
        data = subprocess.run([ffmpeg, "-protocol_whitelist", "pipe", "-f", "webp_pipe", "-i", "pipe:0",
                               "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "pipe:1"],
                              input=source.read_bytes(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              cwd=system32(), env=environment(), check=True, timeout=30).stdout
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError
    target = folder / f"image-{index}.png"
    target.write_bytes(data)
    return target


def stop(reason):
    try:
        Path("problem").write_text(reason, encoding="ascii")
    finally:
        os._exit(1)


def error_code(message):
    if re.search(r"usage.?limit|rate.?limit|quota.?exceeded|insufficient.?quota|credits.?depleted|out of credits"
                 r"|hit your limit|too many requests|\b429\b",
                 message, re.I):
        return "limit"
    if "sandbox" in message.lower():
        return "sandbox"
    return "failed"


def request():
    try:
        contain()
    except OSError:
        stop("sandbox")
    seconds = float(sys.argv[1])
    if not math.isfinite(seconds) or seconds <= 0:
        stop("timeout")
    timer = threading.Timer(seconds, stop, ("timeout",))
    timer.daemon = True
    timer.start()
    # A manager death before SQLite commit closes the pipe without authorizing a turn.
    data = sys.stdin.buffer.read()
    if not data:
        sys.exit()
    return json.loads(data)


def run():
    args, version, model, pictures, _ = request()  # Codex writes its files itself
    folder = Path.cwd()
    try:
        for index, name in enumerate(pictures):
            args += ["-i", str(picture(folder, name, index))]
    except (OSError, ValueError, subprocess.SubprocessError):
        stop("picture")
    try:
        process = launch([*args, "-"], version, folder / "project", subprocess.PIPE)
    except (OSError, ValueError):
        stop("program")
    # Keep only a category. Stderr and event bodies can contain private material.
    errors = set()
    def drain():
        for line in process.stderr:
            errors.add(error_code(line.decode(errors="replace")))

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    try:
        with process.stdin:
            process.stdin.write(Path("prompt.md").read_bytes())
    except BrokenPipeError:
        pass
    usage = None
    with open("log.txt", "w", encoding="ascii") as log:
        for line in process.stdout:
            event = json.loads(line)
            kind = event.get("type")
            if kind in ("turn.started", "turn.completed", "turn.failed", "error"):
                print(kind, file=log, flush=True)
            if kind in ("error", "turn.failed"):
                code = error_code(json.dumps(event))
                # Codex also reports a short connection loss as an error, and then goes on.
                if kind == "turn.failed" or code != "failed":
                    stop(code)
            if kind == "item.completed":
                item = event.get("item", {})
                if item.get("type") == "command_execution" and item.get("exit_code") != 0:
                    if "sandbox" in str(item.get("aggregated_output", "")).lower():
                        stop("sandbox")
            if kind == "turn.completed":
                usage = {key: n for key, n in event["usage"].items()
                         if key in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
                         and type(n) is int and n >= 0}
    if process.wait() or usage is None:
        reader.join()
        stop("limit" if "limit" in errors else "sandbox" if "sandbox" in errors else "failed")
    Path("usage.json").write_text(json.dumps(usage), encoding="utf-8")
    try:
        result = json.loads(Path("last.json").read_bytes())
        if not isinstance(result, dict) or result.get("usage") != {} or not isinstance(result.get("model"), str):
            raise ValueError
        result.update(model=model, usage=usage)
        Path("result.tmp").write_text(json.dumps(result, allow_nan=False), encoding="utf-8")
        os.replace("result.tmp", "result.json")
    except (OSError, ValueError):
        stop("invalid")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        stop("failed")
