"""Horizontal scroll bar along the bottom of the grid.

Drag the thumb, or click anywhere on the bar to jump there, to reach the end
of a long piece quickly. footer_y() is where the hint / status / track-legend
text at the bottom of the window is drawn, just above the bar.

MeasureButtonsMixin inherits this mixin, so it needs no entry of its own in
PianoRollApp's bases (and it draws underneath the measure menu).
"""

import pygame

from .config import *
from .theme import *

SCROLLBAR_H = 14
MIN_THUMB_W = 28


class HScrollMixin:
    hscroll_drag = None     # pixels between the thumb's left edge and the grab point

    def footer_y(self):
        """Top of the one-line text area above the scroll bar."""
        return self.viewport_h - SCROLLBAR_H - 14

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------

    def _hscroll_rects(self):
        track = pygame.Rect(KEY_AREA_WIDTH, self.viewport_h - SCROLLBAR_H, self.viewport_w - KEY_AREA_WIDTH, SCROLLBAR_H)
        inner = track.inflate(-8, -6)
        max_scroll = self.max_scroll_x

        if max_scroll <= 0:
            return track, inner, inner.copy()

        visible = self.viewport_w - KEY_AREA_WIDTH
        total = visible + max_scroll
        thumb_w = max(MIN_THUMB_W, int(inner.width * visible / total))
        thumb_w = min(thumb_w, inner.width)
        thumb_x = inner.x + int((inner.width - thumb_w) * (self.scroll_x / max_scroll))

        return track, inner, pygame.Rect(thumb_x, inner.y, thumb_w, inner.height)

    def _hscroll_to(self, mouse_x):
        _, inner, thumb = self._hscroll_rects()
        span = inner.width - thumb.width

        if span <= 0:
            return

        fraction = (mouse_x - self.hscroll_drag - inner.x) / span
        self.scroll_x = max(0.0, min(fraction, 1.0)) * self.max_scroll_x

    # ------------------------------------------------------------------
    # Drawing (hooked onto draw_measure_labels, which draw() calls after the
    # grid so the bar ends up above the notes)
    # ------------------------------------------------------------------

    def draw_measure_labels(self):
        super().draw_measure_labels()

        track, inner, thumb = self._hscroll_rects()

        pygame.draw.rect(self.screen, LABEL_BG, track)
        pygame.draw.line(self.screen, BRASS_DARK, track.topleft, track.topright)
        pygame.draw.rect(self.screen, SLIDER_TRACK_COLOR, inner, border_radius=3)

        if self.max_scroll_x > 0:
            active = self.hscroll_drag is not None or (
                    not self.popup_open() and thumb.collidepoint(pygame.mouse.get_pos()))
            pygame.draw.rect(self.screen, BRASS if active else BRASS_DARK, thumb, border_radius=3)
        else:
            pygame.draw.rect(self.screen, BTN_DISABLED, thumb, border_radius=3)

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_mouse_down(self, pos, button):
        if button == 1 and not self.popup_open():
            track, _, thumb = self._hscroll_rects()

            if track.collidepoint(pos):
                if self.max_scroll_x > 0:
                    # Grab the thumb where it was clicked, or centre it on the
                    # click when the click was on the empty track.
                    self.hscroll_drag = pos[0] - thumb.x if thumb.collidepoint(pos) else thumb.width // 2
                    self._hscroll_to(pos[0])

                return

        super().handle_mouse_down(pos, button)

    def handle_mouse_motion(self, pos):
        if self.hscroll_drag is not None:
            self._hscroll_to(pos[0])
            return

        super().handle_mouse_motion(pos)

    def handle_mouse_up(self, pos, button):
        if button == 1 and self.hscroll_drag is not None:
            self.hscroll_drag = None
            return

        super().handle_mouse_up(pos, button)

    def update_cursor(self):
        hot = self.hscroll_drag is not None

        if not hot and not self.popup_open():
            hot = self._hscroll_rects()[0].collidepoint(pygame.mouse.get_pos())

        if hot:
            if self.cursor_state != "hand":
                self.cursor_state = "hand"
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)

            return

        super().update_cursor()
