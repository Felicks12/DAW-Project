"""Metronome: toolbar icon next to the BPM box, a popup menu (click on/off and
tap tempo, like FL Studio) and the click sound itself.

Clicks are triggered from the same step clock that starts the notes, so they
are exactly in time with the music, and they are mixed in audio.py.
Accented click on the first beat of each bar; the bar length follows the
current track's time signature.
"""

import math
import threading

import numpy as np
import pygame

from synth_engine import SAMPLE_RATE

from .config import *
from .theme import *
from .widgets import draw_bevel, draw_riveted_panel

METRO_MENU_W = 224
METRO_MENU_H = 150


def _click(freq, milliseconds, amplitude):
    count = int(SAMPLE_RATE * milliseconds / 1000.0)
    t = np.arange(count) / SAMPLE_RATE
    wave = amplitude * np.sin(2.0 * np.pi * freq * t) * np.exp(-t * 4000.0 / milliseconds)
    return wave.astype(np.float32)


class MetronomeClicker:
    """Tiny click synth. trigger() is called from the UI thread, render()
    from the audio callback."""

    def __init__(self):
        self._accent = _click(1500.0, 45.0, 0.9)
        self._normal = _click(900.0, 35.0, 0.6)
        self._voices = []           # [buffer, position]
        self._lock = threading.Lock()

    def trigger(self, accent=False):
        with self._lock:
            self._voices.append([self._accent if accent else self._normal, 0])

    def render(self, frames):
        """Return a block of clicks, or None when nothing is sounding."""
        if not self._voices:
            return None

        out = np.zeros(frames, dtype=np.float32)

        with self._lock:
            alive = []

            for voice in self._voices:
                buffer, position = voice
                count = min(frames, len(buffer) - position)
                out[:count] += buffer[position:position + count]
                voice[1] += count

                if voice[1] < len(buffer):
                    alive.append(voice)

            self._voices = alive

        return out


