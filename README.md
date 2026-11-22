# Workflow-Aware Eye-Rest Assistant

A desktop app that suggests eye-rest breaks during study sessions. When your eye-rest interval is up, it waits for a natural pause in your keyboard and mouse activity, or a switch to another app, before suggesting a break, so it doesn't interrupt you mid-task.

INF2002 Human Computer Interaction, Team 36.

<p align="center">
  <img src=".github/images/break-countdown.png" alt="The guided break: look away from the screen, with a countdown ring" height="360">
  <img src=".github/images/summary-window.png" alt="The end-of-session summary: study time, breaks taken, skipped and postponed, and break opportunities" height="360">
</p>

## Download

**[Download the latest release](https://github.com/inf2002/inf2002-team36-2026/releases/latest)**: no build or install needed. It has three apps, each for Windows 10 and 11 (an exe) and for macOS 14 or later (a zipped app):

| Windows | macOS | Use it for |
| --- | --- | --- |
| `StudyAssistant.exe` | `StudyAssistant-macOS.zip` | Real study sessions, with intervals in minutes |
| `StudyAssistant-Demo.exe` | `StudyAssistant-Demo-macOS.zip` | Demos and the user experiment: [demo mode](#demo-mode), with seconds instead of minutes |
| `StudyAssistant-Demo-Fixed.exe` | `StudyAssistant-Demo-Fixed-macOS.zip` | The user experiment's control condition: demo mode, but reminders appear exactly when the interval ends instead of waiting for a pause |

On Windows:

1. Download an exe, put it anywhere, for example the Desktop, and double-click it.
2. The first time, Windows may show "Windows protected your PC", because the app isn't code-signed. Click **More info**, then **Run anyway**.

The app takes a second or two to start, because it unpacks itself to a temporary folder each time.

On macOS:

1. Download a zip and double-click it to unzip it. Move the app it contains to Applications, or anywhere you like.
2. The first time, macOS says it can't check the app for malicious software, because the app isn't notarised by Apple. Click **Done**, open **System Settings**, then **Privacy & Security**, scroll down and click **Open Anyway** next to the app's name, click **Open Anyway** again and enter your Mac's password. On macOS 14 you can instead Control-click the app and choose **Open**.

## Using it

1. **First launch.** A short guide explains how the assistant works. Reopen it any time with **Help**.
2. **Start a session.** Pick an eye-rest interval and press **Start Session**. The assistant opens in the corner (bottom right on Windows, top right on a Mac) and shows your study time and status.
3. **Go back to your work.** Press **Return to work** to hide the assistant in the system tray, or the menu bar on a Mac. On Windows 11, the tray icon (a green dot) may be under the **^** arrow on the taskbar. Click it to bring the assistant back; on a Mac, click the green dot in the menu bar and choose **Open**, or click the assistant's Dock icon.
4. **Break suggestions.** When the interval is up, the status changes to *Waiting for a pause*. At your next pause, "Good time for an eye break!" appears in the corner (bottom right on Windows, top right on a Mac), without taking the keyboard from what you're doing:
   - **Take a break now** shows a short guided break in the middle of the screen, then "Break completed!".
   - **Remind me in 10 minutes** reminds you again after 10 minutes, even while you're typing. You can change the time with **Preferences** on the start page, before a session.
   - **Remind me at next stopping point** reminds you at your next pause after you get back to work.
   - **Skip this break** starts the interval again.

   Without a mouse: the same options are in the tray icon's menu while the suggestion shows (on Windows, press Win+B, use the arrow keys to reach the icon, then press the menu key; on a Mac, press Control-F8, or Fn-Control-F8 on a laptop, use the arrow keys to reach the icon, press Down Arrow to open its menu, then choose with the arrow keys and Return).
5. **End the session** with **End Session**, from the assistant or from "Break completed!". A summary shows your study time and how many breaks you took, skipped and postponed. Closing the window or quitting the app (including Cmd-Q on a Mac) during a session asks before ending it.

## Demo mode

`StudyAssistant-Demo.exe` swaps minutes for seconds, so a whole session fits in a few minutes:

| Setting | Normal | Demo |
| --- | --- | --- |
| Eye-rest interval choices | 20, 30, 45, 60 minutes | 20, 30, 45, 60 seconds |
| Pause that counts as a stopping point | 10 seconds | 5 seconds |
| Time away that counts as stepping away | 3 minutes | 30 seconds |
| Break length | 20 seconds | 10 seconds |
| "Remind me in…" choices | 5, 10, 15 minutes (default 10) | 5, 10, 15 seconds (default 10) |
| "Break completed!" continues by itself after | 30 seconds | 10 seconds |

### User experiment

The Studio 6 experiment compares the two kinds of reminder timing: `StudyAssistant-Demo.exe` (waits for a pause) and `StudyAssistant-Demo-Fixed.exe` (on time). Only one assistant runs at a time, so quit one from its tray icon before starting the other. The fixed-timer condition keeps its own log, `sessions-fixed.csv` (same columns), and shows its own first-use guide. Both conditions share the demo reminder preferences, so they run with the same interval and postpone time. After each participant, quit the assistant, copy both CSV files, then delete the folder as below. From source, `uv run inf2002 --demo --fixed-timer` gives the fixed-timer condition.

## Session log

Every finished session adds one row to a CSV file, which opens in Excel or any spreadsheet:

| Platform | File |
| --- | --- |
| Windows | `%APPDATA%\Study Assistant\sessions.csv` |
| macOS | `~/Library/Application Support/Study Assistant/sessions.csv` |
| Linux | `~/.local/share/Study Assistant/sessions.csv` |

Columns: `started`, `interval_minutes`, `study_minutes`, `breaks_taken`, `breaks_skipped`, `reminders_postponed`, `opportunities_detected`.

For the user experiment, after each participant: end any running session, quit the assistant (right-click its tray icon, or click its menu bar icon on a Mac, then **Quit**), copy `sessions.csv` and `sessions-fixed.csv`, then delete the `Study Assistant` folder. That gives the next participant an empty log and shows them the first-use guide again.

## If something goes wrong

The assistant says what happened and keeps your session going:

- **The session log can't be saved**, for example because `sessions.csv` is open in Excel: the summary still appears, with **Try again**. Close Excel and press it, or press **Finish** and the session is saved after your next one.
- **Your computer sleeps during a session**: the time asleep isn't counted as study time, and the eye-rest interval starts again when you're back.
- **Pause detection stops working**: the session carries on in timer-only mode, and detection is tried again at the next session.
- **You open the app again while it's running**: the running assistant comes forward instead of a second copy starting.
- **Settings can't be saved**: your choices still apply until you close the assistant.

[docs/error-recovery.md](docs/error-recovery.md) lists every error case (E1 to E7) with its message and recovery.

## Platform support and privacy

| Platform | Pause detection | Notes |
| --- | --- | --- |
| Windows | Yes | Primary platform |
| macOS 14 or later | Yes | No permission prompts: idle time and the frontmost app need neither Input Monitoring nor Accessibility. Keyboard access to the assistant's buttons follows **System Settings > Keyboard > Keyboard navigation** |
| Linux | Not yet: timer-only | Needs `xcb-util-cursor` (Fedora) or `libxcb-cursor0` (Debian/Ubuntu). GNOME shows no tray icon without the AppIndicator extension; the assistant then minimises to the taskbar instead |

The app only reads how long ago the last keyboard or mouse input was, and which app is in front. It never records keys, mouse positions, window titles or screenshots, and never uses the webcam or the network.

## For developers

### Running from source

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the right Python version and the dependencies for you. On Windows, in PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then, from the repository folder:

```sh
uv sync
uv run inf2002          # or: uv run inf2002 --demo
```

The first run downloads Python and PySide6, which takes a minute or two.

### Building the exe

On Windows, run this from the repository folder. It installs uv first if needed, which then provides Python and the dependencies:

```powershell
powershell -ExecutionPolicy ByPass -File .\build.ps1
```

It creates all three exes in `dist\` (about 45 MB each) in about a minute.

### Building the Mac apps

On a Mac with the Command Line Tools (`xcode-select --install`), run `./build-macos.sh` from the repository folder. Like `build.ps1` it installs uv if needed. It creates the three apps in `dist/`, each also zipped for a release (`StudyAssistant-macOS.zip` and so on). The apps run on the kind of Mac that built them: build on an Apple silicon Mac for Apple silicon, and on an Intel Mac for Intel (Apple silicon Macs can also run Intel builds through Rosetta).

### Checks

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

`uv run python -m inf2002.activity` prints idle time and app switches live, for checking pause detection on a new machine.

### Checking on macOS

The macOS calls only run on a Mac, so `tests/test_macos.py` replaces them with fakes. On a Mac, also check by hand, in demo mode (`uv run inf2002 --demo` or `Study Assistant Demo.app`):

1. `uv run python -m inf2002.activity` shows the idle time rising and resetting, and an app switch when you click another app, with no permission prompt.
2. Start a session, press **Return to work**: the window hides and the app you were in has the keyboard again.
3. Type in TextEdit. When you pause, the suggestion appears top right in front of TextEdit. Clicking **Skip this break** leaves TextEdit as the active app, and typing carries on there.
4. The menu bar icon's menu has Open, Quit and, while the suggestion shows, its options; Control-F8 then Down Arrow opens it from the keyboard.
5. With the assistant hidden, clicking its Dock icon brings the window back.
6. During a session, Cmd-Q, and Quit from the Dock or the menu bar icon, ask "End the current session?" first.

### Layout

| Path | Contents |
| --- | --- |
| `src/inf2002/session.py` | Session state machine |
| `src/inf2002/detector.py` | Turns idle time and app switches into pause signals |
| `src/inf2002/stats.py` | Summary metrics and the CSV log |
| `src/inf2002/sleep.py` | Notices when the computer slept during a session |
| `src/inf2002/activity.py` | Reads idle time and the foreground app from the OS (Windows and macOS) |
| `src/inf2002/macos.py` | macOS calls through the Objective-C runtime: the frontmost app, App Nap, hiding and activating the app, non-activating reminder windows |
| `src/inf2002/ui/` | PySide6 windows; all on-screen text is in `ui/strings.py` |
| `src/inf2002/ui/single_instance.py` | Keeps to one running assistant per user |
| `tests/` | Unit tests for the session, detector, statistics and preferences, and for error recovery, including the app window on an offscreen display |
| `docs/error-recovery.md` | Error cases E1 to E7 and how the app recovers from each |
