from dataclasses import dataclass

INTERVALS = (20 * 60, 30 * 60, 45 * 60, 60 * 60)


@dataclass(frozen=True)
class Preferences:
    """Durations in seconds."""

    interval: float = 30 * 60
    short_pause: float = 10
    inactivity: float = 3 * 60
    break_duration: float = 20
    postpone: float = 10 * 60
