"""Palette: warm gunmetal with brass, copper and verdigris accents."""


def lighten(color, amount):
    """Move an RGB color toward white by `amount` (0..1)."""
    return tuple(int(c + (255 - c) * amount) for c in color)


def darken(color, amount):
    """Move an RGB color toward black by `amount` (0..1)."""
    return tuple(int(c * (1.0 - amount)) for c in color)


def mix_color(a, b, amount):
    """Blend color a toward color b by `amount` (0 = a, 1 = b)."""
    return tuple(int(x + (y - x) * amount) for x, y in zip(a, b))


# Metals (the accents)
BRASS = (184, 142, 78)
BRASS_DARK = (112, 88, 50)
BRASS_LIGHT = (230, 198, 128)
COPPER = (200, 126, 66)
VERDIGRIS = (108, 158, 100)

# Neutrals: dark gunmetal with only a hint of warmth
BG_COLOR = (29, 27, 26)
TOOLBAR_COLOR = (22, 20, 19)
LABEL_BG = (26, 24, 23)
GRID_LINE = (58, 53, 49)
BEAT_LINE = (84, 76, 68)
MEASURE_LINE = (140, 114, 76)
NOTE_COLOR = COPPER
NOTE_BORDER = (240, 190, 120)
NOTE_MOVING_COLOR = (120, 170, 110)
NOTE_MOVING_BORDER = (170, 215, 150)
NOTE_SELECTED_BORDER = (255, 226, 140)
NOTE_EDGE_HANDLE = (240, 225, 190)
PLAYHEAD_COLOR = (214, 76, 52)
WHITE_KEY_COLOR = (230, 222, 200)
BLACK_KEY_COLOR = (32, 29, 27)
WHITE_KEY_PRESSED = (196, 160, 104)
BLACK_KEY_PRESSED = (112, 82, 48)
ROW_ALT_COLOR = (35, 32, 30)
BTN_COLOR = (68, 60, 52)
BTN_ACTIVE = (92, 124, 92)
BTN_HELP_ACTIVE = (140, 104, 56)
BTN_DISABLED = (36, 33, 31)
BTN_DISABLED_TEXT = (96, 90, 82)
TEXT_COLOR = (232, 224, 204)
MUTED_TEXT = (148, 139, 124)
INPUT_BOX_COLOR = (18, 16, 15)
INPUT_BOX_EDITING = (62, 50, 38)
HELP_BG = (22, 20, 19)
HELP_BORDER = (140, 114, 76)
DROPDOWN_BG = (33, 30, 28)
DROPDOWN_BORDER = (150, 118, 72)
DROPDOWN_HOVER = (58, 52, 46)
DROPDOWN_SELECTED = (100, 78, 50)
DROPDOWN_ARROW_BG = (46, 41, 37)
FLASH_COLOR = (198, 152, 84)
ADD_BUTTON_COLOR = (92, 128, 88)
MODAL_BG = (27, 25, 24)
MODAL_BORDER = (150, 118, 72)
ERROR_COLOR = (220, 100, 80)
MARQUEE_FILL = (220, 170, 90, 60)
MARQUEE_BORDER = (230, 190, 120)
SLIDER_TRACK_COLOR = (50, 46, 42)
SLIDER_REDLINE_COLOR = (120, 50, 40)
SLIDER_HANDLE_COLOR = (214, 186, 132)
SLIDER_HANDLE_HOT = (230, 100, 70)
METER_BG = (38, 35, 32)
METER_OK_COLOR = (108, 158, 100)
METER_HOT_COLOR = (222, 90, 64)

# Drum parts keep clearly different colors so they stay easy to tell apart.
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

DRUM_PANEL_BG = (27, 25, 24)
DRUM_ITEM_BG = (42, 38, 35)

# Colors used to tell tracks apart in "View All" mode.
TRACK_COLORS = [
    (200, 126, 66),
    (108, 158, 100),
    (200, 170, 90),
    (170, 100, 90),
    (110, 150, 170),
    (180, 130, 170),
    (150, 150, 110),
    (220, 150, 110),
]
