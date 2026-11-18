"""macOS support, checked on any platform: the macOS calls are replaced by fakes.

The calls themselves (inf2002.macos) only run on a Mac; the README's "Checking on
macOS" lists what to try by hand there.
"""

import importlib
import math
import os

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QSystemTrayIcon

from inf2002 import activity, macos
from inf2002.preferences import DEMO
from inf2002.session import State
from inf2002.ui import break_window, corner_window, main_window, strings, tray
from inf2002.ui.main_window import MainWindow


class Working:
    def idle_seconds(self):
        return 0.0

    def foreground_app(self):
        return "1234"


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def calls(monkeypatch):
    """Record the macOS calls the window makes, and act as if on a Mac."""
    made = []
    monkeypatch.setattr(macos, "MAC", True)
    for name in ("hide_app", "activate_app", "allow_nap", "unhide_without_activation"):
        monkeypatch.setattr(
            main_window.macos, name, lambda *args, name=name: made.append(name)
        )
    monkeypatch.setattr(
        main_window.macos, "keep_awake", lambda reason: made.append("keep_awake") or 7
    )
    return made


@pytest.fixture
def window(app, tmp_path, monkeypatch, calls):
    monkeypatch.setattr(activity, "backend", Working)
    window = MainWindow(DEMO, data_dir=tmp_path)
    window.tray = tray.Tray(window)  # the offscreen test display has no tray
    window.show()
    yield window
    app.removeEventFilter(window)
    app.applicationStateChanged.disconnect(window.on_application_state)


def start(window):
    window.start(DEMO.interval)
    window.ticker.stop()


# Activity backend


def test_platform_backend_is_mac_backend_on_macos(monkeypatch):
    monkeypatch.setattr(macos, "MAC", True)
    monkeypatch.setattr(activity.sys, "platform", "darwin")
    monkeypatch.setattr(activity, "MacBackend", lambda: "mac")
    assert activity.platform_backend() == "mac"


def mac_backend(idle: float) -> activity.MacBackend:
    """A MacBackend without CoreGraphics, reporting `idle` seconds."""
    backend = object.__new__(activity.MacBackend)
    backend.seconds_since = lambda state, kind: idle
    return backend


@pytest.mark.parametrize(
    ("pid", "expected"),
    [(4321, "4321"), (os.getpid(), None), (None, None)],
)
def test_mac_backend_reports_the_frontmost_app(monkeypatch, pid, expected):
    # Our own windows don't count, so opening the assistant isn't an app switch.
    monkeypatch.setattr(activity.macos, "frontmost_pid", lambda: pid)
    assert mac_backend(0).foreground_app() == expected


def test_mac_backend_reads_idle_time():
    assert mac_backend(12.5).idle_seconds() == 12.5


@pytest.mark.parametrize("idle", [math.nan, math.inf, -1.0])
def test_mac_backend_raises_for_an_impossible_idle_time(idle):
    # Treated as a failed read (E4) instead of as a long pause.
    with pytest.raises(OSError):
        mac_backend(idle).idle_seconds()


# Text and placement


def strings_on(mac: bool, monkeypatch):
    """The strings module as loaded on macOS, or elsewhere."""
    monkeypatch.setattr(macos, "MAC", mac)
    return importlib.reload(strings)


def test_strings_name_the_menu_bar_on_macos(monkeypatch):
    try:
        mac = strings_on(True, monkeypatch)
        assert "menu bar icon" in mac.TRAY_HINT
        text = mac.ALREADY_RUNNING.format(mode="demo mode", other="normal mode")
        assert "click its menu bar icon and choose Quit" in text
        assert "right-click" not in text
        windows = strings_on(False, monkeypatch)
        assert "tray icon" in windows.TRAY_HINT
        assert "right-click its tray icon" in windows.ALREADY_RUNNING
    finally:
        monkeypatch.undo()
        importlib.reload(strings)


def test_corner_is_below_the_menu_bar_on_macos(app, monkeypatch):
    monkeypatch.setattr(macos, "MAC", True)
    window = corner_window.CornerWindow([QLabel("text", wordWrap=True)])
    window.show()
    area = window.screen().availableGeometry()
    assert window.frameGeometry().top() == area.top() + corner_window.MARGIN
    assert window.frameGeometry().right() < area.right() - corner_window.MARGIN
    window.hide()


