"""Top toolbar: transport icons, BPM gauge, metronome icon, track / instrument
pickers, tool icons, master volume and the gear.

Buttons are grouped (transport | tempo | tracks | tools) with brass grooves
between the groups. The layout is responsive: toolbar_min_width() tells the
side panel how narrow the piano roll may get before the buttons would collide,
and the master volume slider hides itself when there is no room for it (the
effects panel shows a copy at its bottom in that case).
"""

import numpy as np
import pygame

from .config import *
from .theme import *
from .widgets import Button, draw_rivet


class ToolbarMixin:
    # ------------------------------------------------------------------
    # Responsive layout
    # ------------------------------------------------------------------

    def _toolbar_right_edge(self):
        """Right edge of the left-aligned button cluster."""
        edge = 0

        for name in ("btn_instr", "btn_metro", "btn_view_all", "btn_effects"):
            button = getattr(self, name, None)

            if button is not None:
                edge = max(edge, button.rect.right)

        return edge or 520

    def toolbar_min_width(self):
        """Narrowest content width where buttons and the gear don't overlap."""
        return self._toolbar_right_edge() + 16 + 56

    def _master_visible(self):
        return self.viewport_w >= self._toolbar_right_edge() + 195

    # ------------------------------------------------------------------
    # Master volume
    # ------------------------------------------------------------------

    def master_volume_rect(self):
        return pygame.Rect(
            self.viewport_w - 175,
            13,
            MASTER_VOLUME_W,
            MASTER_VOLUME_H
        )

    def master_volume_slider_rect(self):
        if not self._master_visible():
            return pygame.Rect(0, 0, 0, 0)

        rect = self.master_volume_rect()

        return pygame.Rect(
            rect.x + 42,
            rect.y + 5,
            rect.width - 42,
            8
        )

    def update_master_volume_from_mouse(self, pos):
        slider = self.master_volume_slider_rect()

        if slider.width <= 1:
            return

        x = max(
            slider.left,
            min(slider.right - 1, pos[0])
        )

        self.master_volume = (
                (x - slider.left) / (slider.width - 1)
        )

        self.master_volume = max(
            0.0,
            min(1.0, self.master_volume)
        )

    def draw_master_volume(self):
        if not self._master_visible():
            return

        rect = self.master_volume_rect()

        label = self.font_small.render("Master", True, MUTED_TEXT)
        self.screen.blit(label, (rect.x, rect.y + 3))

        slider = self.master_volume_slider_rect()

        pygame.draw.rect(self.screen, SLIDER_TRACK_COLOR, slider, border_radius=4)
        pygame.draw.rect(self.screen, BRASS_DARK, slider, 1, border_radius=4)

        fill = pygame.Rect(
            slider.x,
            slider.y,
            int(slider.width * self.master_volume),
            slider.height
        )
        pygame.draw.rect(self.screen, BRASS, fill, border_radius=4)

        handle_x = int(slider.x + slider.width * self.master_volume)
        pygame.draw.circle(self.screen, BRASS_LIGHT, (handle_x, slider.centery), 6)
        pygame.draw.circle(self.screen, BRASS_DARK, (handle_x, slider.centery), 6, 1)

        percent = self.font_small.render(f"{int(self.master_volume * 100)}%", True, MUTED_TEXT)
        self.screen.blit(percent, (rect.right - percent.get_width(), rect.bottom + 3))

    # ------------------------------------------------------------------
    # Buttons
    # ------------------------------------------------------------------

    def build_toolbar(self):
        x = 10
        y = 11
        h = 28
        dividers = []

        # transport
        self.btn_play = Button((x, y, 32, h), "Play"); x += 36
        self.btn_stop = Button((x, y, 32, h), "Stop"); x += 36
        dividers.append(x + 3); x += 12

        # tempo
        self.btn_bpm_down = Button((x, y, 20, h), "-"); x += 22
        self.bpm_box = pygame.Rect(x, y, 70, h); x += 72
        self.btn_bpm_up = Button((x, y, 20, h), "+"); x += 24
        self.btn_metro = Button((x, y, 32, h), "", tooltip="Metronome and tap tempo"); x += 36
        dividers.append(x + 3); x += 12

        # tracks
        self.btn_tracks = Button((x, y, 70, h), "Tracks", dropdown=True); x += 74
        self.btn_instr = Button((x, y, 98, h), "Piano", dropdown=True); x += 102
        dividers.append(x + 3); x += 12

        # tools (the Effects button is added right after this one)
        self.btn_view_all = Button((x, y, 32, h), "View All"); x += 36

        self.btn_menu = Button((self.windowed_size[0] - 44, y, 36, h), "")
        self._toolbar_dividers = dividers

    def reposition_toolbar(self):
        self.btn_menu.rect.x = self.viewport_w - 44

    def update_toolbar_labels(self):
        self.btn_play.label = "Pause" if self.playing else "Play"
        self.btn_instr.label = self.track.instrument

        # Drum tracks have a fixed kit, so the instrument picker is greyed out
        # (a disabled Button ignores clicks) and its dropdown is kept closed.
        is_drum = getattr(self.track, "is_drum_track", False)
        self.btn_instr.disabled = is_drum

        if is_drum:
            self.show_instr_dropdown = False
            self.hovered_instrument_category = None

        self.reposition_toolbar()

    def draw_toolbar(self):
        width = self.viewport_w

        pygame.draw.rect(self.screen, TOOLBAR_COLOR, (0, 0, width, TOP_BAR_H))

        # Brass rail along the bottom with a row of rivets.
        pygame.draw.line(self.screen, BRASS_DARK, (0, TOP_BAR_H - 1), (width, TOP_BAR_H - 1), 2)

        for rivet_x in range(24, width - 16, 96):
            draw_rivet(self.screen, rivet_x, TOP_BAR_H - 5, 1)

        # Grooves between the button groups.
        for divider_x in getattr(self, "_toolbar_dividers", []):
            pygame.draw.line(self.screen, (10, 9, 8), (divider_x, 9), (divider_x, TOP_BAR_H - 10))
            pygame.draw.line(self.screen, BRASS_DARK, (divider_x + 1, 9), (divider_x + 1, TOP_BAR_H - 10))

        self.btn_play.draw(self.screen, self.font, active=self.playing)
        self.btn_stop.draw(self.screen, self.font)
        self.btn_bpm_down.draw(self.screen, self.font)
        self.btn_bpm_up.draw(self.screen, self.font)

        self.btn_tracks.draw(self.screen, self.font, active=self.show_tracks_dropdown, active_color=BTN_HELP_ACTIVE)
        self.btn_instr.draw(self.screen, self.font, active=self.show_instr_dropdown, active_color=BTN_HELP_ACTIVE)
        self.btn_view_all.draw(self.screen, self.font, active=self.view_all_tracks, active_color=BTN_HELP_ACTIVE)
        self.draw_gear_button()

        self.draw_master_volume()

        # BPM gauge: a recessed readout.
        box_color = INPUT_BOX_EDITING if self.editing_bpm else INPUT_BOX_COLOR
        pygame.draw.rect(self.screen, box_color, self.bpm_box, border_radius=3)
        pygame.draw.rect(self.screen, (10, 9, 8), self.bpm_box.inflate(-2, -2), 1, border_radius=3)
        pygame.draw.rect(self.screen, BRASS_DARK, self.bpm_box, 1, border_radius=3)

        label = self.bpm_input_str if self.editing_bpm else f"{self.bpm}"
        num_text = self.font.render(label, True, BRASS_LIGHT)
        suffix = self.font_small.render("BPM", True, MUTED_TEXT)

        self.screen.blit(num_text, (self.bpm_box.x + 6, self.bpm_box.y + (self.bpm_box.height - num_text.get_height()) // 2))
        self.screen.blit(suffix, (self.bpm_box.right - suffix.get_width() - 6, self.bpm_box.y + (self.bpm_box.height - suffix.get_height()) // 2))

        if self.editing_bpm and (pygame.time.get_ticks() // 500) % 2 == 0:
            caret_x = self.bpm_box.x + 6 + num_text.get_width()
            pygame.draw.line(self.screen, TEXT_COLOR, (caret_x, self.bpm_box.y + 5), (caret_x, self.bpm_box.bottom - 5), 2)

    def draw_gear_button(self):
        rect = self.btn_menu.rect
        now = pygame.time.get_ticks()
        active = self.show_menu
        color = BTN_HELP_ACTIVE if active else BTN_COLOR

        if now < self.btn_menu.pressed_until:
            color = FLASH_COLOR

        pygame.draw.rect(self.screen, color, rect, border_radius=3)
        pygame.draw.rect(self.screen, BRASS_DARK, rect, 1, border_radius=3)

        cx, cy = rect.center
        tooth_color = BRASS_LIGHT

        for i in range(8):
            angle = i * (np.pi / 4)
            x1 = cx + int(np.cos(angle) * 7)
            y1 = cy + int(np.sin(angle) * 7)
            x2 = cx + int(np.cos(angle) * 10)
            y2 = cy + int(np.sin(angle) * 10)
            pygame.draw.line(self.screen, tooth_color, (x1, y1), (x2, y2), 3)

        pygame.draw.circle(self.screen, tooth_color, (cx, cy), 7)
        pygame.draw.circle(self.screen, color, (cx, cy), 3)
