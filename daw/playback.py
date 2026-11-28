"""Transport: play / pause / stop, playhead position and the playback clock.

Two clocks are used while playing:

* the TRIGGER clock decides when notes are started (exactly on the beat);
* the VISUAL clock (playhead) runs `output_latency()` seconds behind it, so
  the playhead reaches a note at the moment its sound actually comes out of
  the speakers. Without this the sound is heard late (audio device latency).
"""

import time

from .config import *

# Extra seconds added to the stream's reported latency. Raise it if the sound
# is still heard AFTER the playhead passes a note; lower it (negative is fine)
# if the sound comes BEFORE the playhead.
LATENCY_TRIM = 0.0


class PlaybackMixin:
    def output_latency(self):
        """Seconds between a note being triggered and it being heard."""
        override = getattr(self, "latency_override", None)

        if override is not None:
            return max(0.0, float(override))

        try:
            latency = float(self.stream.latency)
        except Exception:
            latency = 0.0

        return max(0.0, min(latency + LATENCY_TRIM, 0.6))

    def _restart_clock(self, start_seconds):
        """Start the playback clocks at `start_seconds` (no lead, no bunching)."""
        self.play_origin = start_seconds
        self.playback_start_time = time.perf_counter() - start_seconds
        self._loops_seen = 0
        self.play_pos_seconds = start_seconds
        self.playhead_visual_time = 0.0

    def set_playhead_from_mouse(self, mouse_x):
        step = self.screen_x_to_step(mouse_x)
        step = max(0.0, min(step, self.total_steps))

        self.playhead_step = step
        self.play_pos_seconds = step * self.seconds_per_step
        self.playhead_visual_time = self.play_pos_seconds

        # If playback is running, move its clock to the new position too.
        if self.playing:
            self._restart_clock(self.play_pos_seconds)

            # Stop notes that were sounding at the old position.
            for track in self.tracks:
                track.engine.all_notes_off()

                if hasattr(track, "sounding"):
                    track.sounding.clear()

            # Allow playback to trigger notes at the new step.
            self.last_playback_step = int(step) - 1

    def toggle_play(self):
        self.playing = not self.playing

        if self.playing:
            # Start from the current playhead position.
            start_seconds = self.playhead_step * self.seconds_per_step

            self._restart_clock(start_seconds)
            self.last_playback_step = int(self.playhead_step) - 1

            if not getattr(self, "_latency_reported", False):
                self._latency_reported = True
                print(f"Audio output latency: {self.output_latency() * 1000:.0f} ms")

        else:
            for t in self.tracks:
                t.engine.all_notes_off()

                if hasattr(t, "sounding"):
                    t.sounding.clear()

                if getattr(t, "is_drum_track", False):
                    t.playback_time = 0.0

    def stop_playback(self):
        self.playing = False
        self.play_pos_seconds = 0.0
        self.playhead_visual_time = 0.0
        self.playhead_step = 0.0

        for t in self.tracks:
            t.engine.all_notes_off()

            if hasattr(t, "sounding"):
                t.sounding.clear()

            if getattr(t, "is_drum_track", False):
                t.playback_time = 0.0

        self.last_playback_step = -1

    def update_playback(self, dt):
        if not self.playing:
            return

        step_len = self.seconds_per_step
        loop_len = self.total_steps * step_len

        now = time.perf_counter()

        # Trigger clock (unwrapped); position inside the loop below.
        elapsed = now - self.playback_start_time
        loops = int(elapsed // loop_len)

        if loops > self._loops_seen:
            # Wrapped around: silence everything and start over at step 0.
            self._loops_seen = loops
            self.last_playback_step = -1

            for t in self.tracks:
                t.engine.all_notes_off()

                if hasattr(t, "sounding"):
                    t.sounding.clear()

        trigger_time = elapsed - loops * loop_len
        cur_step = int(trigger_time / step_len)

        if cur_step != self.last_playback_step:

            first_step = self.last_playback_step + 1

            if self.last_playback_step == -1:
                first_step = 0

            for step in range(
                    first_step,
                    cur_step + 1
            ):

                for t in self.tracks:

                    if getattr(
                            t,
                            "is_drum_track",
                            False
                    ):
                        continue

                    # Stop notes that ended on or before this step.
                    ended = [
                        k
                        for k, end in t.sounding.items()
                        if end <= step
                    ]

                    for k in ended:
                        t.engine.note_off(k[0])
                        del t.sounding[k]

                    # Start notes on this step.
                    for note in t.notes:
                        pitch, start, length = note

                        if start == step:
                            t.engine.note_on(
                                pitch,
                                velocity=100
                            )

                            t.sounding[note] = (
                                    start + length
                            )

                for t in self.tracks:

                    if not getattr(
                            t,
                            "is_drum_track",
                            False
                    ):
                        continue

                    for name, notes in t.parts.items():

                        for note in notes:
                            pitch, start, length = note

                            if start == step:
                                t.engine.play_drum(
                                    name,
                                    pitch=pitch,
                                    velocity=100
                                )

            self.last_playback_step = cur_step

        # Visual clock: lags the trigger clock by the output latency, and
        # holds still at the start position until that much time has passed.
        visual = max(self.play_origin, elapsed - self.output_latency())
        visual = visual % loop_len

        self.play_pos_seconds = visual
        self.playhead_visual_time = visual
        self.playhead_step = visual / step_len

        playhead_x = self.step_to_screen_x(self.playhead_step)

        if (
                playhead_x < KEY_AREA_WIDTH
                or playhead_x > self.viewport_w - 150
        ):
            target_scroll = int(
                self.playhead_step * self.step_width - 100
            )

            self.scroll_x = max(
                0,
                min(target_scroll, self.max_scroll_x)
            )
