"""Keyboard shortcuts for editing the selected notes.

The key for each action is set in Settings > Keybinds (see keybinds_menu.py).
Defaults:

  Alt+A              arpeggiate the selected chord(s), lowest note first
  Alt+Shift+A        arpeggiate, highest note first
  Ctrl+Q             quantize the selection to the grid
  Ctrl+A             select every note on this track (or drum part)
  Ctrl+D             duplicate the selection right after itself
  Up / Down          move the selection a semitone  (Shift = an octave)
  Alt+Left / Right   nudge the selection by one grid step

The arrow-key actions only apply while notes are selected; with nothing
selected the arrows keep scrolling the piano roll. A change that wouldn't fit
(off the keyboard, past the end, or onto another note) is refused and
reported, and every change can be undone with Ctrl+Z.

The grid used by quantize / arpeggio is the selected rhythm (see rhythm.py)
or, with Auto, a 16th note.
"""

from .config import *

TOLERANCE = 1e-9

NEEDS_SELECTION = {
    "transpose_up", "transpose_down", "octave_up", "octave_down",
    "nudge_left", "nudge_right",
}


class NoteShortcutsMixin:
    def _shortcut_grid(self):
        """Grid size in steps for quantize / arpeggio."""
        length = getattr(self, "_rhythm_length", lambda: None)()
        return length if length else 1.0

    # ------------------------------------------------------------------
    # Key dispatch
    # ------------------------------------------------------------------

    def handle_keydown(self, event):
        if not (self.popup_open() or self.editing_bpm) and self._note_shortcut(event):
            return

        super().handle_keydown(event)

    def _note_shortcut(self, event):
        action = self.action_for(event)

        if action is None:
            return False

        # Arrow-key shortcuts leave the key alone when nothing is selected.
        if action in NEEDS_SELECTION and not self.selected_notes:
            return False

        if action == "select_all":
            self.selected_notes = set(self.get_current_notes())
        elif action == "duplicate":
            if self.selected_notes:
                self.copy_selected_notes()
                self.paste_notes()
        elif action == "quantize":
            self._quantize_selection()
        elif action == "arpeggiate_up":
            self._arpeggiate_selection(descending=False)
        elif action == "arpeggiate_down":
            self._arpeggiate_selection(descending=True)
        elif action == "transpose_up":
            self._transpose_selection(1)
        elif action == "transpose_down":
            self._transpose_selection(-1)
        elif action == "octave_up":
            self._transpose_selection(12)
        elif action == "octave_down":
            self._transpose_selection(-12)
        elif action == "nudge_left":
            self._nudge_selection(-self.current_snap_steps())
        elif action == "nudge_right":
            self._nudge_selection(self.current_snap_steps())

        return True

    # ------------------------------------------------------------------
    # Replacing the selection
    # ------------------------------------------------------------------

    def _swap_notes(self, old, new):
        """Replace `old` notes with `new` ones if they all fit. Returns success."""
        old = set(old)
        notes = self.get_current_notes()

        for pitch, start, length in new:
            if not (MIN_NOTE <= pitch <= MAX_NOTE):
                return False

            if start < -TOLERANCE or start + length > self.total_steps + TOLERANCE:
                return False

            if self.overlaps(pitch, start, length, exclude=old):
                return False

        ordered = sorted(new)

        for i, first in enumerate(ordered):
            for second in ordered[i + 1:]:
                if (
                        first[0] == second[0]
                        and first[1] < second[1] + second[2] - TOLERANCE
                        and second[1] < first[1] + first[2] - TOLERANCE
                ):
                    return False

        self.save_undo_state()
        notes.difference_update(old)
        notes.update(new)
        self.selected_notes = (set(self.selected_notes) - old) | set(new)
        return True

    def _selection(self):
        return sorted(self.selected_notes & self.get_current_notes())

    # ------------------------------------------------------------------
    # The operations
    # ------------------------------------------------------------------

    def _transpose_selection(self, semitones):
        selected = self._selection()
        moved = [(p + semitones, s, l) for p, s, l in selected]

        if not self._swap_notes(selected, moved):
            self.set_status("Can't move the notes that far")

    def _nudge_selection(self, delta):
        selected = self._selection()
        moved = [(p, s + delta, l) for p, s, l in selected]

        if not self._swap_notes(selected, moved):
            self.set_status("Can't nudge the notes there")

    def _quantize_selection(self):
        selected = self._selection()

        if not selected:
            self.set_status("Select some notes first (Shift+drag)")
            return

        grid = self._shortcut_grid()
        drums = getattr(self.track, "is_drum_track", False)
        quantized = []

        for pitch, start, length in selected:
            new_start = round(start / grid) * grid
            new_length = length if drums else max(grid, round(length / grid) * grid)
            quantized.append((pitch, new_start, new_length))

        if self._swap_notes(selected, quantized):
            self.set_status("Quantized")
        else:
            self.set_status("Quantizing would make notes overlap")

    def _arpeggiate_selection(self, descending=False):
        if getattr(self.track, "is_drum_track", False):
            self.set_status("Arpeggiate works on instrument tracks")
            return

        chords = {}

        for note in self._selection():
            chords.setdefault(round(note[1], 6), []).append(note)

        chords = [group for group in chords.values() if len(group) > 1]

        if not chords:
            self.set_status("Select a chord (two or more notes starting together)")
            return

        grid = self._shortcut_grid()
        old = []
        new = []

        for group in chords:
            group.sort(key=lambda note: note[0], reverse=descending)
            start = group[0][1]
            span = max(note[2] for note in group)

            # One slice per note, as long as the grid allows but never past
            # the end of the original chord.
            slice_length = min(grid, span / len(group))

            for index, (pitch, _, _) in enumerate(group):
                new.append((pitch, start + index * slice_length, slice_length))

            old.extend(group)

        if self._swap_notes(old, new):
            self.set_status("Arpeggiated" + (" (down)" if descending else ""))
        else:
            self.set_status("Arpeggio doesn't fit there")
