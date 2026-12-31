"""Start and identify worker processes."""
import importlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHILDREN = {}
WINDOWS = os.name == "nt"


class NotConnected(Exception):
    pass


if WINDOWS:
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    kernel.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD

    def windows_started(handle):
        code = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != 259:
            return None
        times = [wintypes.FILETIME() for _ in range(4)]
        if kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
            return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        return None


def process_started(pid):
    """Return the process start time if the process is still running."""
    if not isinstance(pid, int) or pid <= 0:
        return None
    if WINDOWS:
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            return None
        try:
            return windows_started(handle)
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return None
    except PermissionError:
        pass
    if Path("/proc/self/stat").is_file():
        try:
            fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
            return int(fields[19]) if fields[0] not in {"Z", "X"} else None
        except (OSError, IndexError, ValueError):
            return None
    try:
        output = subprocess.check_output(["ps", "-p", str(pid), "-o", "lstart=", "-o", "stat="],
                                         text=True, stderr=subprocess.DEVNULL).strip()
        started, state = output.rsplit(maxsplit=1)
        return started if not state.startswith("Z") else None
    except (OSError, subprocess.CalledProcessError, ValueError):
        return None


def alive(pid, started):
    child = CHILDREN.get(pid)
    if child is not None and child.poll() is not None:
        del CHILDREN[pid]
    return started is not None and process_started(pid) == started


def process_options():
    if WINDOWS:
        return {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def git_env(throwaway=True):
    """No GIT_ variable of the caller. A throwaway project also ignores the settings of this computer.
    The real project needs them: without its line-ending setting, Git calls unchanged files changed."""
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    return dict(env, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull) if throwaway else env


def adapter(ai):
    # The standalone demo does not even need the real worker module.
    name = {"codex": "codex_worker", "claude": "claude_worker"}[ai]
    return importlib.import_module("." + name if __package__ else name, __package__)


def throwaway(folder):
    return next((p for p in (folder, *folder.parents) if (p / "THROWAWAY").is_file()), None)


def start(ai, model, folder, pretend, seconds=None):
    folder = Path(folder).resolve()
    root = throwaway(folder)
    if pretend:
        if root is None or root == HERE.parent:
            raise ValueError("Pretend workers need a throwaway project")
        with (folder / "log.txt").open("wb") as log:
            child = subprocess.Popen([sys.executable, "-B", str(HERE / "pretend.py"), str(folder), *["film"] * (ai == "room")],
                                     cwd=folder, stdin=subprocess.DEVNULL, stdout=log,
                                     stderr=subprocess.STDOUT, **process_options())
    else:
        if root or ai not in {"codex", "claude"} or not WINDOWS or not seconds:
            raise NotConnected("Real jobs need Windows and a non-pretend project")
        child = subprocess.Popen([sys.executable, "-I", "-S", "-B", adapter(ai).__file__, str(seconds)],
                                 cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, env=adapter("codex").environment(), **process_options())
    started = process_started(child.pid)
    CHILDREN[child.pid] = child
    return child.pid, started


def start_room(folder, root, seconds, pretend):
    """The film room is no AI. It is Blender with the scripts of the project, so it gets the normal surroundings of this program."""
    folder = Path(folder).resolve()
    if pretend:
        return start("room", "pretend", folder, True)
    if throwaway(folder):
        raise ValueError("Pretend projects cannot start Blender")
    child = subprocess.Popen([sys.executable, "-B", str(HERE / "film_room.py"), str(root), str(seconds)], cwd=folder,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env=git_env(False), **process_options())
    CHILDREN[child.pid] = child
    return child.pid, process_started(child.pid)


def pretend_picture():
    name = "pretend"
    return importlib.import_module("." + name if __package__ else name, __package__).PNG


def release(pid, request):
    """Send only after the manager has committed both the PID and the daily charge."""
    child = CHILDREN.get(pid)
    if child:
        try:
            with child.stdin:
                child.stdin.write(json.dumps(request).encode())
        except OSError:
            pass  # Already stopped. Collect the wrapper's failure as usual.


def stop(pid, started):
    if not alive(pid, started):
        return
    if WINDOWS:
        handle = kernel.OpenProcess(0x101001, False, pid)
        if not handle:
            if alive(pid, started):
                raise OSError("The worker could not be stopped")
            return
        try:
            if windows_started(handle) == started:
                # The wrapper owns the kill-on-close job. Pretend workers run alone.
                if not kernel.TerminateProcess(handle, 1) and windows_started(handle) == started:
                    raise OSError("The worker could not be stopped")
                if kernel.WaitForSingleObject(handle, 5000) != 0:
                    raise OSError("The worker did not stop")
        finally:
            kernel.CloseHandle(handle)
    else:
        try:
            os.killpg(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    child = CHILDREN.get(pid)
    if child is not None:
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            raise OSError("The worker did not stop") from None
        del CHILDREN[pid]
    deadline = time.monotonic() + 5
    while alive(pid, started):
        if time.monotonic() >= deadline:
            raise OSError("The worker did not stop")
        time.sleep(0.05)
