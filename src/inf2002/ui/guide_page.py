from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QStackedWidget, QVBoxLayout, QWidget

from inf2002.ui import strings
from inf2002.ui.style import button, label


class GuidePage(QWidget):
    """The first-use guide: a few short steps with Back and Next."""

    done = Signal()

    def __init__(self, steps: tuple[tuple[str, str], ...] = strings.GUIDE_STEPS):
        """`steps`: (title, text) pairs; fixed-timer mode passes its own."""
        super().__init__()
        self.steps = steps
        self.counter = label("", "hint")
        # One page per step, stacked: the stack takes the height of the longest
        # step, so the window keeps its size between steps whatever the font.
        self.pages = QStackedWidget()
        for title, text in steps:
            page = QWidget()
            column = QVBoxLayout(page, spacing=8)
            column.setContentsMargins(0, 0, 0, 0)
            column.addWidget(label(title, "title"))
            column.addWidget(label(text))
            column.addStretch()
            self.pages.addWidget(page)
        self.back = button(strings.BACK, lambda: self.show_step(self.step - 1))
        self.next = button("", self.next_clicked, "primary")

        buttons = QHBoxLayout()
        buttons.addWidget(self.back)
        buttons.addWidget(self.next)
        layout = QVBoxLayout(self, spacing=8)
        layout.addWidget(self.counter)
        layout.addWidget(self.pages)
        layout.addLayout(buttons)
        self.show_step(0)

    def show_step(self, step: int):
        self.step = step
        last = len(self.steps) - 1
        self.counter.setText(strings.GUIDE_STEP.format(n=step + 1, total=last + 1))
        self.pages.setCurrentIndex(step)
        self.back.setEnabled(step > 0)
        self.next.setText(strings.GET_STARTED if step == last else strings.NEXT)

    def next_clicked(self):
        if self.step == len(self.steps) - 1:
            self.done.emit()
        else:
            self.show_step(self.step + 1)
