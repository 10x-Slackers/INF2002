# Build three single portable executables in dist\: StudyAssistant.exe,
# StudyAssistant-Demo.exe, which always runs in demo mode, and
# StudyAssistant-Demo-Fixed.exe, demo mode with reminders exactly when the interval
# ends (the control condition of the Studio 6 experiment). Run on Windows.

# Install uv if it isn't available yet; it then provides Python and the dependencies.
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}

uv sync --locked
$options = "--noconfirm", "--onefile", "--windowed", "--paths", "src"
uv run pyinstaller @options --name StudyAssistant src\inf2002\__main__.py
uv run pyinstaller @options --name StudyAssistant-Demo packaging\demo.py
uv run pyinstaller @options --name StudyAssistant-Demo-Fixed packaging\demo_fixed.py
