from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from inf2002.session import State
from inf2002.ui import icons, strings
from inf2002.ui.style import GREEN, button, centred, label

# Status chip text and (background, border, text) colours.
ACTIVE = (strings.STATUS_ACTIVE, "#d4edda", GREEN, "#1b3d1f")
WAITING = (strings.STATUS_WAITING, "#fff3cd", "#b8860b", "#4d3800")
POSTPONED = (strings.STATUS_POSTPONED, "#dbe9f7", "#1f5f9e", "#0d2b47")
# Timer-only sessions, including fixed-timer mode, never wait for a pause, so they
# name the reminder neutrally.
SUGGESTED = (strings.STATUS_SUGGESTED, *WAITING[1:])
STATUS = {
    State.ACTIVE: ACTIVE,
    State.WAITING_FOR_PAUSE: WAITING,
    State.SUGGESTING: WAITING,
    State.POSTPONED_TIMED: POSTPONED,
    State.POSTPONED_STOPPING_POINT: POSTPONED,
}


def clock(seconds: float) -> str:
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02}"


class SessionPage(QWidget):
    """Study time, the status chip and the session buttons."""

    return_clicked = Signal()
    end_clicked = Signal()

    def __init__(self, timer_only: bool, fixed_timer: bool = False):
        """`fixed_timer`: reminders come on time by design, so there is no notice
        that activity detection is unavailable."""
        super().__init__()
        self.fixed_timer = fixed_timer
        self.banner = label(strings.SESSION_STARTED, "banner")
        # Margins, not stylesheet padding, so Qt counts them when wrapping the text.
        self.banner.setContentsMargins(8, 6, 8, 6)
        # Keep the banner's space when it hides, so the timer doesn't jump up.
        policy = self.banner.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.banner.setSizePolicy(policy)
        self.banner_timer = QTimer(self, singleShot=True, interval=10_000)
        self.banner_timer.timeout.connect(self.banner.hide)

        self.timer = centred("", "timer")
        self.status = QLabel(objectName="status")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.activity = centred("", "activity")

        buttons = QHBoxLayout()
        buttons.addWidget(button(strings.RETURN_TO_WORK, self.return_clicked))
        buttons.addWidget(button(strings.END_SESSION, self.end_clicked, icon=icons.END))

        layout = QVBoxLayout(self, spacing=6)
        layout.addWidget(self.banner)
        layout.addWidget(
            label(strings.STUDY_TIME, "hint"), alignment=Qt.AlignmentFlag.AlignCenter
        )
        layout.addWidget(self.timer)
        layout.addWidget(self.status, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.activity)
        layout.addStretch()
        layout.addLayout(buttons)
        self.set_timer_only(timer_only)

    def show_banner(self, text: str = strings.SESSION_STARTED):
        """Show a message, by default the "Session started" confirmation, for 10
        seconds."""
        self.banner.setText(text)
        self.banner.show()
        self.banner_timer.start()  # restarts the 10 seconds for a newer message

    def set_timer_only(self, timer_only: bool):
        """Switch between showing the last input and the timer-only notice."""
        self.timer_only = timer_only
        self.activity.setText(strings.TIMER_ONLY if timer_only else "")
        self.activity.setVisible(not self.fixed_timer)

    def refresh(self, study_time: float, state: State, idle: float):
        self.timer.setText(clock(study_time))
        if not self.timer_only:
            ago = (
                strings.JUST_NOW
                if idle < 2
                else strings.AGO.format(duration=strings.duration(round(idle)))
            )
            self.activity.setText(strings.LAST_INPUT.format(ago=ago))
        text, background, border, color = STATUS.get(state, ACTIVE)
        if self.timer_only and STATUS.get(state) is WAITING:
            text, background, border, color = SUGGESTED
        if text == self.status.text():
            return  # restyling re-polishes the label, so only do it on a change
        self.status.setText(text)
        self.status.setStyleSheet(
            f"background: {background}; border: 1px solid {border}; color: {color};"
        )
