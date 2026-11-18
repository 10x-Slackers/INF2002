"""Error recovery in the app window, run on an offscreen display.

Each test drives a real MainWindow in demo mode, with a temporary data folder and
fake activity backends, and checks what the user would see.
"""

import os
import subprocess
import sys
import textwrap
import time

import pytest
from PySide6.QtCore import QDir, QFile, QLockFile
from PySide6.QtNetwork import QLocalServer
from PySide6.QtWidgets import QApplication, QMessageBox

from inf2002 import activity
from inf2002.preferences import DEMO
from inf2002.session import State
from inf2002.ui import main_window, strings
from inf2002.ui.main_window import MainWindow
from inf2002.ui.single_instance import SingleInstance


class Working:
    """A fake activity backend: the user typed just now, in one app."""

    def idle_seconds(self):
        return 0.0

    def foreground_app(self):
        return "1234"


class FailsLater(Working):
    """Works at first, then fails, as if the OS stopped answering."""

    failing, idle = False, 0.0

    def idle_seconds(self):
        if self.failing:
            raise OSError(5, "Access is denied")
        return self.idle


@pytest.fixture
def clock(monkeypatch):
    """A monotonic clock the test moves on by hand, one second per tick."""
    now = [time.monotonic()]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    return now


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def warnings(monkeypatch):
    """Record warning boxes instead of opening them, which would wait for a click."""
    shown = []
    monkeypatch.setattr(
        main_window.QMessageBox, "warning", lambda *args: shown.append(args[2])
    )
    return shown


def make_window(app, tmp_path, monkeypatch, backend=None):
    monkeypatch.setattr(activity, "backend", lambda: backend)
    window = MainWindow(DEMO, data_dir=tmp_path)
    window.show()
    return window


def start(window):
    window.start(DEMO.interval)
    window.ticker.stop()  # the tests call tick() themselves


# E2


def test_log_failure_still_shows_the_summary_and_try_again_saves_it(
    app, tmp_path, monkeypatch
):
    window = make_window(app, tmp_path, monkeypatch)
    start(window)
    window.csv_path.mkdir()  # stands in for sessions.csv being locked by Excel
    window.end()
    assert window.page is window.summary_page
    assert window.summary_page.save_error.isVisibleTo(window)
    assert window.summary_page.retry.isVisibleTo(window)
    assert len(window.unsaved) == 1

    window.csv_path.rmdir()
    window.summary_page.retry.click()
    assert not window.summary_page.save_error.isVisibleTo(window)
    assert window.unsaved == []
    assert len(window.csv_path.read_text().splitlines()) == 2  # header and row


def test_a_locked_log_is_explained(tmp_path):
    error = PermissionError(13, "Permission denied", str(tmp_path / "sessions.csv"))
    reason = main_window.why_unsaved(error)
    assert "open in another program" in reason
    assert str(tmp_path / "sessions.csv") in reason


def test_unsaved_sessions_are_written_after_the_next_session(
    app, tmp_path, monkeypatch
):
    window = make_window(app, tmp_path, monkeypatch)
    start(window)
    window.csv_path.mkdir()
    window.end()
    window.summary_page.finish_clicked.emit()
    window.csv_path.rmdir()
    start(window)
    window.end()
    assert window.unsaved == []
    assert len(window.csv_path.read_text().splitlines()) == 3


def test_quitting_with_unsaved_sessions_asks_first(app, tmp_path, monkeypatch):
    window = make_window(app, tmp_path, monkeypatch)
    start(window)
    window.csv_path.mkdir()
    window.end()
    asked = []

    def cancel(box):
        asked.append(box.text())
        return 0  # clickedButton() stays None, which means Cancel

    monkeypatch.setattr(QMessageBox, "exec", cancel)
    assert not window.close()
    assert "couldn't be added to the session log" in asked[0]
    window.csv_path.rmdir()
    assert window.close()  # saved without asking this time
    assert len(asked) == 1


# E3


