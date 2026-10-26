import csv
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from pathlib import Path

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
    is_new = not path.exists()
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
