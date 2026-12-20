"""MIDI file import (Standard MIDI Files, formats 0 and 1).

parse_midi() reads the bytes; build_import() turns the result into plain
descriptions of the tracks to create (no pygame / Track objects here, so it can
be tested on its own). The mixin that makes the actual tracks is in
midi_import_menu.py.

One step in CS Sound is a 16th note, so step = tick * 4 / ticks_per_beat.
"""

import struct

DRUM_CHANNEL = 9            # channel 10 in 1-based numbering: General MIDI drums
MIN_LENGTH = 1.0 / 16.0

# General MIDI drum note -> our drum part
DRUM_MAP = {
    35: "Kick", 36: "Kick",
    37: "Snare", 38: "Snare", 39: "Snare", 40: "Snare",
    42: "Closed Hat", 44: "Closed Hat", 51: "Closed Hat", 53: "Closed Hat", 59: "Closed Hat",
    46: "Open Hat",
    49: "Crash", 52: "Crash", 55: "Crash", 57: "Crash",
    41: "Low Tom", 43: "Low Tom", 45: "Low Tom",
    47: "High Tom", 48: "High Tom", 50: "High Tom",
}

# General MIDI program -> one of our generated instrument sounds
_PROGRAM_SOUNDS = {
    0: "Grand Piano", 1: "Bright Piano", 3: "Honky Tonk", 4: "Electric Piano", 5: "Electric Piano",
    9: "Glockenspiel", 11: "Vibraphone", 12: "Marimba", 13: "Xylophone",
    16: "Rock Organ", 17: "Rock Organ", 18: "Rock Organ", 19: "Church Organ", 20: "Church Organ",
    24: "Classic Guitar", 25: "Acoustic Guitar",
    32: "Acoustic Bass", 35: "Fretless Bass", 38: "Synth Bass", 39: "Synth Bass",
    40: "Violin", 41: "Viola", 42: "Cello", 43: "Cello",
    56: "Trumpet", 57: "Trombone", 58: "Trombone", 60: "French Horn", 63: "Synth Brass",
    64: "Saxophone", 65: "Saxophone", 66: "Saxophone", 67: "Saxophone",
    68: "Oboe", 69: "Oboe", 70: "Clarinet", 71: "Clarinet",
}
_FAMILY_SOUNDS = [
    "Grand Piano", "Marimba", "Pipe Organ", "Electric Guitar", "Electric Bass",
    "String Ensemble", "String Ensemble", "Brass Section", "Saxophone", "Flute",
    "Lead", "Pad", "Pad", "Pluck", "Marimba", "Pad",
]


def sound_for_program(program):
    if program in _PROGRAM_SOUNDS:
        return _PROGRAM_SOUNDS[program]

    return _FAMILY_SOUNDS[max(0, min(127, program)) // 8]


class MidiError(Exception):
    pass


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def _read_vlq(data, pos):
    value = 0

    for _ in range(4):
        if pos >= len(data):
            raise MidiError("Unexpected end of MIDI data")

        byte = data[pos]
        pos += 1
        value = (value << 7) | (byte & 0x7F)

        if not byte & 0x80:
            return value, pos

    raise MidiError("Bad variable-length number")


def _parse_track(data):
    """-> (name, notes [(channel, pitch, start, end)], programs, tempo, time_signature)"""
    pos = 0
    tick = 0
    status = None
    name = None
    tempo = None
    time_signature = None
    programs = {}
    open_notes = {}         # (channel, pitch) -> [start ticks, ...] (oldest first)
    notes = []

    while pos < len(data):
        delta, pos = _read_vlq(data, pos)
        tick += delta

        if pos >= len(data):
            break

        byte = data[pos]

        if byte == 0xFF:                                # meta event
            if pos + 1 >= len(data):
                break

            meta_type = data[pos + 1]
            length, pos = _read_vlq(data, pos + 2)
            payload = data[pos:pos + length]
            pos += length

            if meta_type == 0x03 and name is None:
                name = payload.decode("latin-1", errors="replace").strip() or None
            elif meta_type == 0x51 and len(payload) == 3 and tempo is None:
                tempo = (payload[0] << 16) | (payload[1] << 8) | payload[2]
            elif meta_type == 0x58 and len(payload) >= 2 and time_signature is None:
                time_signature = (payload[0], 2 ** payload[1])
            elif meta_type == 0x2F:
                break

            continue

        if byte in (0xF0, 0xF7):                        # sysex: skip
            length, pos = _read_vlq(data, pos + 1)
            pos += length
            continue

        if byte & 0x80:                                 # new status byte
            status = byte
            pos += 1
        elif status is None:
            raise MidiError("MIDI data starts with a data byte")
        # else: running status, `byte` is the first data byte

        kind = status & 0xF0
        channel = status & 0x0F
        size = 1 if kind in (0xC0, 0xD0) else 2

        if pos + size > len(data):
            break

        first = data[pos]
        second = data[pos + 1] if size == 2 else 0
        pos += size

        if kind == 0x90 and second > 0:
            open_notes.setdefault((channel, first), []).append(tick)
        elif kind == 0x80 or (kind == 0x90 and second == 0):
            starts = open_notes.get((channel, first))

            if starts:
                notes.append((channel, first, starts.pop(0), tick))
        elif kind == 0xC0:
            programs.setdefault(channel, first)

    # Notes that were never switched off end with the track.
    for (channel, pitch), starts in open_notes.items():
        for start in starts:
            notes.append((channel, pitch, start, max(tick, start + 1)))

    return name, notes, programs, tempo, time_signature


def parse_midi(data):
    if len(data) < 14 or data[:4] != b"MThd":
        raise MidiError("Not a MIDI file")

    header_length = struct.unpack(">I", data[4:8])[0]
    midi_format, track_count, division = struct.unpack(">HHH", data[8:14])

    if division & 0x8000:
        raise MidiError("SMPTE time code MIDI files are not supported")

    if midi_format == 2:
        raise MidiError("Format 2 MIDI files are not supported")

    pos = 8 + header_length
    tracks = []
    tempo = None
    time_signature = None

    while pos + 8 <= len(data) and len(tracks) < track_count:
        chunk_type = data[pos:pos + 4]
        length = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + 8 + length]
        pos += 8 + length

        if chunk_type != b"MTrk":
            continue

        name, notes, programs, track_tempo, track_signature = _parse_track(body)
        tracks.append({"name": name, "notes": notes, "programs": programs})

        if tempo is None and track_tempo is not None:
            tempo = track_tempo

        if time_signature is None and track_signature is not None:
            time_signature = track_signature

    return {
        "ticks_per_beat": division,
        "tempo": tempo or 500000,
        "time_signature": time_signature,
        "tracks": tracks,
    }


