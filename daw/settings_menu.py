"""Settings popup, opened from a new "Settings" row in the gear menu.

This mixin must be the FIRST base of PianoRollApp (after the side panel): while
the popup is open it swallows mouse, wheel and key input before any other
mixin sees it. Mouse cursor shapes for the popup live in cursors.py.
"""

import pygame

from .config import *
from .settings import load_settings, save_settings
from .theme import *
from .widgets import draw_bevel, draw_panel_frame, draw_panel_rivets

# (settings key, label, description)
SETTINGS_ROWS = [
    ("lock_notes", "Lock Notes to Grid", "Snap notes to the grid. Off = free placement"),
    ("lock_playhead", "Lock Playhead to Grid", "Clicking the ruler snaps to the grid"),
    ("follow_playhead", "Follow Playhead", "Scroll along with the playhead"),
    ("custom_sfx", "Custom SFX", "Load a sound file as a new track"),
    ("import_midi", "Import MIDI", "Add the tracks of a .mid file"),
    ("keybinds", "Keybinds", "View and change the shortcuts"),
]

# Rows that are buttons, not on/off switches: key -> (method to run, button text).
ACTION_ROWS = {
    "custom_sfx": ("load_custom_sfx", "Browse..."),
    "import_midi": ("import_midi", "Browse..."),
    "keybinds": ("open_keybinds", "Edit..."),
}

ROW_H = 44


