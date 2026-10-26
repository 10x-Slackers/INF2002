from PySide6.QtCore import QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

from inf2002.preferences import Preferences
from inf2002.ui.style import GREEN, button, centred, duration, label


class SuggestionPage(QWidget):
    """ "Good time for an eye break!" with the take, postpone and skip options."""

    take_break = Signal()
    postpone_timed = Signal()
    postpone_stopping_point = Signal()
    skip = Signal()

    def __init__(self, prefs: Preferences, timer_only: bool):
        super().__init__()
        wait = duration(prefs.postpone)
        layout = QVBoxLayout(self, spacing=6)
        layout.addWidget(label("Good time for an eye break!", "title"))
        layout.addWidget(button("Take a break now", self.take_break, "primary"))
        layout.addWidget(button(f"Remind me in {wait}", self.postpone_timed))
        if timer_only:
            layout.addWidget(label(f"The next reminder comes in {wait}.", "hint"))
        else:
            layout.addWidget(
                label(f"Waits {wait}, then reminds you at your next pause.", "hint")
            )
            # Stopping points need activity detection, so this option needs it too.
            layout.addWidget(
                button("Remind me at next stopping point", self.postpone_stopping_point)
            )
            layout.addWidget(
                label(
                    "Reminds you at your next pause after you get back to work.", "hint"
                )
            )
        layout.addWidget(button("Skip this break", self.skip))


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
        layout.addWidget(centred("Look away from the screen", "breakTitle"))
        layout.addWidget(
            centred("Focus on something far away and blink slowly.", "breakText")
        )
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
        layout.addWidget(centred("Break completed!", "title"))
        self.continue_button = button("", self.continue_clicked, "primary")
        layout.addWidget(self.continue_button)
        layout.addWidget(button("End Session", self.end_clicked))

    def set_remaining(self, seconds: float):
        """Count down on the button until the page continues by itself."""
        self.continue_button.setText(f"Continue Studying ({round(seconds)}s)")
