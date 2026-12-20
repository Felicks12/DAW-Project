"""Keyboard shortcut definitions: the editable note shortcuts, the fixed ones
and the text of the Help window. Pure data + file handling (no pygame).

Bindings are strings like "Ctrl+Alt+Shift+Key" (modifiers in that order).
"""

import json
import os

# (action id, label, default combo)
EDITABLE_ACTIONS = [
    ("arpeggiate_up", "Arpeggiate chord (lowest first)", "Alt+A"),
    ("arpeggiate_down", "Arpeggiate chord (highest first)", "Alt+Shift+A"),
    ("quantize", "Quantize selection", "Ctrl+Q"),
    ("select_all", "Select all notes", "Ctrl+A"),
    ("duplicate", "Duplicate selection", "Ctrl+D"),
    ("transpose_up", "Move selection up a semitone", "Up"),
    ("transpose_down", "Move selection down a semitone", "Down"),
    ("octave_up", "Move selection up an octave", "Shift+Up"),
    ("octave_down", "Move selection down an octave", "Shift+Down"),
    ("nudge_left", "Nudge selection left", "Alt+Left"),
    ("nudge_right", "Nudge selection right", "Alt+Right"),
]

DEFAULT_BINDINGS = {action: combo for action, _, combo in EDITABLE_ACTIONS}
ACTION_LABELS = {action: label for action, label, _ in EDITABLE_ACTIONS}

# Shown in the Keybinds window but not changeable.
FIXED_SHORTCUTS = [
    ("Play / pause", "Space"),
    ("Undo", "Ctrl+Z"),
    ("Redo", "Ctrl+Y"),
    ("Copy", "Ctrl+C"),
    ("Paste", "Ctrl+V"),
    ("Delete selection", "Delete"),
    ("Fullscreen", "F11"),
    ("Scroll the roll (nothing selected)", "Arrow keys"),
]

# Combos an editable action may not take.
RESERVED = {
    "Space", "Ctrl+Z", "Ctrl+Y", "Ctrl+Shift+Z", "Ctrl+C", "Ctrl+V",
    "Delete", "Backspace", "F11", "Escape", "Return",
}


def keybinds_path():
    return os.path.join(os.path.expanduser("~"), ".cs_sound_keybinds.json")


def load_keybinds():
    binds = dict(DEFAULT_BINDINGS)

    try:
        with open(keybinds_path(), "r", encoding="utf-8") as f:
            saved = json.load(f)

        for action in DEFAULT_BINDINGS:
            value = saved.get(action)

            if isinstance(value, str) and value:
                binds[action] = value
    except (OSError, ValueError, AttributeError):
        pass

    return binds


def save_keybinds(binds):
    try:
        with open(keybinds_path(), "w", encoding="utf-8") as f:
            json.dump(binds, f, indent=2)
    except OSError:
        pass


def build_help_lines(binds):
    """The text of the Help window, with the current shortcut bindings."""
    b = binds

    return [
        "-- PLAYING --",
        "Space: play / pause",
        "Click or drag the ruler: move the playhead",
        "Metronome icon (by the BPM): click on / off and tap tempo",
        "F11: fullscreen",
        "",
        "-- NOTES --",
        "Click an empty cell: add a note",
        "Note: menu (top-left of the ruler): place 1/4, 1/8, 1/16 or triplet notes",
        "Drag a note or its edges: move or resize it",
        "Right click (hold and drag): delete notes",
        "Shift + drag: select several notes",
        "Ctrl+C / Ctrl+V: copy / paste      Delete: delete the selection",
        "Ctrl+Z / Ctrl+Y: undo / redo",
        "",
        "-- SELECTION SHORTCUTS (change them in Settings > Keybinds) --",
        f"{b['arpeggiate_up']}: arpeggiate a chord, lowest note first",
        f"{b['arpeggiate_down']}: arpeggiate a chord, highest note first",
        f"{b['quantize']}: quantize to the grid",
        f"{b['select_all']}: select all      {b['duplicate']}: duplicate",
        f"{b['transpose_up']} / {b['transpose_down']}: move up / down a semitone",
        f"{b['octave_up']} / {b['octave_down']}: move up / down an octave",
        f"{b['nudge_left']} / {b['nudge_right']}: nudge left / right",
        "",
        "-- VIEW --",
        "Mouse wheel: scroll left / right      Shift + wheel: up / down",
        "Ctrl + wheel: zoom",
        "Scroll bar (bottom of the grid): drag or click to jump along the timeline",
        "Measure button (after the last measure): add or remove measures",
        "Follow Playhead (Settings): scroll along while playing",
        "",
        "-- TRACKS --",
        "Tracks menu: pick a track, drag to reorder, right-click for its settings",
        "View All: show every track's notes (click a faded note to edit that track)",
        "Effects: + Add effect (type to search); ^ and v change the order",
        "Drum track: drag samples from the left panel onto the grid",
        "",
        "-- SETTINGS (gear menu) --",
        "Lock Notes to Grid: off = free note placement",
        "Lock Playhead to Grid: the ruler click snaps to the grid",
        "Custom SFX: load a sound file as a new track",
        "Import MIDI: add the tracks of a .mid file",
        "Keybinds: view and change the shortcuts",
    ]
