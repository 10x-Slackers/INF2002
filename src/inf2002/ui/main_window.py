import time
from functools import partial

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

from inf2002 import activity
from inf2002.detector import Detector
from inf2002.preferences import Preferences
from inf2002.session import Session, State
from inf2002.stats import summarize
from inf2002.ui import strings
from inf2002.ui.break_window import BreakWindow
from inf2002.ui.corner_window import CornerWindow
from inf2002.ui.session_page import SessionPage
from inf2002.ui.start_page import StartPage
from inf2002.ui.tray import Tray


class MainWindow(CornerWindow):
    """The assistant window. It shows either the start page or the session page, and
    drives the session with a one-second ticker."""

    def __init__(self, prefs: Preferences):
        # Without an activity backend for this platform, sessions run timer-only.
        self.monitor = activity.backend()
        self.detector = Detector(prefs.short_pause, prefs.inactivity)
        self.idle = 0.0
        self.session = Session(prefs, timer_only=self.monitor is None)

        self.start_page = StartPage(prefs)
        self.session_page = SessionPage(self.session.timer_only)
        super().__init__([self.start_page, self.session_page])
        self.ticker = QTimer(self, interval=1000, timeout=self.tick)

        self.start_page.start_clicked.connect(self.start)
        self.session_page.return_clicked.connect(self.return_to_work)
        self.session_page.end_clicked.connect(self.end)

        # A separate top-level window, so it shows while this one is hidden.
        self.break_window = BreakWindow(prefs, self.session.timer_only)
        suggestion, complete = self.break_window.suggestion, self.break_window.complete
        for signal, action in [
            (suggestion.take_break, self.session.take_break),
            (suggestion.postpone_timed, self.session.postpone_timed),
            (suggestion.postpone_stopping_point, self.session.postpone_stopping_point),
            (suggestion.skip, self.session.skip),
            (complete.continue_clicked, self.session.continue_),
        ]:
            signal.connect(partial(self.act, action))
        complete.end_clicked.connect(self.end_from_break)

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = Tray(self)
            self.tray.open_clicked.connect(self.reopen)
            self.tray.quit_clicked.connect(self.quit)

    # Session

    def start(self, interval: float):
        self.session.start(time.monotonic(), interval)
        self.session_page.show_banner()
        self.refresh()  # before showing the page, so it is measured with its content
        self.show_page(self.session_page)
        self.ticker.start()

    def tick(self):
        signals = []
        if self.monitor:
            self.idle = self.monitor.idle_seconds()
            signals = self.detector.tick(self.idle, self.monitor.foreground_app())
        self.session.tick(time.monotonic(), self.idle, signals)
        self.refresh()

    def act(self, action):
        """Apply a user action from the break window, such as `session.skip`."""
        action(time.monotonic())
        self.refresh()

    def refresh(self):
        now = time.monotonic()
        log = [*self.session.log, (now, self.session.state)]
        study_time = summarize(log).study_time
        self.session_page.refresh(study_time, self.session.state, self.idle)
        self.break_window.show_state(self.session.state, self.session.remaining(now))

    def end_from_break(self):
        # Bring the assistant back, where the session summary will appear.
        self.end()
        self.reopen()

    def end(self):
        self.ticker.stop()
        self.session.end(time.monotonic())
        self.session.finish()  # The summary screen comes later.
        self.show_page(self.start_page)
        self.refresh()

    # Showing the window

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
            strings.APP_NAME,
            strings.CONFIRM_END,
            parent=self,
        )
        end = box.addButton(strings.END_SESSION, QMessageBox.ButtonRole.AcceptRole)
        box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        if box.clickedButton() is end:
            self.end()  # Quits for now; will show the summary once it exists.
        else:
            event.ignore()
