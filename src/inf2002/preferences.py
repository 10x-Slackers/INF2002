from dataclasses import dataclass


@dataclass(frozen=True)
class Preferences:
    """Durations in seconds."""

    intervals: tuple[float, ...] = (20 * 60, 30 * 60, 45 * 60, 60 * 60)
    interval: float = 30 * 60
    short_pause: float = 10
    inactivity: float = 3 * 60
    break_duration: float = 20
    postpone: float = 10 * 60
    complete_timeout: float = 30  # "Break completed!" continues by itself


# Minutes become seconds so a whole session fits in a short demo or experiment task.
DEMO = Preferences(
    intervals=(20, 30, 45, 60),
    interval=30,
    short_pause=5,
    inactivity=30,
    break_duration=10,
    postpone=10,
    complete_timeout=10,
)
