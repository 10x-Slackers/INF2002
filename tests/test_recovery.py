"""Error recovery in the core modules (see docs/error-recovery.md)."""

import csv
from datetime import datetime

import pytest

from inf2002 import activity
from inf2002.preferences import Preferences
from inf2002.session import Session, State
from inf2002.sleep import SleepWatch
from inf2002.stats import CSV_COLUMNS, append_pending, summarize

P = Preferences(short_pause=10, inactivity=60, break_duration=20, postpone=50)


# E3: the computer sleeps during a session


def test_sleep_watch_ignores_normal_ticks_and_short_hiccups():
    watch = SleepWatch(threshold=60, now=1000)
    assert not watch.check(1001)
    assert not watch.check(1030)  # a busy PC can miss some ticks
    assert watch.check(1090)  # 60 s without a tick
    assert not watch.check(1091)  # the next tick is normal again


@pytest.mark.parametrize(
    "state",
    [
        State.ACTIVE,
        State.WAITING_FOR_PAUSE,
        State.SUGGESTING,
        State.POSTPONED_TIMED,
        State.POSTPONED_STOPPING_POINT,
        State.ON_BREAK,
        State.BREAK_COMPLETE,
    ],
)
def test_waking_restarts_the_interval(state):
    s = Session(P)
    s.start(0, 100)
    s._enter(state, 10)
    s.resume_after_sleep(20, 3620)
    assert s.state is State.ACTIVE
    assert s.remaining(3620) == 100


def test_sleep_is_not_study_time():
    s = Session(P)
    s.start(0, 100)
    # Where the monotonic clock counts the hour asleep, it is logged as AWAY.
    s.resume_after_sleep(30, 3630)
    s.end(3700)
    assert summarize(s.log).study_time == 30 + 70


def test_sleep_during_a_suggestion_is_not_a_skip():
    s = Session(P)
    s.start(0, 100)
    s.tick(100)
    s.tick(110, 10, [])  # pause under way: suggestion shown
    assert s.state is State.SUGGESTING
    s.resume_after_sleep(120, 4000)
    s.end(4010)
    summary = summarize(s.log)
    assert (summary.opportunities, summary.skipped, summary.taken) == (1, 0, 0)


def test_sleep_after_a_late_action_keeps_the_log_in_order():
    s = Session(P)
    s.start(0, 100)
    s.take_break(100.5)  # clicked after the last tick, at 100
    s.resume_after_sleep(max(100, s.since), 3700)
    times = [t for t, _ in s.log]
    assert times == sorted(times)
    assert summarize(s.log).break_time >= 0


# E2: the session log can't be written


def row(minutes):
    summary = summarize([(0, State.ACTIVE), (minutes * 60, State.ENDED)])
    return datetime(2026, 11, 20, 10, minutes), 30 * 60, summary


def test_unsaved_rows_are_kept_and_written_later_in_order(tmp_path):
    path = tmp_path / "sessions.csv"
    path.mkdir()  # a folder where the file should be: writing fails
    pending = [row(1), row(2)]
    with pytest.raises(OSError):
        append_pending(path, pending)
    assert len(pending) == 2

    path.rmdir()  # the user closes Excel, or the file becomes writable again
    append_pending(path, pending)
    assert pending == []
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.reader(file))
    assert rows[0] == list(CSV_COLUMNS)  # the format is unchanged
    assert [r[0] for r in rows[1:]] == ["2026-11-20 10:01:00", "2026-11-20 10:02:00"]
    assert [r[2] for r in rows[1:]] == ["1", "2"]


def test_written_rows_are_not_written_twice(tmp_path, monkeypatch):
    path = tmp_path / "sessions.csv"
    calls = []

    def flaky(path, *args):  # writes the first row, then fails
        if calls:
            raise PermissionError(13, "Permission denied", str(path))
        calls.append(args)

    monkeypatch.setattr("inf2002.stats.append_csv", flaky)
    pending = [row(1), row(2)]
    with pytest.raises(PermissionError):
        append_pending(path, pending)
    assert pending == [row(2)]


def test_a_postponement_that_e4_makes_timed_counts_once():
    s = Session(P)
    s.start(0, 100)
    s._enter(State.SUGGESTING, 100)
    s.postpone_stopping_point(101)
    s.postpone_timed(110)  # detection lost: now a timed postponement
    s.tick(160)  # waiting again
    s._enter(State.SUGGESTING, 161)
    s.postpone_timed(162)  # a second, separate postponement
    s.end(170)
    assert summarize(s.log).postponed == 2


# E1 and E4: activity detection is unavailable or fails


class Broken:
    def idle_seconds(self):
        raise OSError(5, "Access is denied")

    def foreground_app(self):
        return None


def test_a_backend_that_fails_its_first_read_means_timer_only(monkeypatch):
    monkeypatch.setattr(activity, "platform_backend", Broken)
    assert activity.backend() is None


def test_a_backend_that_cannot_load_means_timer_only(monkeypatch):
    def missing():
        raise AttributeError("function 'GetLastInputInfo' not found")

    monkeypatch.setattr(activity, "platform_backend", missing)
    assert activity.backend() is None


def test_an_empty_log_file_gets_the_header(tmp_path):
    path = tmp_path / "sessions.csv"
    path.touch()
    append_pending(path, [row(1)])
    assert path.read_text(encoding="utf-8").splitlines()[0] == ",".join(CSV_COLUMNS)
