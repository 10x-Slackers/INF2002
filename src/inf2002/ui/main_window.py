import time
from datetime import date, datetime
from functools import partial
from pathlib import Path

from PySide6.QtCore import QEvent, QStandardPaths, Qt, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QSystemTrayIcon

from inf2002 import activity, macos
from inf2002.detector import Detector
from inf2002.preference_store import load_preferences, save_preferences
from inf2002.preferences import DEMO, Preferences
from inf2002.session import Session, State
from inf2002.sleep import SleepWatch
from inf2002.stats import (
    LOG_READ_ERRORS,
    Row,
    append_pending,
    day_total,
    read_csv,
    summarize,
)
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
# E4: failed reads in a row, one per second, before detection counts as lost. A
# single failure, for example while the screen locks or unlocks, is ignored.
MAX_READ_FAILURES = 5
SUMMARY_WIDTH = 480  # centred and roomy, like the break countdown
# States that move on because of user activity, so need a fresh reading to do so.
WAITS_FOR_ACTIVITY = (State.WAITING_FOR_PAUSE, State.POSTPONED_STOPPING_POINT)


class MainWindow(CornerWindow):
    """The assistant window: the guide, start, session and summary pages. It drives
    the session with a one-second ticker.

    It also recovers from the errors listed in docs/error-recovery.md (E1 to E7);
    each recovery is marked with its case number below.
    """

    def __init__(
        self,
        prefs: Preferences,
        data_dir: Path | None = None,
        fixed_timer: bool = False,
    ):
        """`data_dir` holds the settings and session log; tests pass a temporary
        folder instead of the user's app data folder.

        `fixed_timer`: the control condition of the Studio 6 experiment (issue #36).
        Reminders appear exactly when the interval ends, as in timer-only mode, but
        on purpose, so the app says so neutrally instead of reporting an error.
        """
        self.fixed_timer = fixed_timer
        # Settings are stored locally and independently for normal and demo mode.
        self.defaults = prefs
        self.demo_mode = prefs == DEMO
        if data_dir is None:
            data = QStandardPaths.StandardLocation.AppDataLocation
            data_dir = Path(QStandardPaths.writableLocation(data))
        self.data_dir = data_dir
        self.settings_path = self.data_dir / "reminder-preferences.json"
        prefs = load_preferences(self.settings_path, prefs, self.demo_mode)
        # E1: without a working activity backend, sessions run timer-only.
        self.monitor = None if fixed_timer else activity.backend()
        self.idle = 0.0
        # E2: finished sessions not yet in the CSV log, oldest first.
        self.unsaved: list[Row] = []
        self.session = Session(prefs, timer_only=self.monitor is None)

        self.start_page = StartPage(
            prefs, strings.START_HINT_FIXED if fixed_timer else strings.START_HINT
        )
        self.session_page = SessionPage(self.session.timer_only, fixed_timer)
        self.summary_page = SummaryPage()
        self.guide_page = GuidePage(
            strings.GUIDE_STEPS_FIXED if fixed_timer else strings.GUIDE_STEPS
        )
        super().__init__(
            [self.start_page, self.session_page, self.summary_page, self.guide_page]
        )
        self.ticker = QTimer(self, interval=1000, timeout=self.tick)

        self.start_page.start_clicked.connect(self.start)
        self.start_page.help_clicked.connect(self.show_guide)
        self.start_page.preferences_clicked.connect(self.show_preferences)
        self.start_page.summary_clicked.connect(self.show_today)
        self.session_page.return_clicked.connect(self.return_to_work)
        self.session_page.end_clicked.connect(self.end)
        self.summary_page.finish_clicked.connect(self.finish)
        self.summary_page.retry_clicked.connect(self.save_log)
        self.guide_page.done.connect(self.guide_done)

        # The session log and the "guide seen" marker live in the app data folder.
        # Fixed-timer mode keeps its own log and guide marker, so each experiment
        # condition shows its own guide and its sessions can't be mixed up.
        suffix = "-fixed" if fixed_timer else ""
        self.csv_path = self.data_dir / f"sessions{suffix}.csv"
        self.guide_marker = self.data_dir / f"guide-seen{suffix}"
        if not self.guide_marker.exists():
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

        self.tray, self.tray_menu = None, None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = Tray(self)
            self.tray.open_clicked.connect(self.reopen)
            self.tray.summary_clicked.connect(self.show_today)
            self.tray.quit_clicked.connect(self.quit)

        self.quit_confirmed, self.question = False, None
        self.nap_token = None  # macOS: held during a session, see `start`
        if macos.MAC:
            self.break_window.shown.connect(self.raise_question)
            app = QApplication.instance()
            # Cmd+Q and the Dock's Quit ask the same questions as closing this
            # window first (see `eventFilter`). Only macOS has quit routes that skip
            # this window; on Windows the tray's Quit closes it directly.
            app.installEventFilter(self)
            # Clicking the Dock icon, or opening the app again from the Finder,
            # activates this copy rather than starting another (error case E5).
            app.applicationStateChanged.connect(self.on_application_state)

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
        except OSError as error:
            # E6: the choice still applies for now; only remembering it failed.
            QMessageBox.warning(
                self,
                strings.PREFERENCES,
                strings.PREFERENCES_NOT_SAVED.format(reason=strings.reason(error)),
            )
        self.session.prefs = updated
        self.start_page.set_preferences(updated)
        self.break_window.prefs = updated
        self.break_window.suggestion.set_postpone(updated.postpone)

    # Session

    def start(self, interval: float):
        # E1/E4: if detection was unavailable, it may work now, so try it again.
        if self.monitor is None and not self.fixed_timer:
            self.monitor = activity.backend()
            self.set_timer_only(self.monitor is None)
        prefs = self.session.prefs
        self.detector = Detector(prefs.short_pause, prefs.inactivity)
        self.idle, self.read_failures, self.woke = 0.0, 0, False
        self.started_at = datetime.now()
        self.last_tick = time.monotonic()
        # E3: a gap as long as stepping away, with no ticks, means the PC slept.
        self.sleep_watch = SleepWatch(prefs.inactivity, time.time())
        self.session.start(self.last_tick, interval)
        if self.nap_token is None:
            # macOS: App Nap would slow the ticker while the assistant is hidden, so
            # reminders came late and a slow tick could look like sleep (E3).
            self.nap_token = macos.keep_awake(strings.APP_NAME + " session")
        self.session_page.show_banner()
        self.refresh()  # before showing the page, so it is measured with its content
        self.show_page(self.session_page)
        self.ticker.start()

    def resume_if_slept(self, now: float) -> bool:
        """E3: if the computer slept since the last check, don't count the sleep as
        study time, and start the interval again. Returns whether it slept."""
        if not self.sleep_watch.check(time.time()):
            return False
        self.session.resume_after_sleep(max(self.last_tick, self.session.since), now)
        self.last_tick = now
        self.woke = True
        self.notify(strings.WOKE_UP)
        return True

    def tick(self):
        now = time.monotonic()
        self.resume_if_slept(now)
        self.last_tick = now
        signals, fresh = [], self.monitor is None  # timer-only needs no reading
        if self.monitor:
            try:
                idle, app = self.monitor.idle_seconds(), self.monitor.foreground_app()
            except activity.BACKEND_ERRORS:  # E4: keep the last reading for now
                self.read_failures += 1
                if self.read_failures >= MAX_READ_FAILURES:
                    self.lose_activity_detection()
            else:
                self.read_failures, self.idle, fresh = 0, idle, True
                signals = self.detector.tick(idle, app)
                # The first reading after waking can count the sleep as idle time;
                # the detector has now seen it, so it won't count it later either.
                if self.woke:
                    signals, self.woke = [], False
        # A stale reading mustn't count as activity or a pause.
        if fresh or self.session.state not in WAITS_FOR_ACTIVITY:
            self.session.tick(now, self.idle, signals)
        self.refresh()

    def lose_activity_detection(self):
        """E4: activity detection kept failing mid-session, so switch to timer-only
        mode and say so, instead of failing on every tick."""
        self.monitor, self.idle = None, 0.0
        self.set_timer_only(True)
        if self.session.state is State.POSTPONED_STOPPING_POINT:
            # Without detection there is no stopping point to wait for, so wait for
            # the postpone time instead of reminding again at once.
            self.session.postpone_timed(time.monotonic())
        self.notify(strings.DETECTION_LOST)

    def set_timer_only(self, timer_only: bool):
        self.session.timer_only = timer_only
        self.session_page.set_timer_only(timer_only)
        self.break_window.set_timer_only(timer_only)
        self.update_tray_menu()  # the stopping-point option may change
        self.refit(self.session_page)

    def notify(self, message: str):
        """Show a message in the session banner, and as a tray notification if the
        assistant is hidden in the tray."""
        self.session_page.show_banner(message)
        self.refit(self.session_page)
        if self.tray and not self.isVisible():
            self.tray.notify(message)

    def act(self, action):
        """Apply a user action from the break window, such as `session.skip`."""
        now = time.monotonic()
        # A click just after waking, before the next tick, is on a reminder that
        # the wake-up has dismissed.
        if not self.resume_if_slept(now):
            action(now)
        self.refresh()

    def refresh(self):
        now = time.monotonic()
        log = [*self.session.log, (now, self.session.state)]
        study_time = summarize(log).study_time
        self.session_page.refresh(study_time, self.session.state, self.idle)
        self.break_window.show_state(self.session.state, self.session.remaining(now))
        self.update_tray_menu()

    def update_tray_menu(self):
        """Put the suggestion's options in the tray menu while it shows (#35), and
        make Today's summary available between sessions (#41). The menu is only
        rebuilt when these change, so it doesn't close under the user's pointer each
        second."""
        if self.tray is None:
            return
        suggesting = self.session.state is State.SUGGESTING
        options = self.break_window.suggestion.options() if suggesting else []
        labels = [text for text, _, _ in options]
        between = self.session.between_sessions
        if (labels, between) != self.tray_menu:
            self.tray_menu = labels, between
            self.tray.set_menu(options, between)

    def end_from_break(self):
        # Bring the assistant back, where the session summary will appear.
        self.end()
        self.reopen()

    def end(self):
        """End the session, log it and show the summary."""
        self.ticker.stop()
        macos.allow_nap(self.nap_token)
        self.nap_token = None
        now = time.monotonic()
        self.resume_if_slept(now)  # so a sleep just before isn't study time
        self.session.end(now)
        summary = summarize(self.session.log)
        self.unsaved.append((self.started_at, self.session.interval, summary))
        self.summary_page.show_summary(summary)
        self.save_log()
        self.refresh()

    def write_log(self) -> OSError | None:
        """Add unsaved sessions to the CSV log. Returns the error if that failed."""
        try:
            append_pending(self.csv_path, self.unsaved)
        except OSError as error:
            return error
        return None

    def save_log(self):
        """Add unsaved sessions to the CSV log and show the summary, with the reason
        and Try again if that failed (E2)."""
        error = self.write_log()
        self.summary_page.show_save_error(
            error and strings.LOG_NOT_SAVED.format(reason=why_unsaved(error))
        )
        self.show_page(self.summary_page, SUMMARY_WIDTH, centre=True)

    def finish(self):
        self.session.finish()
        self.update_tray_menu()
        self.show_page(self.start_page)

    def show_today(self):
        """Today's Study Summary again, adding up every session that started today
        (#41): those in the session log and any not yet saved to it (E2)."""
        if self.page is self.guide_page or QApplication.activeModalWidget():
            self.reopen()  # finish the guide, or answer the open question, first
            return
        unsaved = [(started, summary) for started, _, summary in self.unsaved]
        try:
            logged, error = read_csv(self.csv_path), None
        except LOG_READ_ERRORS as problem:
            logged, error = [], problem
        summary, count = day_total(logged + unsaved, date.today())
        if error:
            reason = (
                why_unsaved(error)
                if isinstance(error, OSError)
                else strings.LOG_NOT_CSV
            )
            caption = strings.LOG_NOT_READ.format(reason=reason)
        elif count:
            caption = strings.plural(strings.SESSIONS_TODAY, count)
        else:
            caption = strings.NO_SESSIONS_TODAY
        self.summary_page.show_summary(summary, caption)
        # A save error from the last session is about that session, not the day.
        self.summary_page.show_save_error(None)
        self.show_page(self.summary_page, SUMMARY_WIDTH, centre=True)
        self.reopen()  # from the tray, the assistant may be hidden

    # Guide

    def show_guide(self):
        self.guide_page.show_step(0)
        self.show_page(self.guide_page, WIDE)

    def guide_done(self):
        self.show_page(self.start_page)
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self.guide_marker.touch()
        except OSError as error:
            # E6: the app still works; the guide just shows again next launch.
            QMessageBox.warning(
                self,
                strings.APP_NAME,
                strings.GUIDE_NOT_SAVED.format(reason=strings.reason(error)),
            )

    # Showing the window

    def return_to_work(self):
        if self.tray:
            self.hide()
            self.tray.show_hint_once()
        else:
            self.showMinimized()
        # Unlike Windows, macOS leaves the assistant as the active app with no
        # window; hiding the app gives the keyboard back to the user's app. A
        # reminder that is showing stays.
        macos.hide_app()
        if self.break_window.isVisible():
            macos.unhide_without_activation()

    def reopen(self):
        # Only un-minimise when needed: showNormal() on a visible window can make X11
        # put back its previous size, undoing a page change made just before.
        self.quit_confirmed = False  # a close that didn't quit doesn't count
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        macos.activate_app()
        self.activateWindow()

    def on_application_state(self, state: Qt.ApplicationState):
        """macOS: the assistant became the active app, for example from the Dock
        icon, so show its window if it was hidden in the menu bar."""
        if state == Qt.ApplicationState.ApplicationActive and not self.isVisible():
            self.reopen()

    # Closing

    def quit(self):
        if self.question is None and self.close():
            QApplication.quit()

    def raise_question(self):
        """Keep an open quit question above a reminder that appears meanwhile: both
        stay on top in the same corner."""
        if self.question:
            self.question.raise_()

    def eventFilter(self, watched, event) -> bool:
        """macOS: before the app quits by any route, close this window, with its questions
        about a running session or unsaved results, even if it is hidden. Qt only
        closes visible windows, so Cmd+Q would otherwise lose a running session."""
        if event.type() != QEvent.Type.Quit or self.quit_confirmed:
            return False
        if self.question is not None or not self.close():
            event.ignore()
            return True
        return False

    def ask(self, box: QMessageBox):
        """Show a question about quitting and wait for the answer.

        While it is open, other requests to quit are refused: Qt's close() reports
        success for a window that is already closing, so a second Cmd+Q or tray Quit
        would otherwise quit without waiting for the answer."""
        if macos.MAC and (not self.isVisible() or self.isMinimized()):
            # Behind the user's app, or hidden with the app, the box would go unseen.
            self.reopen()
        if macos.MAC:
            # Above the break window, which stays on top in the same corner.
            box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.question = box
        try:
            box.exec()
        finally:
            self.question = None

    def closeEvent(self, event):
        if self.session.between_sessions:
            if self.unsaved and not self.confirm_quit_unsaved():
                event.ignore()
                return
            self.quit_confirmed = True
            return
        box = QMessageBox(
            QMessageBox.Icon.Question,
            strings.APP_NAME,
            strings.CONFIRM_END,
            parent=self,
        )
        end = box.addButton(strings.END_SESSION, QMessageBox.ButtonRole.AcceptRole)
        box.addButton(QMessageBox.StandardButton.Cancel)
        self.ask(box)
        # Either way the app keeps running: Cancel continues the session, and End
        # Session shows its summary.
        event.ignore()
        if box.clickedButton() is end:
            self.end()
            self.reopen()

    def confirm_quit_unsaved(self) -> bool:
        """E2: before quitting with sessions not yet in the log, try once more, then
        offer Try again, Quit anyway or Cancel. Returns whether to quit."""
        while error := self.write_log():
            count = len(self.unsaved)
            sessions = strings.plural(strings.UNSAVED_SESSIONS, count)
            box = QMessageBox(
                QMessageBox.Icon.Warning,
                strings.APP_NAME,
                strings.LOG_NOT_SAVED_ON_QUIT.format(
                    sessions=sessions, reason=why_unsaved(error)
                ),
                parent=self,
            )
            retry = box.addButton(strings.TRY_AGAIN, QMessageBox.ButtonRole.AcceptRole)
            quit_ = box.addButton(
                strings.QUIT_ANYWAY, QMessageBox.ButtonRole.DestructiveRole
            )
            box.addButton(QMessageBox.StandardButton.Cancel)
            self.ask(box)
            if box.clickedButton() is quit_:
                return True
            if box.clickedButton() is not retry:
                return False
        return True


def why_unsaved(error: OSError) -> str:
    """E2: why the session log couldn't be written."""
    # Excel locks files it has open, which Windows reports as PermissionError.
    locked = isinstance(error, PermissionError)
    return strings.reason(error, strings.LOG_LOCKED if locked else None)
