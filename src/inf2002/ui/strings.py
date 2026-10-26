"""All user-facing text, in one place. Templates are filled in with `str.format`."""

APP_NAME = "Study Assistant"

# Start page
SELECT_INTERVAL = "Select eye-rest interval"
START_HINT = "Reminders wait for a natural pause in your work, not a fixed time."
START_SESSION = "Start Session"

# Session page
SESSION_STARTED = (
    "Session started. You can go back to your work; "
    "the assistant keeps running in the background."
)
STUDY_TIME = "Study time"
STATUS_ACTIVE = "Session active"
STATUS_WAITING = "Waiting for a pause"
STATUS_POSTPONED = "Reminder postponed"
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

# Tray and closing
TRAY_OPEN = "Open"
TRAY_QUIT = "Quit"
TRAY_HINT = "Your session is still running. Reopen the assistant from its tray icon."
CONFIRM_END = "End the current session?"


def duration(seconds: float) -> str:
    """A duration such as "30 minutes", or "30 seconds" in demo mode."""
    unit, n = ("minute", seconds // 60) if seconds > 60 else ("second", seconds)
    return f"{n:g} {unit}" + ("" if n == 1 else "s")
