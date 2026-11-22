"""The first-use guide sizes itself for its longest step."""

from PySide6.QtWidgets import QApplication, QLabel

from inf2002.preferences import DEMO
from inf2002.ui.main_window import MainWindow


def test_every_guide_step_fits_without_clipping(tmp_path):
    # The window's height is fixed when the guide opens, so a step with more text
    # than the space left for it would be cut off at the bottom.
    QApplication.instance() or QApplication([])
    window = MainWindow(DEMO, data_dir=tmp_path)  # a new data folder shows the guide
    window.show()
    guide = window.guide_page
    assert window.page is guide
    for step in range(len(guide.steps)):
        guide.show_step(step)
        guide.layout().activate()
        for text in guide.pages.currentWidget().findChildren(QLabel):
            assert text.height() >= text.heightForWidth(text.width())
