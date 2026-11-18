# Error cases and recovery (issue #12)

The heuristic evaluation in Assignment 3 found missing or unclear error feedback (H3)
and proposed to "identify actual error scenarios, then design specific feedback and a
suitable recovery action for each". These are the seven cases, E1 to E7. Each one has
a specific message that says what happened and what the app does about it, and none of
them stops the session or loses data. The code marks each recovery with its number.

| Case | What goes wrong | What the user sees | Recovery | Code |
| --- | --- | --- | --- | --- |
| E1 | Activity detection is unavailable at startup: no backend for this platform, or the backend fails its first read (for example a missing OS function) | "Activity detection is unavailable, so reminders will appear when your interval ends." under the status; no "Remind me at next stopping point" | Timer-only mode: reminders appear when the interval ends. Detection is tried again at the start of each session | `activity.backend`, `MainWindow.start` |
| E2 | `sessions.csv` can't be written, most often because it is open in Excel on Windows, which locks it | The summary still appears, with "This session couldn't be added to the session log: the file is open in another program, such as Excel, or is read-only (path to sessions.csv). Press Try again, or Finish to try again after your next session." | **Try again** writes it now. Otherwise the row is kept and written, in order, after the next session. Quitting with unsaved rows asks first: Try again, Quit anyway or Cancel. The CSV format is unchanged | `stats.append_pending`, `MainWindow.save_log`, `MainWindow.confirm_quit_unsaved` |
| E3 | The computer sleeps or hibernates during a session | "Welcome back. Your computer was asleep, so that time isn't counted and your eye-rest interval has restarted." (also as a tray notification if the assistant is hidden) | The sleep is logged as `AWAY` and left out of study time. Any reminder, postponement or break in progress is dropped and the interval starts again, since the user has been away from the screen | `sleep.SleepWatch`, `Session.resume_after_sleep`, `MainWindow.tick` |
| E4 | Activity detection stops working during a session: an OS call fails 5 times in a row, one second apart (a single failure, for example while the screen locks, is ignored) | "Activity detection stopped working. Your session continues." and the timer-only notice from E1; the stopping-point option disappears | The session carries on in timer-only mode instead of failing every second. Detection is tried again at the next session | `MainWindow.lose_activity_detection` |
| E5 | The app is launched a second time, for example by double-clicking the exe again while the first copy is in the tray | The running assistant comes forward. If it runs in the other mode (demo or normal): "Study Assistant is already running in demo mode. To use normal mode instead, first quit the running assistant: right-click its tray icon and choose Quit." If it is frozen and doesn't reply: "Study Assistant is already running but isn't responding. Wait a moment and try again, or end it in Task Manager (Activity Monitor on a Mac), then open the assistant again." | The second copy exits, so there is only one tray icon, one set of reminders and one log row per session | `ui/single_instance.py`, `inf2002.main` |
| E6 | The app data folder can't be written (read-only, full disk or blocked by policy) | After the guide: "The assistant couldn't save to its data folder, so this guide will show again next time: (reason)." After Preferences: "Your preferences apply until you close the assistant, but couldn't be saved for next time: (reason)." | The app keeps working. The guide finishes and the chosen preferences apply until the app closes; only remembering them fails. The session log is covered by E2 | `MainWindow.guide_done`, `MainWindow.show_preferences` |
| E7 | The window is closed during a session, possibly by accident | "End the current session?" with End Session and Cancel | Cancel continues the session; End Session shows the summary instead of quitting | `MainWindow.closeEvent` |

## Notes

- **Which errors are covered.** These are the failures that can actually happen in this
  app: it reads two values from the OS, writes three small files and runs in the
  tray. The app has no network, accounts or text input, so it has no generic error
  messages.
- **E3 detection.** The app checks the session every second. A gap with no check that
  is as long as "stepping away" (3 minutes; 30 seconds in demo mode) means the computer
  was asleep. Locking the screen without sleeping isn't a gap: the existing stepping-away
  behaviour applies, and the suggestion is waiting on return. Changing the system clock
  forward by more than the threshold also counts as sleep, which only restarts the
  interval.
- **E5 and modes.** Demo and normal mode share one log, so only one copy runs at a
  time, whatever its mode.
- **On macOS.** E7 also covers quitting with Cmd-Q or the Dock's Quit, even while the
  assistant is hidden in the menu bar: the app asks first, as when closing the window.
  For E3, the app opts out of App Nap during a session, which would otherwise slow
  the one-second check while the assistant is hidden and make it look like sleep. For
  E5, opening the app again from the Finder or the Dock brings the running copy
  forward; the E5 message says "click its menu bar icon" instead of "right-click its
  tray icon".

## How it was tested

- `tests/test_recovery.py` covers the core logic: sleep detection, the `AWAY` state
  and its effect on the summary, keeping and later writing unsaved rows in order with
  an unchanged CSV format, and backends that fail their first read or can't load.
- `tests/test_recovery_ui.py` drives a real `MainWindow` on an offscreen display with
  a temporary data folder and fake activity backends, for E2, E3, E4 and E6. For E5 it
  runs a first copy in a separate process and checks that a second copy finds it and
  learns its mode.
- By hand on Linux (X11 under Xvfb, with openbox as the window manager), with
  `uv run inf2002 --demo`. E2: a read-only `sessions.csv`, then made writable before
  Try again. E3: a simulated hour-long gap. E4: a backend that starts failing
  mid-session. E6: a data folder that can't be created. E5: a duplicate launch exits in
  under a second and restores the minimised first copy; a launch in the other mode
  shows the message; a first copy killed with `kill -9` leaves a stale socket that
  doesn't block the next launch; a frozen first copy (stopped with SIGSTOP) gets the
  "isn't responding" message. A Linux PyInstaller build of the demo entry point also
  handles a duplicate launch.
- **Still to check on Windows.** Excel's lock on an open `sessions.csv` (E2), a real
  sleep and wake (E3), and whether
  Windows lets the first copy take focus when it comes forward (E5; Windows may flash
  its taskbar button instead).
