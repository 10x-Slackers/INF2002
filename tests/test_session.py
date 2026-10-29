import math

import pytest

from inf2002.detector import Signal
from inf2002.preferences import Preferences
from inf2002.session import Session, State

# Short test durations in seconds. Each test session starts at time 0, and `make`
# puts it in the given state at time 0, so `now` is also the time spent in that state.
INTERVAL, SHORT_PAUSE, INACTIVITY, BREAK, POSTPONE, COMPLETE = 100, 10, 60, 20, 50, 30
P = Preferences(
    short_pause=SHORT_PAUSE,
    inactivity=INACTIVITY,
    break_duration=BREAK,
    postpone=POSTPONE,
    complete_timeout=COMPLETE,
)
STOP, INACT = Signal.STOPPING_POINT, Signal.INACTIVITY
RUNNING = [s for s in State if s not in (State.IDLE, State.ENDED)]


def make(state, timer_only=False):
    """A session that has just entered `state` at time 0."""
    s = Session(P, timer_only)
    if state is not State.IDLE:
        s.start(0, INTERVAL)
        s._enter(state, 0)
    return s


def test_start():
    s = make(State.IDLE)
    s.start(0, INTERVAL)
    assert s.state is State.ACTIVE


@pytest.mark.parametrize(
    "state, now, idle, signals, expected",
    [
        # Interval not yet elapsed, then elapsed
        (State.ACTIVE, INTERVAL - 1, 0, [], State.ACTIVE),
        (State.ACTIVE, INTERVAL, 0, [], State.WAITING_FOR_PAUSE),
        # Stepping away before the interval ends still suggests a break
        (State.ACTIVE, 1, INACTIVITY, [INACT], State.SUGGESTING),
        # Any pause signal while waiting suggests a break; no signal keeps waiting
        (State.WAITING_FOR_PAUSE, 1, SHORT_PAUSE, [STOP], State.SUGGESTING),
        (State.WAITING_FOR_PAUSE, 1, INACTIVITY, [INACT], State.SUGGESTING),
        (State.WAITING_FOR_PAUSE, 1, 0, [], State.WAITING_FOR_PAUSE),
        # Already pausing when waiting starts, so the signal fired earlier
        (State.WAITING_FOR_PAUSE, 1, SHORT_PAUSE, [], State.SUGGESTING),
        # Timed postponement not yet over, then over: remind right away
        (State.POSTPONED_TIMED, POSTPONE - 1, 0, [], State.POSTPONED_TIMED),
        (State.POSTPONED_TIMED, POSTPONE, 0, [], State.SUGGESTING),
        # Postponed 5 s ago and idle for 5 s: no input since postponing
        (State.POSTPONED_STOPPING_POINT, 5, 5, [], State.POSTPONED_STOPPING_POINT),
        # Postponed 5 s ago but idle for only 2 s: input resumed after postponing
        (State.POSTPONED_STOPPING_POINT, 5, 2, [], State.WAITING_FOR_PAUSE),
        # Input 0.5 s after postponing is still the click itself, not resumed work
        (State.POSTPONED_STOPPING_POINT, 5, 4.5, [], State.POSTPONED_STOPPING_POINT),
        # Break countdown not yet finished, then finished
        (State.ON_BREAK, BREAK - 1, 0, [], State.ON_BREAK),
        (State.ON_BREAK, BREAK, 0, [], State.BREAK_COMPLETE),
        # The "Break completed!" card continues by itself if left alone
        (State.BREAK_COMPLETE, COMPLETE - 1, 0, [], State.BREAK_COMPLETE),
        (State.BREAK_COMPLETE, COMPLETE, 0, [], State.ACTIVE),
    ],
)
def test_tick(state, now, idle, signals, expected):
    s = make(state)
    s.tick(now, idle, signals)
    assert s.state is expected


@pytest.mark.parametrize(
    "action, expected",
    [
        ("take_break", State.ON_BREAK),
        ("postpone_timed", State.POSTPONED_TIMED),
        ("postpone_stopping_point", State.POSTPONED_STOPPING_POINT),
        ("skip", State.ACTIVE),
    ],
)
def test_suggestion_actions(action, expected):
    s = make(State.SUGGESTING)
    getattr(s, action)(1)
    assert s.state is expected


def test_remaining():
    assert make(State.ON_BREAK).remaining(5) == BREAK - 5
    assert make(State.ON_BREAK).remaining(BREAK + 5) == 0
    assert make(State.SUGGESTING).remaining(5) == math.inf


def test_continue_after_break():
    s = make(State.BREAK_COMPLETE)
    s.continue_(1)
    assert s.state is State.ACTIVE


@pytest.mark.parametrize("state", RUNNING)
def test_end_from_any_running_state(state):
    s = make(state)
    s.end(1)
    assert s.state is State.ENDED


def test_finish():
    s = make(State.ENDED)
    s.finish()
    assert s.state is State.IDLE


@pytest.mark.parametrize(
    "state", [s for s in State if s not in (State.ACTIVE, State.WAITING_FOR_PAUSE)]
)
def test_signals_ignored(state):
    # 1 s in, so no timer has run out. A long idle time means no input since
    # entering the state, so a stopping-point postponement doesn't end either.
    s = make(state)
    s.tick(1, 1000, [STOP, INACT])
    assert s.state is state


def test_stopping_point_ignored_while_active():
    s = make(State.ACTIVE)
    s.tick(1, SHORT_PAUSE, [STOP])
    assert s.state is State.ACTIVE


def test_timer_only_suggests_without_signal():
    s = make(State.WAITING_FOR_PAUSE, timer_only=True)
    s.tick(1)
    assert s.state is State.SUGGESTING


def test_interval_restarts_on_return_to_active():
    s = make(State.SUGGESTING)
    s.skip(150)  # back to ACTIVE at 150 s, so the next interval ends at 250 s
    s.tick(150 + INTERVAL - 1)
    assert s.state is State.ACTIVE
    s.tick(150 + INTERVAL)
    assert s.state is State.WAITING_FOR_PAUSE


def test_timed_postponement_reminds_on_time_while_typing():
    # "Remind me in 50 s" means 50 s, even if the user never pauses.
    s = make(State.SUGGESTING)
    s.postpone_timed(0)
    for now in range(1, POSTPONE + 1):
        s.tick(now, idle=0)  # typing the whole time
    assert s.state is State.SUGGESTING
