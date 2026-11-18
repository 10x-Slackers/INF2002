"""Entry script for StudyAssistant-Demo-Fixed.exe: demo mode with reminders exactly
when the interval ends, the control condition of the Studio 6 experiment (#36)."""

import sys

from inf2002 import main

sys.argv += ["--demo", "--fixed-timer"]
main()
