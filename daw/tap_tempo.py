"""Tap tempo logic (the button lives in the metronome menu, see metronome.py)."""

import time

TAP_RESET_SECONDS = 2.0     # a longer pause starts a new tap sequence
TAP_HISTORY = 7             # taps kept (6 intervals are averaged)


class TapTempoMixin:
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
