"""Behaviour switched by settings: Lock Playhead to Grid and Follow Playhead.

Both wrap existing methods in playback.py instead of editing them.
"""


class PlayheadOptionsMixin:
    def set_playhead_from_mouse(self, mouse_x):
        if self.settings["lock_playhead"]:
            # Snap to the nearest 16th-note line. The tiny offset keeps the
            # converted step from landing just BELOW the integer (float error),
            # which would make int(step) start on the previous step.
            step = round(self.screen_x_to_step(mouse_x))
            mouse_x = self.step_to_screen_x(step + 1e-6)

        super().set_playhead_from_mouse(mouse_x)

    def update_playback(self, dt):
        scroll_before = self.scroll_x

        super().update_playback(dt)

        # update_playback auto-scrolls to follow the playhead; undo that when
        # the setting is off (manual scrolling happens elsewhere).
        if self.playing and not self.settings["follow_playhead"]:
            self.scroll_x = scroll_before
