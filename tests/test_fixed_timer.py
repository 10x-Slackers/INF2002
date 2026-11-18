"""Fixed-timer mode, the control condition of the Studio 6 experiment (issue #36).

Reminders appear exactly when the interval ends, even where activity detection
works, and the app describes this neutrally instead of reporting an error.
"""

import pytest
from PySide6.QtWidgets import QApplication

from inf2002 import activity
from inf2002.preferences import DEMO
from inf2002.session import State
from inf2002.ui import strings
from inf2002.ui.main_window import MainWindow


class Working:
    def idle_seconds(self):
        return 0.0

    def foreground_app(self):
        return "1234"


@pytest.fixture
def window(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(activity, "backend", Working)  # detection would work
    return MainWindow(DEMO, data_dir=tmp_path, fixed_timer=True)


def test_detection_is_never_used(window):
    assert window.monitor is None
    window.start(DEMO.interval)
    window.ticker.stop()
    assert window.monitor is None  # not re-enabled at session start
    assert window.session.timer_only


def test_the_reminder_comes_when_the_interval_ends(window):
    window.start(DEMO.interval)
    window.ticker.stop()
    start = window.session.since
    window.session.tick(start + DEMO.interval - 1)
    assert window.session.state is State.ACTIVE
    window.session.tick(start + DEMO.interval)  # on time, not a tick later
    assert window.session.state is State.SUGGESTING


def test_no_error_notice_or_pause_wording(window):
    window.start(DEMO.interval)
    window.ticker.stop()
    assert not window.session_page.activity.isVisibleTo(window.session_page)
    texts = [strings.START_HINT_FIXED] + [
        t for step in window.guide_page.steps for t in step
    ]
    assert window.guide_page.steps is strings.GUIDE_STEPS_FIXED
    assert not any("pause" in t.lower() or "unavailable" in t.lower() for t in texts)
    suggestion = window.break_window.suggestion
    assert not suggestion.stopping_point_button.isVisibleTo(suggestion)


def test_status_chip_never_mentions_a_pause(window):
    window.start(DEMO.interval)
    window.ticker.stop()
    for state in (State.WAITING_FOR_PAUSE, State.SUGGESTING):
        window.session._enter(state, window.session.since)
        window.refresh()
        assert window.session_page.status.text() == strings.STATUS_SUGGESTED


def test_status_chip_in_timer_only_mode_from_e1(window, tmp_path, monkeypatch):
    monkeypatch.setattr(activity, "backend", lambda: None)  # E1, not fixed-timer
    e1 = MainWindow(DEMO, data_dir=tmp_path / "e1")
    e1.start(DEMO.interval)
    e1.ticker.stop()
    e1.session._enter(State.SUGGESTING, e1.session.since)
    e1.refresh()
    assert e1.session_page.status.text() == strings.STATUS_SUGGESTED
    assert e1.session_page.activity.text() == strings.TIMER_ONLY


def test_own_log_and_guide_marker(window, tmp_path):
    window.guide_done()
    assert (tmp_path / "guide-seen-fixed").exists()
    assert not (tmp_path / "guide-seen").exists()  # the other condition's guide shows
    window.start(DEMO.interval)
    window.ticker.stop()
    window.end()
    assert (tmp_path / "sessions-fixed.csv").exists()
    assert not (tmp_path / "sessions.csv").exists()


def test_normal_demo_mode_is_unchanged(tmp_path, monkeypatch):
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(activity, "backend", Working)
    window = MainWindow(DEMO, data_dir=tmp_path)
    assert isinstance(window.monitor, Working)
    assert window.csv_path.name == "sessions.csv"
    assert window.guide_page.steps is strings.GUIDE_STEPS
    assert not window.session.timer_only