# ---------------------------------------------------------------------------
# Conversion to CS Sound tracks
# ---------------------------------------------------------------------------

def _tidy(notes):
    """Round to 1/16 of a step and trim notes that overlap a later note of the
    same pitch (the editor does not allow overlaps)."""
    by_pitch = {}

    for pitch, start, length in notes:
        start = round(start * 16) / 16
        length = max(MIN_LENGTH, round(length * 16) / 16)
        by_pitch.setdefault(pitch, []).append([start, length])

    result = []

    for pitch, items in by_pitch.items():
        items.sort()

        for index, (start, length) in enumerate(items):
            if index + 1 < len(items):
                next_start = items[index + 1][0]

                if start + length > next_start:
                    length = next_start - start

            if length >= MIN_LENGTH:
                result.append((pitch, start, length))

    return result


def build_import(parsed, max_steps):
    """-> dict(bpm, time_signature, end_step, tracks=[spec, ...]).

    A spec is {"name", "kind": "instrument" | "drums", "sound", "notes"}.
    Instrument notes are (pitch, start, length) in steps; drum notes are
    {part: {(pitch, start, length), ...}}.
    """
    scale = 4.0 / parsed["ticks_per_beat"]
    specs = []
    end_step = 0.0
    drum_parts = {}

    for track in parsed["tracks"]:
        channels = {}

        for channel, pitch, start, end in track["notes"]:
            channels.setdefault(channel, []).append((pitch, start * scale, (end - start) * scale))

        for channel in sorted(channels):
            notes = [n for n in channels[channel] if n[1] < max_steps]

            if not notes:
                continue

            if channel == DRUM_CHANNEL:
                for pitch, start, length in notes:
                    part = DRUM_MAP.get(pitch)

                    if part is not None:
                        drum_parts.setdefault(part, set()).add((60, round(start * 16) / 16, 1))
                        end_step = max(end_step, start + 1)

                continue

            tidy = [n for n in _tidy(notes) if n[1] < max_steps]

            if not tidy:
                continue

            end_step = max(end_step, max(s + l for _, s, l in tidy))
            program = track["programs"].get(channel, 0)
            label = track["name"] or f"MIDI ch {channel + 1}"

            specs.append({
                "name": label,
                "kind": "instrument",
                "sound": sound_for_program(program),
                "notes": tidy,
            })

    if drum_parts:
        specs.append({"name": "MIDI Drums", "kind": "drums", "sound": None, "notes": drum_parts})

    return {
        "bpm": max(20, min(300, int(round(60_000_000 / parsed["tempo"])))),
        "time_signature": parsed["time_signature"],
        "end_step": end_step,
        "tracks": specs,
    }
