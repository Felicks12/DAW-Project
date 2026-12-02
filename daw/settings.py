"""User settings, stored as JSON in the user's home folder.

To add a setting: add a default below, then add a row to SETTINGS_ROWS in
settings_menu.py and read it with self.settings["name"] wherever it applies.
"""

import json
import os

DEFAULTS = {
    "lock_notes": True,         # notes snap to the grid (off = free placement)
    "grid_32nd": False,         # 1/32 subdivisions: grid lines and snapping
    "lock_playhead": False,     # clicking the ruler snaps the playhead to the grid
    "follow_playhead": True,    # scroll along with the playhead while playing
}


def settings_path():
    return os.path.join(os.path.expanduser("~"), ".cs_sound_settings.json")


def load_settings():
    data = dict(DEFAULTS)

    try:
        with open(settings_path(), "r", encoding="utf-8") as f:
            saved = json.load(f)

        for key in DEFAULTS:
            if isinstance(saved.get(key), bool):
                data[key] = saved[key]
    except (OSError, ValueError, AttributeError):
        pass

    return data


def save_settings(data):
    try:
        with open(settings_path(), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass
