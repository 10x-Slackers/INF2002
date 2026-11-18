"""macOS calls the assistant needs, made through the Objective-C runtime with ctypes.

Using ctypes and the system frameworks, as the Windows backend does with user32,
adds no dependency. The frameworks are loaded on first use. `keep_awake`,
`allow_nap`, `hide_app`, `unhide_without_activation` and `activate_app` do nothing
on other platforms, so callers need not check; the rest are for macOS only.

- `frontmost_pid`: which app is in front, for app switches (activity.MacBackend).
- `keep_awake` / `allow_nap`: stop App Nap from slowing the session's one-second
  ticker while the assistant is hidden; otherwise a slowed tick could look like the
  computer sleeping (error case E3).
- `hide_app`, `unhide_without_activation`, `activate_app`: hand the keyboard back to
  the user's work on "Return to work", show reminders without taking it, and bring
  the assistant forward when it is reopened.
- `make_non_activating`: clicking a reminder doesn't make the assistant the active
  app, so typing carries on in the user's app afterwards.
- `run_loop`: let AppKit catch up outside Qt's event loop.
"""

import ctypes
import sys
from contextlib import contextmanager
from ctypes import c_bool, c_char_p, c_double, c_int32, c_uint64, c_ulong, c_void_p
from functools import cache

MAC = sys.platform == "darwin"

FRAMEWORKS = "/System/Library/Frameworks"
APPKIT = f"{FRAMEWORKS}/AppKit.framework/AppKit"
CORE_FOUNDATION = f"{FRAMEWORKS}/CoreFoundation.framework/CoreFoundation"
CORE_GRAPHICS = f"{FRAMEWORKS}/CoreGraphics.framework/CoreGraphics"
OBJC = "/usr/lib/libobjc.A.dylib"

# NSActivityUserInitiatedAllowingIdleSystemSleep: exempt from App Nap, but the Mac
# may still sleep when idle (E3 then notices the sleep as on other platforms).
USER_INITIATED_ALLOWING_SLEEP = 0x00EFFFFF
NON_ACTIVATING_PANEL = 1 << 7  # NSWindowStyleMaskNonactivatingPanel


@cache
def objc() -> ctypes.CDLL:
    ctypes.CDLL(APPKIT)  # registers NSApplication, NSWorkspace and NSWindow
    lib = ctypes.CDLL(OBJC)
    lib.objc_getClass.restype = c_void_p
    lib.objc_getClass.argtypes = [c_char_p]
    lib.sel_registerName.restype = c_void_p
    lib.sel_registerName.argtypes = [c_char_p]
    lib.objc_autoreleasePoolPush.restype = c_void_p
    lib.objc_autoreleasePoolPop.argtypes = [c_void_p]
    return lib


@cache
def prototype(restype, *argtypes):
    """objc_msgSend cast to one signature. objc_msgSend must be called with the
    exact types of the method, which matters on Apple silicon."""
    address = ctypes.cast(objc().objc_msgSend, c_void_p).value
    return ctypes.CFUNCTYPE(restype, c_void_p, c_void_p, *argtypes)(address)


def send(receiver, selector: str, *args, restype=c_void_p):
    """Send an Objective-C message, such as `[receiver selector:arg]`. Each
    argument is a ctypes value, such as `c_bool(True)`, whose type is the method's
    parameter type."""
    selector_ = objc().sel_registerName(selector.encode())
    prototype_ = prototype(restype, *(type(arg) for arg in args))
    return prototype_(receiver, selector_, *args)


def class_(name: str) -> int:
    return objc().objc_getClass(name.encode())


@contextmanager
def autorelease_pool():
    """Frees the temporary objects that AppKit returns, such as the frontmost app."""
    pool = objc().objc_autoreleasePoolPush()
    try:
        yield
    finally:
        objc().objc_autoreleasePoolPop(pool)


def app() -> int:
    return send(class_("NSApplication"), "sharedApplication")


def frontmost_pid() -> int | None:
    """The process id of the app in front (the one owning the menu bar), or None.

    AppKit updates this as the main run loop runs, which Qt's event loop does."""
    with autorelease_pool():
        workspace = send(class_("NSWorkspace"), "sharedWorkspace")
        running_app = send(workspace, "frontmostApplication")
        if not running_app:
            return None
        return send(running_app, "processIdentifier", restype=c_int32)


def keep_awake(reason: str) -> int | None:
    """Exempt the assistant from App Nap until `allow_nap` is called with the
    returned token (None on other platforms)."""
    if not MAC:
        return None
    with autorelease_pool():
        info = send(class_("NSProcessInfo"), "processInfo")
        text = send(
            class_("NSString"), "stringWithUTF8String:", c_char_p(reason.encode())
        )
        token = send(
            info,
            "beginActivityWithOptions:reason:",
            c_uint64(USER_INITIATED_ALLOWING_SLEEP),
            c_void_p(text),
        )
        return send(token, "retain")  # keep it past the pool


def allow_nap(token: int | None):
    if token is None:
        return
    info = send(class_("NSProcessInfo"), "processInfo")
    send(info, "endActivity:", c_void_p(token))
    send(token, "release")


def hide_app():
    """Hide the assistant, as Cmd+H does, so the app the user was in gets the
    keyboard back."""
    if MAC:
        send(app(), "hide:", c_void_p(None))


def unhide_without_activation():
    """Undo `hide_app` without taking the keyboard, so a reminder can show."""
    if MAC and send(app(), "isHidden", restype=c_bool):
        send(app(), "unhideWithoutActivation")


def activate_app():
    """Bring the assistant forward, as clicking it in the Dock does."""
    if MAC:
        send(app(), "unhide:", c_void_p(None))
        send(app(), "activateIgnoringOtherApps:", c_bool(True))


def make_non_activating(win_id: int):
    """Make the window of a Qt widget, given its `winId()` (an NSView), a panel that
    clicks don't activate. Qt only allows this for windows it made as panels, such
    as Qt.Tool windows. Only call it on Qt's Cocoa platform."""
    window = send(win_id, "window")
    if not window:
        return
    mask = send(window, "styleMask", restype=c_ulong)
    send(window, "setStyleMask:", c_ulong(mask | NON_ACTIVATING_PANEL))
    # Changing the style after the window exists doesn't reach the window server,
    # so clicks would still activate the app; AppKit's private setter does (as in
    # Electron). Without it, the style mask is the best that can be done.
    prevents = c_void_p(objc().sel_registerName(b"_setPreventsActivation:"))
    if send(window, "respondsToSelector:", prevents, restype=c_bool):
        send(window, "_setPreventsActivation:", c_bool(True))


@cache
def core_foundation() -> ctypes.CDLL:
    lib = ctypes.CDLL(CORE_FOUNDATION)
    lib.CFRunLoopRunInMode.argtypes = [c_void_p, c_double, c_bool]
    return lib


def run_loop(seconds: float):
    """Run AppKit's run loop for `seconds`, as Qt's event loop would, so that a
    script without Qt still hears about app switches."""
    app()  # a process needs to be an app to hear about them
    mode = c_void_p.in_dll(core_foundation(), "kCFRunLoopDefaultMode")
    core_foundation().CFRunLoopRunInMode(mode, seconds, False)
