import csv
import math
from collections import Counter
from dataclasses import dataclass, fields
from datetime import date, datetime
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


# What reading a session log that exists can raise: it can't be opened, for
# example without permission, or isn't text in the expected encoding or format.
LOG_READ_ERRORS = (OSError, UnicodeDecodeError, csv.Error)
COUNT_COLUMNS = (  # in the order of Summary's count fields
    "opportunities_detected",
    "breaks_taken",
    "breaks_skipped",
    "reminders_postponed",
)


def read_csv(path: Path) -> list[tuple[datetime, Summary]]:
    """The finished sessions in a session log, as (started, summary) pairs: the
    inverse of `append_csv`.

    A missing file has no sessions; one that can't be read raises one of
    LOG_READ_ERRORS. Rows that can't be read, for example ones edited by hand in
    Excel, are left out. The log keeps study time in minutes and no break time, so
    `break_time` is 0.
    """
    if not path.exists():
        return []
    # utf-8-sig also reads a file Excel has saved as "CSV UTF-8", which starts with
    # a byte order mark that would otherwise become part of the first column name.
    with path.open(newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    sessions = []
    for row in rows:
        try:
            started = datetime.fromisoformat(row["started"])
            minutes = float(row["study_minutes"])
            counts = [int(row[column]) for column in COUNT_COLUMNS]
        except (KeyError, TypeError, ValueError):
            continue
        # A value typed by hand, such as nan, inf or a negative number, would make
        # the totals meaningless or impossible to show.
        if not math.isfinite(minutes) or min(minutes, *counts) < 0:
            continue
        sessions.append((started, Summary(minutes * 60, *counts, break_time=0.0)))
    return sessions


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


def day_total(
    sessions: list[tuple[datetime, Summary]], day: date
) -> tuple[Summary, int]:
    """The totals of the sessions that started on `day`, and how many there were."""
    today = [summary for started, summary in sessions if started.date() == day]
    total = Summary(
        **{
            field.name: sum(getattr(summary, field.name) for summary in today)
            for field in fields(Summary)
        }
    )
    return total, len(today)
