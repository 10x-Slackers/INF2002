from collections.abc import Callable
from functools import partial

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from inf2002 import macos
from inf2002.ui import icons, strings


class Tray(QSystemTrayIcon):
    """Tray icon: a click reopens the assistant, a right-click shows Open and Quit.
    On macOS it is a menu bar icon, and any click shows the menu.

    While a break is suggested, the menu also has the suggestion's options. The tray
    menu can be reached with the keyboard (on Windows: Win+B, the arrow keys, then
    the menu key; on macOS: Control-F8, then Down Arrow to open the menu, the arrow
    keys and Return), so the suggestion can be answered without a mouse (issue #35).
    """

    open_clicked = Signal()
    summary_clicked = Signal()
    quit_clicked = Signal()

    def __init__(self, parent):
        super().__init__(parent.windowIcon(), parent, toolTip=strings.APP_NAME)
        self.menu = QMenu()
        self.set_menu([], summary_enabled=True)
        self.setContextMenu(self.menu)
        self.activated.connect(self.on_activated)
        self.hint_shown = False
        self.show()

    def set_menu(
        self, options: list[tuple[str, str, Callable[[], None]]], summary_enabled: bool
    ):
        """Show `options`, as (label, icon, action), above Open, Today's summary and
        Quit; an empty list removes them. Today's summary is only available between
        sessions."""
        # Close the menu if it is open, so its items don't move under the pointer.
        self.menu.close()
        self.menu.clear()
        for text, icon, action in options:
            # Run after the menu has handled the click: the action changes the
            # session, which rebuilds this menu and deletes the clicked item.
            self.menu.addAction(
                menu_icon(icon), text, partial(QTimer.singleShot, 0, action)
            )
        if options:
            self.menu.addSeparator()
        self.menu.addAction(
            menu_icon(icons.OPEN), strings.TRAY_OPEN, self.open_clicked.emit
        )
        summary = self.menu.addAction(
            menu_icon(icons.SUMMARY), strings.TODAY_SUMMARY, self.summary_clicked.emit
        )
        summary.setEnabled(summary_enabled)
        self.menu.addAction(
            menu_icon(icons.QUIT), strings.TRAY_QUIT, self.quit_clicked.emit
        )

    def on_activated(self, reason: QSystemTrayIcon.ActivationReason):
        # On macOS every click opens the menu, which has Open, and still reports a
        # Trigger.
        if macos.MAC:
            return
        # Right-clicks (Context) open the menu instead.
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.open_clicked.emit()

    def show_hint_once(self):
        """Windows 11 hides new tray icons behind the ^ arrow, so point it out once.
        The macOS menu bar shows its icons, and a notification there would first
        ask for permission, covering the corner where reminders appear."""
        if not self.hint_shown and not macos.MAC:
            self.notify(strings.TRAY_HINT)
            self.hint_shown = True

    def notify(self, message: str):
        self.showMessage(strings.APP_NAME, message, self.icon())


def menu_icon(name: str):
    return icons.icon(name, icons.Role.MENU)
