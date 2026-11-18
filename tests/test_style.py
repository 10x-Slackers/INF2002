"""Text contrast against WCAG 2.2 SC 1.4.3 (level AA: at least 4.5:1)."""

import pytest

from inf2002.ui import session_page, style

AA = 4.5
# Window colours of light and dark themes, including Windows' light #f0f0f0 and
# Fusion's dark #353535.
LIGHT = ["#ffffff", "#f0f0f0", "#e6e6e6", "#dcdcdc"]
DARK = ["#1e1e1e", "#2d2d2d", "#353535", "#3c3c3c", "#404040"]


def test_contrast_matches_known_values():
    assert style.contrast("#000000", "#ffffff") == pytest.approx(21)
    assert style.contrast("#808080", "#ffffff") == pytest.approx(3.95, abs=0.01)


@pytest.mark.parametrize("window", LIGHT + DARK)
def test_hint_text_meets_aa(window):
    assert style.contrast(style.hint_colour(window), window) >= AA


@pytest.mark.parametrize(
    ("foreground", "background"),
    [
        ("#ffffff", style.GREEN),  # primary button
        ("#ffffff", "#276b2b"),  # primary button, hovered
        # Status chips: (text, background, border, text colour)
        *[(chip[3], chip[1]) for chip in session_page.STATUS.values()],
        ("#1b3d1f", "#e8f4ea"),  # banner
        ("#611a15", "#fdecea"),  # error box
    ],
)
def test_fixed_colours_meet_aa(foreground, background):
    assert style.contrast(foreground, background) >= AA


def test_stylesheet_follows_a_theme_change():
    from PySide6.QtGui import QColor, QPalette
    from PySide6.QtWidgets import QApplication, QWidget

    from inf2002.ui.corner_window import CornerWindow

    app = QApplication.instance() or QApplication([])
    original = app.palette()
    try:
        light = QPalette(original)
        light.setColor(QPalette.ColorRole.Window, QColor("#f0f0f0"))
        app.setPalette(light)
        window = CornerWindow([QWidget()])
        assert style.HINT_ON_LIGHT in window.styleSheet()
        dark = QPalette(original)
        dark.setColor(QPalette.ColorRole.Window, QColor("#2d2d2d"))
        app.setPalette(dark)
        app.processEvents()
        assert style.HINT_ON_DARK in window.styleSheet()
    finally:
        app.setPalette(original)
