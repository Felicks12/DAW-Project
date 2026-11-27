"""Audio effects engine (no UI yet).

Every track has an ordered `effects` list. audio.py runs the enabled effects
on a track's output block (mono float32) before the EQ and the mix.

Thread safety: the audio callback iterates the list on its own thread, so
the UI must REPLACE the list rather than edit it in place. Use add_effect,
remove_effect and move_effect below, which all do that.

To add an effect: subclass Effect, fill in PARAMS, implement process(), and
decorate the class with @register.
"""

import numpy as np

from synth_engine import SAMPLE_RATE

EFFECT_TYPES = {}


def register(cls):
    EFFECT_TYPES[cls.type_name] = cls
    return cls


class Effect:
    type_name = "Effect"
    instruments = ("all",)    # for the future browser filter, e.g. ("drums",)
    PARAMS = {}               # name -> (default, min, max)

    def __init__(self, **values):
        self.enabled = True
        self.params = {name: spec[0] for name, spec in self.PARAMS.items()}

        for name, value in values.items():
            self.set_param(name, value)

        self.reset()

    def reset(self):
        """Clear internal state (delay buffers, filter memory)."""

    def set_param(self, name, value):
        _, low, high = self.PARAMS[name]
        self.params[name] = float(min(high, max(low, value)))

    def process(self, block):
        """block: mono float32 array. Return an array of the same length."""
        return block

    def to_dict(self):
        return {
            "type": self.type_name,
            "enabled": self.enabled,
            "params": dict(self.params),
        }


@register
class Gain(Effect):
    type_name = "Gain"
    PARAMS = {"gain": (1.0, 0.0, 2.0)}

    def process(self, block):
        return (block * self.params["gain"]).astype(np.float32)


@register
class Distortion(Effect):
    type_name = "Distortion"
    PARAMS = {
        "drive": (4.0, 1.0, 20.0),
        "mix": (1.0, 0.0, 1.0),
        "level": (0.3, 0.05, 1.0),     # output level of the distorted signal
    }

    # Track audio is quiet (peaks around 0.1 - 0.3) and tanh only clips near
    # +-1, so the input is boosted by this fixed amount first. Tune it if the
    # effect sounds too mild or too harsh at drive = 1.
    INPUT_BOOST = 4.0

    def process(self, block):
        drive = self.params["drive"]
        mix = self.params["mix"]
        level = self.params["level"]

        wet = np.tanh(block * (drive * self.INPUT_BOOST)) * level
        return (block * (1.0 - mix) + wet * mix).astype(np.float32)


@register
class Delay(Effect):
    type_name = "Delay"
    PARAMS = {
        "time": (0.25, 0.02, 1.0),       # seconds
        "feedback": (0.35, 0.0, 0.95),
        "mix": (0.3, 0.0, 1.0),
    }

    def reset(self):
        self._len = SAMPLE_RATE + 256
        self._buf = np.zeros(self._len, dtype=np.float32)
        self._pos = 0

    def process(self, block):
        n = len(block)
        delay = max(1, int(self.params["time"] * SAMPLE_RATE))
        feedback = self.params["feedback"]
        mix = self.params["mix"]

        out = np.empty(n, dtype=np.float32)
        start = 0

        # Chunks are at most `delay` long so every read lands on samples
        # written before this chunk started (fully vectorised).
        while start < n:
            m = min(n - start, delay)
            idx = np.arange(m)
            echoed = self._buf[(self._pos - delay + idx) % self._len]
            chunk = block[start:start + m]

            self._buf[(self._pos + idx) % self._len] = chunk + feedback * echoed
            out[start:start + m] = chunk + mix * echoed

            self._pos = (self._pos + m) % self._len
            start += m

        return out


@register
class LowPass(Effect):
    type_name = "Low-Pass Filter"
    PARAMS = {"cutoff": (4000.0, 50.0, 18000.0)}    # Hz

    def reset(self):
        self._y = 0.0

    def process(self, block):
        # One-pole filter y[k] = r*y[k-1] + a*x[k], solved in closed form per
        # chunk of 64 samples (keeps r**-k far from float64 overflow).
        a = 1.0 - np.exp(-2.0 * np.pi * self.params["cutoff"] / SAMPLE_RATE)
        r = 1.0 - a

        x_all = block.astype(np.float64)
        out = np.empty(len(block), dtype=np.float32)

        for start in range(0, len(x_all), 64):
            x = x_all[start:start + 64]
            rk = r ** np.arange(len(x))
            y = r * rk * self._y + a * rk * np.cumsum(x / rk)
            out[start:start + len(x)] = y
            self._y = float(y[-1])

        return out


# ---------------------------------------------------------------------------
# Helpers for the rest of the app
# ---------------------------------------------------------------------------

def create_effect(type_name, **values):
    return EFFECT_TYPES[type_name](**values)


def effect_from_dict(data):
    """Rebuild an effect from to_dict() output; None if the type is unknown."""
    cls = EFFECT_TYPES.get(data.get("type"))

    if cls is None:
        return None

    params = {k: v for k, v in data.get("params", {}).items() if k in cls.PARAMS}
    effect = cls(**params)
    effect.enabled = bool(data.get("enabled", True))
    return effect


def add_effect(track, effect, index=None):
    effects = list(track.effects)
    effects.insert(len(effects) if index is None else index, effect)
    track.effects = effects
    return effect


def remove_effect(track, index):
    effects = list(track.effects)

    if 0 <= index < len(effects):
        del effects[index]

    track.effects = effects


def move_effect(track, src, dst):
    effects = list(track.effects)

    if not (0 <= src < len(effects)) or not (0 <= dst < len(effects)):
        return

    effects.insert(dst, effects.pop(src))
    track.effects = effects
