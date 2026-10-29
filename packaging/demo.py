"""Entry script for StudyAssistant-Demo.exe, which always runs in demo mode."""

import sys

from inf2002 import main

sys.argv.append("--demo")
main()
