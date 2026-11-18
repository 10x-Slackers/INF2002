import csv
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from pathlib import Path

from inf2002.session import State

POSTPONED = (State.POSTPONED_TIMED, State.POSTPONED_STOPPING_POINT)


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
        study_time=log[-1][0] - log[0][0] - on_break - time_in[State.AWAY],
        opportunities=states.count(State.SUGGESTING),
        taken=states.count(State.ON_BREAK),
        skipped=list(pairwise(states)).count((State.SUGGESTING, State.ACTIVE)),
        # A stopping-point postponement that became timed (E4) counts once.
        postponed=sum(
            state in POSTPONED and before not in POSTPONED
            for before, state in pairwise([None, *states])
        ),
        break_time=time_in[State.ON_BREAK],
    )


CSV_COLUMNS = (
    "started",
    "interval_minutes",
    "study_minutes",
    "breaks_taken",
    "breaks_skipped",
    "reminders_postponed",
    "opportunities_detected",
)


def append_csv(path: Path, started: datetime, interval: float, summary: Summary):
    """Add one row for a finished session, creating the file with a header if needed."""
    # An empty file, for example one cleared by hand, gets the header too.
    is_new = not path.exists() or path.stat().st_size == 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if is_new:
            writer.writerow(CSV_COLUMNS)
        writer.writerow(
            [
                started.isoformat(" ", "seconds"),
                f"{interval / 60:g}",
                f"{round(summary.study_time / 60, 1):g}",
                summary.taken,
                summary.skipped,
                summary.postponed,
                summary.opportunities,
            ]
        )


# A finished session waiting to be written: the `append_csv` arguments after `path`.
Row = tuple[datetime, float, Summary]


def append_pending(path: Path, pending: list[Row]):
    """Write `pending` rows in order, removing each one once it is written.

    On failure, such as the file being open in Excel on Windows (error case E2), the
    OSError is raised and the unwritten rows stay in `pending` for a later try.
    """
    while pending:
        append_csv(path, *pending[0])
        pending.pop(0)
