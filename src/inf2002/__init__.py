import argparse
import os
import sys

from inf2002.preferences import DEMO, Preferences


def main() -> None:
    parser = argparse.ArgumentParser(prog="inf2002")
    parser.add_argument(
        "--demo", action="store_true", help="use seconds instead of minutes"
    )
    args = parser.parse_args()

    # Qt's xcb plugin (XWayland) lets the app position its windows and keep them on top.
    if sys.platform == "linux":
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

    # Imported here so the core modules can be imported without Qt.
    from PySide6.QtWidgets import QApplication

    from inf2002.ui import MainWindow, strings

    app = QApplication(sys.argv)
    app.setApplicationName(strings.APP_NAME)  # names the app data folder
    app.setStyle("Fusion")
    window = MainWindow(DEMO if args.demo else Preferences())
    window.show()
    sys.exit(app.exec())
