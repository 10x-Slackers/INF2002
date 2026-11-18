from PySide6.QtCore import Qt

from inf2002.preferences import Preferences
from inf2002.session import State
from inf2002.ui.break_pages import CompletePage, CountdownPage, SuggestionPage
from inf2002.ui.corner_window import CornerWindow

COUNTDOWN_WIDTH = 420  # roomier than the corner pages


class BreakWindow(CornerWindow):
    """The break suggestion, countdown and completion, in one small window.

    It stays on top and never takes keyboard focus from the user's work, not even
    when clicked, so typing carries on in the same app afterwards. For keyboard
    users, the suggestion's options are in the tray menu instead (issue #35, WCAG
    2.1.1 Keyboard). The suggestion and completion sit in the corner; the
    countdown sits in the middle of the screen, to draw the eyes away from the
    user's work.
    """

    def __init__(self, prefs: Preferences, timer_only: bool):
        self.prefs = prefs
        self.suggestion = SuggestionPage(prefs, timer_only)
        self.countdown = CountdownPage()
        self.complete = CompletePage()
        super().__init__([self.suggestion, self.countdown, self.complete])
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

    def set_timer_only(self, timer_only: bool):
        """Show or hide the stopping-point option, for example when activity
        detection stops working mid-session (error case E4)."""
        self.suggestion.set_timer_only(timer_only)
        self.refit(self.suggestion)

    def show_state(self, state: State, remaining: float):
        """Show the page for `state`, which times out in `remaining` seconds, or hide
        the window when there is none."""
        page = {
            State.SUGGESTING: self.suggestion,
            State.ON_BREAK: self.countdown,
            State.BREAK_COMPLETE: self.complete,
        }.get(state)
        if page is None:
            self.hide()
            return
        if page is not self.suggestion:
            page.set_remaining(remaining)
        if page is not self.page:
            if page is self.countdown:
                self.show_page(page, COUNTDOWN_WIDTH, centre=True)
                self.countdown.ring.drain(remaining, self.prefs.break_duration)
            else:
                self.show_page(page)
        self.show()

    def hideEvent(self, event):
        self.placed = False  # the next suggestion opens in the corner again

    def closeEvent(self, event):
        # The window closes by changing the session state, not directly. The close
        # button skips a suggestion (counted as skipped) and continues after a break.
        event.ignore()
        if self.page is self.suggestion:
            self.suggestion.skip.emit()
        elif self.page is self.complete:
            self.complete.continue_clicked.emit()
