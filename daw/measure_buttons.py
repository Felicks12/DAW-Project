"""Measure button at the end of the last measure.

One small button, vertically centered on the grid, just past the last
measure (scroll right to reach it, or use the scroll bar). It opens a menu
where you pick a number (type it, or use - / +, like the tempo box) and press
Add or Remove to add or remove that many measures from the current total.

Removing is refused while any of the measures it would remove still contain
notes, so nothing is ever deleted by accident.
"""

import pygame

from .config import *
from .hscroll import HScrollMixin
from .theme import *
from .widgets import draw_bevel, draw_riveted_panel

BUTTON_W = 24
BUTTON_H = 52
MENU_W = 232
MENU_H = 156
MAX_AMOUNT = MAX_MEASURES - MIN_MEASURES
REMOVE_COLOR = (140, 66, 50)


class MeasureButtonsMixin(HScrollMixin):
    show_measure_menu = False
    measure_amount = 1
    measure_editing = False
    measure_input = ""

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------

    def measure_button_rect(self):
        x = int(self.step_to_screen_x(self.total_steps)) + 8
        y = GRID_Y + (self.viewport_h - GRID_Y - BUTTON_H) // 2
        return pygame.Rect(x, y, BUTTON_W, BUTTON_H)

    def measure_button_visible(self):
        rect = self.measure_button_rect()
        return rect.x >= KEY_AREA_WIDTH and rect.right <= self.viewport_w

    def measure_menu_rect(self):
        button = self.measure_button_rect()
        x = max(KEY_AREA_WIDTH + 4, button.x - MENU_W - 6)
        y = button.centery - MENU_H // 2
        y = max(GRID_Y + 4, min(y, self.viewport_h - MENU_H - 4))
        return pygame.Rect(x, y, MENU_W, MENU_H)

    def measure_menu_rects(self):
        menu = self.measure_menu_rect()
        half = (menu.width - 44) // 2

        return {
            "minus": pygame.Rect(menu.x + 16, menu.y + 58, 30, 28),
            "box": pygame.Rect(menu.x + 52, menu.y + 58, menu.width - 104, 28),
            "plus": pygame.Rect(menu.right - 46, menu.y + 58, 30, 28),
            "add": pygame.Rect(menu.x + 16, menu.y + 100, half, 30),
            "remove": pygame.Rect(menu.x + 28 + half, menu.y + 100, half, 30),
        }

    # ------------------------------------------------------------------
    # Behave like the other popup menus
    # ------------------------------------------------------------------

    def popup_open(self):
        return self.show_measure_menu or super().popup_open()

    def overlay_layer_rects(self):
        layers = super().overlay_layer_rects()

        if self.show_measure_menu:
            layers.append((LAYER_MENU, self.measure_menu_rect()))

        return layers

    def close_dropdowns(self):
        self.show_measure_menu = False
        self.measure_editing = False
        super().close_dropdowns()

    # ------------------------------------------------------------------
    # Add / remove
    # ------------------------------------------------------------------

    def _commit_measure_input(self):
        if self.measure_editing:
            try:
                value = int(self.measure_input)
            except ValueError:
                value = self.measure_amount

            self.measure_amount = max(1, min(MAX_AMOUNT, value))
            self.measure_editing = False

    def add_measures(self, count):
        added = min(count, MAX_MEASURES - self.num_measures)

        if added <= 0:
            self.set_status(f"Already at the maximum of {MAX_MEASURES} measures")
            return

        self.num_measures += added
        self.set_status(f"Added {added} - now {self.num_measures} measures")

    def remove_measures(self, count):
        target = max(MIN_MEASURES, self.num_measures - count)
        removed = self.num_measures - target

        if removed <= 0:
            self.set_status("At least one measure is required")
            return

        new_total = target * STEPS_PER_MEASURE

        for track in self.tracks:
            if getattr(track, "is_drum_track", False):
                groups = list(track.parts.values())
            else:
                groups = [track.notes]

            for notes in groups:
                if any(note[1] >= new_total for note in notes):
                    self.set_status(f"Measures after {target} still have notes - clear them first")
                    return

        self.num_measures = target
        self.playhead_step = min(self.playhead_step, float(self.total_steps))
        self.scroll_x = min(self.scroll_x, self.max_scroll_x)
        self.set_status(f"Removed {removed} - now {self.num_measures} measures")

    # ------------------------------------------------------------------
    # Drawing (hooked onto draw_measure_labels, which draw() calls after the
    # grid so the button and menu end up above the notes)
    # ------------------------------------------------------------------

    def draw_measure_labels(self):
        super().draw_measure_labels()

        if not self.measure_button_visible():
            return

        mouse = pygame.mouse.get_pos()
        rect = self.measure_button_rect()

        if self.show_measure_menu:
            color = BTN_HELP_ACTIVE
        elif rect.collidepoint(mouse) and not self.popup_open():
            color = FLASH_COLOR
        else:
            color = BTN_COLOR

        draw_bevel(self.screen, rect, color)

        # Icon: a plus above a minus (add / remove measures)
        cx = rect.centerx
        pygame.draw.line(self.screen, TEXT_COLOR, (cx - 5, rect.y + 17), (cx + 5, rect.y + 17), 2)
        pygame.draw.line(self.screen, TEXT_COLOR, (cx, rect.y + 12), (cx, rect.y + 22), 2)
        pygame.draw.line(self.screen, TEXT_COLOR, (cx - 5, rect.y + 34), (cx + 5, rect.y + 34), 2)

        if self.show_measure_menu:
            self.draw_measure_menu()

    def draw_measure_menu(self):
        menu = self.measure_menu_rect()
        rects = self.measure_menu_rects()
        mouse = pygame.mouse.get_pos()

        draw_riveted_panel(self.screen, menu, DROPDOWN_BG)

        title = self.font.render("MEASURES", True, BRASS_LIGHT)
        self.screen.blit(title, (menu.x + 18, menu.y + 14))
        count = self.font_small.render(f"now {self.num_measures}", True, MUTED_TEXT)
        self.screen.blit(count, (menu.right - 18 - count.get_width(), menu.y + 17))
        pygame.draw.line(self.screen, BRASS_DARK, (menu.x + 16, menu.y + 34), (menu.right - 16, menu.y + 34))

        label = self.font_small.render("AMOUNT", True, MUTED_TEXT)
        self.screen.blit(label, (menu.x + 18, menu.y + 41))

        # - [ number ] +  (same idea as the tempo box)
        for name, sign in (("minus", "-"), ("plus", "+")):
            rect = rects[name]
            draw_bevel(self.screen, rect, FLASH_COLOR if rect.collidepoint(mouse) else BTN_COLOR, radius=3)
            cx, cy = rect.center
            pygame.draw.line(self.screen, TEXT_COLOR, (cx - 5, cy), (cx + 5, cy), 2)

            if sign == "+":
                pygame.draw.line(self.screen, TEXT_COLOR, (cx, cy - 5), (cx, cy + 5), 2)

        box = rects["box"]
        pygame.draw.rect(self.screen, INPUT_BOX_EDITING if self.measure_editing else INPUT_BOX_COLOR, box, border_radius=4)
        pygame.draw.rect(self.screen, BRASS_DARK, box, 1, border_radius=4)

        text = self.measure_input if self.measure_editing else str(self.measure_amount)
        number = self.font_title.render(text, True, BRASS_LIGHT)
        self.screen.blit(number, (box.centerx - number.get_width() // 2, box.centery - number.get_height() // 2))

        if self.measure_editing and (pygame.time.get_ticks() // 500) % 2 == 0:
            caret_x = box.centerx + number.get_width() // 2 + 2
            pygame.draw.line(self.screen, TEXT_COLOR, (caret_x, box.y + 6), (caret_x, box.bottom - 6), 2)

        # Add / Remove
        can_add = self.num_measures < MAX_MEASURES
        can_remove = self.num_measures > MIN_MEASURES

        for name, word, color, enabled in (
                ("add", "Add", ADD_BUTTON_COLOR, can_add),
                ("remove", "Remove", REMOVE_COLOR, can_remove),
        ):
            rect = rects[name]
            shade = BTN_DISABLED if not enabled else (FLASH_COLOR if rect.collidepoint(mouse) else color)
            draw_bevel(self.screen, rect, shade, radius=4)
            caption = self.font.render(word, True, TEXT_COLOR if enabled else BTN_DISABLED_TEXT)
            self.screen.blit(caption, (rect.centerx - caption.get_width() // 2, rect.centery - caption.get_height() // 2))

        hint = self.font_small.render("Remove needs empty measures", True, MUTED_TEXT)
        self.screen.blit(hint, (menu.x + 18, menu.bottom - 20))

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_mouse_down(self, pos, button):
        if self.show_measure_menu:
            self._measure_menu_click(pos, button)
            return

        if (
                button == 1
                and not self.popup_open()
                and self.measure_button_visible()
                and self.measure_button_rect().collidepoint(pos)
        ):
            self.close_dropdowns()
            self.show_menu = False
            self.show_measure_menu = True
            return

        super().handle_mouse_down(pos, button)

    def _measure_menu_click(self, pos, button):
        menu = self.measure_menu_rect()

        # A click outside the menu (or on the button again) closes it.
        if button != 1 or not menu.collidepoint(pos) or self.measure_button_rect().collidepoint(pos):
            self._commit_measure_input()
            self.show_measure_menu = False
            return

        rects = self.measure_menu_rects()

        if rects["box"].collidepoint(pos):
            if not self.measure_editing:
                self.measure_editing = True
                self.measure_input = str(self.measure_amount)

            return

        # Any other click first applies what was typed in the box.
        self._commit_measure_input()

        if rects["minus"].collidepoint(pos):
            self.measure_amount = max(1, self.measure_amount - 1)
        elif rects["plus"].collidepoint(pos):
            self.measure_amount = min(MAX_AMOUNT, self.measure_amount + 1)
        elif rects["add"].collidepoint(pos):
            self.add_measures(self.measure_amount)
        elif rects["remove"].collidepoint(pos):
            self.remove_measures(self.measure_amount)

    def handle_keydown(self, event):
        if self.show_measure_menu:
            key = event.key

            if self.measure_editing:
                if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._commit_measure_input()
                elif key == pygame.K_ESCAPE:
                    self.measure_editing = False
                elif key == pygame.K_BACKSPACE:
                    self.measure_input = self.measure_input[:-1]
                elif event.unicode.isdigit() and len(self.measure_input) < 3:
                    self.measure_input += event.unicode

                return

            if key == pygame.K_ESCAPE:
                self.show_measure_menu = False
                return

        super().handle_keydown(event)
