"""All user-facing text, in one place. Templates are filled in with `str.format`."""

from inf2002.macos import MAC

APP_NAME = "Study Assistant"
# Where the tray icon is, and how to reach its Quit: the macOS menu bar icon shows
# its menu on any click.
if MAC:
    TRAY_ICON, OPEN_TRAY_MENU = "menu bar icon", "click"
else:
    TRAY_ICON, OPEN_TRAY_MENU = "tray icon", "right-click"

# Start page
SELECT_INTERVAL = "Select eye-rest interval"
START_HINT = "Reminders wait for a natural pause in your work, not a fixed time."
START_SESSION = "Start Session"
HELP = "Help"
PREFERENCES = "Preferences"
TODAY_SUMMARY = "Today's summary"
PREFERENCES_TITLE = "Reminder preferences"
PREFERENCES_HINT = "Choose when to take eye rests and how long to postpone a reminder."
DEFAULT_INTERVAL = "Default eye-rest interval"
POSTPONE_DURATION = "Remind me later duration"
PREFERENCES_APPLY_HINT = (
    "Changes apply to your next study session and are saved on this device."
)
RESET_DEFAULTS = "Reset to defaults"

# First-use guide: (title, text) per step
GUIDE_STEPS = (
    (
        "Start a session",
        (
            "Choose how often you want an eye-rest reminder, then press Start Session. "
            "Go back to your work; the assistant keeps running in the background."
        ),
    ),
    (
        "Reminders wait for a pause",
        (
            "When your interval is up, the assistant waits until you pause or switch "
            "apps, so it never interrupts you mid-sentence. If you step away, the "
            "reminder is waiting when you come back. To spot pauses it only checks "
            "how long ago you last typed or moved the mouse, and which app is in "
            "front. It never records your keystrokes, screen or window text, and "
            "your session totals are saved only on this device."
        ),
    ),
    (
        "Choose what to do",
        (
            "Take a break now starts a short guided break. Remind me later puts it off "
            "for a few minutes or until your next pause. Skip this break starts the "
            "interval again."
        ),
    ),
    (
        "See how it went",
        (
            "When you end the session, a summary shows your study time, not counting "
            "breaks, how many breaks you took, skipped and postponed, and how many "
            "good moments for a break the assistant found."
        ),
    ),
)
# Fixed-timer mode, the control condition of the Studio 6 experiment (issue #36):
# accurate for reminders that come exactly when the interval ends, and worded as
# neutrally as the normal text, so the condition doesn't look broken or worse.
START_HINT_FIXED = "Reminders appear when your eye-rest interval ends."
GUIDE_STEPS_FIXED = (
    GUIDE_STEPS[0],
    (
        "Reminders come on time",
        (
            "When your interval is up, the assistant suggests an eye break. If you "
            "step away, the reminder is waiting when you come back."
        ),
    ),
    (
        "Choose what to do",
        (
            "Take a break now starts a short guided break. Remind me later puts it off "
            "for a few minutes. Skip this break starts the interval again."
        ),
    ),
    GUIDE_STEPS[3],
)
GUIDE_STEP = "{n} of {total}"
BACK = "Back"
NEXT = "Next"
GET_STARTED = "Get started"

# Session page
SESSION_STARTED = (
    "Session started. You can go back to your work; "
    "the assistant keeps running in the background."
)
STUDY_TIME = "Study time"
STATUS_ACTIVE = "Session active"
STATUS_WAITING = "Waiting for a pause"
STATUS_POSTPONED = "Reminder postponed"
STATUS_SUGGESTED = "Break suggested"  # timer-only, instead of STATUS_WAITING
TIMER_ONLY = (
    "Activity detection is unavailable, so reminders will appear when your "
    "interval ends."
)
LAST_INPUT = "Last input: {ago}"
JUST_NOW = "just now"
AGO = "{duration} ago"
RETURN_TO_WORK = "Return to work"
END_SESSION = "End Session"

