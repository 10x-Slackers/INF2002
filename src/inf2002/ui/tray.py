from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from inf2002.ui.style import GREEN


def app_icon() -> QIcon:
    """A green dot, used for the window and the tray."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(GREEN))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(4, 4, 56, 56)
    painter.end()
    return QIcon(pixmap)


class Tray(QSystemTrayIcon):
    """Tray icon: a click reopens the assistant, a right-click shows Open and Quit."""

    open_clicked = Signal()
    quit_clicked = Signal()

    def __init__(self, parent):
        super().__init__(app_icon(), parent, toolTip="Study Assistant")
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
                "Study Assistant",
                "Your session is still running. Reopen the assistant from its tray icon.",
                self.icon(),
            )
            self.hint_shown = True
