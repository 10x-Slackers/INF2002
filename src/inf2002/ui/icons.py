"""Icons for the buttons and the tray menu (issue #42), from the Lucide icon set
(https://lucide.dev, ISC licence, see lucide/LICENSE).

The SVG files in lucide/ are copied unchanged from the lucide-static package. Lucide
draws in `currentColor`, which is replaced when an icon is painted by the colour of
the text next to it, so icons follow light and dark themes, a disabled button and a
highlighted menu item, with the same contrast as their labels.

To add an icon, copy its SVG from lucide-static's icons/ folder into lucide/.
"""

from enum import Enum, auto
from functools import cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QIconEngine, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

LUCIDE = Path(__file__).with_name("lucide")

# Lucide's names for the icons the app uses.
START = "play"
END = "square"  # a stop button
BREAK = "eye"
REMIND_IN = "clock"
STOPPING_POINT = "pause"
SKIP = "skip-forward"
PREFERENCES = "settings"
HELP = "circle-question-mark"
OPEN = "app-window"
QUIT = "power"
SUMMARY = "chart-column"


class Role(Enum):
    """Where an icon goes, which decides its colour."""

    BUTTON = auto()
    PRIMARY = auto()  # white, like the label on the green button
    MENU = auto()


def colour(role: Role, mode: QIcon.Mode) -> QColor:
    if role is Role.PRIMARY:
        return QColor("white")
    disabled = mode == QIcon.Mode.Disabled
    group = QPalette.ColorGroup.Disabled if disabled else QPalette.ColorGroup.Active
    if role is Role.BUTTON:
        text = QPalette.ColorRole.ButtonText
    elif mode in (QIcon.Mode.Active, QIcon.Mode.Selected):
        # Menus draw the item under the pointer, or reached with the arrow keys,
        # in the Active mode on the highlight colour. Buttons use Active for focus
        # instead, on their usual background.
        text = QPalette.ColorRole.HighlightedText
    else:
        text = QPalette.ColorRole.Text
    return QApplication.palette().color(group, text)


@cache
def svg(name: str) -> str:
    return (LUCIDE / f"{name}.svg").read_text(encoding="utf-8")


class Engine(QIconEngine):
    """Paints a Lucide icon at any size, in the colour for `role`."""

    def __init__(self, name: str, role: Role):
        super().__init__()
        self.name, self.role = name, role

    def paint(self, painter: QPainter, rect: QRect, mode, state):
        source = svg(self.name).replace("currentColor", colour(self.role, mode).name())
        QSvgRenderer(QByteArray(source.encode())).render(painter, QRectF(rect))

    def scaledPixmap(self, size: QSize, mode, state, scale: float) -> QPixmap:
        # Drawn at the screen's pixel density, so icons stay sharp on HiDPI screens.
        pixmap = QPixmap(size * scale)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        self.paint(painter, pixmap.rect(), mode, state)
        painter.end()
        pixmap.setDevicePixelRatio(scale)
        return pixmap

    def pixmap(self, size: QSize, mode, state) -> QPixmap:
        return self.scaledPixmap(size, mode, state, 1.0)

    def clone(self) -> QIconEngine:
        return Engine(self.name, self.role)


def icon(name: str, role: Role = Role.BUTTON) -> QIcon:
    """The Lucide icon `name`, such as `START`, coloured for `role`."""
    result = QIcon(Engine(name, role))
    if role is Role.MENU:
        # macOS draws mask icons in its menu text colour, as it does for its own.
        result.setIsMask(True)
    return result
