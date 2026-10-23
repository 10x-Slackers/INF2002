from enum import Enum, auto

from inf2002.detector import Signal
from inf2002.preferences import Preferences


class State(Enum):
    IDLE = auto()
    ACTIVE = auto()
    WAITING_FOR_PAUSE = auto()
    SUGGESTING = auto()
    POSTPONED_TIMED = auto()
    POSTPONED_STOPPING_POINT = auto()
    ON_BREAK = auto()
    BREAK_COMPLETE = auto()
    ENDED = auto()


# Where `tick` moves each state once it is ready.
NEXT = {
    State.ACTIVE: State.WAITING_FOR_PAUSE,
    State.WAITING_FOR_PAUSE: State.SUGGESTING,
    State.POSTPONED_TIMED: State.WAITING_FOR_PAUSE,
    State.POSTPONED_STOPPING_POINT: State.WAITING_FOR_PAUSE,
    State.ON_BREAK: State.BREAK_COMPLETE,
}


class Session:
    """The study-session state machine.

    `log` records every state entered as `(time, state)`, from which `stats` works
    out the summary.
    """

    def __init__(self, prefs: Preferences, timer_only: bool = False):
        self.prefs, self.timer_only, self.interval = prefs, timer_only, prefs.interval
        self.state, self.since, self.log = State.IDLE, 0.0, []

    def _enter(self, state: State, now: float):
        self.state, self.since = state, now
        self.log.append((now, state))

    def start(self, now: float, interval: float):
        self.interval, self.log = interval, []
        self._enter(State.ACTIVE, now)

    def tick(self, now: float, idle: float = 0.0, signals: list[Signal] = ()):
        elapsed = now - self.since
        ready = {
            State.ACTIVE: elapsed >= self.interval,
            State.WAITING_FOR_PAUSE: bool(signals) or self.timer_only,
            State.POSTPONED_TIMED: elapsed >= self.prefs.postpone,
            State.POSTPONED_STOPPING_POINT: idle < elapsed,  # input since postponing
            State.ON_BREAK: elapsed >= self.prefs.break_duration,
        }
        if self.state is State.ACTIVE and Signal.INACTIVITY in signals:
            self._enter(State.SUGGESTING, now)
        elif ready.get(self.state):
            self._enter(NEXT[self.state], now)

    def take_break(self, now: float):
        self._enter(State.ON_BREAK, now)

    def postpone_timed(self, now: float):
        self._enter(State.POSTPONED_TIMED, now)

    def postpone_stopping_point(self, now: float):
        self._enter(State.POSTPONED_STOPPING_POINT, now)

    def skip(self, now: float):
        self._enter(State.ACTIVE, now)

    def continue_(self, now: float):
        self._enter(State.ACTIVE, now)

    def end(self, now: float):
        self._enter(State.ENDED, now)

    def finish(self):
        self.state = State.IDLE
