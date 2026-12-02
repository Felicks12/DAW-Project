"""+ and - buttons at the end of the last measure (add / remove a measure).

Removing a measure is refused while it still contains notes, so nothing is
ever deleted by accident.
"""

import pygame

from .config import *
from .theme import *
from .widgets import draw_bevel

BUTTON_SIZE = 22


class MeasureButtonsMixin:
    def measure_button_rects(self):
        x = self.step_to_screen_x(self.total_steps) + 8
        y = TOP_BAR_H + (LABEL_H - BUTTON_SIZE) // 2

        return {
            "minus": pygame.Rect(x, y, BUTTON_SIZE, BUTTON_SIZE),
            "plus": pygame.Rect(x + BUTTON_SIZE + 4, y, BUTTON_SIZE, BUTTON_SIZE),
        }

    def _measure_buttons_visible(self):
        rects = self.measure_button_rects()
        return rects["minus"].x >= KEY_AREA_WIDTH and rects["plus"].right <= self.viewport_w

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw_measure_labels(self):
        super().draw_measure_labels()

        if not self._measure_buttons_visible():
            return

        rects = self.measure_button_rects()
        mouse = pygame.mouse.get_pos()
        can_remove = self.num_measures > MIN_MEASURES
        can_add = self.num_measures < MAX_MEASURES

        for name, enabled in (("minus", can_remove), ("plus", can_add)):
            rect = rects[name]

            if not enabled:
                color = BTN_DISABLED
            elif rect.collidepoint(mouse) and not self.popup_open():
                color = FLASH_COLOR
            else:
                color = BTN_COLOR

            draw_bevel(self.screen, rect, color, radius=3)

            ink = TEXT_COLOR if enabled else BTN_DISABLED_TEXT
            cx, cy = rect.center
            pygame.draw.line(self.screen, ink, (cx - 5, cy), (cx + 5, cy), 2)

            if name == "plus":
                pygame.draw.line(self.screen, ink, (cx, cy - 5), (cx, cy + 5), 2)

    # ------------------------------------------------------------------
    # Behaviour
    # ------------------------------------------------------------------

    def remove_measure(self):
        if self.num_measures <= MIN_MEASURES:
            return

        new_total = (self.num_measures - 1) * STEPS_PER_MEASURE

        for track in self.tracks:
            if getattr(track, "is_drum_track", False):
                groups = list(track.parts.values())
            else:
                groups = [track.notes]

            for notes in groups:
                if any(note[1] >= new_total for note in notes):
                    self.set_status("The last measure still has notes - clear them first")
                    return

        super().remove_measure()
        self.playhead_step = min(self.playhead_step, float(self.total_steps))

    def handle_mouse_down(self, pos, button):
        if (
                button == 1
                and not self.popup_open()
                and TOP_BAR_H <= pos[1] < GRID_Y
                and self._measure_buttons_visible()
        ):
            rects = self.measure_button_rects()

            if rects["plus"].collidepoint(pos):
                self.add_measure()
                return

            if rects["minus"].collidepoint(pos):
                self.remove_measure()
                return

        super().handle_mouse_down(pos, button)
