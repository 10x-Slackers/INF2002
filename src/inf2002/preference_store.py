"""Persist only explicit reminder choices; never track user activity."""

import json
import os
from dataclasses import replace
from pathlib import Path

from inf2002.preferences import Preferences

POSTPONE_MINUTES = (5, 10, 15)


def postpone_choices(demo: bool) -> tuple[int, ...]:
    """In demo mode seconds stand in for minutes."""
    factor = 1 if demo else 60
    return tuple(value * factor for value in POSTPONE_MINUTES)


def load_preferences(path: Path, defaults: Preferences, demo: bool) -> Preferences:
    """Reject invalid or outdated settings without crashing app startup."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        values = payload["demo" if demo else "normal"]
        interval = values["interval"]
        postpone = values["postpone"]
        if type(interval) not in (int, float) or interval not in defaults.intervals:
            return defaults
        if type(postpone) not in (int, float) or postpone not in postpone_choices(demo):
            return defaults
        return replace(defaults, interval=interval, postpone=postpone)
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, AttributeError):
        return defaults


def save_preferences(path: Path, prefs: Preferences, demo: bool) -> None:
    """Keep real-session and demo choices separate; write atomically."""
    if prefs.interval not in prefs.intervals:
        raise ValueError("Invalid eye-rest interval")
    if prefs.postpone not in postpone_choices(demo):
        raise ValueError("Invalid postponement duration")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            payload = {}
    except (OSError, UnicodeError, ValueError):
        payload = {}
    payload["demo" if demo else "normal"] = {
        "interval": prefs.interval,
        "postpone": prefs.postpone,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    try:
        temp_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)
