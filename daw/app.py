"""PianoRollApp: owns the application state and wires the feature mixins together.

Feature code lives in the sibling modules (toolbar, playback, note_editing,
dropdowns, track_menu, ...). Add new features in their own module/mixin so
that parallel work doesn't collide in one giant file.

Mixin order matters: mixins that wrap an existing handler come first and call
super() to fall through to the base handlers further down the list.
"""

import ctypes
import sys

import pygame

from .audio import start_audio
from .config import *
from .cursors import CursorMixin
from .custom_sfx import CustomSfxMixin
from .drawing import DrawingMixin
from .drum_panel import DrumPanelMixin
from .dropdowns import DropdownsMixin
from .events import EventsMixin
from .free_notes import FreeNotesMixin
from .history import HistoryMixin
from .keybinds_menu import KeybindsMixin
from .measure_buttons import MeasureButtonsMixin
from .metronome import MetronomeMixin
from .midi_import_menu import MidiImportMixin
from .mouse_down import MouseDownMixin
from .mouse_motion import MouseMotionMixin
from .note_editing import NoteEditingMixin
from .note_shortcuts import NoteShortcutsMixin
from .overlays import OverlayMixin
from .paths import resource_path
from .playback import PlaybackMixin
from .playhead_options import PlayheadOptionsMixin
from .preview import PreviewMixin
from .project_io import ProjectIOMixin
from .rhythm import RhythmMixin
from .settings_menu import SettingsMixin
from .side_panel import SidePanelMixin
from .tap_tempo import TapTempoMixin
from .time_signature import TimeSignatureMixin
from .toolbar import ToolbarMixin
from .track_menu import TrackMenuMixin
from .track_naming import TrackNamingMixin
from .track_reorder import TrackReorderMixin
from .tracks import Track, DrumTrack
from .view_all import ViewAllMixin
from .viewport import ViewportMixin


