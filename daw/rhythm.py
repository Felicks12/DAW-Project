"""Rhythm type: pick a note value and click the grid to place it.

A "Note: ..." button sits in the top-left corner of the ruler. Its menu picks
what a click on the grid places:

  Auto          the normal behaviour (nothing changes)
  1/4, 1/8, 1/16 straight notes of that length
  1/4, 1/8, 1/16 triplets (three in the time of two)

With a rhythm selected, a click places a note of that length at the start of
the grid cell you clicked (the cells are as wide as the note, so triplets land
on the triplet grid), and moving / resizing notes snaps to that same grid.
With "Lock Notes to Grid" off, notes are placed freely but still get the
rhythm's length. Triplet notes start between the normal grid lines, which the
free-note playback in free_notes.py already handles.

Place this mixin BEFORE FreeNotesMixin in PianoRollApp's bases.
"""

import math

import pygame

from .config import *
from .theme import *
from .widgets import draw_bevel

# (label, length in steps). One step is a 16th note.
RHYTHMS = [
    ("Auto", None),
    ("1/4", 4.0),
    ("1/8", 2.0),
    ("1/16", 1.0),
    ("1/4 triplet", 8.0 / 3.0),
    ("1/8 triplet", 4.0 / 3.0),
    ("1/16 triplet", 2.0 / 3.0),
]

FREE_STEP = 1.0 / 16.0
ROW_H = 22
EDGE_TOLERANCE = 1e-9


