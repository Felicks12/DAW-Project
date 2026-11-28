"""Effects side panel (left side) that pushes the piano roll aside.

How it works without touching the rest of the UI code:

* `screen` becomes a property. With the panel closed it is the window; with
  the panel open it is a SUBSURFACE of the window to the right of the panel.
  Every existing draw / layout routine keeps drawing to "self.screen" in
  content coordinates, and viewport_w shrinks automatically, so the toolbar,
  grid, dropdowns and popups all move over by themselves.
* Mouse input is translated the same way: events are shifted by fx_offset()
  before they reach the other mixins, and pygame.mouse.get_pos is wrapped so
  hover / cursor code also sees content coordinates.
* The panel itself is drawn straight onto the window and handles its own
  clicks in window coordinates.

This mixin must be the FIRST base of PianoRollApp.

Current scope: per-track effect list (enable, reorder, remove, add) and the
selected effect's parameter sliders. The effect browser, automation and the
node editor come later.
"""

import pygame

from .config import *
from .drum_panel import _fit_text
from .effects import EFFECT_TYPES, add_effect, create_effect, move_effect, remove_effect
from .theme import *
from .widgets import Button

HANDLE_W = 6            # draggable strip between the panel and the piano roll
MIN_PANEL_W = 200
MAX_PANEL_FRACTION = 0.6
HEADER_H = 34
ROW_H = 30
PAD = 10


def _window_mouse():
    """Mouse position in WINDOW coordinates (pygame.mouse.get_pos is wrapped)."""
    getter = getattr(pygame.mouse, "_fx_real", None) or pygame.mouse.get_pos
    return getter()


