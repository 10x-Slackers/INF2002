from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from inf2002.ui import icons

GREEN = "#2e7d32"

# Grey for secondary text (hints, "Last input", the timer-only notice). Both keep
# WCAG 2.2 SC 1.4.3 (level AA, at least 4.5:1) on light and dark window colours.
HINT_ON_LIGHT = "#595959"
HINT_ON_DARK = "#b3b3b3"


def luminance(colour: str) -> float:
    """WCAG relative luminance of a colour such as "#808080"."""
    channels = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(foreground: str, background: str) -> float:
    """WCAG contrast ratio, (L1 + 0.05) / (L2 + 0.05), from 1 to 21."""
    lighter, darker = sorted(
        (luminance(foreground), luminance(background)), reverse=True
    )
    return (lighter + 0.05) / (darker + 0.05)


def hint_colour(window: str) -> str:
    """The secondary-text grey with the better contrast on a window colour."""
    return max((HINT_ON_LIGHT, HINT_ON_DARK), key=lambda grey: contrast(grey, window))


def stylesheet() -> str:
    """STYLE plus the hint grey that suits the current theme's window colour."""
    window = QApplication.palette().window().color().name()
    return STYLE + f"#hint, #activity {{ color: {hint_colour(window)}; }}\n"


STYLE = f"""
QWidget {{ font-size: 14px; }}
#title {{ font-size: 20px; font-weight: 600; }}
#timer {{ font-size: 44px; font-weight: 300; }}
#metric {{ font-size: 30px; font-weight: 600; }}
#metricName {{ font-weight: 600; }}
QFrame#card {{ border: 1px solid #d0d0d0; border-radius: 10px; }}
#divider {{ background: #d0d0d0; }}
#breakTitle {{ font-size: 26px; font-weight: 600; }}
#breakText {{ font-size: 17px; }}
#status {{ border-radius: 13px; padding: 4px 14px; font-weight: 600; }}
#banner {{ background: #e8f4ea; color: #1b3d1f; border-radius: 8px; }}
#error {{ background: #fdecea; color: #611a15; border-radius: 8px; }}
QPushButton {{
    padding: 5px 10px; border-radius: 6px;
    border: 1px solid palette(dark); background: palette(button);
}}
QPushButton:hover {{ background: palette(midlight); }}
#primary {{ background: {GREEN}; border-color: {GREEN}; color: white; font-weight: 600; }}
#primary:hover {{ background: #276b2b; }}
"""


def label(text: str, name: str = "") -> QLabel:
    """A word-wrapping label; `name` selects its style in STYLE."""
    return QLabel(text, objectName=name, wordWrap=True)


def centred(text: str, name: str = "") -> QLabel:
    widget = label(text, name)
    widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return widget


def button(text: str, on_click, name: str = "", icon: str | None = None) -> QPushButton:
    """A button; `icon` is a name from `icons`, such as `icons.START`, to show
    before its text."""
    widget = QPushButton(text, objectName=name)
    widget.clicked.connect(on_click)
    if icon is not None:
        role = icons.Role.PRIMARY if name == "primary" else icons.Role.BUTTON
        widget.setIcon(icons.icon(icon, role))
    return widget


def app_icon() -> QIcon:
    """A green dot, used for the windows and the tray."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(GREEN))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(4, 4, 56, 56)
    painter.end()
    return QIcon(pixmap)