class PianoRollApp(
    # handler wrappers (outermost first)
    SidePanelMixin,  # must be first: translates mouse coordinates
    SettingsMixin,
    KeybindsMixin,       # right after SettingsMixin (opened from its popup)
    MetronomeMixin,
    TapTempoMixin,
    PlayheadOptionsMixin,
    RhythmMixin,         # must come before FreeNotesMixin (it overrides its snap)
    FreeNotesMixin,
    NoteShortcutsMixin,
    MeasureButtonsMixin,
    TimeSignatureMixin,
    CursorMixin,     # decides the cursor shape; OverlayMixin's version is not reached
    OverlayMixin,
    TrackReorderMixin,
    DrumPanelMixin,
    ViewAllMixin,
    HistoryMixin,
    # features
    ToolbarMixin,
    ViewportMixin,
    PlaybackMixin,
    PreviewMixin,
    NoteEditingMixin,
    DropdownsMixin,
    TrackMenuMixin,
    TrackNamingMixin,
    ProjectIOMixin,
    CustomSfxMixin,
    MidiImportMixin,
    # base input / drawing
    EventsMixin,
    MouseDownMixin,
    MouseMotionMixin,
    DrawingMixin,
):
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("CS Sound")
        icon = pygame.image.load(resource_path("MusicApp.ico"))
        pygame.display.set_icon(icon)

        pygame.mixer.init(
            frequency=44100,
            size=-16,
            channels=1,
            buffer=512
        )

        self.undo_stack = []
        self.redo_stack = []
        self.max_undo_history = 100

        self.playhead_visual_time = 0.0
        self.playhead_delay = 0
        self.playback_start_time = 0.0
        self.last_playback_step = -1
        # Notes are triggered when the playback clock reaches their step.
        # A non-zero lead fired notes early (and bunched the first steps
        # together on Play) because notes can't be scheduled ahead of time.
        self.audio_lead = 0.0

        # Effects side panel (see side_panel.py). Set before the window is
        # created because the `screen` property reads fx_panel_open.
        self.fx_panel_open = False
        self.fx_panel_w = 300
        self.fx_selected = -1
        self.fx_add_open = False
        self.fx_resizing = False
        self.fx_drag_param = None

        self.windowed_size = (DEFAULT_WINDOW_W, DEFAULT_WINDOW_H)
        self.fullscreen = False
        self.screen = pygame.display.set_mode(
            self.windowed_size,
            pygame.RESIZABLE
        )

        # Windows dark title bar
        import ctypes

        wm_info = pygame.display.get_wm_info()
        hwnd = wm_info.get("window")

        if hwnd:
            DWMWA_USE_IMMERSIVE_DARK_MODE = 20
            value = ctypes.c_int(1)

            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_USE_IMMERSIVE_DARK_MODE,
                ctypes.byref(value),
                ctypes.sizeof(value)
            )

        self.clock = pygame.time.Clock()

        self.font = pygame.font.SysFont("Consolas", 12, bold=True)
        self.font_small = pygame.font.SysFont("Consolas", 10, bold=True)
        self.font_title = pygame.font.SysFont("Consolas", 15, bold=True)

        self.current_track_index = 0
        # None = no track isolated. Otherwise this is the index of the
        # single track that is allowed to play while isolation is active.
        self.isolated_track_index = None

        self.tracks = [Track(waveform="saw")]

        self.drum_track = DrumTrack()
        self.tracks.append(self.drum_track)
        self.drum_part = "Kick"
        self.editing_drum = False

        self.stream = start_audio(self)

        self.scroll_x = 0
        self.scroll_y = 0
        self.step_width = DEFAULT_STEP_WIDTH

        self.num_measures = INITIAL_MEASURES
        self.bpm = 120

        self.dragging_master_volume = False

        # Master output controls
        self.master_volume = 1.0

        # Metronome click on/off (see metronome.py)
        self.metronome_enabled = False

        # Playhead dragging
        self.dragging_playhead = False
        self.playhead_step = 0.0

        # Tap BPM (see tap_tempo.py)
        self.tap_times = []


        self.playing = False
        self.play_pos_seconds = 0.0
        self.playhead_step = 0.0

        self.preview_pitch = None
        self.grid_preview_pitch = None
        self.grid_preview_release_at = 0

        self.resizing = None
        self.moving = None
        self.erasing = False

        # multi-select / clipboard
        self.selected_notes = set()
        self.marquee = None            # {"start": (x,y), "current": (x,y)}
        self.clipboard = []            # [(pitch, rel_start, length), ...]
        self.clipboard_end = 0

        self.editing_bpm = False
        self.bpm_input_str = ""

        self.show_help = False
        self.show_menu = False
        self.help_scroll = 0
        self.show_tracks_dropdown = False
        self.show_instr_dropdown = False
        self.hovered_instrument_category = None
        self.hovered_drum_track = None

        # track right-click context menu + settings popup
        self.track_context_menu = None     # {"index": i, "pos": (x, y)}
        self.show_track_settings = False
        self.track_settings_index = None
        self.dragging_slider = None        # {"index": i, "band": "bass"|"mid"|"treble"}

        self.show_time_signature_dropdown = False

        self.naming_track = False
        self.track_name_input = ""
        self.track_name_focused = False
        self.new_track_type = "instrument"

        # "View All" (all tracks' notes at once)
        self.view_all_tracks = False

        # Drag to reorder tracks in the Tracks dropdown
        self.track_reorder = None          # {"index": i, "start": (x, y), "active": bool}

        # Drum sample panel (replaces the piano keys on drum tracks)
        self.drum_drag = None              # {"part": name, "start": pos, "pos": pos, "moved": bool}
        self.drum_panel_scroll = 0

        self.current_file = None
        self.status_message = ""
        self.status_until = 0

        self.cursor_state = "arrow"

        mid_row = pitch_to_row(60)
        self.scroll_y = max(0, mid_row * ROW_HEIGHT - 200)

        self.running = True
        self.build_toolbar()

        self.drumNUM = 1
        self.customNUM = 0
        self.trackNUM = 1

    @property
    def track(self):
        return self.tracks[self.current_track_index]

    @property
    def notes(self):
        return self.track.notes

    @property
    def engine(self):
        return self.track.engine

    @property
    def total_steps(self):
        return self.num_measures * STEPS_PER_MEASURE

    @property
    def seconds_per_step(self):
        return 60.0 / self.bpm / STEPS_PER_BEAT

    @property
    def viewport_w(self):
        return self.screen.get_width()

    @property
    def viewport_h(self):
        return self.screen.get_height()

    @property
    def max_scroll_x(self):
        return max(
            0,
            self.total_steps * self.step_width
            - (self.viewport_w - KEY_AREA_WIDTH)
            + MEASURE_BTN_WIDTH * 2,
        )

    @property
    def max_scroll_y(self):
        return max(0, TOTAL_ROWS * ROW_HEIGHT - (self.viewport_h - GRID_Y))

    def set_status(self, message, error=False):
        self.status_message = message
        self.status_until = pygame.time.get_ticks() + 3500
        if error:
            print(message, file=sys.stderr)

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0

            self.handle_events()
            self.update_previews()
            self.update_playback(dt)
            self.draw()

        for t in self.tracks:
            if getattr(t, "is_drum_track", False):
                t.playback_time = 0.0
            else:
                t.engine.all_notes_off()
                t.sounding.clear()

        self.stream.stop()
        self.stream.close()
        pygame.quit()