# Break window
SUGGESTION_TITLE = "Good time for an eye break!"
TAKE_BREAK = "Take a break now"
REMIND_IN = "Remind me in {wait}"
REMIND_AT_STOPPING_POINT = "Remind me at next stopping point"
SKIP_BREAK = "Skip this break"
LOOK_AWAY = "Look away from the screen"
LOOK_AWAY_TIP = "Focus on something far away and blink slowly."
BREAK_COMPLETED = "Break completed!"
CONTINUE_STUDYING = "Continue Studying ({seconds}s)"

# Error recovery (see docs/error-recovery.md for each case)
# E4, shown in the session banner, above the TIMER_ONLY notice that explains more
DETECTION_LOST = "Activity detection stopped working. Your session continues."
WOKE_UP = (  # E3, shown in the session banner
    "Welcome back. Your computer was asleep, so that time isn't counted and "
    "your eye-rest interval has restarted."
)
LOG_NOT_SAVED = (  # E2, shown on the summary page
    "This session couldn't be added to the session log: {reason}. "
    "Press Try again, or Finish to try again after your next session."
)
LOG_LOCKED = "the file is open in another program, such as Excel, or is read-only"
TRY_AGAIN = "Try again"
LOG_NOT_SAVED_ON_QUIT = (  # E2, when quitting with sessions still unsaved
    "{sessions} couldn't be added to the session log: {reason}. "
    "Quitting now loses their results."
)
UNSAVED_SESSIONS = ("1 finished session", "{count} finished sessions")
QUIT_ANYWAY = "Quit anyway"
GUIDE_NOT_SAVED = (  # E6
    "The assistant couldn't save to its data folder, so this guide will show "
    "again next time: {reason}."
)
PREFERENCES_NOT_SAVED = (  # E6
    "Your preferences apply until you close the assistant, but couldn't be saved "
    "for next time: {reason}."
)
ALREADY_RUNNING = (  # E5, when the running copy is in the other mode
    "Study Assistant is already running in {mode}. To use {other} instead, first "
    f"quit the running assistant: {OPEN_TRAY_MENU} its {TRAY_ICON} and choose Quit."
)
ALREADY_RUNNING_NOT_RESPONDING = (  # E5, when the running copy doesn't reply
    "Study Assistant is already running but isn't responding. Wait a moment and "
    "try again, or end it in Task Manager (Activity Monitor on a Mac), then open "
    "the assistant again."
)
DEMO_MODE = "demo mode"
FIXED_MODE = "fixed-timer mode"
NORMAL_MODE = "normal mode"

# Summary page: metric names, in display order
SUMMARY_TITLE = "Today's Study Summary"
METRICS = (
    "Study time",
    "Breaks taken",
    "Breaks skipped",
    "Reminders postponed",
    "Break opportunities",
)
FINISH = "Finish"
# Under the title when the summary is reopened with Today's summary (#41), which
# adds up every session that started today.
SESSIONS_TODAY = ("From 1 session today", "From {count} sessions today")
NO_SESSIONS_TODAY = "No study sessions today yet."
LOG_NOT_READ = (
    "The session log couldn't be read, so these totals may be incomplete: {reason}."
)
LOG_NOT_CSV = "it isn't a CSV file saved as UTF-8"

# Tray and closing
TRAY_OPEN = "Open"
TRAY_QUIT = "Quit"
TRAY_HINT = f"Your session is still running. Reopen the assistant from its {TRAY_ICON}."
CONFIRM_END = "End the current session?"


def plural(forms: tuple[str, str], count: int) -> str:
    """The singular or plural form, such as `UNSAVED_SESSIONS`, for `count`."""
    singular, many = forms
    return singular if count == 1 else many.format(count=count)


def reason(error: OSError, text: str | None = None) -> str:
    """Why a file couldn't be written, in words, such as "No space left on device
    (C:\\...\\sessions.csv)". `text` replaces the OS's own description."""
    text = text or error.strerror or str(error)
    return f"{text} ({error.filename})" if error.filename else text


def duration(seconds: float) -> str:
    """A duration such as "30 minutes", or "30 seconds" in demo mode."""
    unit, n = ("minute", seconds // 60) if seconds > 60 else ("second", seconds)
    return f"{n:g} {unit}" + ("" if n == 1 else "s")
