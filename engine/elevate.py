"""
Start the USB writer with administrator rights and stream its output lines.

Linux:   pkexec (polkit password dialog), output read from the pipe.
Windows: UAC prompt through ShellExecuteEx("runas"); an elevated process
         cannot share our pipes, so the writer appends to a log file that
         we tail until it exits.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

from .platform_info import IS_WINDOWS, is_admin

WRITER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "usb_writer.py")


class ElevationCancelled(RuntimeError):
    pass


def writer_command(job_path):
    """Command that runs the writer, from source or from a PyInstaller build."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--usb-writer", "--job", job_path]
    return [sys.executable, "-I", WRITER, "--job", job_path]


def run_writer(device, items, cancel_event=None, expect_size=None):
    """
    items: [(name, dmg_path)]. Yields writer protocol lines; returns the exit
    code via StopIteration.value (use `yield from`).
    cancel_event: threading.Event; when set, a flag file tells the (root) writer to stop.
    expect_size: drive size the user picked; the writer refuses a different disk.
    """
    tmp = tempfile.mkdtemp(prefix="unimac-")
    job_path = os.path.join(tmp, "job.json")
    log_path = os.path.join(tmp, "writer.log")
    cancel_path = os.path.join(tmp, "cancel")
    job = {"device": device, "items": [{"name": n, "path": p} for n, p in items],
           "cancel_file": cancel_path}
    if expect_size:
        job["expect_size"] = int(expect_size)
    if IS_WINDOWS and not is_admin():
        job["log"] = log_path
    with open(job_path, "w", encoding="utf-8") as f:
        json.dump(job, f)

    stop_watch = threading.Event()
    if cancel_event is not None:
        def watch():
            while not stop_watch.is_set():
                if cancel_event.wait(0.2):
                    open(cancel_path, "w").close()
                    return
        threading.Thread(target=watch, daemon=True).start()

    cmd = writer_command(job_path)
    try:
        if is_admin():
            return (yield from _run_piped(cmd))
        if IS_WINDOWS:
            return (yield from _run_uac(cmd, log_path))
        return (yield from _run_piped(["pkexec"] + cmd, pkexec=True))
    finally:
        stop_watch.set()
        for p in (job_path, log_path, cancel_path):
            try:
                os.unlink(p)
            except OSError:
                pass
        try:
            os.rmdir(tmp)
        except OSError:
            pass


def _run_piped(cmd, pkexec=False):
    kw = {"creationflags": 0x08000000} if IS_WINDOWS else {}
    yield "@L [CMD] " + " ".join(cmd)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace", **kw)
    for line in proc.stdout:
        yield line.rstrip("\n")
    proc.wait()
    if pkexec and proc.returncode in (126, 127):
        raise ElevationCancelled("Administrator authentication was cancelled or no polkit agent is running.")
    return proc.returncode


def _run_uac(cmd, log_path):
    import ctypes
    from ctypes import wintypes

    class SHELLEXECUTEINFOW(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
            ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR),
            ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
            ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
            ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR),
            ("hkeyClass", wintypes.HKEY), ("dwHotKey", wintypes.DWORD),
            ("hIconOrMonitor", wintypes.HANDLE), ("hProcess", wintypes.HANDLE),
        ]

    SEE_MASK_NOCLOSEPROCESS = 0x40
    SW_HIDE = 0
    exe = cmd[0]
    if exe.lower().endswith("pythonw.exe"):
        exe = exe[:-5] + ".exe"  # python.exe; window is hidden anyway
    params = subprocess.list2cmdline(cmd[1:])

    info = SHELLEXECUTEINFOW()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = SEE_MASK_NOCLOSEPROCESS
    info.lpVerb = "runas"
    info.lpFile = exe
    info.lpParameters = params
    info.nShow = SW_HIDE

    yield "@L [CMD] (UAC) " + exe + " " + params
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(info)):
        err = ctypes.GetLastError()
        if err == 1223:  # ERROR_CANCELLED
            raise ElevationCancelled("Administrator permission was refused (UAC cancelled).")
        raise RuntimeError(f"Could not start elevated writer (error {err})")

    kernel32 = ctypes.windll.kernel32
    pos = 0
    pending = ""
    while True:
        finished = kernel32.WaitForSingleObject(info.hProcess, 200) == 0
        if os.path.exists(log_path):
            with open(log_path, encoding="utf-8", errors="replace") as f:
                f.seek(pos)
                chunk = f.read()
                pos = f.tell()
            pending += chunk
            *lines, pending = pending.split("\n")
            for line in lines:
                yield line
        if finished:
            break
        time.sleep(0.1)
    if pending.strip():
        yield pending

    code = wintypes.DWORD()
    kernel32.GetExitCodeProcess(info.hProcess, ctypes.byref(code))
    kernel32.CloseHandle(info.hProcess)
    return code.value
