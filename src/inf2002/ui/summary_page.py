from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from inf2002.stats import Summary
from inf2002.ui import strings
from inf2002.ui.session_page import clock
from inf2002.ui.style import button, centred, label


def metric(name: str, value_style: str) -> tuple[QLabel, QWidget]:
    """A value with its name underneath, both centred."""
    value, box = centred("", value_style), QWidget()
    layout = QVBoxLayout(box, spacing=2)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(value)
    layout.addWidget(centred(name, "metricName"))
    layout.addStretch()  # keep side-by-side metrics aligned at the top
    return value, box


def card(*widgets: QWidget) -> QFrame:
    """A rounded box around widgets laid out side by side, with dividers between."""
    frame = QFrame(objectName="card")
    layout = QHBoxLayout(frame, spacing=12)
    layout.setContentsMargins(16, 14, 16, 14)
    for i, widget in enumerate(widgets):
        if i:
            layout.addWidget(QFrame(objectName="divider", fixedWidth=1))
        layout.addWidget(widget, stretch=1)
    return frame


class SummaryPage(QWidget):
    """Today's Study Summary, roomy like the break countdown: study time on top, then
    the break counts."""

    finish_clicked = Signal()
    retry_clicked = Signal()  # try again to add the session to the log

    def __init__(self):
        super().__init__()
        study, taken, skipped, postponed, opportunities = [
            metric(name, "timer" if i == 0 else "metric")
            for i, name in enumerate(strings.METRICS)
        ]
        self.values = [
            value for value, _ in (study, taken, skipped, postponed, opportunities)
        ]
        finish = button(strings.FINISH, self.finish_clicked, "primary")
        finish.setFixedWidth(200)
        # Shown only when the session couldn't be added to the log (error case E2).
        self.save_error = label("", "error")
        self.save_error.setContentsMargins(10, 8, 10, 8)
        self.retry = button(strings.TRY_AGAIN, self.retry_clicked)
        self.retry.setFixedWidth(200)

        layout = QVBoxLayout(self, spacing=14)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.addWidget(centred(strings.SUMMARY_TITLE, "breakTitle"))
        # How many sessions the totals cover, when reopened with Today's summary.
        self.scope = centred("", "hint")
        layout.addWidget(self.scope)
        layout.addWidget(card(study[1]))
        layout.addWidget(card(taken[1], skipped[1], postponed[1]))
        layout.addWidget(card(opportunities[1]))
        layout.addWidget(self.save_error)
        layout.addWidget(self.retry, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(finish, alignment=Qt.AlignmentFlag.AlignCenter)
        self.show_save_error(None)

    def show_summary(self, summary: Summary, caption: str | None = None):
        """Show `summary`, with `caption` under the title, such as how many
        sessions today's totals add up; None for the session that just ended."""
        self.scope.setVisible(caption is not None)
        self.scope.setText(caption or "")
        numbers = (
            clock(summary.study_time),
            summary.taken,
            summary.skipped,
            summary.postponed,
            summary.opportunities,
        )
        for value, number in zip(self.values, numbers):
            value.setText(str(number))

    def show_save_error(self, message: str | None):
        """Show why the session wasn't logged, with Try again, or hide both."""
        self.save_error.setText(message or "")
        self.save_error.setVisible(message is not None)
        self.retry.setVisible(message is not None)
