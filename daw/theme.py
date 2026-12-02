"""Colors: a dark steampunk palette (default) and a light parchment one.

Every name in PALETTE_NAMES can be switched at runtime with apply_palette().
Other modules read these names as globals (from .theme import *), and
apply_palette() rewrites them in every daw module, so the whole UI re-colors
on the next frame. Don't use a palette color as a default argument value
(it would be frozen at import time).
"""

import sys


def lighten(color, amount):
    """Move an RGB color toward white by `amount` (0..1)."""
    return tuple(int(c + (255 - c) * amount) for c in color)


def darken(color, amount):
    """Move an RGB color toward black by `amount` (0..1)."""
    return tuple(int(c * (1.0 - amount)) for c in color)


def mix_color(a, b, amount):
    """Blend color a toward color b by `amount` (0 = a, 1 = b)."""
    return tuple(int(x + (y - x) * amount) for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# Dark palette (default). Warm charcoal, brass, copper and verdigris.
# ---------------------------------------------------------------------------

BRASS = (181, 137, 72)
BRASS_DARK = (116, 84, 42)
BRASS_LIGHT = (232, 198, 122)
COPPER = (204, 128, 64)
VERDIGRIS = (112, 160, 96)

BG_COLOR = (31, 28, 25)
TOOLBAR_COLOR = (23, 21, 19)
LABEL_BG = (27, 25, 22)
GRID_LINE = (62, 56, 49)
BEAT_LINE = (90, 80, 68)
MEASURE_LINE = (150, 118, 76)
NOTE_COLOR = COPPER
NOTE_BORDER = (240, 190, 120)
NOTE_MOVING_COLOR = (120, 170, 110)
NOTE_MOVING_BORDER = (170, 215, 150)
NOTE_SELECTED_BORDER = (255, 226, 140)
NOTE_EDGE_HANDLE = (240, 225, 190)
PLAYHEAD_COLOR = (214, 76, 52)
WHITE_KEY_COLOR = (232, 222, 198)
BLACK_KEY_COLOR = (34, 30, 27)
WHITE_KEY_PRESSED = (200, 160, 100)
BLACK_KEY_PRESSED = (120, 80, 45)
ROW_ALT_COLOR = (38, 34, 30)
BTN_COLOR = (74, 64, 52)
BTN_ACTIVE = (96, 128, 88)
BTN_HELP_ACTIVE = (150, 110, 58)
BTN_DISABLED = (36, 32, 28)
BTN_DISABLED_TEXT = (96, 88, 76)
TEXT_COLOR = (232, 224, 205)
MUTED_TEXT = (154, 143, 122)
INPUT_BOX_COLOR = (19, 17, 15)
INPUT_BOX_EDITING = (62, 50, 36)
HELP_BG = (22, 20, 18)
HELP_BORDER = (150, 115, 70)
DROPDOWN_BG = (36, 32, 28)
DROPDOWN_BORDER = (150, 115, 70)
DROPDOWN_HOVER = (62, 54, 45)
DROPDOWN_SELECTED = (104, 80, 50)
DROPDOWN_ARROW_BG = (48, 42, 35)
FLASH_COLOR = (200, 150, 80)
ADD_BUTTON_COLOR = (94, 130, 84)
MODAL_BG = (28, 25, 22)
MODAL_BORDER = (160, 122, 72)
ERROR_COLOR = (220, 100, 80)
MARQUEE_FILL = (220, 170, 90, 60)
MARQUEE_BORDER = (230, 190, 120)
SLIDER_TRACK_COLOR = (56, 49, 41)
SLIDER_REDLINE_COLOR = (120, 50, 40)
SLIDER_HANDLE_COLOR = (214, 186, 132)
SLIDER_HANDLE_HOT = (230, 100, 70)
METER_BG = (40, 35, 30)
METER_OK_COLOR = (112, 160, 96)
METER_HOT_COLOR = (222, 90, 64)
DRUM_PANEL_BG = (28, 25, 22)
DRUM_ITEM_BG = (44, 39, 33)

PALETTE_NAMES = (
    "BRASS", "BRASS_DARK", "BRASS_LIGHT", "COPPER", "VERDIGRIS",
    "BG_COLOR", "TOOLBAR_COLOR", "LABEL_BG", "GRID_LINE", "BEAT_LINE", "MEASURE_LINE",
    "NOTE_COLOR", "NOTE_BORDER", "NOTE_MOVING_COLOR", "NOTE_MOVING_BORDER",
    "NOTE_SELECTED_BORDER", "NOTE_EDGE_HANDLE", "PLAYHEAD_COLOR",
    "WHITE_KEY_COLOR", "BLACK_KEY_COLOR", "WHITE_KEY_PRESSED", "BLACK_KEY_PRESSED",
    "ROW_ALT_COLOR", "BTN_COLOR", "BTN_ACTIVE", "BTN_HELP_ACTIVE",
    "BTN_DISABLED", "BTN_DISABLED_TEXT", "TEXT_COLOR", "MUTED_TEXT",
    "INPUT_BOX_COLOR", "INPUT_BOX_EDITING", "HELP_BG", "HELP_BORDER",
    "DROPDOWN_BG", "DROPDOWN_BORDER", "DROPDOWN_HOVER", "DROPDOWN_SELECTED",
    "DROPDOWN_ARROW_BG", "FLASH_COLOR", "ADD_BUTTON_COLOR", "MODAL_BG", "MODAL_BORDER",
    "ERROR_COLOR", "MARQUEE_FILL", "MARQUEE_BORDER",
    "SLIDER_TRACK_COLOR", "SLIDER_REDLINE_COLOR", "SLIDER_HANDLE_COLOR", "SLIDER_HANDLE_HOT",
    "METER_BG", "METER_OK_COLOR", "METER_HOT_COLOR", "DRUM_PANEL_BG", "DRUM_ITEM_BG",
)

DARK = {name: globals()[name] for name in PALETTE_NAMES}

# ---------------------------------------------------------------------------
# Light palette: parchment paper with dark-brass ink. Anything not listed
# here keeps its dark value.
# ---------------------------------------------------------------------------

LIGHT = {
    **DARK,
    "BRASS": (160, 118, 56),
    "BRASS_DARK": (104, 72, 34),
    "BRASS_LIGHT": (120, 84, 36),
    "COPPER": (178, 98, 40),
    "VERDIGRIS": (84, 136, 76),
    "BG_COLOR": (232, 222, 200),
    "TOOLBAR_COLOR": (200, 184, 150),
    "LABEL_BG": (214, 200, 168),
    "GRID_LINE": (196, 182, 152),
    "BEAT_LINE": (170, 150, 116),
    "MEASURE_LINE": (122, 92, 52),
    "NOTE_COLOR": (190, 104, 40),
    "NOTE_BORDER": (110, 58, 20),
    "NOTE_MOVING_COLOR": (96, 150, 84),
    "NOTE_MOVING_BORDER": (50, 100, 44),
    "NOTE_SELECTED_BORDER": (40, 26, 14),
    "NOTE_EDGE_HANDLE": (250, 240, 220),
    "PLAYHEAD_COLOR": (196, 52, 32),
    "WHITE_KEY_COLOR": (250, 244, 228),
    "BLACK_KEY_COLOR": (58, 44, 34),
    "WHITE_KEY_PRESSED": (226, 190, 130),
    "BLACK_KEY_PRESSED": (150, 104, 60),
    "ROW_ALT_COLOR": (218, 205, 176),
    "BTN_COLOR": (190, 166, 124),
    "BTN_ACTIVE": (128, 164, 112),
    "BTN_HELP_ACTIVE": (206, 160, 86),
    "BTN_DISABLED": (214, 202, 176),
    "BTN_DISABLED_TEXT": (150, 136, 112),
    "TEXT_COLOR": (44, 30, 20),
    "MUTED_TEXT": (112, 94, 72),
    "INPUT_BOX_COLOR": (246, 238, 218),
    "INPUT_BOX_EDITING": (255, 246, 220),
    "HELP_BG": (240, 230, 206),
    "HELP_BORDER": (122, 92, 52),
    "DROPDOWN_BG": (238, 228, 204),
    "DROPDOWN_BORDER": (122, 92, 52),
    "DROPDOWN_HOVER": (218, 202, 164),
    "DROPDOWN_SELECTED": (204, 170, 114),
    "DROPDOWN_ARROW_BG": (212, 196, 160),
    "FLASH_COLOR": (226, 184, 110),
    "ADD_BUTTON_COLOR": (128, 164, 112),
    "MODAL_BG": (240, 230, 206),
    "MODAL_BORDER": (122, 92, 52),
    "ERROR_COLOR": (178, 52, 36),
    "MARQUEE_FILL": (190, 120, 50, 60),
    "MARQUEE_BORDER": (150, 90, 30),
    "SLIDER_TRACK_COLOR": (198, 182, 150),
    "SLIDER_REDLINE_COLOR": (208, 142, 122),
    "SLIDER_HANDLE_COLOR": (110, 80, 46),
    "SLIDER_HANDLE_HOT": (196, 60, 40),
    "METER_BG": (206, 190, 158),
    "METER_OK_COLOR": (88, 140, 76),
    "METER_HOT_COLOR": (196, 60, 40),
    "DRUM_PANEL_BG": (224, 210, 180),
    "DRUM_ITEM_BG": (240, 230, 206),
}


def apply_palette(light):
    """Switch every daw module to the light (True) or dark (False) palette."""
    palette = LIGHT if light else DARK

    for module in list(sys.modules.values()):
        name = getattr(module, "__name__", "")

        if name == __name__ or name.startswith("daw."):
            namespace = vars(module)

            for key, value in palette.items():
                if key in namespace:
                    namespace[key] = value


# Drum parts keep clearly different colors in both themes so they stay easy
# to tell apart.
DRUM_PART_COLORS = {
    "Kick": (84, 132, 210),         # blue
    "Snare": (240, 150, 50),        # orange
    "Closed Hat": (235, 210, 70),   # yellow
    "Open Hat": (170, 115, 230),    # purple
    "Crash": (92, 190, 118),        # green
    "Low Tom": (60, 180, 176),      # teal
    "High Tom": (225, 80, 72),      # red
}
DRUM_PART_BORDERS = {name: lighten(color, 0.35) for name, color in DRUM_PART_COLORS.items()}

# Colors used to tell tracks apart in "View All" mode.
TRACK_COLORS = [
    (204, 128, 64),
    (112, 160, 96),
    (200, 170, 90),
    (170, 100, 90),
    (110, 150, 170),
    (180, 130, 170),
    (150, 150, 110),
    (220, 150, 110),
]
