from inf2002.detector import Detector, Signal

STOP, INACT = Signal.STOPPING_POINT, Signal.INACTIVITY
SHORT_PAUSE, INACTIVITY = 10, 60  # seconds


def run(ticks):
    """Feed one tick per item and return the signals from each.

    An item is either the idle seconds, or `(idle seconds, foreground app id)`.
    """
    detector = Detector(SHORT_PAUSE, INACTIVITY)
    return [
        detector.tick(*t) if isinstance(t, tuple) else detector.tick(t) for t in ticks
    ]


def test_stopping_point_fires_once_per_idle_period():
    # Idle time grows past the short pause and keeps growing: one signal only
    assert run([0, 5, 10, 11, 12]) == [[], [], [STOP], [], []]


def test_inactivity_fires_once_after_stopping_point():
    # Same idle period reaches the short pause, then the inactivity threshold
    assert run([10, 30, 60, 61]) == [[STOP], [], [INACT], []]


def test_rearms_when_input_resumes():
    # Idle time drops back to 0 (input), so the next short pause fires again
    assert run([10, 0, 10]) == [[STOP], [], [STOP]]


def test_app_switch_while_active_is_stopping_point():
    # User is typing (idle ~0) and switches from app "a" to app "b"
    assert run([(0, "a"), (1, "a"), (0, "b"), (0, "b")]) == [[], [], [STOP], []]


def test_unknown_app_is_ignored():
    # None means the platform can't report the foreground app; it is not a switch
    assert run([(0, None), (0, "a"), (0, None)]) == [[], [], []]
