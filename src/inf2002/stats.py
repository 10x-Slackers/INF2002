from collections import Counter
from dataclasses import dataclass
from itertools import pairwise

from inf2002.session import State


@dataclass(frozen=True)
class Summary:
    """End-of-session metrics. Times in seconds."""

    study_time: float
    opportunities: int
    taken: int
    skipped: int
    postponed: int
    break_time: float


def summarize(log: list[tuple[float, State]]) -> Summary:
    states = [state for _, state in log]
    time_in = Counter()
    for (t, state), (next_t, _) in pairwise(log):
        time_in[state] += next_t - t
    on_break = time_in[State.ON_BREAK] + time_in[State.BREAK_COMPLETE]
    return Summary(
        study_time=log[-1][0] - log[0][0] - on_break,
        opportunities=states.count(State.SUGGESTING),
        taken=states.count(State.ON_BREAK),
        skipped=list(pairwise(states)).count((State.SUGGESTING, State.ACTIVE)),
        postponed=states.count(State.POSTPONED_TIMED)
        + states.count(State.POSTPONED_STOPPING_POINT),
        break_time=time_in[State.ON_BREAK],
    )
