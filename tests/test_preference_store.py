import json
from dataclasses import replace

import pytest

from inf2002.preference_store import (
    load_preferences,
    postpone_choices,
    save_preferences,
)
from inf2002.preferences import DEMO, Preferences


def test_normal_preferences_round_trip(tmp_path):
    path = tmp_path / "reminder-preferences.json"
    defaults = Preferences()
    chosen = replace(defaults, interval=45 * 60, postpone=15 * 60)
    save_preferences(path, chosen, demo=False)
    assert load_preferences(path, defaults, demo=False) == chosen
    assert json.loads(path.read_text())["normal"]["postpone"] == 900


def test_demo_preferences_are_independent(tmp_path):
    path = tmp_path / "reminder-preferences.json"
    normal = replace(Preferences(), postpone=5 * 60)
    demo = replace(DEMO, interval=20, postpone=15)
    save_preferences(path, normal, demo=False)
    save_preferences(path, demo, demo=True)
    assert load_preferences(path, Preferences(), demo=False) == normal
    assert load_preferences(path, DEMO, demo=True) == demo


def test_missing_invalid_and_corrupted_settings_use_defaults(tmp_path):
    path = tmp_path / "reminder-preferences.json"
    defaults = Preferences()
    assert load_preferences(path, defaults, demo=False) == defaults
    path.write_text("not json")
    assert load_preferences(path, defaults, demo=False) == defaults
    path.write_text(json.dumps({"normal": {"interval": 13, "postpone": 600}}))
    assert load_preferences(path, defaults, demo=False) == defaults
    path.write_text(json.dumps({"normal": {"interval": 1200, "postpone": True}}))
    assert load_preferences(path, defaults, demo=False) == defaults


def test_reject_unsupported_values(tmp_path):
    path = tmp_path / "reminder-preferences.json"
    with pytest.raises(ValueError):
        save_preferences(path, replace(Preferences(), postpone=123), demo=False)
    with pytest.raises(ValueError):
        save_preferences(path, replace(DEMO, interval=7), demo=True)


def test_demo_duration_choices():
    assert postpone_choices(False) == (300, 600, 900)
    assert postpone_choices(True) == (5, 10, 15)
