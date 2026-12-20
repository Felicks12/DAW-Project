"""Import MIDI: Settings > Import MIDI > Browse...

Every instrument channel of the file becomes a new track (named after the MIDI
track, with a similar generated instrument picked from its program number).
General MIDI drums (channel 10) become one "MIDI Drums" drum track. The tempo
and time signature of the file are applied and the project gets enough
measures to hold the music. Existing tracks are left alone.
"""

import math
import os
from tkinter import filedialog

from .config import *
from .midi_import import build_import, parse_midi
from .tracks import DrumTrack, Track

MAX_IMPORTED_TRACKS = 16


class MidiImportMixin:
    def import_midi(self):
        root = self._file_dialog_root()
        path = filedialog.askopenfilename(
            parent=root,
            title="Import a MIDI file",
            filetypes=[("MIDI files", "*.mid *.midi"), ("All files", "*.*")],
        )
        root.destroy()

        if not path:
            return

        try:
            with open(path, "rb") as f:
                parsed = parse_midi(f.read())

            plan = build_import(parsed, max_steps=MAX_MEASURES * STEPS_PER_MEASURE)
        except Exception as exc:
            self.set_status(f"MIDI import failed: {exc}", error=True)
            return

        if not plan["tracks"]:
            self.set_status("No notes found in that MIDI file")
            return

        specs = plan["tracks"][:MAX_IMPORTED_TRACKS]
        skipped = len(plan["tracks"]) - len(specs)
        new_tracks = [self._track_from_spec(spec, plan["time_signature"]) for spec in specs]

        first_new = len(self.tracks)
        self.tracks.extend(new_tracks)

        self.bpm = plan["bpm"]

        needed = math.ceil(plan["end_step"] / STEPS_PER_MEASURE) + 1
        self.num_measures = max(self.num_measures, max(MIN_MEASURES, min(MAX_MEASURES, needed)))

        self.current_track_index = first_new
        self.selected_notes = set()
        self.show_settings = False
        self.update_toolbar_labels()

        message = f"Imported {len(new_tracks)} track(s) from {os.path.basename(path)} at {self.bpm} BPM"

        if skipped:
            message += f" ({skipped} more skipped)"

        self.set_status(message)

    def _track_from_spec(self, spec, time_signature):
        if spec["kind"] == "drums":
            track = DrumTrack(name=spec["name"])

            for part, notes in spec["notes"].items():
                track.parts[part].update(notes)
        else:
            sound = spec["sound"]
            category = next((name for name, sounds in INSTRUMENTS.items() if sound in sounds), "Piano")
            track = Track(name=spec["name"], instrument=category, sound=sound)
            track.notes = set(spec["notes"])

        if time_signature in TIME_SIGNATURES:
            track.time_signature = time_signature

        return track