class RhythmMixin:
    rhythm = "Auto"
    show_rhythm_menu = False

    def _rhythm_length(self):
        """Length in steps of the selected rhythm, or None for Auto."""
        for label, length in RHYTHMS:
            if label == self.rhythm:
                return length

        return None

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------

    def rhythm_button_rect(self):
        return pygame.Rect(6, TOP_BAR_H + 3, KEY_AREA_WIDTH - 12, LABEL_H - 6)

    def rhythm_menu_rect(self):
        return pygame.Rect(6, GRID_Y, KEY_AREA_WIDTH - 12, len(RHYTHMS) * ROW_H + 8)

    def _rhythm_row_rect(self, index):
        menu = self.rhythm_menu_rect()
        return pygame.Rect(menu.x + 4, menu.y + 4 + index * ROW_H, menu.width - 8, ROW_H)

    # ------------------------------------------------------------------
    # Behave like the other popup menus
    # ------------------------------------------------------------------

    def popup_open(self):
        return self.show_rhythm_menu or super().popup_open()

    def overlay_layer_rects(self):
        layers = super().overlay_layer_rects()

        if self.show_rhythm_menu:
            layers.append((LAYER_MENU, self.rhythm_menu_rect()))

        return layers

    def close_dropdowns(self):
        self.show_rhythm_menu = False
        super().close_dropdowns()

    # ------------------------------------------------------------------
    # Snap and placement
    # ------------------------------------------------------------------

    def _snap(self):
        length = self._rhythm_length()

        # Unlocked notes stay free; otherwise moving / resizing follows the
        # rhythm's grid.
        if length is None or not self.settings["lock_notes"]:
            return super()._snap()

        return length

    def add_note(self, pitch, step, audition=True):
        length = self._rhythm_length()

        if length is None:
            return super().add_note(pitch, step, audition)

        exact = self.screen_x_to_step(pygame.mouse.get_pos()[0])

        if self.settings["lock_notes"]:
            start = math.floor(exact / length + EDGE_TOLERANCE) * length
        else:
            start = round(exact / FREE_STEP) * FREE_STEP

        start = max(0.0, start)

        if start >= self.total_steps:
            return

        # Drum hits are always one step long; only their position follows the rhythm.
        if getattr(self.track, "is_drum_track", False):
            return super().add_note(pitch, start, audition)

        note_length = min(length, self.total_steps - start)

        for npitch, nstart, nlen in self.get_current_notes():
            if npitch != pitch:
                continue

            if nstart <= start + EDGE_TOLERANCE and start < nstart + nlen - EDGE_TOLERANCE:
                return

            if nstart > start:
                note_length = min(note_length, nstart - start)

        if note_length < FREE_STEP - EDGE_TOLERANCE:
            return

        self.save_undo_state()
        self.get_current_notes().add((pitch, start, note_length))

        if audition:
            self.preview_grid_note(pitch)

    # ------------------------------------------------------------------
    # Drawing (hooked onto draw_measure_labels)
    # ------------------------------------------------------------------

    def draw_measure_labels(self):
        super().draw_measure_labels()

        button = self.rhythm_button_rect()
        mouse = pygame.mouse.get_pos()

        if self.show_rhythm_menu:
            color = BTN_HELP_ACTIVE
        elif button.collidepoint(mouse) and not self.popup_open():
            color = FLASH_COLOR
        else:
            color = BTN_COLOR

        draw_bevel(self.screen, button, color, radius=3)

        text = self.font_small.render(f"Note: {self.rhythm}", True, TEXT_COLOR)
        self.screen.blit(text, (button.x + 8, button.centery - text.get_height() // 2))

        arrow_x = button.right - 12
        arrow = [(arrow_x - 3, button.centery - 2), (arrow_x + 3, button.centery - 2), (arrow_x, button.centery + 2)]
        pygame.draw.polygon(self.screen, BRASS_LIGHT, arrow)

        if self.show_rhythm_menu:
            self._draw_rhythm_menu()

    def _draw_rhythm_menu(self):
        menu = self.rhythm_menu_rect()
        mouse = pygame.mouse.get_pos()

        pygame.draw.rect(self.screen, DROPDOWN_BG, menu, border_radius=4)
        pygame.draw.rect(self.screen, DROPDOWN_BORDER, menu, 1, border_radius=4)

        for index, (label, _) in enumerate(RHYTHMS):
            row = self._rhythm_row_rect(index)

            if label == self.rhythm:
                pygame.draw.rect(self.screen, DROPDOWN_SELECTED, row)
            elif row.collidepoint(mouse):
                pygame.draw.rect(self.screen, DROPDOWN_HOVER, row)

            text = self.font_small.render(label, True, TEXT_COLOR)
            self.screen.blit(text, (row.x + 8, row.centery - text.get_height() // 2))

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_mouse_down(self, pos, button):
        if self.show_rhythm_menu:
            self._rhythm_menu_click(pos, button)
            return

        if button == 1 and not self.popup_open() and self.rhythm_button_rect().collidepoint(pos):
            self.close_dropdowns()
            self.show_menu = False
            self.show_rhythm_menu = True
            return

        super().handle_mouse_down(pos, button)

    def _rhythm_menu_click(self, pos, button):
        if button == 1:
            for index, (label, _) in enumerate(RHYTHMS):
                if self._rhythm_row_rect(index).collidepoint(pos):
                    self.rhythm = label
                    self.show_rhythm_menu = False
                    self.set_status("Click places normal notes" if label == "Auto" else f"Click places {label} notes")
                    return

        # Anything else (including the button itself) just closes the menu.
        self.show_rhythm_menu = False

    def handle_keydown(self, event):
        if self.show_rhythm_menu and event.key == pygame.K_ESCAPE:
            self.show_rhythm_menu = False
            return

        super().handle_keydown(event)

    def update_cursor(self):
        mouse = pygame.mouse.get_pos()

        if self.show_rhythm_menu:
            hot = any(self._rhythm_row_rect(i).collidepoint(mouse) for i in range(len(RHYTHMS)))
        else:
            hot = not self.popup_open() and self.rhythm_button_rect().collidepoint(mouse)

        if hot or self.show_rhythm_menu:
            state, shape = ("hand", pygame.SYSTEM_CURSOR_HAND) if hot else ("arrow", pygame.SYSTEM_CURSOR_ARROW)

            if self.cursor_state != state:
                self.cursor_state = state
                pygame.mouse.set_cursor(shape)

            return

        super().update_cursor()
