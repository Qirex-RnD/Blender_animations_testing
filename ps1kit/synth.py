"""Tiny numpy synthesiser for PS1-flavoured soundtracks.

Everything works on numpy arrays at 44.1 kHz: mono signals are 1-D, stereo
signals are shape (n, 2). A music script builds layers with the oscillators
and envelopes below, places them on a ``Mix`` and returns its buffer.
"""

import wave

import numpy as np

SR = 44100
_NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(note):
    """Frequency of a note name ('A4', 'C#3', 'Bb2') or MIDI number."""
    if isinstance(note, (int, float)):
        midi = note
    else:
        name, rest = note[0].upper(), note[1:]
        semis = _NOTES[name]
        while rest and rest[0] in "#b":
            semis += 1 if rest[0] == "#" else -1
            rest = rest[1:]
        midi = 12 * (int(rest) + 1) + semis
    return 440.0 * 2 ** ((midi - 69) / 12)


def samples(seconds):
    return max(int(round(seconds * SR)), 1)


# ---------------------------------------------------------------- oscillators
def _phase(freq, n, phase=0.0):
    inc = np.broadcast_to(np.asarray(freq, dtype=np.float64) / SR, (n,))
    ph = (phase + np.concatenate([[0.0], np.cumsum(inc[:-1])])) % 1.0
    return ph, np.array(inc)


def _blep(t, dt):
    """PolyBLEP correction: removes most aliasing from hard waveform edges."""
    y = np.zeros_like(t)
    m = t < dt
    x = t[m] / dt[m]
    y[m] = x + x - x * x - 1
    m = t > 1 - dt
    x = (t[m] - 1) / dt[m]
    y[m] = x * x + x + x + 1
    return y


def sine(freq, seconds, phase=0.0):
    ph, _ = _phase(freq, samples(seconds), phase)
    return np.sin(2 * np.pi * ph)


def saw(freq, seconds, phase=0.0):
    ph, dt = _phase(freq, samples(seconds), phase)
    return 2 * ph - 1 - _blep(ph, dt)


def square(freq, seconds, duty=0.5, phase=0.0):
    ph, dt = _phase(freq, samples(seconds), phase)
    y = np.where(ph < duty, 1.0, -1.0)
    return y + _blep(ph, dt) - _blep((ph + 1 - duty) % 1.0, dt)


def triangle(freq, seconds, phase=0.0):
    ph, _ = _phase(freq, samples(seconds), phase)
    return 4 * np.abs(ph - 0.5) - 1


def noise(seconds, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, samples(seconds))


def bell(freq, seconds, brightness=1.0):
    """FM bell: inharmonic and glassy."""
    t = np.arange(samples(seconds)) / SR
    index = brightness * 3.0 * np.exp(-t * 2.5)
    return np.sin(2 * np.pi * freq * t + index * np.sin(2 * np.pi * freq * 3.5 * t))


# ------------------------------------------------------------------ envelopes
def adsr(seconds, attack=0.01, decay=0.1, sustain=0.7, release=0.2):
    """Envelope for a note held for ``seconds`` (release happens inside that time)."""
    n = samples(seconds)
    t = np.arange(n) / SR
    a = max(attack, 1e-4)
    env = np.where(t < a, t / a, sustain + (1 - sustain) * np.exp(-(t - a) / max(decay, 1e-4)))
    env *= np.clip((seconds - t) / max(release, 1e-4), 0, 1)
    return env


def ramp(seconds, start, end):
    return np.linspace(start, end, samples(seconds))


# -------------------------------------------------------------------- filters
def _fft_filter(x, response):
    x = np.asarray(x, dtype=np.float64)
    n = x.shape[0]
    size = 1 << int(np.ceil(np.log2(n + 1)))
    f = np.fft.rfftfreq(size, 1 / SR)
    spec = np.fft.rfft(x, size, axis=0)
    h = response(f)
    spec *= h[:, None] if x.ndim == 2 else h
    return np.fft.irfft(spec, size, axis=0)[:n]


def lowpass(x, cutoff, order=2):
    """Gentle Butterworth-shaped low-pass over a whole signal."""
    return _fft_filter(x, lambda f: 1 / np.sqrt(1 + (f / cutoff) ** (2 * order)))


