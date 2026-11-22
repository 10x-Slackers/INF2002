from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QVBoxLayout, QWidget

from inf2002.preferences import Preferences
from inf2002.ui import icons, strings
from inf2002.ui.style import button, label


class StartPage(QWidget):
    """The interval dropdown, Help and the Start Session button."""

    start_clicked = Signal(float)  # the chosen interval in seconds
    help_clicked = Signal()
    preferences_clicked = Signal()
    summary_clicked = Signal()

    def __init__(self, prefs: Preferences, hint: str = strings.START_HINT):
        super().__init__()
        self.interval = QComboBox()
        for seconds in prefs.intervals:
            self.interval.addItem(strings.duration(seconds), seconds)
        self.set_preferences(prefs)
        start = button(
            strings.START_SESSION,
            lambda: self.start_clicked.emit(self.interval.currentData()),
            "primary",
            icons.START,
        )

        layout = QVBoxLayout(self, spacing=6)
        layout.addWidget(label(strings.APP_NAME, "title"))
        layout.addWidget(label(strings.SELECT_INTERVAL))
        layout.addWidget(self.interval)
        layout.addWidget(label(hint, "hint"))
        layout.addWidget(
            button(strings.TODAY_SUMMARY, self.summary_clicked, icon=icons.SUMMARY),
            alignment=Qt.AlignmentFlag.AlignLeft,
        )
        buttons = QHBoxLayout()
        buttons.addWidget(button(strings.HELP, self.help_clicked, icon=icons.HELP))
        buttons.addWidget(
            button(
                strings.PREFERENCES, self.preferences_clicked, icon=icons.PREFERENCES
            )
        )

        layout.addStretch()
        # Start Session gets its own row: with icons, the three buttons no longer
        # fit side by side in the corner window.
        layout.addLayout(buttons)
        layout.addWidget(start)

    def set_preferences(self, prefs: Preferences):
        """Update the choice shown on the start page after saving preferences."""
        self.interval.setCurrentIndex(self.interval.findData(prefs.interval))
