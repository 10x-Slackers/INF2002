import math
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
    AWAY = auto()  # the computer was asleep; not counted as study time
    ENDED = auto()


# Where `tick` moves each state once it is ready.
NEXT = {
    State.ACTIVE: State.WAITING_FOR_PAUSE,
    State.WAITING_FOR_PAUSE: State.SUGGESTING,
    State.POSTPONED_TIMED: State.SUGGESTING,  # "Remind me in…" reminds on time
    State.POSTPONED_STOPPING_POINT: State.WAITING_FOR_PAUSE,
    State.ON_BREAK: State.BREAK_COMPLETE,
    State.BREAK_COMPLETE: State.ACTIVE,
}


class Session:
    """The study-session state machine.

    `log` records every state entered as `(time, state)`, from which `stats` works
    out the summary.
    """

    def __init__(self, prefs: Preferences, timer_only: bool = False):
        self.prefs, self.timer_only, self.interval = prefs, timer_only, prefs.interval
        self.state, self.since, self.log = State.IDLE, 0.0, []

    @property
    def between_sessions(self) -> bool:
        """No session is running: before the first, or after one has ended."""
        return self.state in (State.IDLE, State.ENDED)

    def _enter(self, state: State, now: float):
        self.state, self.since = state, now
        self.log.append((now, state))

    def start(self, now: float, interval: float):
        self.interval, self.log = interval, []
        self._enter(State.ACTIVE, now)

    def timeout(self) -> float:
        """How long the current state lasts before `tick` moves on by itself."""
        return {
            State.ACTIVE: self.interval,
            State.POSTPONED_TIMED: self.prefs.postpone,
            State.ON_BREAK: self.prefs.break_duration,
            State.BREAK_COMPLETE: self.prefs.complete_timeout,
        }.get(self.state, math.inf)

    def remaining(self, now: float) -> float:
        """Seconds left before the current state times out."""
        return max(self.timeout() - (now - self.since), 0)

    def tick(self, now: float, idle: float = 0.0, signals: list[Signal] = ()):
        # States without a timeout move on when their condition is met instead.
        # A pause already under way counts too: its signal may have fired, and been
        # ignored, before this state began (for example just before the interval ended).
        # Input in the first second after postponing is the click that postponed.
        ready = {
            State.WAITING_FOR_PAUSE: (
                bool(signals) or self.timer_only or idle >= self.prefs.short_pause
            ),
            State.POSTPONED_STOPPING_POINT: idle < now - self.since - 1,
        }.get(self.state, self.remaining(now) == 0)
        if self.state is State.ACTIVE and Signal.INACTIVITY in signals:
            self._enter(State.SUGGESTING, now)
        elif ready:
            state = NEXT[self.state]
            if state is State.WAITING_FOR_PAUSE and self.timer_only:
                state = State.SUGGESTING  # no pause to wait for: remind on time
            self._enter(state, now)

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

    def resume_after_sleep(self, asleep_since: float, now: float):
        """Restart the interval after the computer slept from `asleep_since` to `now`
        (error case E3).

        The sleep is logged as AWAY, so it doesn't count as study time, and any
        reminder, postponement or break in progress is dropped: the user has been
        away from the screen for longer than a break, so the interval starts again.
        """
        self._enter(State.AWAY, asleep_since)
        self._enter(State.ACTIVE, now)

    def end(self, now: float):
        self._enter(State.ENDED, now)

    def finish(self):
        self.state = State.IDLE
