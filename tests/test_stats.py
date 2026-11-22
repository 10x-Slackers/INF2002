import csv
from datetime import date, datetime

from inf2002.detector import Signal
from inf2002.preferences import Preferences
from inf2002.session import Session
from inf2002.stats import (
    CSV_COLUMNS,
    Summary,
    append_csv,
    day_total,
    read_csv,
    summarize,
)

# Durations in seconds; the interval is 100 s.
P = Preferences(short_pause=10, inactivity=60, break_duration=20, postpone=50)
STOP, INACT = Signal.STOPPING_POINT, Signal.INACTIVITY


def invariant_holds(summary, open_suggestion):
    return summary.opportunities == (
        summary.taken + summary.skipped + summary.postponed + open_suggestion
    )


def test_full_session():
    s = Session(P)
    s.start(0, 100)
    # Opportunity 1: taken
    s.tick(100)  # interval over, waiting for a pause
    s.tick(110, 10, [STOP])  # 10 s pause, suggestion shown
    s.take_break(115)  # 5 s looking at the suggestion
    s.tick(135)  # 20 s break done, completion card shown
    s.continue_(140)  # 5 s on the completion card
    # Opportunity 2: postponed by 10 minutes (50 s here)
    s.tick(240)  # next interval over
    s.tick(250, 10, [STOP])
    s.postpone_timed(255)
    s.tick(305)  # postponement over, waiting again
    # Opportunity 3: skipped
    s.tick(310, 10, [STOP])
    s.skip(312)
    # Opportunity 4: user steps away, session ends with the suggestion open
    s.tick(320, 60, [INACT])
    s.end(400)

    summary = summarize(s.log)
    assert summary.opportunities == 4
    assert (summary.taken, summary.skipped, summary.postponed) == (1, 1, 1)
    assert summary.break_time == 20
    # 400 s session minus 20 s on break and 5 s on the completion card
    assert summary.study_time == 400 - 20 - 5
    assert invariant_holds(summary, open_suggestion=1)


def test_session_without_breaks():
    s = Session(P)
    s.start(0, 100)
    s.end(50)  # ended before the first interval
    summary = summarize(s.log)
    assert summary.study_time == 50
    assert summary.opportunities == summary.break_time == 0
    assert invariant_holds(summary, open_suggestion=0)


def test_append_csv(tmp_path):
    s = Session(P)
    s.start(0, 600)
    s.end(1800)  # 30 minutes, no breaks
    path = tmp_path / "logs" / "sessions.csv"
    started = datetime(2026, 11, 4, 9, 30)
    append_csv(path, started, 600, summarize(s.log))
    append_csv(path, started, 600, summarize(s.log))  # the header is written once

    rows = list(csv.reader(path.open()))
    assert rows[0] == list(CSV_COLUMNS)
    assert rows[1] == ["2026-11-04 09:30:00", "10", "30", "0", "0", "0", "0"]
    assert len(rows) == 3


def test_todays_summary_adds_up_only_todays_sessions(tmp_path):
    path = tmp_path / "sessions.csv"
    one = Summary(
        study_time=750, opportunities=3, taken=1, skipped=1, postponed=1, break_time=20
    )
    append_csv(path, datetime(2026, 11, 21, 23, 50), 1800, one)  # yesterday
    append_csv(path, datetime(2026, 11, 22, 9, 0), 1800, one)
    with path.open("a", encoding="utf-8") as file:
        file.write("not a date,30,x,1,1,1,1\n")  # rows mangled by hand are left out
        file.write("2026-11-22 10:00:00,30,nan,1,1,1,1\n")
    append_csv(path, datetime(2026, 11, 22, 14, 0), 1800, one)

    total, sessions = day_total(read_csv(path), date(2026, 11, 22))
    assert sessions == 2
    # Study time is logged in minutes to one decimal place: 12.5 minutes each.
    assert (total.study_time, total.taken, total.skipped) == (1500, 2, 2)
    assert (total.postponed, total.opportunities) == (2, 6)
    assert day_total(read_csv(tmp_path / "missing.csv"), date(2026, 11, 22))[1] == 0

    # Excel's "CSV UTF-8" starts the file with a byte order mark.
    excel = tmp_path / "excel.csv"
    excel.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    assert day_total(read_csv(excel), date(2026, 11, 22))[1] == 2