class SidePanelMixin:
    # ------------------------------------------------------------------
    # Geometry / screen redirect
    # ------------------------------------------------------------------

    def fx_offset(self):
        """Width taken by the panel + resize handle (0 when closed)."""
        if not getattr(self, "fx_panel_open", False):
            return 0

        offset = int(self.fx_panel_w) + HANDLE_W
        window = getattr(self, "_window", None)

        if window is not None:
            offset = min(offset, window.get_width() - 50)

        return max(0, offset)

    @property
    def screen(self):
        window = self._window
        offset = self.fx_offset()

        if offset <= 0:
            return window

        width, height = window.get_size()
        key = (width, height, offset)

        if getattr(self, "_sub_key", None) != key:
            self._sub = window.subsurface(pygame.Rect(offset, 0, width - offset, height))
            self._sub_key = key

        return self._sub

    @screen.setter
    def screen(self, value):
        self._window = value
        self._sub_key = None

    def _install_mouse_offset(self):
        if getattr(pygame.mouse, "_fx_real", None) is not None:
            return

        real = pygame.mouse.get_pos
        app = self

        def get_pos():
            x, y = real()
            return (x - app.fx_offset(), y)

        pygame.mouse._fx_real = real
        pygame.mouse.get_pos = get_pos

    def toggle_fx_panel(self):
        self.fx_panel_open = not self.fx_panel_open
        self.fx_resizing = False
        self.fx_drag_param = None
        self.fx_add_open = False

        if self.fx_panel_open:
            self._set_panel_width(self.fx_panel_w)

    def _set_panel_width(self, width):
        limit = int(self._window.get_width() * MAX_PANEL_FRACTION)
        self.fx_panel_w = max(MIN_PANEL_W, min(int(width), limit))

    def _fx_selected_index(self):
        selected = self.fx_selected
        return selected if 0 <= selected < len(self.track.effects) else -1

    def _fx_layout(self):
        """Rects for everything in the panel (window coordinates)."""
        panel_w = self.fx_offset() - HANDLE_W
        effects = self.track.effects

        layout = {
            "close": pygame.Rect(panel_w - 28, 8, 20, 20),
            "rows": [],
            "add_rows": [],
            "sliders": [],
        }

        y = HEADER_H

        for _ in effects:
            rect = pygame.Rect(PAD, y, panel_w - 2 * PAD, ROW_H - 4)
            size = 20
            right = rect.right - 4
            top = rect.y + 4
            height = rect.height - 8

            layout["rows"].append({
                "rect": rect,
                "check": pygame.Rect(rect.x + 4, rect.y + (rect.height - 16) // 2, 16, 16),
                "del": pygame.Rect(right - size, top, size, height),
                "down": pygame.Rect(right - 2 * size - 2, top, size, height),
                "up": pygame.Rect(right - 3 * size - 4, top, size, height),
            })
            y += ROW_H

        if not effects:
            y += 24

        layout["add"] = pygame.Rect(PAD, y + 4, panel_w - 2 * PAD, 26)
        y += 36

        if self.fx_add_open:
            for name in EFFECT_TYPES:
                layout["add_rows"].append((name, pygame.Rect(PAD + 6, y, panel_w - 2 * PAD - 12, 24)))
                y += 26

            y += 4

        layout["params_y"] = y + 8
        selected = self._fx_selected_index()

        if selected >= 0:
            slider_y = layout["params_y"] + 26

            for name in effects[selected].PARAMS:
                layout["sliders"].append((name, pygame.Rect(PAD + 2, slider_y + 18, panel_w - 2 * PAD - 4, 8)))
                slider_y += 44

        return layout

    # ------------------------------------------------------------------
    # Toolbar button
    # ------------------------------------------------------------------

    def build_toolbar(self):
        super().build_toolbar()

        view = self.btn_view_all.rect
        self.btn_effects = Button((view.right + 6, view.y, 74, view.height), "Effects")

        self._install_mouse_offset()

    def draw_toolbar(self):
        super().draw_toolbar()
        self.btn_effects.draw(self.screen, self.font, active=self.fx_panel_open, active_color=BTN_HELP_ACTIVE)

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw(self):
        # The panel is drawn first, straight onto the window; the normal draw
        # then fills the content subsurface and flips the display.
        if self.fx_panel_open:
            self.draw_fx_panel()

        super().draw()

    def draw_fx_panel(self):
        window = self._window
        offset = self.fx_offset()
        panel_w = offset - HANDLE_W
        height = window.get_height()
        mouse = _window_mouse()
        track = self.track
        effects = track.effects
        layout = self._fx_layout()
        selected = self._fx_selected_index()

        pygame.draw.rect(window, DRUM_PANEL_BG, (0, 0, panel_w, height))

        over_handle = self.fx_resizing or (panel_w <= mouse[0] < offset)
        handle_color = (80, 80, 92) if over_handle else (45, 45, 52)
        pygame.draw.rect(window, handle_color, (panel_w, 0, HANDLE_W, height))

        clip = window.get_clip()
        window.set_clip(pygame.Rect(0, 0, panel_w, height))

        # Header
        title = self.font_title.render("Effects", True, TEXT_COLOR)
        window.blit(title, (PAD, 8))
        track_name = _fit_text(self.font_small, str(track.name), max(20, panel_w - 130))
        name_text = self.font_small.render(track_name, True, MUTED_TEXT)
        window.blit(name_text, (PAD + title.get_width() + 8, 12))

        close = layout["close"]
        pygame.draw.rect(window, BTN_COLOR, close, border_radius=4)
        x_text = self.font.render("x", True, TEXT_COLOR)
        window.blit(x_text, (close.centerx - x_text.get_width() // 2, close.centery - x_text.get_height() // 2))

        # Effect list
        if not effects:
            hint = self.font_small.render("No effects on this track yet.", True, MUTED_TEXT)
            window.blit(hint, (PAD + 2, HEADER_H + 6))

        for index, (effect, row) in enumerate(zip(effects, layout["rows"])):
            rect = row["rect"]

            if index == selected:
                background = DROPDOWN_SELECTED
            elif rect.collidepoint(mouse):
                background = DROPDOWN_HOVER
            else:
                background = DRUM_ITEM_BG

            pygame.draw.rect(window, background, rect, border_radius=4)

            check = row["check"]
            pygame.draw.rect(window, (10, 10, 10), check, 1, border_radius=3)

            if effect.enabled:
                pygame.draw.rect(window, METER_OK_COLOR, check.inflate(-6, -6), border_radius=2)

            label_width = row["up"].x - check.right - 14
            label_text = _fit_text(self.font, effect.type_name, max(10, label_width))
            label = self.font.render(label_text, True, TEXT_COLOR if effect.enabled else MUTED_TEXT)
            window.blit(label, (check.right + 8, rect.y + (rect.height - label.get_height()) // 2))

            for key, symbol in (("up", "^"), ("down", "v"), ("del", "x")):
                button = row[key]
                pygame.draw.rect(window, BTN_COLOR, button, border_radius=3)
                glyph = self.font_small.render(symbol, True, TEXT_COLOR)
                window.blit(glyph, (button.centerx - glyph.get_width() // 2, button.centery - glyph.get_height() // 2))

        # Add button + type list
        add = layout["add"]
        pygame.draw.rect(window, FLASH_COLOR if self.fx_add_open else ADD_BUTTON_COLOR, add, border_radius=4)
        add_text = self.font.render("+ Add effect", True, TEXT_COLOR)
        window.blit(add_text, (add.centerx - add_text.get_width() // 2, add.centery - add_text.get_height() // 2))

        for name, rect in layout["add_rows"]:
            pygame.draw.rect(window, DROPDOWN_HOVER if rect.collidepoint(mouse) else DROPDOWN_BG, rect, border_radius=3)
            text = self.font.render(name, True, TEXT_COLOR)
            window.blit(text, (rect.x + 8, rect.y + (rect.height - text.get_height()) // 2))

        # Parameters of the selected effect
        params_y = layout["params_y"]

        if selected >= 0:
            effect = effects[selected]
            head = self.font.render(effect.type_name, True, TEXT_COLOR)
            window.blit(head, (PAD + 2, params_y))

            for name, rect in layout["sliders"]:
                _, low, high = effect.PARAMS[name]
                value = effect.params[name]
                fraction = (value - low) / (high - low) if high > low else 0.0

                name_text = self.font_small.render(name, True, MUTED_TEXT)
                value_text = self.font_small.render(f"{value:.2f}", True, TEXT_COLOR)
                window.blit(name_text, (rect.x, rect.y - 16))
                window.blit(value_text, (rect.right - value_text.get_width(), rect.y - 16))

                pygame.draw.rect(window, SLIDER_TRACK_COLOR, rect, border_radius=4)
                fill = pygame.Rect(rect.x, rect.y, int(rect.width * fraction), rect.height)
                pygame.draw.rect(window, (90, 160, 220), fill, border_radius=4)
                pygame.draw.circle(window, TEXT_COLOR, (rect.x + int(rect.width * fraction), rect.centery), 6)
        elif effects:
            hint = self.font_small.render("Select an effect to edit it.", True, MUTED_TEXT)
            window.blit(hint, (PAD + 2, params_y))

        window.set_clip(clip)

    # ------------------------------------------------------------------
    # Panel input (window coordinates)
    # ------------------------------------------------------------------

    def _update_param_from_mouse(self, pos):
        drag = self.fx_drag_param

        if drag is None:
            return

        effect, name = drag
        rect = dict(self._fx_layout()["sliders"]).get(name)

        if rect is None or effect not in self.track.effects:
            self.fx_drag_param = None
            return

        _, low, high = effect.PARAMS[name]
        fraction = max(0.0, min(1.0, (pos[0] - rect.x) / max(1, rect.width)))
        effect.set_param(name, low + fraction * (high - low))

    def _panel_mouse_down(self, pos, button):
        """True if the click belongs to the panel or its resize handle."""
        offset = self.fx_offset()

        if pos[0] >= offset:
            return False

        # Popups (naming / settings / help) dim only the piano roll side; the
        # panel just ignores clicks while one is open.
        if self.modal_open():
            return True

        panel_w = offset - HANDLE_W

        if pos[0] >= panel_w:
            if button == 1:
                self.fx_resizing = True
            return True

        if button != 1:
            return True

        track = self.track
        effects = track.effects
        layout = self._fx_layout()

        if layout["close"].collidepoint(pos):
            self.toggle_fx_panel()
            return True

        if self.fx_add_open:
            for name, rect in layout["add_rows"]:
                if rect.collidepoint(pos):
                    add_effect(track, create_effect(name))
                    self.fx_selected = len(track.effects) - 1
                    self.fx_add_open = False
                    return True

        if layout["add"].collidepoint(pos):
            self.fx_add_open = not self.fx_add_open
            return True

        for index, row in enumerate(layout["rows"]):
            if row["check"].collidepoint(pos):
                effects[index].enabled = not effects[index].enabled
                return True

            if row["del"].collidepoint(pos):
                remove_effect(track, index)

                if self.fx_selected > index:
                    self.fx_selected -= 1

                self.fx_selected = min(self.fx_selected, len(track.effects) - 1)
                return True

            for key, target in (("up", index - 1), ("down", index + 1)):
                if row[key].collidepoint(pos):
                    if 0 <= target < len(effects):
                        move_effect(track, index, target)

                        if self.fx_selected == index:
                            self.fx_selected = target
                        elif self.fx_selected == target:
                            self.fx_selected = index

                    return True

            if row["rect"].collidepoint(pos):
                self.fx_selected = index
                self.fx_add_open = False
                return True

        selected = self._fx_selected_index()

        if selected >= 0:
            for name, rect in layout["sliders"]:
                if rect.inflate(0, 14).collidepoint(pos):
                    self.fx_drag_param = (effects[selected], name)
                    self._update_param_from_mouse(pos)
                    return True

        self.fx_add_open = False
        return True

    # ------------------------------------------------------------------
    # Event wrappers: translate window -> content coordinates
    # ------------------------------------------------------------------

    def handle_mouse_down(self, pos, button):
        offset = self.fx_offset()

        if offset > 0 and self._panel_mouse_down(pos, button):
            return

        pos = (pos[0] - offset, pos[1])

        if button == 1 and not self.popup_open() and self.btn_effects.contains(pos):
            self.btn_effects.flash()
            self.toggle_fx_panel()
            return

        super().handle_mouse_down(pos, button)

    def handle_mouse_up(self, pos, button):
        if button == 1:
            self.fx_resizing = False
            self.fx_drag_param = None

        super().handle_mouse_up((pos[0] - self.fx_offset(), pos[1]), button)

    def handle_mouse_motion(self, pos):
        if self.fx_resizing:
            self._set_panel_width(pos[0])
            return

        if self.fx_drag_param is not None:
            self._update_param_from_mouse(pos)
            return

        super().handle_mouse_motion((pos[0] - self.fx_offset(), pos[1]))

    def handle_wheel(self, event):
        # The panel doesn't scroll yet; just don't let the wheel leak through.
        if self.fx_panel_open and _window_mouse()[0] < self.fx_offset():
            return

        super().handle_wheel(event)

    def update_cursor(self):
        if self.fx_panel_open:
            x = _window_mouse()[0]
            offset = self.fx_offset()

            if self.fx_resizing or offset - HANDLE_W <= x < offset:
                if self.cursor_state != "resize":
                    self.cursor_state = "resize"
                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_SIZEWE)
                return

        super().update_cursor()
