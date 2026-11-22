from collections.abc import Callable

from PySide6.QtCore import QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget

from inf2002.preferences import Preferences
from inf2002.ui import icons, strings
from inf2002.ui.style import GREEN, button, centred, label


class SuggestionPage(QWidget):
    """ "Good time for an eye break!" with the take, postpone and skip options."""

    take_break = Signal()
    postpone_timed = Signal()
    postpone_stopping_point = Signal()
    skip = Signal()

    def __init__(self, prefs: Preferences, timer_only: bool):
        super().__init__()
        wait = strings.duration(prefs.postpone)
        layout = QVBoxLayout(self, spacing=6)
        layout.addWidget(label(strings.SUGGESTION_TITLE, "title"))
        # Each button with its icon, which the tray menu shows too.
        self.buttons: list[tuple[QPushButton, str]] = []

        def option(text: str, signal: Signal, icon: str, name: str = ""):
            widget = button(text, signal, name, icon)
            self.buttons.append((widget, icon))
            layout.addWidget(widget)
            return widget

        option(strings.TAKE_BREAK, self.take_break, icons.BREAK, "primary")
        self.postpone_button = option(
            strings.REMIND_IN.format(wait=wait), self.postpone_timed, icons.REMIND_IN
        )
        self.stopping_point_button = option(
            strings.REMIND_AT_STOPPING_POINT,
            self.postpone_stopping_point,
            icons.STOPPING_POINT,
        )
        option(strings.SKIP_BREAK, self.skip, icons.SKIP)
        self.set_timer_only(timer_only)

    def set_timer_only(self, timer_only: bool):
        """Stopping points need activity detection, so this option needs it too."""
        self.stopping_point_button.setVisible(not timer_only)

    def options(self) -> list[tuple[str, str, Callable[[], None]]]:
        """The options as (label, icon, action), for the tray menu. Each action
        clicks its button; hidden ones (`isHidden`, as the page may not show) are
        left out."""
        return [
            (b.text(), icon, b.click) for b, icon in self.buttons if not b.isHidden()
        ]

    def set_postpone(self, seconds: float):
        """Keep the suggested action label consistent with the saved duration."""
        self.postpone_button.setText(
            strings.REMIND_IN.format(wait=strings.duration(seconds))
        )


class Ring(QWidget):
    """A ring that drains smoothly as the break counts down, with the time inside."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(190, 190)
        self.fraction, self.text = 1.0, ""
        self.animation = QVariantAnimation(self)
        self.animation.valueChanged.connect(self.set_fraction)

    def drain(self, remaining: float, total: float):
        """Animate from `remaining / total` down to empty over `remaining` seconds."""
        self.animation.stop()
        self.animation.setStartValue(remaining / total)
        self.animation.setEndValue(0.0)
        self.animation.setDuration(int(remaining * 1000))
        self.animation.start()

    def set_fraction(self, fraction: float):
        self.fraction = fraction
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ring = QRectF(self.rect()).adjusted(8, 8, -8, -8)
        pen = QPen(QColor("#e3e3e3"), 12)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawEllipse(ring)
        pen.setColor(QColor(GREEN))
        painter.setPen(pen)
        # Angles are in 1/16 degree; start at the top and go clockwise.
        painter.drawArc(ring, 90 * 16, round(-self.fraction * 360 * 16))
        font = painter.font()
        font.setPixelSize(48)
        painter.setFont(font)
        painter.setPen(self.palette().windowText().color())
        painter.drawText(ring, Qt.AlignmentFlag.AlignCenter, self.text)


class CountdownPage(QWidget):
    """The guided break, larger and roomier than the other pages. Typing or moving
    the mouse doesn't cancel it."""

    def __init__(self):
        super().__init__()
        self.ring = Ring()
        layout = QVBoxLayout(self, spacing=16)
        layout.setContentsMargins(24, 28, 24, 28)
        layout.addWidget(centred(strings.LOOK_AWAY, "breakTitle"))
        layout.addWidget(centred(strings.LOOK_AWAY_TIP, "breakText"))
        layout.addWidget(self.ring, alignment=Qt.AlignmentFlag.AlignCenter)

    def set_remaining(self, seconds: float):
        minutes, seconds = divmod(round(seconds), 60)
        self.ring.text = f"{minutes}:{seconds:02}"
        self.ring.update()


class CompletePage(QWidget):
    """ "Break completed!" with Continue Studying and End Session."""

    continue_clicked = Signal()
    end_clicked = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self, spacing=6)
        layout.addWidget(centred(strings.BREAK_COMPLETED, "title"))
        self.continue_button = button("", self.continue_clicked, "primary")
        layout.addWidget(self.continue_button)
        layout.addWidget(button(strings.END_SESSION, self.end_clicked, icon=icons.END))

    def set_remaining(self, seconds: float):
        """Count down on the button until the page continues by itself."""
        self.continue_button.setText(
            strings.CONTINUE_STUDYING.format(seconds=round(seconds))
        )