def highpass(x, cutoff, order=2):
    return _fft_filter(x, lambda f: 1 / np.sqrt(1 + (cutoff / np.maximum(f, 1e-3)) ** (2 * order)))


def bandpass(x, low, high, order=2):
    return highpass(lowpass(x, high, order), low, order)


def _comb(x, delay, gain):
    y = x.copy()
    for s in range(delay, len(x), delay):
        e = min(s + delay, len(x))
        y[s:e] += gain * y[s - delay:e - delay]
    return y


def _allpass(x, delay, gain):
    y = -gain * x
    y[delay:] += x[:-delay]
    for s in range(delay, len(x), delay):
        e = min(s + delay, len(x))
        y[s:e] += gain * y[s - delay:e - delay]
    return y


def reverb(x, seconds=2.5, mix=0.3, damp=5000.0, predelay=0.02):
    """Schroeder hall reverb, in the spirit of the PS1 sound chip's reverb.

    seconds: decay time (RT60). mix: wet level. damp: wet low-pass in Hz.
    """
    x = to_stereo(x)
    pre = int(predelay * SR)
    wet = np.zeros_like(x)
    combs = (0.0297, 0.0371, 0.0411, 0.0437)
    for ch, spread in ((0, 0.0), (1, 0.0011)):
        src = np.concatenate([np.zeros(pre), x[:, ch]])[: len(x)]
        acc = np.zeros(len(x))
        for c in combs:
            d = int((c + spread) * SR)
            g = 10 ** (-3 * d / (seconds * SR))
            acc += _comb(src, d, g)
        acc /= len(combs)
        for a in (0.005, 0.0017):
            acc = _allpass(acc, int((a + spread / 3) * SR), 0.5)
        wet[:, ch] = acc
    wet = lowpass(wet, damp)
    return x + wet * mix


def echo(x, seconds=0.375, feedback=0.45, mix=0.4, taps=6):
    """Ping-pong delay: each repeat bounces between left and right."""
    x = to_stereo(x)
    out = x.copy()
    d = int(seconds * SR)
    mono = x.mean(axis=1)
    for k in range(1, taps + 1):
        if k * d >= len(x):
            break
        side = 0 if k % 2 else 1
        out[k * d:, side] += mono[: len(x) - k * d] * (feedback ** k) * mix
    return out


# ---------------------------------------------------------------------- mixing
def to_stereo(x):
    x = np.asarray(x, dtype=np.float64)
    return np.column_stack([x, x]) if x.ndim == 1 else x


class Mix:
    """A stereo timeline ``seconds`` long. Place sounds on it with ``add``."""

    def __init__(self, seconds):
        self.seconds = seconds
        self.buf = np.zeros((samples(seconds), 2))

    def add(self, x, at=0.0, gain=1.0, pan=0.0):
        """Place x (mono or stereo) starting at ``at`` seconds. pan: -1 left .. 1 right."""
        x = np.asarray(x, dtype=np.float64)
        start = int(round(at * SR))
        if start >= len(self.buf):
            return self
        if x.ndim == 1:
            angle = (np.clip(pan, -1, 1) + 1) * np.pi / 4
            x = np.column_stack([x * np.cos(angle), x * np.sin(angle)]) * np.sqrt(2)
        end = min(start + len(x), len(self.buf))
        self.buf[start:end] += x[: end - start] * gain
        return self


def master(buf, peak=0.89, fade_in=0.02, fade_out=1.5):
    """Soft-clip, normalise and fade the finished mix."""
    buf = to_stereo(buf).copy()
    buf -= buf.mean(axis=0)
    m = np.max(np.abs(buf)) or 1.0
    buf = np.tanh(buf / m * 1.2) / np.tanh(1.2)
    n = len(buf)
    fi, fo = samples(fade_in), min(samples(fade_out), n)
    buf[:fi] *= np.linspace(0, 1, fi)[:, None]
    buf[n - fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    return buf * peak


def write_wav(path, buf):
    data = (np.clip(to_stereo(buf), -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
