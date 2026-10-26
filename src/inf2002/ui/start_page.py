from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QVBoxLayout, QWidget

from inf2002.preferences import Preferences
from inf2002.ui import strings
from inf2002.ui.style import button, label


class StartPage(QWidget):
    """The interval dropdown, Help and the Start Session button."""

    start_clicked = Signal(float)  # the chosen interval in seconds
    help_clicked = Signal()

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
        buttons = QHBoxLayout()
        buttons.addWidget(button(strings.HELP, self.help_clicked))
        buttons.addWidget(start, stretch=1)

        layout.addStretch()
        layout.addLayout(buttons)
