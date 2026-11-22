#!/bin/sh
# Build the three apps in dist/, each also zipped for a release: Study Assistant.app,
# Study Assistant Demo.app, which always runs in demo mode, and Study Assistant Demo
# Fixed.app, demo mode with reminders exactly when the interval ends (the control
# condition of the Studio 6 experiment). Run on a Mac; the apps are for the Mac's
# own processor (Apple silicon or Intel). Needs the Command Line Tools
# (xcode-select --install), as PyInstaller uses their lipo and codesign.
set -eu
cd "$(dirname "$0")"

# Install uv if it isn't available yet; it then provides Python and the dependencies.
if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    PATH="$HOME/.local/bin:$PATH"
fi

uv sync --locked
build() {  # name, zip name, bundle id suffix, entry script
    # --add-data bundles the Lucide icon files the buttons and tray menu use.
    uv run pyinstaller --noconfirm --windowed --paths src --name "$1" \
        --add-data src/inf2002/ui/lucide:inf2002/ui/lucide \
        --osx-bundle-identifier "io.github.inf2002.studyassistant$3" "$4"
    # ditto keeps the app's symlinks and signature, unlike zip.
    ditto -c -k --keepParent "dist/$1.app" "dist/$2-macOS.zip"
}
build "Study Assistant" StudyAssistant "" src/inf2002/__main__.py
build "Study Assistant Demo" StudyAssistant-Demo .demo packaging/demo.py
build "Study Assistant Demo Fixed" StudyAssistant-Demo-Fixed .demofixed \
    packaging/demo_fixed.py
