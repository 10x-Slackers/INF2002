from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from inf2002 import macos
from inf2002.ui import strings
from inf2002.ui.style import app_icon, stylesheet

WIDTH = 300
MARGIN = 16  # gap to the screen edge


class CornerWindow(QWidget):
    """A fixed-width window that shows one page at a time.

    Each page gets its own height, as if it were a separate window, and the window
    moves when the page changes: to the corner near the tray icon (bottom right; top
    right on macOS, below the menu bar), or to the middle of the screen for pages
    that should draw the eyes away from the user's work.
    """

    def __init__(self, pages: list[QWidget]):
        super().__init__(windowTitle=strings.APP_NAME, windowIcon=app_icon())
        self.setStyleSheet(stylesheet())
        QApplication.instance().paletteChanged.connect(self.follow_theme)
        # A plain layout (unlike QStackedLayout) ignores hidden pages, so the window
        # can take the visible page's height.
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for page in pages:
            layout.addWidget(page)
        self.pages = pages
        self.placed = False
        self.show_page(pages[0])

    def follow_theme(self):
        """Pick the hint grey again when the theme changes, e.g. Windows light to
        dark, so secondary text keeps its contrast."""
        sheet = stylesheet()
        if sheet != self.styleSheet():
            self.setStyleSheet(sheet)

    def show_page(self, page: QWidget, width: int = WIDTH, centre: bool = False):
        self.page, self.page_width, self.centre = page, width, centre
        for other in self.pages:
            other.setVisible(other is page)
        self.setFixedSize(width, page.heightForWidth(width))
        if self.placed:
            self.place()

    def refit(self, page: QWidget):
        """Take the new height of `page` if it is showing, for example after its
        text changed."""
        if self.page is page:
            self.show_page(page, self.page_width, self.centre)

    def showEvent(self, event):
        if not self.placed:
            self.placed = True
            self.place()

    def place(self):
        """Move the window to the middle of the screen, or to the corner: bottom right
        above the taskbar, or top right below the macOS menu bar."""
        frame, area = self.frameGeometry(), self.screen().availableGeometry()
        if self.centre:
            frame.moveCenter(area.center())
            self.move(frame.topLeft())
            return
        title_bar = frame.height() - self.height()
        # Windows' tray is at the bottom right, and the macOS menu bar, where
        # notifications also appear, is at the top: the corner nearest the icon.
        if macos.MAC:
            top = area.top() + MARGIN
        else:
            top = area.bottom() - self.height() - title_bar - MARGIN
        self.move(area.right() - frame.width() - MARGIN, top)
