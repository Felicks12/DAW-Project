"""Mouse cursor shapes.

  hand      clickable things (buttons, menu rows, keys, sliders, samples) and
            note bodies (they can be dragged)
  no        disabled buttons
  ibeam     text boxes (BPM, measure amount)
  resize    note edges, the timeline ruler (scrub), the panel handle
  arrow     everything else, including empty grid cells

The shape is chosen from the mouse position every frame, using the same
rectangles the drawing and click code use. This replaces the cursor logic
that used to live in mouse_motion.py / overlays.py (those are no longer
reached). Place it before OverlayMixin in PianoRollApp's bases.
"""

import pygame

from .config import *
from .settings_menu import SETTINGS_ROWS
from .side_panel import _window_mouse

CURSORS = {
    "arrow": pygame.SYSTEM_CURSOR_ARROW,
    "hand": pygame.SYSTEM_CURSOR_HAND,
    "ibeam": pygame.SYSTEM_CURSOR_IBEAM,
    "resize": pygame.SYSTEM_CURSOR_SIZEWE,
    "no": pygame.SYSTEM_CURSOR_NO,
}

TOOLBAR_BUTTONS = (
    "btn_play", "btn_stop", "btn_bpm_down", "btn_bpm_up", "btn_metro",
    "btn_tracks", "btn_instr", "btn_view_all", "btn_effects", "btn_menu",
)


class CursorMixin:
    def update_cursor(self):
        state = self._cursor_for_mouse()

        if state != self.cursor_state:
            self.cursor_state = state
            pygame.mouse.set_cursor(CURSORS[state])

    # ------------------------------------------------------------------

    def _cursor_for_mouse(self):
        # Drags in progress decide the shape on their own.
        if self.resizing is not None or self.dragging_playhead:
            return "resize"

        if self.moving is not None:
            return "hand"

        drag = self.drum_drag

        if drag is not None and drag["moved"]:
            return "hand"

        if self.dragging_master_volume or self.dragging_slider is not None:
            return "hand"

        # The effects panel is in window coordinates.
        if self.fx_panel_open and _window_mouse()[0] < self.fx_offset():
            return self._fx_panel_cursor()

        pos = pygame.mouse.get_pos()

        if self.show_settings:
            return self._settings_cursor(pos)

        if self.modal_open():
            return "arrow"

        # Open menus: hand inside them, plain arrow outside (a click outside
        # only closes the menu).
        if self.show_measure_menu:
            return self._measure_menu_cursor(pos)

        if self.show_metro_menu:
            return self._metro_cursor(pos)

        if self.show_menu:
            return "hand" if self.menu_panel_rect().collidepoint(pos) else "arrow"

        if self.track_context_menu is not None:
            return "hand" if self.track_context_menu_rect().collidepoint(pos) else "arrow"

        if self.show_tracks_dropdown:
            return "hand" if self.tracks_panel_rect().collidepoint(pos) else "arrow"

        if self.show_instr_dropdown:
            if self.instr_panel_rect().collidepoint(pos):
                return "hand"

            if self.hovered_instrument_category is not None and self.instr_subpanel_rect().collidepoint(pos):
                return "hand"

            return "arrow"

        return self._main_cursor(pos)

    def _settings_cursor(self, pos):
        panel = self._settings_panel_rect()
        close = pygame.Rect(panel.right - 30, panel.y + 8, 22, 22)

        if close.collidepoint(pos):
            return "hand"

        for index in range(len(SETTINGS_ROWS)):
            if self._settings_row_rect_at(index).collidepoint(pos):
                return "hand"

        return "arrow"

    def _metro_cursor(self, pos):
        rects = self._metro_rects()

        if rects["toggle"].collidepoint(pos) or rects["pad"].collidepoint(pos):
            return "hand"

        return "arrow"

    def _measure_menu_cursor(self, pos):
        rects = self.measure_menu_rects()

        if rects["box"].collidepoint(pos):
            return "ibeam"

        if any(rects[name].collidepoint(pos) for name in ("minus", "plus", "add", "remove")):
            return "hand"

        if self.measure_button_rect().collidepoint(pos):
            return "hand"

        return "arrow"

    def _fx_panel_cursor(self):
        pos = _window_mouse()

        if self.modal_open():
            return "arrow"

        layout = self._fx_layout()

        spots = [layout["close"], layout["add"]]
        spots += [rect for _, rect in layout["add_rows"]]
        spots += [row["rect"] for row in layout["rows"]]

        if any(rect.collidepoint(pos) for rect in spots):
            return "hand"

        if any(rect.inflate(0, 14).collidepoint(pos) for _, rect in layout["sliders"]):
            return "hand"

        master = layout.get("master")

        if master is not None and master.inflate(0, 16).collidepoint(pos):
            return "hand"

        return "arrow"

    def _main_cursor(self, pos):
        x, y = pos

        # Toolbar
        if y < TOP_BAR_H:
            for name in TOOLBAR_BUTTONS:
                button = getattr(self, name, None)

                if button is not None and button.rect.collidepoint(pos):
                    return "no" if button.disabled else "hand"

            if self.bpm_box.collidepoint(pos):
                return "ibeam"

            slider = self.master_volume_slider_rect()

            if slider.width > 1 and slider.inflate(0, 12).collidepoint(pos):
                return "hand"

            return "arrow"

        # Timeline ruler: click / drag to move the playhead
        if y < GRID_Y:
            return "resize" if x >= KEY_AREA_WIDTH else "arrow"

        # Piano keys / drum sample panel
        if x < KEY_AREA_WIDTH:
            if self.is_drum_selected():
                return "hand" if self.drum_panel_part_at(pos) is not None else "arrow"

            return "hand"

        # The measure button at the end of the last measure
        if self.measure_button_visible() and self.measure_button_rect().collidepoint(pos):
            return "hand"

        # Grid: note edges resize, note bodies can be dragged, empty cells
        # keep the normal arrow.
        row = self.screen_y_to_row(y)

        if not (0 <= row < TOTAL_ROWS):
            return "arrow"

        pitch = row_to_pitch(row)

        if self.is_drum_selected():
            hit = self.drum_note_at(pitch, int(self.screen_x_to_step(x) // 1))
            return "hand" if hit is not None else "arrow"

        _, region = self.hit_test_note(pitch, x)

        if region in ("left", "right"):
            return "resize"

        if region == "body":
            return "hand"

        return "arrow"
