""""Lock Notes to Grid" setting.

Locked (default): notes snap to 16th notes, exactly as before.
Unlocked: notes can be placed, moved and resized freely (resolution 1/16 of a
16th note). The playback code only starts notes whose start is a whole step,
so this mixin starts the fractional ones at the right moment and releases
notes at their exact end.
"""

import time

import pygame

from .config import *

FREE_SNAP = 1.0 / 16.0          # exact in binary, so sums never drift
MIN_FREE_LENGTH = FREE_SNAP
SEEK_LIMIT_STEPS = 4.0          # a bigger jump in one frame is a seek, not playback


class FreeNotesMixin:
    def _notes_locked(self):
        return self.settings["lock_notes"]

    # ------------------------------------------------------------------
    # Editing
    # ------------------------------------------------------------------

    def current_snap_steps(self):
        if self._notes_locked():
            return super().current_snap_steps()

        return FREE_SNAP

    def add_note(self, pitch, step, audition=True):
        if self._notes_locked():
            return super().add_note(pitch, step, audition)

        # Place the note exactly where the mouse is.
        exact = self.screen_x_to_step(pygame.mouse.get_pos()[0])
        step = round(exact / FREE_SNAP) * FREE_SNAP
        step = max(0.0, min(step, self.total_steps - FREE_SNAP))

        if getattr(self.track, "is_drum_track", False):
            return super().add_note(pitch, step, audition)

        max_length = min(DEFAULT_NOTE_LEN_STEPS, self.total_steps - step)

        for npitch, nstart, nlen in self.get_current_notes():
            if npitch != pitch:
                continue

            if nstart <= step < nstart + nlen:
                return

            if nstart > step:
                max_length = min(max_length, nstart - step)

        if max_length < MIN_FREE_LENGTH:
            return

        self.save_undo_state()
        self.get_current_notes().add((pitch, step, max_length))

        if audition:
            self.preview_grid_note(pitch)

    def handle_mouse_motion(self, pos):
        super().handle_mouse_motion(pos)

        # The normal resize drag rounds to whole steps; redo it freely.
        if self.resizing is not None and not self._notes_locked():
            self._free_resize(pos[0])

    def _free_resize(self, mouse_x):
        r = self.resizing
        delta = round((mouse_x - r["mouse_x_start"]) / self.step_width / FREE_SNAP) * FREE_SNAP
        edge = r["edge"]
        new_notes = []

        for pitch, start, length in r["selected_orig"]:
            if edge == "right":
                new_length = max(MIN_FREE_LENGTH, min(length + delta, self.total_steps - start))
                new_notes.append((pitch, start, new_length))
            else:
                right_edge = start + length
                new_start = max(0.0, min(start + delta, right_edge - MIN_FREE_LENGTH))
                new_notes.append((pitch, new_start, right_edge - new_start))

        selected_set = set(r["selected_orig"])

        r["valid"] = not any(
            self.overlaps(p, s, l, exclude=selected_set) for p, s, l in new_notes
        )
        r["current_delta_steps"] = delta
        r["current_notes"] = new_notes

    # ------------------------------------------------------------------
    # Playback of notes that don't start on a whole step
    # ------------------------------------------------------------------

    def update_playback(self, dt):
        super().update_playback(dt)

        if not self.playing:
            self._free_pos = None
            return

        step_len = self.seconds_per_step
        total = self.total_steps
        position = ((time.perf_counter() - self.playback_start_time) % (total * step_len)) / step_len

        previous = getattr(self, "_free_pos", None)
        self._free_pos = position

        if previous is None:
            return

        advance = position - previous

        if advance < 0:
            advance += total        # the loop wrapped

        if advance > SEEK_LIMIT_STEPS:
            return                  # the playhead was moved; don't fire a burst

        high = previous + advance

        def crossed(start):
            return previous < start <= high or previous < start + total <= high

        for track in self.tracks:
            # Release notes at their exact end (the normal code only does it
            # on whole steps).
            sounding = getattr(track, "sounding", None)

            if sounding:
                for note, end in list(sounding.items()):
                    if end <= position:
                        track.engine.note_off(note[0])
                        del sounding[note]

            if getattr(track, "is_drum_track", False):
                for name, notes in track.parts.items():
                    for pitch, start, length in notes:
                        if start != int(start) and crossed(start):
                            track.engine.play_drum(name, pitch=pitch, velocity=100)
            else:
                for note in track.notes:
                    pitch, start, length = note

                    if start != int(start) and crossed(start):
                        track.engine.note_on(pitch, velocity=100)
                        track.sounding[note] = start + length
