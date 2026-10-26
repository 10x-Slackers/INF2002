from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QVBoxLayout, QWidget

from inf2002.preferences import Preferences
from inf2002.ui import strings
from inf2002.ui.style import button, label


class StartPage(QWidget):
    """The interval dropdown and the Start Session button."""

    start_clicked = Signal(float)  # the chosen interval in seconds

    def __init__(self, prefs: Preferences):
        super().__init__()
        interval = QComboBox()
        for seconds in prefs.intervals:
            interval.addItem(strings.duration(seconds), seconds)
        interval.setCurrentIndex(prefs.intervals.index(prefs.interval))
        start = button(
            strings.START_SESSION,
            lambda: self.start_clicked.emit(interval.currentData()),
            "primary",
        )

        layout = QVBoxLayout(self, spacing=6)
        layout.addWidget(label(strings.APP_NAME, "title"))
        layout.addWidget(label(strings.SELECT_INTERVAL))
        layout.addWidget(interval)
        layout.addWidget(label(strings.START_HINT, "hint"))
        layout.addStretch()
        layout.addWidget(start)
