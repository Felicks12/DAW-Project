"""Tap tempo: a "Tap" button in the toolbar that sets the BPM from your taps."""

import time

from .widgets import Button

TAP_RESET_SECONDS = 2.0     # a longer pause starts a new tap sequence
TAP_HISTORY = 7             # taps kept (6 intervals are averaged)
TAP_BUTTON_OFFSET = 235     # distance of the button from the right window edge


class TapTempoMixin:
    def build_toolbar(self):
        super().build_toolbar()

        y = self.btn_menu.rect.y
        height = self.btn_menu.rect.height
        self.btn_tap = Button((0, y, 52, height), "Tap")
        self.reposition_toolbar()

    def reposition_toolbar(self):
        super().reposition_toolbar()

        if hasattr(self, "btn_tap"):
            self.btn_tap.rect.x = self.viewport_w - TAP_BUTTON_OFFSET

    def draw_toolbar(self):
        super().draw_toolbar()
        self.btn_tap.draw(self.screen, self.font)

    def tap_tempo(self):
        now = time.perf_counter()
        taps = self.tap_times

        if taps and now - taps[-1] > TAP_RESET_SECONDS:
            taps.clear()

        taps.append(now)
        del taps[:-TAP_HISTORY]

        if len(taps) >= 2:
            intervals = [b - a for a, b in zip(taps, taps[1:])]
            bpm = 60.0 / (sum(intervals) / len(intervals))

            self.bpm = int(round(max(20, min(300, bpm))))
            self.set_status(f"Tap tempo: {self.bpm} BPM")

    def handle_mouse_down(self, pos, button):
        if button == 1 and not self.popup_open() and self.btn_tap.contains(pos):
            self.btn_tap.flash()
            self.tap_tempo()
            return

        super().handle_mouse_down(pos, button)
