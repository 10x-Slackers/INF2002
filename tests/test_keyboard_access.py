"""Answering a break suggestion without a mouse (issue #35, WCAG 2.1.1 Keyboard)."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from inf2002 import activity
from inf2002.preferences import DEMO
from inf2002.session import State
from inf2002.ui import strings
from inf2002.ui.main_window import MainWindow
from inf2002.ui.tray import Tray


class Working:
    def idle_seconds(self):
        return 0.0

    def foreground_app(self):
        return "1234"


@pytest.fixture
def window(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(activity, "backend", Working)
    window = MainWindow(DEMO, data_dir=tmp_path)
    window.tray = Tray(window)  # the offscreen test display has no tray of its own
    window.start(DEMO.interval)
    window.ticker.stop()
    return window


def suggest(window):
    window.session._enter(State.SUGGESTING, window.session.since)
    window.refresh()


def menu_texts(window):
    return [a.text() for a in window.tray.menu.actions() if not a.isSeparator()]


def test_suggestion_never_takes_focus(window):
    # Not even when clicked, so typing carries on in the user's app afterwards; the
    # tray menu is the keyboard route instead.
    flags = window.break_window.windowFlags()
    assert flags & Qt.WindowType.WindowDoesNotAcceptFocus
    assert window.break_window.testAttribute(
        Qt.WidgetAttribute.WA_ShowWithoutActivating
    )


def test_tray_menu_offers_the_suggestion_while_it_shows(window):
    assert menu_texts(window) == [strings.TRAY_OPEN, strings.TRAY_QUIT]
    suggest(window)
    wait = strings.REMIND_IN.format(wait=strings.duration(DEMO.postpone))
    assert menu_texts(window) == [
        strings.TAKE_BREAK,
        wait,
        strings.REMIND_AT_STOPPING_POINT,
        strings.SKIP_BREAK,
        strings.TRAY_OPEN,
        strings.TRAY_QUIT,
    ]


@pytest.mark.parametrize(
    ("option", "state"),
    [
        (strings.TAKE_BREAK, State.ON_BREAK),
        (strings.REMIND_AT_STOPPING_POINT, State.POSTPONED_STOPPING_POINT),
        (strings.SKIP_BREAK, State.ACTIVE),
    ],
)
def test_tray_options_act_like_the_buttons(window, option, state):
    suggest(window)
    action = next(a for a in window.tray.menu.actions() if a.text() == option)
    action.trigger()
    QApplication.processEvents()  # the option runs once the menu is done
    assert window.session.state is state
    assert menu_texts(window) == [strings.TRAY_OPEN, strings.TRAY_QUIT]


def test_timer_only_menu_has_no_stopping_point_option(window):
    window.set_timer_only(True)
    suggest(window)
    assert strings.REMIND_AT_STOPPING_POINT not in menu_texts(window)
    assert strings.SKIP_BREAK in menu_texts(window)


def test_menu_follows_detection_lost_while_suggesting(window):
    suggest(window)
    assert strings.REMIND_AT_STOPPING_POINT in menu_texts(window)
    window.set_timer_only(True)  # E4 while the suggestion shows
    assert strings.REMIND_AT_STOPPING_POINT not in menu_texts(window)
    assert strings.TAKE_BREAK in menu_texts(window)


def test_an_open_menu_closes_when_the_suggestion_arrives(window):
    window.tray.menu.popup(window.pos())
    assert window.tray.menu.isVisible()
    suggest(window)  # its items would otherwise move under the pointer
    assert not window.tray.menu.isVisible()