def test_waking_from_sleep_restarts_the_interval(app, tmp_path, monkeypatch):
    window = make_window(app, tmp_path, monkeypatch, Working())
    start(window)
    window.session._enter(State.SUGGESTING, window.last_tick)
    window.refresh()
    assert window.break_window.isVisible()  # the suggestion is showing
    window.sleep_watch.last -= 3600  # an hour with no ticks
    window.tick()
    assert window.session.state is State.ACTIVE
    assert State.AWAY in [state for _, state in window.session.log]
    assert window.session_page.banner.text() == strings.WOKE_UP
    assert not window.break_window.isVisible()


def test_a_click_just_after_waking_is_on_a_dismissed_reminder(
    app, tmp_path, monkeypatch
):
    window = make_window(app, tmp_path, monkeypatch, Working())
    start(window)
    window.session._enter(State.SUGGESTING, window.last_tick)
    window.sleep_watch.last -= 3600  # woke up, and clicked before the next tick
    window.break_window.suggestion.take_break.emit()
    assert window.session.state is State.ACTIVE
    assert State.AWAY in [state for _, state in window.session.log]


def test_ending_just_after_waking_leaves_out_the_sleep(app, tmp_path, monkeypatch):
    window = make_window(app, tmp_path, monkeypatch, Working())
    start(window)
    window.sleep_watch.last -= 3600
    window.end()
    assert State.AWAY in [state for _, state in window.session.log]


def test_the_sleep_is_not_a_pause_even_if_the_wake_read_fails(
    app, tmp_path, monkeypatch, clock
):
    backend = FailsLater()
    window = make_window(app, tmp_path, monkeypatch, backend)
    start(window)
    window.sleep_watch.last -= 3600
    backend.failing = True  # the read on the wake-up tick fails
    clock[0] += 1
    window.tick()
    backend.failing, backend.idle = False, 3600.0  # idle since before the sleep
    clock[0] += 1
    window.tick()
    assert window.session.state is State.ACTIVE  # not "stepped away", no reminder


# E4


def test_detection_failing_mid_session_switches_to_timer_only(
    app, tmp_path, monkeypatch
):
    backend = FailsLater()
    window = make_window(app, tmp_path, monkeypatch, backend)
    start(window)
    suggestion = window.break_window.suggestion
    assert not window.session.timer_only
    assert suggestion.stopping_point_button.isVisibleTo(suggestion)

    backend.failing = True
    for _ in range(main_window.MAX_READ_FAILURES - 1):
        window.tick()  # a few failures in a row are ignored
    assert window.monitor is backend
    window.tick()
    assert window.monitor is None
    assert window.session.timer_only
    assert window.session_page.banner.text() == strings.DETECTION_LOST
    assert window.session_page.activity.text() == strings.TIMER_ONLY
    assert not suggestion.stopping_point_button.isVisibleTo(suggestion)
    window.tick()  # later ticks carry on quietly in timer-only mode


def test_detection_lost_keeps_a_stopping_point_postponement(
    app, tmp_path, monkeypatch, clock
):
    backend = FailsLater()
    window = make_window(app, tmp_path, monkeypatch, backend)
    start(window)
    window.session.postpone_stopping_point(window.session.since)
    backend.failing = True
    for _ in range(main_window.MAX_READ_FAILURES + 2):
        clock[0] += 1  # the last good reading gets older each second
        window.tick()
    assert window.monitor is None
    assert window.session.state is State.POSTPONED_TIMED  # not reminded at once


def test_detection_is_tried_again_at_the_next_session(app, tmp_path, monkeypatch):
    window = make_window(app, tmp_path, monkeypatch, None)
    assert window.session.timer_only
    monkeypatch.setattr(activity, "backend", Working)
    start(window)
    assert not window.session.timer_only


def test_one_failed_read_is_ignored(app, tmp_path, monkeypatch):
    backend = FailsLater()
    window = make_window(app, tmp_path, monkeypatch, backend)
    start(window)
    backend.failing = True
    window.tick()
    backend.failing = False
    for _ in range(main_window.MAX_READ_FAILURES):
        window.tick()
    assert window.monitor is backend
    assert not window.session.timer_only


