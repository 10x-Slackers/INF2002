import time
from datetime import datetime
from functools import partial
from pathlib import Path

from PySide6.QtCore import QStandardPaths, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QSystemTrayIcon

from inf2002 import activity
from inf2002.detector import Detector
from inf2002.preference_store import load_preferences, save_preferences
from inf2002.preferences import DEMO, Preferences
from inf2002.session import Session, State
from inf2002.stats import append_csv, summarize
from inf2002.ui import strings
from inf2002.ui.break_window import BreakWindow
from inf2002.ui.corner_window import CornerWindow
from inf2002.ui.guide_page import GuidePage
from inf2002.ui.preferences_dialog import PreferencesDialog
from inf2002.ui.session_page import SessionPage
from inf2002.ui.start_page import StartPage
from inf2002.ui.summary_page import SummaryPage
from inf2002.ui.tray import Tray

WIDE = 340  # for the guide, which has more to say
SUMMARY_WIDTH = 480  # centred and roomy, like the break countdown


class MainWindow(CornerWindow):
    """The assistant window: the guide, start, session and summary pages. It drives
    the session with a one-second ticker."""

    def __init__(self, prefs: Preferences):
        # Settings are stored locally and independently for normal and demo mode.
        self.defaults = prefs
        self.demo_mode = prefs == DEMO
        data = QStandardPaths.StandardLocation.AppDataLocation
        self.data_dir = Path(QStandardPaths.writableLocation(data))
        self.settings_path = self.data_dir / "reminder-preferences.json"
        prefs = load_preferences(self.settings_path, prefs, self.demo_mode)
        # Without an activity backend for this platform, sessions run timer-only.
        self.monitor = activity.backend()
        self.detector = Detector(prefs.short_pause, prefs.inactivity)
        self.idle = 0.0
        self.session = Session(prefs, timer_only=self.monitor is None)

        self.start_page = StartPage(prefs)
        self.session_page = SessionPage(self.session.timer_only)
        self.summary_page = SummaryPage()
        self.guide_page = GuidePage()
        super().__init__(
            [self.start_page, self.session_page, self.summary_page, self.guide_page]
        )
        self.ticker = QTimer(self, interval=1000, timeout=self.tick)

        self.start_page.start_clicked.connect(self.start)
        self.start_page.help_clicked.connect(self.show_guide)
        self.start_page.preferences_clicked.connect(self.show_preferences)
        self.session_page.return_clicked.connect(self.return_to_work)
        self.session_page.end_clicked.connect(self.end)
        self.summary_page.finish_clicked.connect(self.finish)
        self.guide_page.done.connect(self.guide_done)

        # The session log and the "guide seen" marker live in the app data folder.
        self.csv_path = self.data_dir / "sessions.csv"
        if not (self.data_dir / "guide-seen").exists():
            self.show_guide()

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

    # Reminder preferences (available from start page, not during a session)

    def show_preferences(self):
        dialog = PreferencesDialog(
            self.session.prefs, self.defaults, self.demo_mode, parent=self
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        updated = dialog.preferences()
        try:
            save_preferences(self.settings_path, updated, self.demo_mode)
        except OSError as exc:
            QMessageBox.warning(
                self, strings.PREFERENCES, f"Could not save preferences: {exc}"
            )
            return
        self.session.prefs = updated
        self.start_page.set_preferences(updated)
        self.break_window.prefs = updated
        self.break_window.suggestion.set_postpone(updated.postpone)

    # Session

    def start(self, interval: float):
        self.started_at = datetime.now()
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
        """End the session, log it and show the summary."""
        self.ticker.stop()
        self.session.end(time.monotonic())
        summary = summarize(self.session.log)
        append_csv(self.csv_path, self.started_at, self.session.interval, summary)
        self.summary_page.show_summary(summary)
        self.show_page(self.summary_page, SUMMARY_WIDTH, centre=True)
        self.refresh()

    def finish(self):
        self.session.finish()
        self.show_page(self.start_page)

    # Guide

    def show_guide(self):
        self.guide_page.show_step(0)
        self.show_page(self.guide_page, WIDE)

    def guide_done(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "guide-seen").touch()
        self.show_page(self.start_page)

    # Showing the window

    def return_to_work(self):
        if self.tray:
            self.hide()
            self.tray.show_hint_once()
        else:
            self.showMinimized()

    def reopen(self):
        # Only un-minimise when needed: showNormal() on a visible window can make X11
        # put back its previous size, undoing a page change made just before.
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    # Closing

    def quit(self):
        if self.close():
            QApplication.quit()

    def closeEvent(self, event):
        if self.session.state in (State.IDLE, State.ENDED):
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
        # Either way the app keeps running: Cancel continues the session, and End
        # Session shows its summary.
        event.ignore()
        if box.clickedButton() is end:
            self.end()
            self.reopen()
