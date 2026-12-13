"""Dance Interrupted soundtrack: the Bass Player funk groove, unchanged, plus
sound effects for the jump, the landing and the slap.

TIMES is the shared timeline: scene.py reads it so the animation and the
sound effects line up.
"""

import importlib.util
import os

import numpy as np

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "dance_groove", os.path.join(_here, "..", "bass-player", "music.py"))
groove = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(groove)

BPM = groove.BPM
TIMES = {
    "run": 7.85,      # the blonde woman starts her run-up (off screen)
    "jump": 8.12,     # takeoff
    "land": 8.42,     # lands on the stage
    "slap": 8.68,     # the slap connects
}


def whoosh(s, seconds):
    t = np.arange(s.samples(seconds)) / s.SR
    swell = np.sin(np.pi * t / seconds) ** 2
    return s.bandpass(s.noise(seconds, seed=21), 500, 3000) * swell


def thud(s):
    d = 0.25
    t = np.arange(s.samples(d)) / s.SR
    return (s.sine(70 + 60 * np.exp(-t / 0.02), d) * np.exp(-t / 0.07)
            + 0.4 * s.lowpass(s.noise(d, seed=22), 800) * np.exp(-t / 0.03))


def slap(s):
    d = 0.3
    t = np.arange(s.samples(d)) / s.SR
    crack = s.highpass(s.noise(d, seed=23), 1200) * np.exp(-t / 0.018)
    smack = s.bandpass(s.noise(d, seed=24), 300, 2500) * np.exp(-t / 0.045)
    body = s.sine(180 + 120 * np.exp(-t / 0.01), d) * np.exp(-t / 0.04)
    return crack + 0.6 * smack + 0.5 * body


def compose(s, seconds):
    song = s.Mix(seconds)
    song.add(groove.compose(s, seconds))
    song.add(whoosh(s, TIMES["land"] - TIMES["jump"] + 0.05), TIMES["jump"], gain=0.25, pan=-0.4)
    song.add(thud(s), TIMES["land"], gain=0.6, pan=-0.3)
    song.add(s.reverb(slap(s), seconds=0.6, mix=0.2), TIMES["slap"] - 0.005, gain=1.1, pan=-0.1)
    return song.buf