# E6


def test_unwritable_data_folder_still_finishes_the_guide(
    app, tmp_path, monkeypatch, warnings
):
    blocked = tmp_path / "file-not-folder"
    blocked.write_text("")
    monkeypatch.setattr(activity, "backend", lambda: None)
    window = MainWindow(DEMO, data_dir=blocked)
    assert window.page is window.guide_page
    window.guide_done()
    assert window.page is window.start_page
    assert "guide will show again" in warnings[0]


def test_unsaved_preferences_still_apply(app, tmp_path, monkeypatch, warnings):
    from dataclasses import replace

    window = make_window(app, tmp_path, monkeypatch)
    chosen = replace(DEMO, interval=45)

    class Dialog:
        def __init__(self, *args, **kwargs):
            pass

        def exec(self):
            return main_window.QDialog.DialogCode.Accepted

        def preferences(self):
            return chosen

    monkeypatch.setattr(main_window, "PreferencesDialog", Dialog)
    monkeypatch.setattr(main_window, "save_preferences", fail_to_save)
    window.show_preferences()
    assert window.session.prefs is chosen
    assert window.start_page.interval.currentData() == 45
    assert "apply until you close" in warnings[0]


def fail_to_save(*args):
    raise PermissionError(13, "Permission denied", "reminder-preferences.json")


# E5


def run_first_copy(name: str, delay: float = 0) -> subprocess.Popen:
    """A first copy in its own process, which takes `delay` seconds to start
    listening after it took the lock."""
    first = textwrap.dedent(f"""
        import time
        from PySide6.QtCore import QCoreApplication, QTimer
        from inf2002.ui.single_instance import SingleInstance
        app = QCoreApplication([])
        instance = SingleInstance("demo", {name!r})
        assert instance.running_mode() is None
        print("locked", flush=True)
        time.sleep({delay})
        assert instance.listen()
        activated = lambda: print("activated", flush=True)  # noqa: E731
        instance.activated.connect(activated)
        print("listening", flush=True)
        QTimer.singleShot(10_000, app.quit)
        app.exec()
    """)
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    return subprocess.Popen(
        [sys.executable, "-c", first], stdout=subprocess.PIPE, text=True, env=env
    )


@pytest.fixture
def name():
    """A server name for one test. The test's copies may be killed, so remove
    their socket and lock files afterwards."""
    name = f"inf2002-test-{os.getpid()}-{time.monotonic_ns()}"
    yield name
    QLocalServer.removeServer(name)
    QFile.remove(f"{QDir.tempPath()}/{name}.lock")


def test_second_copy_finds_the_first_and_learns_its_mode(app, name):
    process = run_first_copy(name)
    try:
        assert process.stdout.readline().strip() == "locked"
        assert process.stdout.readline().strip() == "listening"
        assert SingleInstance("normal", name).running_mode() == "demo"
        assert process.stdout.readline().strip() == "activated"
    finally:
        process.kill()
        process.wait()


def test_second_copy_waits_for_a_first_copy_still_starting(app, name):
    # Two launches at once: the first has the lock but isn't listening yet.
    process = run_first_copy(name, delay=1)
    try:
        assert process.stdout.readline().strip() == "locked"
        assert SingleInstance("normal", name).running_mode() == "demo"
    finally:
        process.kill()
        process.wait()


def test_a_lock_file_that_cannot_be_written_is_not_another_copy(app, tmp_path, name):
    instance = SingleInstance("demo", name)
    instance.lock = QLockFile(str(tmp_path / "missing" / "assistant.lock"))
    assert instance.running_mode() is None


def test_no_running_copy(app, name):
    instance = SingleInstance("demo", name)
    assert instance.running_mode() is None


def test_a_crashed_copy_does_not_block_the_next_launch(app, name):
    process = run_first_copy(name)
    assert process.stdout.readline().strip() == "locked"
    process.kill()  # leaves its lock file and socket behind
    process.wait()
    instance = SingleInstance("demo", name)
    assert instance.running_mode() is None
    assert instance.listen()
