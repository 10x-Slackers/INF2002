from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QPushButton, QVBoxLayout, QWidget

from inf2002.preferences import Preferences
from inf2002.ui.style import label


def duration(seconds: float) -> str:
    """Interval label: "30 minutes", or "30 seconds" in demo mode."""
    unit, n = ("minutes", seconds // 60) if seconds > 60 else ("seconds", seconds)
    return f"{n:g} {unit}"


class StartPage(QWidget):
    """The interval dropdown and the Start Session button."""

    start_clicked = Signal(float)  # the chosen interval in seconds

    def __init__(self, prefs: Preferences):
        super().__init__()
        interval = QComboBox()
        for seconds in prefs.intervals:
            interval.addItem(duration(seconds), seconds)
        interval.setCurrentIndex(prefs.intervals.index(prefs.interval))
        start = QPushButton("Start Session", objectName="primary")
        start.clicked.connect(lambda: self.start_clicked.emit(interval.currentData()))

        layout = QVBoxLayout(self, spacing=6)
        layout.addWidget(label("Study Assistant", "title"))
        layout.addWidget(label("Select eye-rest interval"))
        layout.addWidget(interval)
        layout.addWidget(
            label(
                "Reminders wait for a natural pause in your work, not a fixed time.",
                "hint",
            )
        )
        layout.addStretch()
        layout.addWidget(start)
