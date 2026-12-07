"""Custom SFX: load your own sound file as a new track.

Settings > Custom SFX > Browse... opens a file dialog. The chosen file becomes a
new track named "SFX 1", "SFX 2", ... whose notes play the sound, pitched like
a sampler (middle C plays it at its original speed). The file path is saved
with the project, so the track comes back when the project is loaded (if the
file is still there).
"""

import os
from tkinter import filedialog

from synth_engine import SynthEngine, load_wav_file

from .tracks import Track

SFX_FILETYPES = [
    ("Sound files", "*.wav *.flac *.ogg *.aif *.aiff"),
    ("All files", "*.*"),
]


class SfxEngine(SynthEngine):
    """Plays one loaded sound for every note, pitched by the note."""

    def __init__(self, sample, *args, **kwargs):
        self._sfx_sample = sample
        super().__init__(*args, **kwargs)

    def load_drum_samples(self, drum_folder):
        # SynthEngine calls this while it is being created.
        self._drum_samples["SFX"] = self._sfx_sample

    def set_sound(self, sound):
        pass        # an SFX track always plays its loaded sound

    def note_on(self, note, velocity=100):
        self.play_drum("SFX", pitch=note, velocity=velocity)

    def note_off(self, note):
        pass        # one-shot: the sound plays to its end


def make_sfx_track(path, name=None):
    """Build a track that plays the sound file at `path`."""
    sample = load_wav_file(path)

    track = Track(
        name=name,
        track_type="custom",
        instrument="Custom",
        sound=os.path.basename(path),
    )
    track.engine = SfxEngine(sample)
    track.sfx_path = path
    return track


class CustomSfxMixin:
    def _next_sfx_name(self):
        taken = {str(track.name) for track in self.tracks}
        number = 1

        while f"SFX {number}" in taken:
            number += 1

        return f"SFX {number}"

    def load_custom_sfx(self):
        root = self._file_dialog_root()
        path = filedialog.askopenfilename(
            parent=root,
            title="Load a sound file",
            filetypes=SFX_FILETYPES,
        )
        root.destroy()

        if not path:
            return

        try:
            track = make_sfx_track(path, self._next_sfx_name())
        except Exception as exc:
            self.set_status(f"Could not load that sound: {exc}", error=True)
            return

        self.tracks.append(track)
        self.current_track_index = len(self.tracks) - 1
        self.selected_notes = set()
        self.show_settings = False
        self.update_toolbar_labels()
        self.set_status(f"Loaded {os.path.basename(path)} as {track.name}")
