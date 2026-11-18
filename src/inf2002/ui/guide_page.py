from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from inf2002.ui import strings
from inf2002.ui.style import button, label


class GuidePage(QWidget):
    """The first-use guide: a few short steps with Back and Next."""

    done = Signal()

    def __init__(self, steps: tuple[tuple[str, str], ...] = strings.GUIDE_STEPS):
        """`steps`: (title, text) pairs; fixed-timer mode passes its own."""
        super().__init__()
        self.steps = steps
        self.counter, self.title, self.text = (
            label("", "hint"),
            label("", "title"),
            label(""),
        )
        # Room for the longest step, so the window keeps its size between steps.
        self.text.setMinimumHeight(self.text.fontMetrics().lineSpacing() * 6)
        self.text.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.back = button(strings.BACK, lambda: self.show_step(self.step - 1))
        self.next = button("", self.next_clicked, "primary")

        buttons = QHBoxLayout()
        buttons.addWidget(self.back)
        buttons.addWidget(self.next)
        layout = QVBoxLayout(self, spacing=8)
        layout.addWidget(self.counter)
        layout.addWidget(self.title)
        layout.addWidget(self.text)
        layout.addStretch()
        layout.addLayout(buttons)
        self.show_step(0)

    def show_step(self, step: int):
        self.step = step
        last = len(self.steps) - 1
        title, text = self.steps[step]
        self.counter.setText(strings.GUIDE_STEP.format(n=step + 1, total=last + 1))
        self.title.setText(title)
        self.text.setText(text)
        self.back.setEnabled(step > 0)
        self.next.setText(strings.GET_STARTED if step == last else strings.NEXT)

    def next_clicked(self):
        if self.step == len(self.steps) - 1:
            self.done.emit()
        else:
            self.show_step(self.step + 1)
