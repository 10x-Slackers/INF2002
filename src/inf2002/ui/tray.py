from PySide6.QtCore import Signal
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from inf2002.ui.style import APP_NAME


class Tray(QSystemTrayIcon):
    """Tray icon: a click reopens the assistant, a right-click shows Open and Quit."""

    open_clicked = Signal()
    quit_clicked = Signal()

    def __init__(self, parent):
        super().__init__(parent.windowIcon(), parent, toolTip=APP_NAME)
        self.menu = QMenu()
        self.menu.addAction("Open", self.open_clicked.emit)
        self.menu.addAction("Quit", self.quit_clicked.emit)
        self.setContextMenu(self.menu)
        self.activated.connect(self.on_activated)
        self.hint_shown = False
        self.show()

    def on_activated(self, reason: QSystemTrayIcon.ActivationReason):
        # Right-clicks (Context) open the menu instead.
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.open_clicked.emit()

    def show_hint_once(self):
        """Windows 11 hides new tray icons behind the ^ arrow, so point it out once."""
        if not self.hint_shown:
            self.showMessage(
                APP_NAME,
                "Your session is still running. Reopen the assistant from its tray icon.",
                self.icon(),
            )
            self.hint_shown = True