class SettingsMixin:
    show_settings = False

    @property
    def settings(self):
        if not hasattr(self, "_settings"):
            self._settings = load_settings()

        return self._settings

    # ------------------------------------------------------------------
    # Behave like the other modal popups
    # ------------------------------------------------------------------

    def modal_open(self):
        return self.show_settings or super().modal_open()

    # ------------------------------------------------------------------
    # Gear menu: a 4th row "Settings"
    # ------------------------------------------------------------------

    def menu_panel_rect(self):
        rect = super().menu_panel_rect()
        rect.height += DROPDOWN_ROW_H
        return rect

    def _menu_settings_rect(self):
        rect = self.menu_panel_rect()
        return pygame.Rect(rect.x, rect.y + 4 + 3 * DROPDOWN_ROW_H, rect.width, DROPDOWN_ROW_H)

    def draw_menu_dropdown(self):
        super().draw_menu_dropdown()

        if not self.show_menu:
            return

        row = self._menu_settings_rect()

        if self.hover_ok(row, LAYER_MENU):
            pygame.draw.rect(self.screen, DROPDOWN_HOVER, row)

        text = self.font.render("Settings", True, TEXT_COLOR)
        self.screen.blit(text, (row.x + 12, row.y + (row.height - text.get_height()) // 2))

    # ------------------------------------------------------------------
    # Popup geometry
    # ------------------------------------------------------------------

    def _settings_panel_rect(self):
        width = 440
        height = 64 + len(SETTINGS_ROWS) * ROW_H + 16
        return pygame.Rect((self.viewport_w - width) // 2, (self.viewport_h - height) // 2, width, height)

    def _settings_close_rect(self):
        panel = self._settings_panel_rect()
        return pygame.Rect(panel.right - 34, panel.y + 12, 22, 22)

    def _settings_row_rect_at(self, index):
        panel = self._settings_panel_rect()
        return pygame.Rect(panel.x + 12, panel.y + 52 + index * ROW_H, panel.width - 24, ROW_H - 4)

    # ------------------------------------------------------------------
    # Drawing (hooked onto draw_track_settings, which draw() calls last so
    # the popup ends up on top of everything)
    # ------------------------------------------------------------------

    def draw_track_settings(self):
        super().draw_track_settings()
        self.draw_settings_popup()

    def draw_settings_popup(self):
        if not self.show_settings:
            return

        overlay = pygame.Surface((self.viewport_w, self.viewport_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.screen.blit(overlay, (0, 0))

        panel = self._settings_panel_rect()
        draw_panel_frame(self.screen, panel, MODAL_BG, radius=6)
        pygame.draw.rect(self.screen, BRASS_DARK, panel.inflate(-6, -6), 1, border_radius=4)

        title = self.font_title.render("Settings", True, BRASS_LIGHT)
        self.screen.blit(title, (panel.x + 22, panel.y + 16))

        close = self._settings_close_rect()
        draw_bevel(self.screen, close, BTN_COLOR, radius=3)
        x_text = self.font.render("x", True, TEXT_COLOR)
        self.screen.blit(x_text, (close.centerx - x_text.get_width() // 2, close.centery - x_text.get_height() // 2))

        mouse = pygame.mouse.get_pos()

        for index, (key, label, description) in enumerate(SETTINGS_ROWS):
            row = self._settings_row_rect_at(index)

            if row.collidepoint(mouse):
                pygame.draw.rect(self.screen, DROPDOWN_HOVER, row, border_radius=4)

            name = self.font.render(label, True, TEXT_COLOR)
            self.screen.blit(name, (row.x + 10, row.y + 5))

            note = self.font_small.render(description, True, MUTED_TEXT)
            self.screen.blit(note, (row.x + 10, row.y + 5 + name.get_height() + 3))

            # Action rows get a button; the others a brass toggle (a recessed
            # slot with a sliding knob).
            if key in ACTION_ROWS:
                button = pygame.Rect(row.right - 88, row.centery - 11, 76, 22)
                draw_bevel(self.screen, button, FLASH_COLOR if button.collidepoint(mouse) else BTN_COLOR, radius=3)
                caption = self.font_small.render(ACTION_ROWS[key][1], True, TEXT_COLOR)
                self.screen.blit(caption, (button.centerx - caption.get_width() // 2, button.centery - caption.get_height() // 2))
                continue

            enabled = self.settings[key]
            switch = pygame.Rect(row.right - 50, row.centery - 9, 38, 18)
            pygame.draw.rect(self.screen, INPUT_BOX_COLOR, switch, border_radius=9)
            pygame.draw.rect(self.screen, BRASS_DARK, switch, 1, border_radius=9)

            if enabled:
                pygame.draw.rect(self.screen, VERDIGRIS, switch.inflate(-6, -6), border_radius=6)

            knob_x = switch.right - 10 if enabled else switch.x + 10
            pygame.draw.circle(self.screen, BRASS_LIGHT, (knob_x, switch.centery), 7)
            pygame.draw.circle(self.screen, BRASS_DARK, (knob_x, switch.centery), 7, 1)

        saved = self.font_small.render("Changes are saved automatically.", True, MUTED_TEXT)
        self.screen.blit(saved, (panel.x + 22, panel.bottom - 24))

        draw_panel_rivets(self.screen, panel, inset=8)

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_mouse_down(self, pos, button):
        if self.show_settings:
            self._settings_mouse_down(pos, button)
            return

        if self.show_menu and button == 1 and self._menu_settings_rect().collidepoint(pos):
            self.show_menu = False
            self.show_settings = True
            return

        super().handle_mouse_down(pos, button)

    def _settings_mouse_down(self, pos, button):
        if button != 1:
            return

        panel = self._settings_panel_rect()

        if self._settings_close_rect().collidepoint(pos) or not panel.collidepoint(pos):
            self.show_settings = False
            return

        for index, (key, _, _) in enumerate(SETTINGS_ROWS):
            if self._settings_row_rect_at(index).collidepoint(pos):
                if key in ACTION_ROWS:
                    getattr(self, ACTION_ROWS[key][0])()
                else:
                    self.settings[key] = not self.settings[key]
                    save_settings(self.settings)

                return

    def handle_keydown(self, event):
        if self.show_settings:
            if event.key == pygame.K_ESCAPE:
                self.show_settings = False

            return

        super().handle_keydown(event)

    def handle_wheel(self, event):
        if self.show_settings:
            return

        super().handle_wheel(event)
