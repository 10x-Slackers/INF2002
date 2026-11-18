"""Activity Monitor: how long since the last input, and which app is in front.

Only the idle time and an opaque id for the foreground app are read. Keys, pointer
positions and window titles are never read.

| Platform | Idle time | Foreground app |
| --- | --- | --- |
| Windows | GetLastInputInfo | process id of the foreground window |
| macOS | CoreGraphics event source | process id of the frontmost app (NSWorkspace) |
| Linux | none: timer-only mode | |

Both backends use ctypes and libraries that come with the OS, so neither adds a
dependency, and neither needs a permission prompt: on macOS, the idle time doesn't
need Input Monitoring and the frontmost app doesn't need Accessibility.

Run `python -m inf2002.activity` to print both live, for checking a backend by hand.
"""

import ctypes
import math
import os
import sys
import time
from ctypes import wintypes
from typing import Protocol

from inf2002 import macos

# What a backend can raise when it can't read the system: an OS call failing
# (OSError), an OS function or library that is missing (AttributeError), or a
# value ctypes can't convert (ValueError, ctypes.ArgumentError).
BACKEND_ERRORS = (OSError, AttributeError, ValueError, ctypes.ArgumentError)


class ActivityBackend(Protocol):
    def idle_seconds(self) -> float: ...
    def foreground_app(self) -> str | None: ...  # None: unknown or our own window


class LastInputInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def app_id(pid: int | None) -> str | None:
    """The app id for a foreground process, or None if it is unknown. Our own
    windows don't count, so opening the assistant isn't an app switch."""
    return None if pid in (None, os.getpid()) else str(pid)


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
        return app_id(self.pid.value)


class MacBackend:
    """Idle time from CoreGraphics; the frontmost app's process id as the app."""

    COMBINED_SESSION_STATE = 0  # kCGEventSourceStateCombinedSessionState
    ANY_INPUT_EVENT = 0xFFFFFFFF  # kCGAnyInputEventType

    def __init__(self):
        core_graphics = ctypes.CDLL(macos.CORE_GRAPHICS)
        self.seconds_since = core_graphics.CGEventSourceSecondsSinceLastEventType
        self.seconds_since.restype = ctypes.c_double
        self.seconds_since.argtypes = [ctypes.c_int32, ctypes.c_uint32]

    def idle_seconds(self) -> float:
        idle = self.seconds_since(self.COMBINED_SESSION_STATE, self.ANY_INPUT_EVENT)
        # The call has no error code, so treat an impossible value as a failed read
        # (error case E4) rather than as a pause.
        if not 0 <= idle < math.inf:  # also NaN
            raise OSError("CGEventSourceSecondsSinceLastEventType failed")
        return idle

    def foreground_app(self) -> str | None:
        return app_id(macos.frontmost_pid())


def platform_backend() -> ActivityBackend | None:
    """The backend for this platform, without checking that it works."""
    if sys.platform == "win32":
        return WindowsBackend()
    if macos.MAC:
        return MacBackend()
    return None  # Linux and other systems: timer-only mode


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


def wait_a_second():
    """Sleep for a second. On macOS, AppKit's run loop runs meanwhile, as Qt's would
    in the app, so the frontmost app is kept up to date."""
    end = time.monotonic() + 1
    if macos.MAC:
        macos.run_loop(1)
    # The run loop returns at once if it has nothing to wait for.
    time.sleep(max(0.0, end - time.monotonic()))


if __name__ == "__main__":
    monitor, last_app = backend(), None
    if monitor is None:
        sys.exit("No working activity backend here: the app runs timer-only.")
    while True:
        try:
            app, idle = monitor.foreground_app(), monitor.idle_seconds()
        except BACKEND_ERRORS as error:  # the app would ignore one failed read
            print(f"read failed: {error}", flush=True)
        else:
            switch = (
                f"  app switch: {last_app} -> {app}" if app and app != last_app else ""
            )
            print(f"idle {idle:6.1f} s{switch}", flush=True)
            last_app = app or last_app
        wait_a_second()
