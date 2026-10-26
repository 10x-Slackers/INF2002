from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QLabel, QPushButton

APP_NAME = "Study Assistant"
GREEN = "#2e7d32"

STYLE = f"""
QWidget {{ font-size: 14px; }}
#title {{ font-size: 20px; font-weight: 600; }}
#timer {{ font-size: 44px; font-weight: 300; }}
#breakTitle {{ font-size: 26px; font-weight: 600; }}
#breakText {{ font-size: 17px; }}
#hint, #activity {{ color: #808080; }}
#status {{ border-radius: 13px; padding: 4px 14px; font-weight: 600; }}
#banner {{ background: #e8f4ea; color: #1b3d1f; border-radius: 8px; }}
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


def button(text: str, on_click, name: str = "") -> QPushButton:
    widget = QPushButton(text, objectName=name)
    widget.clicked.connect(on_click)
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


def duration(seconds: float) -> str:
    """A duration such as "30 minutes", or "30 seconds" in demo mode."""
    unit, n = ("minute", seconds // 60) if seconds > 60 else ("second", seconds)
    return f"{n:g} {unit}" + ("" if n == 1 else "s")
