"""Notices when the computer has slept or hibernated during a session (error case E3).

The app checks the session once a second. A much longer gap between two checks, on
the wall clock, means the computer was asleep: Qt timers don't run while it sleeps.
The wall clock is used because the monotonic clock stops during sleep on Linux and
macOS, so it would not show the gap there.
"""


class SleepWatch:
    def __init__(self, threshold: float, now: float):
        """`threshold`: the shortest gap, in seconds, that counts as sleep. `now`:
        the wall-clock time of the first check, from `time.time()`."""
        self.threshold, self.last = threshold, now

    def check(self, now: float) -> bool:
        """Whether the computer slept since the last check, at wall-clock time `now`."""
        slept = now - self.last >= self.threshold
        self.last = now
        return slept
