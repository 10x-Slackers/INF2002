import argparse
import os
import sys

from inf2002 import macos
from inf2002.preferences import DEMO, Preferences


def main() -> None:
    parser = argparse.ArgumentParser(prog="inf2002")
    parser.add_argument(
        "--demo", action="store_true", help="use seconds instead of minutes"
    )
    # The control condition of the Studio 6 experiment: reminders appear exactly
    # when the interval ends. Hidden from --help; StudyAssistant-Demo-Fixed.exe
    # passes it (issue #36).
    parser.add_argument("--fixed-timer", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    # Qt's xcb plugin (XWayland) lets the app position its windows and keep them on top.
    if sys.platform == "linux":
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

    # Imported here so the core modules can be imported without Qt.
    from PySide6.QtWidgets import QApplication, QMessageBox

    from inf2002.ui import MainWindow, strings
    from inf2002.ui.single_instance import SingleInstance
    from inf2002.ui.style import app_icon

    app = QApplication(sys.argv)
    app.setApplicationName(strings.APP_NAME)  # names the app data folder
    app.setStyle("Fusion")
    if macos.MAC:
        app.setWindowIcon(app_icon())  # the Dock icon

    # If the assistant is already running, bring it forward instead (error case E5).
    mode = "demo" if args.demo else "normal"
    if args.fixed_timer:
        mode = "fixed"
    instance = SingleInstance(mode)
    running = instance.running_mode()
    names = {
        "demo": strings.DEMO_MODE,
        "normal": strings.NORMAL_MODE,
        "fixed": strings.FIXED_MODE,
    }
    if running is not None:
        if running not in names:  # it accepted the connection but never replied
            text = strings.ALREADY_RUNNING_NOT_RESPONDING
            QMessageBox.warning(None, strings.APP_NAME, text)
        elif running != mode:
            text = strings.ALREADY_RUNNING.format(
                mode=names[running], other=names[mode]
            )
            QMessageBox.information(None, strings.APP_NAME, text)
        return
    # Listen before building the window, so a launch moments later finds this copy.
    instance.listen()

    # Fixed-timer mode is the experiment's control condition, so it is always demo
    # mode, with the same preferences as the other condition.
    demo = args.demo or args.fixed_timer
    window = MainWindow(DEMO if demo else Preferences(), fixed_timer=args.fixed_timer)
    instance.activated.connect(window.reopen)
    window.show()
    sys.exit(app.exec())
