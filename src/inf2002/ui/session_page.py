from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from inf2002.session import State
from inf2002.ui.style import GREEN, button, centred, duration, label

# Status chip text and (background, border, text) colours.
ACTIVE = ("Session active", "#d4edda", GREEN, "#1b3d1f")
WAITING = ("Waiting for a pause", "#fff3cd", "#b8860b", "#4d3800")
POSTPONED = ("Reminder postponed", "#dbe9f7", "#1f5f9e", "#0d2b47")
STATUS = {
    State.ACTIVE: ACTIVE,
    State.WAITING_FOR_PAUSE: WAITING,
    State.SUGGESTING: WAITING,
    State.POSTPONED_TIMED: POSTPONED,
    State.POSTPONED_STOPPING_POINT: POSTPONED,
}

STARTED = (
    "Session started. You can go back to your work; "
    "the assistant keeps running in the background."
)
TIMER_ONLY = "Activity detection is unavailable, so reminders will appear when your interval ends."


def clock(seconds: float) -> str:
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02}"


class SessionPage(QWidget):
    """Study time, the status chip and the session buttons."""

    return_clicked = Signal()
    end_clicked = Signal()

    def __init__(self, timer_only: bool):
        super().__init__()
        self.timer_only = timer_only
        self.banner = label(STARTED, "banner")
        # Margins, not stylesheet padding, so Qt counts them when wrapping the text.
        self.banner.setContentsMargins(8, 6, 8, 6)
        # Keep the banner's space when it hides, so the timer doesn't jump up.
        policy = self.banner.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.banner.setSizePolicy(policy)

        self.timer = centred("", "timer")
        self.status = QLabel(objectName="status")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.activity = centred(TIMER_ONLY if timer_only else "", "activity")

        buttons = QHBoxLayout()
        buttons.addWidget(button("Return to work", self.return_clicked))
        buttons.addWidget(button("End Session", self.end_clicked))

        layout = QVBoxLayout(self, spacing=6)
        layout.addWidget(self.banner)
        layout.addWidget(
            label("Study time", "hint"), alignment=Qt.AlignmentFlag.AlignCenter
        )
        layout.addWidget(self.timer)
        layout.addWidget(self.status, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.activity)
        layout.addStretch()
        layout.addLayout(buttons)

    def show_banner(self):
        """Show the "Session started" confirmation for 10 seconds."""
        self.banner.show()
        QTimer.singleShot(10_000, self.banner.hide)

    def refresh(self, study_time: float, state: State, idle: float):
        self.timer.setText(clock(study_time))
        if not self.timer_only:
            ago = "just now" if idle < 2 else f"{duration(round(idle))} ago"
            self.activity.setText(f"Last input: {ago}")
        text, background, border, color = STATUS.get(state, ACTIVE)
        if text == self.status.text():
            return  # restyling re-polishes the label, so only do it on a change
        self.status.setText(text)
        self.status.setStyleSheet(
            f"background: {background}; border: 1px solid {border}; color: {color};"
        )
