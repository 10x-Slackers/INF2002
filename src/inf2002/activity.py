"""Activity Monitor: how long since the last input, and which app is in front.

Only the idle time and an opaque id for the foreground app are read. Keys, pointer
positions and window titles are never read.

Run `python -m inf2002.activity` to print both live, for checking a backend by hand.
"""

import ctypes
import os
import sys
import time
from ctypes import wintypes
from typing import Protocol

# What a backend can raise when it can't read the system: an OS call failing
# (OSError), an OS function or library that is missing (AttributeError), or a
# value ctypes can't convert (ValueError, ctypes.ArgumentError).
BACKEND_ERRORS = (OSError, AttributeError, ValueError, ctypes.ArgumentError)


class ActivityBackend(Protocol):
    def idle_seconds(self) -> float: ...
    def foreground_app(self) -> str | None: ...  # None: unknown or our own window


class LastInputInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


class WindowsBackend:
    """Idle time from GetLastInputInfo; the foreground window's process id as the app."""

    def __init__(self):
        self.user32, self.kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
        self.user32.GetForegroundWindow.restype = wintypes.HWND
        self.info = LastInputInfo(ctypes.sizeof(LastInputInfo))
        self.pid = wintypes.DWORD()

    def idle_seconds(self) -> float:
        # A zero return means the call failed and `dwTime` is stale, so raise
        # instead of reporting a wrong idle time (error case E4, see docs/error-recovery.md).
        if not self.user32.GetLastInputInfo(ctypes.byref(self.info)):
            raise ctypes.WinError()
        # Both are 32-bit millisecond tick counts; the mask handles the wrap-around.
        return ((self.kernel32.GetTickCount() - self.info.dwTime) & 0xFFFFFFFF) / 1000

    def foreground_app(self) -> str | None:
        window = self.user32.GetForegroundWindow()
        if not window:
            return None
        self.user32.GetWindowThreadProcessId(window, ctypes.byref(self.pid))
        # Our own windows don't count, so opening the assistant isn't an app switch.
        return None if self.pid.value == os.getpid() else str(self.pid.value)


def platform_backend() -> ActivityBackend | None:
    """The backend for this platform, without checking that it works."""
    if sys.platform == "win32":
        return WindowsBackend()
    return None  # macOS and Linux backends come later


def backend() -> ActivityBackend | None:
    """A working backend for this platform, or None, which means timer-only mode.

    The backend is tried once here, so one that can't read the system (for example
    a missing OS function, or a remote desktop that hides input) starts the app in
    timer-only mode instead of failing on every tick.
    """
    try:
        monitor = platform_backend()
        if monitor is not None:
            monitor.idle_seconds()
            monitor.foreground_app()
        return monitor
    except BACKEND_ERRORS:
        return None


if __name__ == "__main__":
    monitor, last_app = backend(), None
    if monitor is None:
        sys.exit("No activity backend on this platform.")
    while True:
        app = monitor.foreground_app()
        switch = f"  app switch: {last_app} -> {app}" if app and app != last_app else ""
        print(f"idle {monitor.idle_seconds():6.1f} s{switch}", flush=True)
        last_app = app or last_app
        time.sleep(1)
