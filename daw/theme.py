"""Colors: dark steampunk palette (warm charcoal, brass, copper, verdigris).

Palette colors are looked up when drawing; don't use them as default
argument values.
"""


def lighten(color, amount):
    """Move an RGB color toward white by `amount` (0..1)."""
    return tuple(int(c + (255 - c) * amount) for c in color)


def darken(color, amount):
    """Move an RGB color toward black by `amount` (0..1)."""
    return tuple(int(c * (1.0 - amount)) for c in color)


def mix_color(a, b, amount):
    """Blend color a toward color b by `amount` (0 = a, 1 = b)."""
    return tuple(int(x + (y - x) * amount) for x, y in zip(a, b))


# Metals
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
