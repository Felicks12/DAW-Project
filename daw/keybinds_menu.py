"""Keybinds window (Settings > Keybinds > Edit...) and shortcut lookup.

Click a shortcut, then press the new keys. Esc cancels, Backspace puts the
default back. The fixed shortcuts (Space, Ctrl+Z, ...) are shown but can't be
changed. Bindings are saved to ~/.cs_sound_keybinds.json, and the Help window
is rebuilt from them whenever they change.

Place this mixin right after SettingsMixin in PianoRollApp's bases.
"""

import pygame

from .config import *
from .keybinds import (
    ACTION_LABELS,
    DEFAULT_BINDINGS,
    EDITABLE_ACTIONS,
    FIXED_SHORTCUTS,
    RESERVED,
    build_help_lines,
    load_keybinds,
    save_keybinds,
)
from .theme import *
from .widgets import draw_bevel, draw_panel_frame, draw_panel_rivets

ROW_H = 24
PANEL_W = 500

MODIFIER_KEYS = {
    pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LCTRL, pygame.K_RCTRL,
    pygame.K_LALT, pygame.K_RALT, pygame.K_LMETA, pygame.K_RMETA,
    pygame.K_LSUPER, pygame.K_RSUPER, pygame.K_CAPSLOCK, pygame.K_NUMLOCK,
}


