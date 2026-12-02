"""Behaviour switched by settings: Lock Playhead to Grid and Follow Playhead.

Both wrap existing methods in playback.py instead of editing them.
"""

from .config import *

# Follow Playhead: once the playhead reaches this fraction of the visible
# grid it stays there and the piano roll scrolls along with it.
FOLLOW_ANCHOR = 0.35


class PlayheadOptionsMixin:
    def set_playhead_from_mouse(self, mouse_x):
        if self.settings["lock_playhead"]:
            # Snap to the grid (32nds when 1/32 is on). The tiny offset keeps
            # the converted step from landing just BELOW the line (float
            # error), which would make int(step) start on the previous step.
            snap = 0.5 if self.settings["grid_32nd"] else 1.0
            step = round(self.screen_x_to_step(mouse_x) / snap) * snap
            mouse_x = self.step_to_screen_x(step + 1e-6)

        super().set_playhead_from_mouse(mouse_x)

    def update_playback(self, dt):
        scroll_before = self.scroll_x

        super().update_playback(dt)

        if not self.playing:
            return

        # Playback's own auto-scroll jumps the view whenever the playhead
        # leaves the screen. Undo that, then scroll smoothly if wanted.
        self.scroll_x = scroll_before

        if self.settings["follow_playhead"]:
            anchor = (self.viewport_w - KEY_AREA_WIDTH) * FOLLOW_ANCHOR
            target = self.playhead_step * self.step_width - anchor
            self.scroll_x = max(0, min(target, self.max_scroll_x))
