"""One assistant per user (error case E5).

Launching the app a second time, for example by double-clicking the exe again while
the first copy sits in the tray, would otherwise start a second assistant with its
own tray icon, reminders and session log rows. Instead the second copy asks the
first to come forward, then exits.

A lock file decides which copy is first, even for two launches at the same moment,
such as a double-click on the exe. The copies then talk over a local socket (a named
pipe on Windows): the first copy listens; each later copy connects, and the first
replies with its mode ("demo" or "normal") and brings its window forward.
"""

import ctypes
import getpass
import re
import sys
import time

from PySide6.QtCore import QDir, QLockFile, QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

TIMEOUT_MS = 1000
STARTING_S = 5  # how long a copy that holds the lock may take to start listening


def server_name() -> str:
    """A per-user name, so that two users on one PC each get their own assistant."""
    try:
        user = getpass.getuser()
    except (OSError, KeyError):  # no user name found; one shared name will do
        user = "user"
    return "inf2002-study-assistant-" + re.sub(r"\W", "_", user)


class SingleInstance(QObject):
    activated = Signal()  # another copy was launched: show the window

    def __init__(self, mode: str, name: str | None = None):
        super().__init__()
        self.mode, self.name = mode, name or server_name()
        self.server = QLocalServer(self)
        self.server.newConnection.connect(self.on_connection)
        # Held until this copy exits. A copy that crashed leaves a stale lock file,
        # which QLockFile removes because its process is gone.
        self.lock = QLockFile(f"{QDir.tempPath()}/{self.name}.lock")
        self.lock.setStaleLockTime(0)  # stale only when its process has ended

    def running_mode(self) -> str | None:
        """Ask a running copy to come forward. Returns its mode, or None when no
        copy is running, in which case this copy now holds the lock."""
        if self.lock.tryLock(0):
            return None
        # A lock file that can't be written (for example on a full disk) isn't
        # another copy: then only a copy already listening counts as running.
        contended = self.lock.error() == QLockFile.LockError.LockFailedError
        if sys.platform == "win32":
            # Windows only lets the foreground process (this one, just launched)
            # bring a window forward, so pass that permission to the running copy.
            ctypes.windll.user32.AllowSetForegroundWindow(-1)  # ASFW_ANY
        socket = QLocalSocket()
        deadline = time.monotonic() + STARTING_S
        while True:  # the other copy may still be starting
            socket.connectToServer(self.name)
            if socket.waitForConnected(TIMEOUT_MS):
                break
            if not contended:
                return None
            if time.monotonic() > deadline:
                return "unknown"
            time.sleep(0.1)
        reply = b""
        while not reply.endswith(b"\n") and socket.waitForReadyRead(TIMEOUT_MS):
            reply += bytes(socket.readAll())
        socket.abort()
        # A copy that is running but too busy to reply still counts as running.
        return reply.decode(errors="replace").strip() or "unknown"

    def listen(self) -> bool:
        """Become the copy that later launches talk to. Call after `running_mode`
        found no other copy."""
        # A copy that crashed can leave its socket file behind on macOS and Linux;
        # with the lock held, no running copy is using it.
        QLocalServer.removeServer(self.name)
        return self.server.listen(self.name)

    def on_connection(self):
        while socket := self.server.nextPendingConnection():
            socket.disconnected.connect(socket.deleteLater)
            socket.write(self.mode.encode() + b"\n")
            # Send now, even if the event loop is about to stop. The other copy hangs
            # up once it has read the reply: on Windows, disconnecting here could
            # throw away a reply it hasn't read yet.
            socket.flush()
        self.activated.emit()
