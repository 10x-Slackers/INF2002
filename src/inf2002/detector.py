from enum import Enum


class Signal(Enum):
    STOPPING_POINT = "stopping_point"
    INACTIVITY = "inactivity"


class Detector:
    """Turns idle time and foreground-app changes into break signals.

    Each signal fires once per idle period and re-arms when input resumes.
    """

    def __init__(self, short_pause: float, inactivity: float):
        self.short_pause, self.inactivity = short_pause, inactivity
        self._last_idle = 0.0
        self._app = None
        self._fired = set()

    def tick(self, idle: float, app: str | None = None) -> list[Signal]:
        if idle < self._last_idle:
            self._fired.clear()
        switched = None not in (app, self._app) and app != self._app
        self._last_idle = idle
        self._app = app or self._app

        signals = []
        if idle >= self.short_pause or switched:
            signals.append(Signal.STOPPING_POINT)
        if idle >= self.inactivity:
            signals.append(Signal.INACTIVITY)
        signals = [s for s in signals if s not in self._fired]
        self._fired.update(signals)
        return signals
