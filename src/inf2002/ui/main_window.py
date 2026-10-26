import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication,
    QMessageBox,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from inf2002.preferences import Preferences
from inf2002.session import Session, State
from inf2002.stats import summarize
from inf2002.ui.session_page import SessionPage
from inf2002.ui.start_page import StartPage
from inf2002.ui.style import STYLE
from inf2002.ui.tray import Tray, app_icon

WIDTH = 300
MARGIN = 16  # gap to the screen edge


class MainWindow(QWidget):
    """The assistant window. It shows either the start page or the session page, and
    drives the session with a one-second ticker."""

    def __init__(self, prefs: Preferences):
        super().__init__(windowTitle="Study Assistant", windowIcon=app_icon())
        self.setStyleSheet(STYLE)
        # No activity backend yet, so sessions run in timer-only mode.
        self.session = Session(prefs, timer_only=True)
        self.ticker = QTimer(self, interval=1000, timeout=self.tick)

        self.start_page = StartPage(prefs)
        self.start_page.start_clicked.connect(self.start)
        self.session_page = SessionPage()
        self.session_page.return_clicked.connect(self.return_to_work)
        self.session_page.end_clicked.connect(self.end)

        # Only one page is visible at a time. A plain layout (unlike QStackedLayout)
        # ignores hidden pages, so the window can take the visible page's height.
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.start_page)
        layout.addWidget(self.session_page)
        self.placed = False
        self.show_page(self.start_page)

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = Tray(self)
            self.tray.open_clicked.connect(self.reopen)
            self.tray.quit_clicked.connect(self.quit)

    # Session

    def start(self, interval: float):
        self.session.start(time.monotonic(), interval)
        self.session_page.show_banner()
        self.show_page(self.session_page)
        self.ticker.start()
        self.refresh()

    def tick(self):
        self.session.tick(time.monotonic())
        self.refresh()

    def refresh(self):
        log = [*self.session.log, (time.monotonic(), self.session.state)]
        self.session_page.refresh(summarize(log).study_time, self.session.state)

    def end(self):
        self.ticker.stop()
        self.session.end(time.monotonic())
        self.session.finish()  # The summary screen comes later.
        self.show_page(self.start_page)

    # Showing and placing the window

    def show_page(self, page: QWidget):
        # The start and session pages act like separate windows: each has its own
        # height and opens in the corner.
        for other in (self.start_page, self.session_page):
            other.setVisible(other is page)
        self.setFixedSize(WIDTH, page.heightForWidth(WIDTH))
        if self.placed:
            self.place()

    def showEvent(self, event):
        if not self.placed:
            self.placed = True
            self.place()

    def place(self):
        """Move the window to the bottom-right of the screen, above the taskbar."""
        title_bar = self.frameGeometry().height() - self.height()
        area = self.screen().availableGeometry()
        self.move(
            area.right() - self.frameGeometry().width() - MARGIN,
            area.bottom() - self.height() - title_bar - MARGIN,
        )

    def return_to_work(self):
        if self.tray:
            self.hide()
            self.tray.show_hint_once()
        else:
            self.showMinimized()

    def reopen(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    # Closing

    def quit(self):
        if self.close():
            QApplication.quit()

    def closeEvent(self, event):
        if self.session.state is State.IDLE:
            return
        box = QMessageBox(
            QMessageBox.Icon.Question,
            "Study Assistant",
            "End the current session?",
            parent=self,
        )
        end = box.addButton("End Session", QMessageBox.ButtonRole.AcceptRole)
        box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        if box.clickedButton() is end:
            self.end()  # Quits for now; will show the summary once it exists.
        else:
            event.ignore()