class MetronomeMixin:
    show_metro_menu = False
    _tap_flash_until = 0

    @property
    def clicker(self):
        if not hasattr(self, "_clicker"):
            self._clicker = MetronomeClicker()

        return self._clicker

    # ------------------------------------------------------------------
    # Behave like the other popup menus
    # ------------------------------------------------------------------

    def popup_open(self):
        return self.show_metro_menu or super().popup_open()

    def overlay_layer_rects(self):
        layers = super().overlay_layer_rects()

        if self.show_metro_menu:
            layers.append((LAYER_MENU, self.metro_menu_rect()))

        return layers

    def close_dropdowns(self):
        self.show_metro_menu = False
        super().close_dropdowns()

    # ------------------------------------------------------------------
    # Click playback
    # ------------------------------------------------------------------

    def update_playback(self, dt):
        previous = self.last_playback_step

        super().update_playback(dt)

        if not (self.playing and self.metronome_enabled):
            return

        current = self.last_playback_step
        numerator, denominator = self.track.time_signature
        beat_steps = 2 if denominator == 8 else STEPS_PER_BEAT
        bar_steps = numerator * beat_steps

        # current < previous means the loop wrapped back to the start.
        first = 0 if current < previous else previous + 1

        for step in range(first, current + 1):
            if step % beat_steps == 0:
                self.clicker.trigger(accent=(step % bar_steps == 0))

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------

    def metro_menu_rect(self):
        button = self.btn_metro.rect
        x = max(4, min(button.x, self.viewport_w - METRO_MENU_W - 4))
        return pygame.Rect(x, TOP_BAR_H, METRO_MENU_W, METRO_MENU_H)

    def _metro_rects(self):
        menu = self.metro_menu_rect()
        return {
            "toggle": pygame.Rect(menu.x + 10, menu.y + 12, menu.width - 20, 30),
            "pad": pygame.Rect(menu.x + 14, menu.y + 78, menu.width - 28, 46),
        }

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw_toolbar(self):
        super().draw_toolbar()

        button = self.btn_metro
        active = self.metronome_enabled or self.show_metro_menu
        button.draw(self.screen, self.font, active=active, active_color=BTN_HELP_ACTIVE)

        # Metronome icon: tapered case with a swinging pendulum.
        rect = button.rect
        color = (34, 22, 14) if active else TEXT_COLOR
        cx = rect.centerx
        base = rect.bottom - 6
        top = rect.y + 6

        pygame.draw.polygon(
            self.screen, color,
            [(cx - 8, base), (cx + 8, base), (cx + 3, top), (cx - 3, top)], 2)

        if self.metronome_enabled and self.playing:
            swing = 6.0 * math.cos(math.pi * self.playhead_step / STEPS_PER_BEAT)
        else:
            swing = 4.0

        tip = (cx + swing, rect.y + 4)
        pygame.draw.line(self.screen, color, (cx, base - 2), tip, 2)
        pygame.draw.circle(self.screen, color, (int(cx + swing * 0.55), int(base - 2 - (base - 2 - tip[1]) * 0.55)), 2)

    def draw_menu_dropdown(self):
        super().draw_menu_dropdown()
        self.draw_metro_menu()

    def draw_metro_menu(self):
        if not self.show_metro_menu:
            return

        menu = self.metro_menu_rect()
        rects = self._metro_rects()
        mouse = pygame.mouse.get_pos()

        draw_riveted_panel(self.screen, menu, DROPDOWN_BG)

        # Toggle row
        toggle = rects["toggle"]

        if toggle.collidepoint(mouse):
            pygame.draw.rect(self.screen, DROPDOWN_HOVER, toggle, border_radius=4)

        box = pygame.Rect(toggle.x + 6, toggle.centery - 9, 18, 18)
        pygame.draw.rect(self.screen, INPUT_BOX_COLOR, box, border_radius=3)
        pygame.draw.rect(self.screen, BRASS, box, 1, border_radius=3)

        if self.metronome_enabled:
            pygame.draw.rect(self.screen, VERDIGRIS, box.inflate(-6, -6), border_radius=2)

        label = self.font.render("Metronome click", True, TEXT_COLOR)
        self.screen.blit(label, (box.right + 10, toggle.centery - label.get_height() // 2))

        # Tap tempo
        title = self.font_small.render("TAP TEMPO", True, MUTED_TEXT)
        self.screen.blit(title, (menu.x + 18, menu.y + 56))
        pygame.draw.line(
            self.screen, BRASS_DARK,
            (menu.x + 18 + title.get_width() + 6, menu.y + 61), (menu.right - 18, menu.y + 61))

        pad = rects["pad"]
        flashing = pygame.time.get_ticks() < self._tap_flash_until
        draw_bevel(self.screen, pad, FLASH_COLOR if flashing else BTN_COLOR, radius=6)

        tap = self.font_title.render("TAP", True, (34, 22, 14) if flashing else BRASS_LIGHT)
        self.screen.blit(tap, (pad.centerx - tap.get_width() // 2, pad.y + 6))
        bpm = self.font_small.render(f"{self.bpm} BPM", True, (34, 22, 14) if flashing else MUTED_TEXT)
        self.screen.blit(bpm, (pad.centerx - bpm.get_width() // 2, pad.bottom - bpm.get_height() - 6))

        hint = self.font_small.render("Tap along to the beat", True, MUTED_TEXT)
        self.screen.blit(hint, (menu.x + 18, menu.bottom - 20))

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def handle_mouse_down(self, pos, button):
        if self.show_metro_menu:
            self._metro_menu_click(pos, button)
            return

        if button == 1 and not self.popup_open() and self.btn_metro.contains(pos):
            self.btn_metro.flash()
            self.close_dropdowns()
            self.show_menu = False
            self.show_metro_menu = True
            return

        super().handle_mouse_down(pos, button)

    def _metro_menu_click(self, pos, button):
        menu = self.metro_menu_rect()

        # Any click outside the menu (or on the icon again) just closes it.
        if button != 1 or not menu.collidepoint(pos) or self.btn_metro.rect.collidepoint(pos):
            self.show_metro_menu = False
            return

        rects = self._metro_rects()

        if rects["toggle"].collidepoint(pos):
            self.metronome_enabled = not self.metronome_enabled
        elif rects["pad"].collidepoint(pos):
            self.tap_tempo()
            self._tap_flash_until = pygame.time.get_ticks() + 90

    def handle_keydown(self, event):
        if self.show_metro_menu and event.key == pygame.K_ESCAPE:
            self.show_metro_menu = False
            return

        super().handle_keydown(event)
