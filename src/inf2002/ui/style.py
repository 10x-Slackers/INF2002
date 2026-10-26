from PySide6.QtWidgets import QLabel

GREEN = "#2e7d32"

STYLE = f"""
QWidget {{ font-size: 14px; }}
#title {{ font-size: 20px; font-weight: 600; }}
#timer {{ font-size: 44px; font-weight: 300; }}
#hint, #activity {{ color: #808080; }}
#status {{
    border: 1px solid transparent; border-radius: 13px; padding: 4px 14px; font-weight: 600;
}}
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