def test_menu_bar_click_shows_the_menu_only(app, monkeypatch, tmp_path):
    # On macOS every click opens the menu and also reports a Trigger, which must not
    # open the window behind the menu as well.
    monkeypatch.setattr(activity, "backend", lambda: None)
    icon = tray.Tray(MainWindow(DEMO, data_dir=tmp_path))
    opened = []
    icon.open_clicked.connect(lambda: opened.append(True))
    monkeypatch.setattr(macos, "MAC", True)
    icon.on_activated(QSystemTrayIcon.ActivationReason.Trigger)
    assert opened == []
    monkeypatch.setattr(macos, "MAC", False)
    icon.on_activated(QSystemTrayIcon.ActivationReason.Trigger)
    assert opened == [True]


# Window behaviour


def test_return_to_work_gives_the_keyboard_back(window, calls):
    start(window)
    window.return_to_work()
    assert not window.isVisible()
    assert calls[-1] == "hide_app"


def test_reopening_activates_the_app(window, calls):
    window.reopen()
    assert calls[-1] == "activate_app"


def test_dock_click_reopens_a_hidden_window(app, window, calls):
    start(window)
    window.return_to_work()
    app.applicationStateChanged.emit(Qt.ApplicationState.ApplicationActive)
    assert window.isVisible()


def test_dock_click_reopens_the_window_while_a_reminder_shows(app, window):
    start(window)
    window.return_to_work()
    window.session._enter(State.SUGGESTING, window.session.since)
    window.refresh()
    app.applicationStateChanged.emit(Qt.ApplicationState.ApplicationActive)
    assert window.isVisible()


def test_app_nap_is_held_only_during_a_session(window, calls):
    start(window)
    assert calls.count("keep_awake") == 1
    window.end()
    assert calls.count("allow_nap") == 1
    assert window.nap_token is None


def refused_quit() -> QEvent:
    """Send a Quit event to the app, as Cmd+Q does, and check it was refused. Only
    for quits that are refused: one that went ahead would close the test's windows."""
    event = QEvent(QEvent.Type.Quit)
    QApplication.sendEvent(QApplication.instance(), event)
    assert not event.isAccepted()
    return event


def test_quitting_mid_session_asks_first_even_when_hidden(window, monkeypatch):
    # Cmd+Q with the assistant hidden in the menu bar mustn't lose the session.
    asked = []

    def answer(box):  # Cancel
        asked.append(box.text())
        assert box.parent().isVisible()  # brought forward, so the box can be seen

    monkeypatch.setattr(QMessageBox, "exec", answer)
    start(window)
    window.return_to_work()
    refused_quit()
    assert asked == [strings.CONFIRM_END]
    assert window.session.state is State.ACTIVE


def test_a_second_quit_waits_for_the_first_answer(window, monkeypatch):
    # Qt's close() reports success for a window that is already closing, so a
    # second Cmd+Q while the question is open must not quit and lose the session.
    monkeypatch.setattr(QMessageBox, "exec", lambda box: refused_quit())
    start(window)
    refused_quit()
    assert window.session.state is State.ACTIVE
    window.quit()  # the tray's Quit, likewise
    assert window.session.state is State.ACTIVE


def quit_event(window) -> QEvent:
    """Pass a Quit event through the window's filter only."""
    event = QEvent(QEvent.Type.Quit)
    window.eventFilter(QApplication.instance(), event)
    return event


def test_a_quit_question_stays_above_a_new_reminder(window):
    raised = []

    class Question:
        def raise_(self):
            raised.append(True)

    window.question = Question()
    window.break_window.shown.emit()
    assert raised == [True]


def test_quitting_between_sessions_goes_ahead(window):
    assert quit_event(window).isAccepted()
    assert window.quit_confirmed


# Reminder window


@pytest.fixture
def mac_break_window(app, monkeypatch):
    """A BreakWindow made as on a Mac, with the macOS calls recorded."""
    made = []
    monkeypatch.setattr(macos, "MAC", True)
    monkeypatch.setattr(break_window.QGuiApplication, "platformName", lambda: "cocoa")
    for name in ("make_non_activating", "unhide_without_activation"):
        monkeypatch.setattr(
            break_window.macos, name, lambda *args, name=name: made.append(name)
        )
    window = break_window.BreakWindow(DEMO, timer_only=False)
    yield window, made
    window.hide()


def test_reminder_shows_while_another_app_is_in_front(mac_break_window):
    window, made = mac_break_window
    assert window.testAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
    assert made == ["make_non_activating"]


def test_reminder_unhides_the_app_only_for_a_new_page(mac_break_window):
    window, made = mac_break_window
    for _ in range(3):  # one show_state per tick
        window.show_state(State.SUGGESTING, 10)
    assert made.count("unhide_without_activation") == 1
    # Qt still counts a window hidden with its app (Cmd+H) as visible, so the
    # next page unhides the app too.
    window.show_state(State.ON_BREAK, 10)
    assert made.count("unhide_without_activation") == 2
