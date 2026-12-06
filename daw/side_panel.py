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

The panel can't be dragged wider than toolbar_min_width() allows, so the
toolbar buttons never collide. When the master volume slider no longer fits
in the toolbar, a copy is shown at the bottom of the panel.

This mixin must be the FIRST base of PianoRollApp.

Current scope: per-track effect list (enable, reorder, remove, add) with
live level meters, a searchable "add effect" list (alphabetical), and the
selected effect's parameter sliders. Automation and the node editor come
later.
"""

import pygame

from .config import *
from .drum_panel import _fit_text
from .effects import EFFECT_TYPES, add_effect, create_effect, move_effect, remove_effect
from .theme import *
from .widgets import Button, draw_bevel

HANDLE_W = 6            # draggable strip between the panel and the piano roll
MIN_PANEL_W = 200
HEADER_H = 34
ROW_H = 30
PAD = 10
METER_W = 28


def _window_mouse():
    """Mouse position in WINDOW coordinates (pygame.mouse.get_pos is wrapped)."""
    getter = getattr(pygame.mouse, "_fx_real", None) or pygame.mouse.get_pos
    return getter()


class SidePanelMixin:
    fx_drag_master = False
    fx_search = ""          # text typed into the "add effect" search box

    # ------------------------------------------------------------------
    # Geometry / screen redirect
    # ------------------------------------------------------------------

    def _max_panel_offset(self):
        floor = HANDLE_W + MIN_PANEL_W
        window = getattr(self, "_window", None)

        if window is None:
            return floor

        return max(floor, window.get_width() - self.toolbar_min_width())

    def fx_offset(self):
        """Width taken by the panel + resize handle (0 when closed)."""
        if not getattr(self, "fx_panel_open", False):
            return 0

        offset = int(self.fx_panel_w) + HANDLE_W
        return max(0, min(offset, self._max_panel_offset()))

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
        self.fx_drag_master = False
        self._set_add_open(False)

        if self.fx_panel_open:
            self._set_panel_width(self.fx_panel_w)

    def _set_panel_width(self, width):
        limit = self._max_panel_offset() - HANDLE_W
        self.fx_panel_w = max(MIN_PANEL_W, min(int(width), limit))

    def _fx_selected_index(self):
        selected = self.fx_selected
        return selected if 0 <= selected < len(self.track.effects) else -1

    # ------------------------------------------------------------------
    # "Add effect" list with search
    # ------------------------------------------------------------------

    def _set_add_open(self, value):
        self.fx_add_open = value
        self.fx_search = ""

    def _fx_matches(self):
        """Effect names containing the search text, alphabetical."""
        query = self.fx_search.strip().lower()
        return [name for name in sorted(EFFECT_TYPES, key=str.lower) if query in name.lower()]

    def _add_effect_named(self, name):
        track = self.track
        add_effect(track, create_effect(name))
        self.fx_selected = len(track.effects) - 1
        self._set_add_open(False)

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
            layout["search"] = pygame.Rect(PAD + 6, y, panel_w - 2 * PAD - 12, 24)
            y += 28

            matches = self._fx_matches()

            for name in matches:
                layout["add_rows"].append((name, pygame.Rect(PAD + 6, y, panel_w - 2 * PAD - 12, 24)))
                y += 26

            if not matches:
                y += 22

            y += 4

        layout["params_y"] = y + 8
        selected = self._fx_selected_index()

        if selected >= 0:
            slider_y = layout["params_y"] + 26

            for name in effects[selected].PARAMS:
                layout["sliders"].append((name, pygame.Rect(PAD + 2, slider_y + 18, panel_w - 2 * PAD - 4, 8)))
                slider_y += 44

        # Master volume copy when the toolbar has no room for its slider.
        if not self._master_visible():
            bottom = self._window.get_height()
            layout["master"] = pygame.Rect(PAD + 52, bottom - 22, panel_w - 2 * PAD - 52 - 44, 8)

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

    def _draw_meter(self, window, rect, level, color):
        pygame.draw.rect(window, METER_BG, rect)
        width = int(rect.width * max(0.0, min(1.0, level * 3.0)))

        if width > 0:
            pygame.draw.rect(window, METER_HOT_COLOR if level * 3.0 > 0.85 else color, (rect.x, rect.y, width, rect.height))

    def _draw_slider(self, window, rect, fraction):
        pygame.draw.rect(window, SLIDER_TRACK_COLOR, rect, border_radius=4)
        pygame.draw.rect(window, BRASS_DARK, rect, 1, border_radius=4)
        fill = pygame.Rect(rect.x, rect.y, int(rect.width * fraction), rect.height)
        pygame.draw.rect(window, BRASS, fill, border_radius=4)
        knob = (rect.x + int(rect.width * fraction), rect.centery)
        pygame.draw.circle(window, BRASS_LIGHT, knob, 7)
        pygame.draw.circle(window, BRASS_DARK, knob, 7, 1)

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
        handle_color = BRASS if over_handle else BRASS_DARK
        pygame.draw.rect(window, handle_color, (panel_w, 0, HANDLE_W, height))

        for dy in (-10, 0, 10):
            pygame.draw.circle(window, darken(handle_color, 0.55), (panel_w + HANDLE_W // 2, height // 2 + dy), 1)

        clip = window.get_clip()
        window.set_clip(pygame.Rect(0, 0, panel_w, height))

        # Header plate
        pygame.draw.rect(window, TOOLBAR_COLOR, (0, 0, panel_w, HEADER_H))
        pygame.draw.line(window, BRASS_DARK, (0, HEADER_H - 1), (panel_w, HEADER_H - 1), 2)

        title = self.font_title.render("Effects", True, BRASS_LIGHT)
        window.blit(title, (PAD, 8))
        track_name = _fit_text(self.font_small, str(track.name), max(20, panel_w - 130))
        name_text = self.font_small.render(track_name, True, MUTED_TEXT)
        window.blit(name_text, (PAD + title.get_width() + 8, 12))

        close = layout["close"]
        draw_bevel(window, close, BTN_COLOR)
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

            draw_bevel(window, rect, background)

            check = row["check"]
            pygame.draw.rect(window, INPUT_BOX_COLOR, check, border_radius=3)
            pygame.draw.rect(window, BRASS, check, 1, border_radius=3)

            if effect.enabled:
                pygame.draw.rect(window, VERDIGRIS, check.inflate(-6, -6), border_radius=2)

            # Live meters: top bar = signal going in, bottom bar = coming out.
            # (A delay keeps showing output after the input has gone quiet.)
            meter = pygame.Rect(row["up"].x - METER_W - 8, rect.y + 6, METER_W, 4)
            self._draw_meter(window, meter, getattr(effect, "meter_in", 0.0), BRASS_DARK)
            self._draw_meter(window, meter.move(0, 7), getattr(effect, "meter_out", 0.0), VERDIGRIS)

            label_width = meter.x - check.right - 14
            label_text = _fit_text(self.font, effect.type_name, max(10, label_width))
            label = self.font.render(label_text, True, TEXT_COLOR if effect.enabled else MUTED_TEXT)
            window.blit(label, (check.right + 8, rect.y + (rect.height - label.get_height()) // 2))

            for key, symbol in (("up", "^"), ("down", "v"), ("del", "x")):
                button = row[key]
                draw_bevel(window, button, BTN_COLOR, radius=3)
                glyph = self.font_small.render(symbol, True, TEXT_COLOR)
                window.blit(glyph, (button.centerx - glyph.get_width() // 2, button.centery - glyph.get_height() // 2))

        # Add button, search box and the (alphabetical) list of matches
        add = layout["add"]
        draw_bevel(window, add, FLASH_COLOR if self.fx_add_open else ADD_BUTTON_COLOR)
        add_text = self.font.render("+ Add effect", True, TEXT_COLOR)
        window.blit(add_text, (add.centerx - add_text.get_width() // 2, add.centery - add_text.get_height() // 2))

        search = layout.get("search")

        if search is not None:
            pygame.draw.rect(window, INPUT_BOX_EDITING, search, border_radius=4)
            pygame.draw.rect(window, BRASS, search, 1, border_radius=4)

            if self.fx_search:
                typed = self.font.render(self.fx_search, True, BRASS_LIGHT)
            else:
                typed = self.font.render("Search effects...", True, MUTED_TEXT)

            window.blit(typed, (search.x + 8, search.centery - typed.get_height() // 2))

            if (pygame.time.get_ticks() // 500) % 2 == 0:
                caret_x = search.x + 8 + (self.font.size(self.fx_search)[0] if self.fx_search else 0)
                pygame.draw.line(window, TEXT_COLOR, (caret_x, search.y + 5), (caret_x, search.bottom - 5), 2)

            if not layout["add_rows"]:
                none = self.font_small.render("No matching effects", True, MUTED_TEXT)
                window.blit(none, (search.x + 4, search.bottom + 6))

        for name, rect in layout["add_rows"]:
            pygame.draw.rect(window, DROPDOWN_HOVER if rect.collidepoint(mouse) else DROPDOWN_BG, rect, border_radius=3)
            pygame.draw.rect(window, BRASS_DARK, rect, 1, border_radius=3)
            text = self.font.render(name, True, TEXT_COLOR)
            window.blit(text, (rect.x + 8, rect.y + (rect.height - text.get_height()) // 2))

        # Parameters of the selected effect
        params_y = layout["params_y"]

        if selected >= 0:
            effect = effects[selected]
            head = self.font.render(effect.type_name, True, BRASS_LIGHT)
            window.blit(head, (PAD + 2, params_y))

            for name, rect in layout["sliders"]:
                _, low, high = effect.PARAMS[name]
                value = effect.params[name]
                fraction = (value - low) / (high - low) if high > low else 0.0

                name_text = self.font_small.render(name, True, MUTED_TEXT)
                value_text = self.font_small.render(f"{value:.2f}", True, TEXT_COLOR)
                window.blit(name_text, (rect.x, rect.y - 16))
                window.blit(value_text, (rect.right - value_text.get_width(), rect.y - 16))
                self._draw_slider(window, rect, fraction)
        elif effects:
            hint = self.font_small.render("Select an effect to edit it.", True, MUTED_TEXT)
            window.blit(hint, (PAD + 2, params_y))

        # Master volume copy (only when the toolbar slider is hidden)
        master = layout.get("master")

        if master is not None:
            label = self.font_small.render("Master", True, MUTED_TEXT)
            window.blit(label, (PAD, master.centery - label.get_height() // 2))
            self._draw_slider(window, master, self.master_volume)
            percent = self.font_small.render(f"{int(self.master_volume * 100)}%", True, MUTED_TEXT)
            window.blit(percent, (master.right + 12, master.centery - percent.get_height() // 2))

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

    def _update_master_from_mouse(self, pos):
        rect = self._fx_layout().get("master")

        if rect is None:
            self.fx_drag_master = False
            return

        x = max(rect.left, min(rect.right - 1, pos[0]))
        self.master_volume = max(0.0, min(1.0, (x - rect.left) / max(1, rect.width - 1)))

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

        master = layout.get("master")

        if master is not None and master.inflate(0, 16).collidepoint(pos):
            self.fx_drag_master = True
            self._update_master_from_mouse(pos)
            return True

        if self.fx_add_open:
            for name, rect in layout["add_rows"]:
                if rect.collidepoint(pos):
                    self._add_effect_named(name)
                    return True

            search = layout.get("search")

            if search is not None and search.collidepoint(pos):
                return True

        if layout["add"].collidepoint(pos):
            self._set_add_open(not self.fx_add_open)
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
                self._set_add_open(False)
                return True

        selected = self._fx_selected_index()

        if selected >= 0:
            for name, rect in layout["sliders"]:
                if rect.inflate(0, 14).collidepoint(pos):
                    self.fx_drag_param = (effects[selected], name)
                    self._update_param_from_mouse(pos)
                    return True

        self._set_add_open(False)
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
            self.fx_drag_master = False

        super().handle_mouse_up((pos[0] - self.fx_offset(), pos[1]), button)

    def handle_mouse_motion(self, pos):
        if self.fx_resizing:
            self._set_panel_width(pos[0])
            return

        if self.fx_drag_param is not None:
            self._update_param_from_mouse(pos)
            return

        if self.fx_drag_master:
            self._update_master_from_mouse(pos)
            return

        super().handle_mouse_motion((pos[0] - self.fx_offset(), pos[1]))

    def handle_keydown(self, event):
        # While the "add effect" list is open, typing goes to its search box:
        # Enter adds the first match, Esc closes the list.
        if self.fx_panel_open and self.fx_add_open and not self.popup_open():
            key = event.key

            if key == pygame.K_ESCAPE:
                self._set_add_open(False)
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                matches = self._fx_matches()

                if matches:
                    self._add_effect_named(matches[0])
            elif key == pygame.K_BACKSPACE:
                self.fx_search = self.fx_search[:-1]
            elif event.unicode and event.unicode.isprintable() and len(self.fx_search) < 24:
                self.fx_search += event.unicode

            return

        super().handle_keydown(event)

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
