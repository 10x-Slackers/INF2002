"""Simple, reversible reminder choices before starting a session."""

from dataclasses import replace

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QVBoxLayout,
)

from inf2002.preference_store import postpone_choices
from inf2002.preferences import Preferences
from inf2002.ui import strings
from inf2002.ui.style import button, label


class PreferencesDialog(QDialog):
    def __init__(
        self, current: Preferences, defaults: Preferences, demo: bool, parent=None
    ):
        super().__init__(parent)
        self.defaults = defaults
        self.setWindowTitle(strings.PREFERENCES)
        self.setMinimumWidth(340)
        self.interval = QComboBox()
        for value in defaults.intervals:
            self.interval.addItem(strings.duration(value), value)
        self.postpone = QComboBox()
        for value in postpone_choices(demo):
            self.postpone.addItem(strings.duration(value), value)
        self.set_values(current)

        layout = QVBoxLayout(self, spacing=10)
        layout.addWidget(label(strings.PREFERENCES_TITLE, "title"))
        layout.addWidget(label(strings.PREFERENCES_HINT, "hint"))
        layout.addWidget(label(strings.DEFAULT_INTERVAL))
        layout.addWidget(self.interval)
        layout.addWidget(label(strings.POSTPONE_DURATION))
        layout.addWidget(self.postpone)
        layout.addWidget(label(strings.PREFERENCES_APPLY_HINT, "hint"))
        actions = QHBoxLayout()
        actions.addWidget(
            button(strings.RESET_DEFAULTS, lambda: self.set_values(defaults))
        )
        actions.addStretch()
        layout.addLayout(actions)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def set_values(self, values: Preferences):
        self.interval.setCurrentIndex(self.interval.findData(values.interval))
        self.postpone.setCurrentIndex(self.postpone.findData(values.postpone))

    def preferences(self) -> Preferences:
        return replace(
            self.defaults,
            interval=self.interval.currentData(),
            postpone=self.postpone.currentData(),
        )