class KeybindsMixin:
    show_keybinds = False
    keybind_listening = None        # action id waiting for a key press
    keybind_scroll = 0
    keybind_message = ""

    @property
    def keybinds(self):
        if not hasattr(self, "_keybinds"):
            self._keybinds = load_keybinds()

        return self._keybinds

    def build_toolbar(self):
        super().build_toolbar()
        self._refresh_help()

    def _refresh_help(self):
        # HELP_LINES is shared with drawing.py, so change it in place.
        HELP_LINES[:] = build_help_lines(self.keybinds)

    def modal_open(self):
        return self.show_keybinds or super().modal_open()

    def open_keybinds(self):
        self.show_settings = False
        self.show_keybinds = True
        self.keybind_listening = None
        self.keybind_scroll = 0
        self.keybind_message = ""

    # ------------------------------------------------------------------
    # Looking shortcuts up (used by note_shortcuts.py)
    # ------------------------------------------------------------------

    def combo_for(self, event):
        """"Ctrl+Alt+Shift+Key" text for a key press, or None."""
        name = pygame.key.name(event.key)

        if not name:
            return None

        mods = pygame.key.get_mods()
        parts = []

        if mods & pygame.KMOD_CTRL:
            parts.append("Ctrl")

        if mods & pygame.KMOD_ALT:
            parts.append("Alt")

        if mods & pygame.KMOD_SHIFT:
            parts.append("Shift")

        parts.append(name.upper() if len(name) == 1 else name.title())
        return "+".join(parts)

    def action_for(self, event):
        combo = self.combo_for(event)

        for action, bound in self.keybinds.items():
            if bound == combo:
                return action

        return None

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------

    def _keybind_rows(self):
        rows = [("header", "Note shortcuts - click one, then press the new keys", None)]

        for action, label, _ in EDITABLE_ACTIONS:
            rows.append(("action", label, action))

        rows.append(("header", "Fixed shortcuts", None))

        for label, combo in FIXED_SHORTCUTS:
            rows.append(("fixed", label, combo))

        return rows

    def _keybinds_panel_rect(self):
        height = min(self.viewport_h - 30, 48 + len(self._keybind_rows()) * ROW_H + 62)
        return pygame.Rect((self.viewport_w - PANEL_W) // 2, (self.viewport_h - height) // 2, PANEL_W, height)

    def _keybinds_close_rect(self):
        panel = self._keybinds_panel_rect()
        return pygame.Rect(panel.right - 34, panel.y + 12, 22, 22)

    def _keybinds_list_rect(self):
        panel = self._keybinds_panel_rect()
        return pygame.Rect(panel.x + 14, panel.y + 44, panel.width - 28, panel.height - 44 - 58)

    def _keybinds_buttons(self):
        panel = self._keybinds_panel_rect()
        return {
            "reset": pygame.Rect(panel.x + 20, panel.bottom - 42, 120, 26),
            "done": pygame.Rect(panel.right - 20 - 90, panel.bottom - 42, 90, 26),
        }

    def _keybind_max_scroll(self):
        return max(0, len(self._keybind_rows()) * ROW_H - self._keybinds_list_rect().height)

    def _keybind_row_rect(self, index):
        listing = self._keybinds_list_rect()
        return pygame.Rect(listing.x, listing.y + index * ROW_H - self.keybind_scroll, listing.width, ROW_H)

    @staticmethod
    def _keybind_chip_rect(row):
        return pygame.Rect(row.right - 156, row.y + 2, 150, ROW_H - 4)

    # ------------------------------------------------------------------
    # Drawing (hooked onto draw_track_settings, which draw() calls last)
    # ------------------------------------------------------------------

    def draw_track_settings(self):
        super().draw_track_settings()
        self.draw_keybinds_popup()

    def draw_keybinds_popup(self):
        if not self.show_keybinds:
            return

        overlay = pygame.Surface((self.viewport_w, self.viewport_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))

        panel = self._keybinds_panel_rect()
        draw_panel_frame(self.screen, panel, MODAL_BG, radius=6)
        pygame.draw.rect(self.screen, BRASS_DARK, panel.inflate(-6, -6), 1, border_radius=4)

        title = self.font_title.render("Keybinds", True, BRASS_LIGHT)
        self.screen.blit(title, (panel.x + 22, panel.y + 16))

        close = self._keybinds_close_rect()
        draw_bevel(self.screen, close, BTN_COLOR, radius=3)
        x_text = self.font.render("x", True, TEXT_COLOR)
        self.screen.blit(x_text, (close.centerx - x_text.get_width() // 2, close.centery - x_text.get_height() // 2))

        mouse = pygame.mouse.get_pos()
        listing = self._keybinds_list_rect()
        clip = self.screen.get_clip()
        self.screen.set_clip(listing)

        for index, (kind, label, value) in enumerate(self._keybind_rows()):
            row = self._keybind_row_rect(index)

            if row.bottom < listing.top or row.top > listing.bottom:
                continue

            if kind == "header":
                text = self.font_small.render(label.upper(), True, BRASS_LIGHT)
                self.screen.blit(text, (row.x + 6, row.centery - text.get_height() // 2))
                pygame.draw.line(self.screen, BRASS_DARK, (row.x + 4, row.bottom - 2), (row.right - 4, row.bottom - 2))
                continue

            editable = kind == "action"

            if editable and row.collidepoint(mouse):
                pygame.draw.rect(self.screen, DROPDOWN_HOVER, row, border_radius=3)

            name = self.font.render(label, True, TEXT_COLOR if editable else MUTED_TEXT)
            self.screen.blit(name, (row.x + 8, row.centery - name.get_height() // 2))

            chip = self._keybind_chip_rect(row)
            listening = editable and self.keybind_listening == value
            combo = self.keybinds[value] if editable else value

            if listening:
                draw_bevel(self.screen, chip, FLASH_COLOR, radius=3)
                caption = self.font_small.render("Press the keys...", True, (30, 20, 14))
            else:
                draw_bevel(self.screen, chip, BTN_COLOR if editable else BTN_DISABLED, radius=3)
                caption = self.font_small.render(combo, True, BRASS_LIGHT if editable else BTN_DISABLED_TEXT)

            self.screen.blit(caption, (chip.centerx - caption.get_width() // 2, chip.centery - caption.get_height() // 2))

        self.screen.set_clip(clip)

        # Scroll bar (only when the list is taller than the window)
        max_scroll = self._keybind_max_scroll()

        if max_scroll > 0:
            track = pygame.Rect(listing.right - 4, listing.y, 4, listing.height)
            pygame.draw.rect(self.screen, SLIDER_TRACK_COLOR, track, border_radius=2)
            thumb_h = max(20, int(track.height * listing.height / (listing.height + max_scroll)))
            thumb_y = track.y + int((track.height - thumb_h) * self.keybind_scroll / max_scroll)
            pygame.draw.rect(self.screen, BRASS_DARK, (track.x, thumb_y, 4, thumb_h), border_radius=2)

        # Footer
        buttons = self._keybinds_buttons()

        for name, caption in (("reset", "Reset all"), ("done", "Done")):
            rect = buttons[name]
            draw_bevel(self.screen, rect, FLASH_COLOR if rect.collidepoint(mouse) else BTN_COLOR, radius=3)
            text = self.font.render(caption, True, TEXT_COLOR)
            self.screen.blit(text, (rect.centerx - text.get_width() // 2, rect.centery - text.get_height() // 2))

        if self.keybind_message:
            message = self.font_small.render(self.keybind_message, True, MUTED_TEXT)
            self.screen.blit(message, (buttons["reset"].right + 14, buttons["reset"].centery - message.get_height() // 2))

        draw_panel_rivets(self.screen, panel, inset=8)

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_mouse_down(self, pos, button):
        if self.show_keybinds:
            self._keybinds_click(pos, button)
            return

        super().handle_mouse_down(pos, button)

    def _keybinds_click(self, pos, button):
        if button != 1:
            return

        panel = self._keybinds_panel_rect()
        buttons = self._keybinds_buttons()

        if self._keybinds_close_rect().collidepoint(pos) or buttons["done"].collidepoint(pos) or not panel.collidepoint(pos):
            self.show_keybinds = False
            self.keybind_listening = None
            return

        if buttons["reset"].collidepoint(pos):
            self.keybinds.clear()
            self.keybinds.update(DEFAULT_BINDINGS)
            save_keybinds(self.keybinds)
            self._refresh_help()
            self.keybind_listening = None
            self.keybind_message = "Everything is back to the defaults"
            return

        listing = self._keybinds_list_rect()

        if not listing.collidepoint(pos):
            return

        for index, (kind, _, value) in enumerate(self._keybind_rows()):
            if kind == "action" and self._keybind_row_rect(index).collidepoint(pos):
                self.keybind_listening = None if self.keybind_listening == value else value
                self.keybind_message = ""
                return

    def handle_keydown(self, event):
        if self.show_keybinds:
            self._keybinds_key(event)
            return

        super().handle_keydown(event)

    def _keybinds_key(self, event):
        key = event.key
        action = self.keybind_listening

        if action is None:
            if key == pygame.K_ESCAPE:
                self.show_keybinds = False

            return

        if key == pygame.K_ESCAPE:
            self.keybind_listening = None
            return

        if key == pygame.K_BACKSPACE:
            self._set_binding(action, DEFAULT_BINDINGS[action], "Back to the default")
            return

        if key in MODIFIER_KEYS:
            return

        combo = self.combo_for(event)

        if combo is None:
            return

        if combo in RESERVED:
            self.keybind_message = f"{combo} is reserved"
            return

        for other, bound in self.keybinds.items():
            if other != action and bound == combo:
                self.keybind_message = f"{combo} is already used by {ACTION_LABELS[other]}"
                return

        self._set_binding(action, combo, f"{ACTION_LABELS[action]}: {combo}")

    def _set_binding(self, action, combo, message):
        self.keybinds[action] = combo
        save_keybinds(self.keybinds)
        self._refresh_help()
        self.keybind_listening = None
        self.keybind_message = message

    def handle_wheel(self, event):
        if self.show_keybinds:
            scroll = self.keybind_scroll - event.y * ROW_H * 2
            self.keybind_scroll = max(0, min(scroll, self._keybind_max_scroll()))
            return

        super().handle_wheel(event)

    def update_cursor(self):
        if self.show_keybinds:
            mouse = pygame.mouse.get_pos()
            buttons = self._keybinds_buttons()
            listing = self._keybinds_list_rect()

            hot = (
                self._keybinds_close_rect().collidepoint(mouse)
                or buttons["reset"].collidepoint(mouse)
                or buttons["done"].collidepoint(mouse)
                or (
                    listing.collidepoint(mouse)
                    and any(
                        kind == "action" and self._keybind_row_rect(i).collidepoint(mouse)
                        for i, (kind, _, _) in enumerate(self._keybind_rows())
                    )
                )
            )
            state, shape = ("hand", pygame.SYSTEM_CURSOR_HAND) if hot else ("arrow", pygame.SYSTEM_CURSOR_ARROW)

            if self.cursor_state != state:
                self.cursor_state = state
                pygame.mouse.set_cursor(shape)

            return

        super().update_cursor()
