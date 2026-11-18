import os

# Qt tests need no screen: draw offscreen. Set before any test imports PySide6.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
