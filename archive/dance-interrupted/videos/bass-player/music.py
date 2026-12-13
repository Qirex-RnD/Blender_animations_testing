"""Bass Player soundtrack: a simple funk groove in E.

96 BPM, four bars of 16th-note funk: a slap-style bass line with octave pops
and muted ghost notes, a tight drum kit, and clav-style chord stabs. The
last bar runs up the neck and lands on a final low E.

RIFF is also read by scene.py so the bassist's hands follow the notes.
"""

import numpy as np

BPM = 96
STEP = 60 / BPM / 4  # one 16th note, in seconds

# Each bar: (16th-note step, note, length in 16ths). "x" is a muted ghost note.
RIFF = [
    [(0, "E1", 2), (2, "x", 1), (3, "E1", 1), (4, "E2", 1), (6, "E1", 1), (7, "D2", 1),
     (8, "E2", 1), (10, "G1", 1), (11, "x", 1), (12, "A1", 2), (14, "B1", 1), (15, "D2", 1)],
    [(0, "E1", 2), (2, "x", 1), (3, "E1", 1), (4, "E2", 1), (5, "x", 1), (6, "G2", 1),
     (7, "E2", 1), (8, "D2", 1), (9, "E1", 1), (10, "G1", 1), (12, "A1", 1), (13, "A#1", 1),
     (14, "B1", 2)],
    [(0, "A1", 2), (2, "x", 1), (3, "A1", 1), (4, "A2", 1), (6, "A1", 1), (7, "G2", 1),
     (8, "A2", 1), (10, "C2", 1), (11, "x", 1), (12, "C#2", 1), (13, "D2", 1), (14, "D#2", 2)],
    [(0, "E1", 2), (2, "x", 1), (3, "E1", 1), (4, "E2", 1), (6, "D2", 1), (7, "E2", 1),
     (8, "G2", 1), (9, "A2", 1), (10, "B2", 1), (11, "D3", 1), (12, "E1", 4)],
]

# Drum pattern per bar (16th steps). The last bar stops after the final hit.
KICK = (0, 7, 10)
SNARE = (4, 12)
GHOST_SNARE = (9, 15)
OPEN_HAT = (14,)
FINAL_STEP = 3 * 16 + 12  # the last note of the song

# Clav stabs: (step, length in 16ths); chord per bar.
STABS = ((2, 1), (6, 1), (10, 1), (13, 1))
CHORDS = [
    ["D4", "F#4", "G4", "B4"],    # Em9
    ["D4", "F#4", "G4", "B4"],
    ["C#4", "E4", "G4", "B4"],    # A9
    ["D4", "F#4", "G4", "B4"],
]


def midi(note):
    import math
    from ps1kit import synth
    return round(69 + 12 * math.log2(synth.hz(note) / 440))


def events():
    """Every bass note: dict(t, note, seconds, ghost, pop)."""
    out = []
    for b, bar in enumerate(RIFF):
        for step, note, length in bar:
            ghost = note == "x"
            out.append(dict(t=(b * 16 + step) * STEP, note=note, seconds=length * STEP,
                            ghost=ghost, pop=(not ghost and midi(note) >= 40)))
    return out


# ------------------------------------------------------------------ voices
def bass_note(s, note, seconds, pop):
    f = s.hz(note)
    t = np.arange(s.samples(seconds)) / s.SR
    body = 0.65 * s.saw(f, seconds) + 0.25 * s.square(f, seconds, 0.5)
    dark = s.lowpass(body, 650 if pop else 420)
    bright = s.lowpass(body, 4500 if pop else 2200)
    snap = np.exp(-t / (0.07 if pop else 0.035))       # quick filter "bite"
    tone = dark * (1 - snap) + bright * snap + 0.75 * s.sine(f, seconds)
    return tone * s.adsr(seconds, 0.002, 0.2, 0.6, 0.03)


def ghost_note(s):
    d = STEP * 0.8
    t = np.arange(s.samples(d)) / s.SR
    thump = s.lowpass(s.noise(d, seed=5), 900) * np.exp(-t / 0.012)
    return thump + 0.6 * s.sine(s.hz("E2"), d) * np.exp(-t / 0.018)


def kick(s):
    d = 0.35
    t = np.arange(s.samples(d)) / s.SR
    f = 46 + 110 * np.exp(-t / 0.025)
    return s.sine(f, d) * np.exp(-t / 0.16) + 0.3 * s.lowpass(s.noise(d, 1), 2500) * np.exp(-t / 0.004)


def snare(s, seed=2):
    d = 0.25
    t = np.arange(s.samples(d)) / s.SR
    body = 0.6 * s.sine(190, d) * np.exp(-t / 0.045)
    rattle = s.bandpass(s.noise(d, seed), 1500, 8000) * np.exp(-t / 0.075)
    return body + rattle


def hat(s, open_=False, seed=3):
    d = 0.3 if open_ else 0.06
    t = np.arange(s.samples(d)) / s.SR
    return s.highpass(s.noise(d, seed), 7000) * np.exp(-t / (0.11 if open_ else 0.014))


def stab(s, notes, seconds):
    t = np.arange(s.samples(seconds)) / s.SR
    x = sum(s.square(s.hz(n), seconds, 0.22) for n in notes) / len(notes)
    x = s.bandpass(x, 400, 3500)
    return x * np.exp(-t / 0.07) * s.adsr(seconds, 0.002, 0.1, 1.0, 0.02)


# --------------------------------------------------------------------- song
def compose(s, seconds):
    bass = s.Mix(seconds)
    for e in events():
        if e["ghost"]:
            bass.add(ghost_note(s), e["t"], gain=0.5)
        else:
            bass.add(bass_note(s, e["note"], e["seconds"] + 0.02, e["pop"]), e["t"],
                     gain=0.62 if e["pop"] else 0.55)

    drums = s.Mix(seconds)
    room = s.Mix(seconds)    # the parts that get a little reverb
    for bar in range(len(RIFF)):
        for step in range(16):
            n = bar * 16 + step
            if n > FINAL_STEP:
                break
            at = n * STEP
            if step in KICK or n == FINAL_STEP:
                drums.add(kick(s), at, gain=0.55)
            if step in SNARE:
                room.add(snare(s), at, gain=0.42)
            elif step in GHOST_SNARE:
                room.add(snare(s, seed=step), at, gain=0.1)
            if n == FINAL_STEP:
                room.add(hat(s, True, seed=9), at, gain=0.25)
            elif step in OPEN_HAT:
                drums.add(hat(s, True), at, gain=0.12, pan=0.3)
            else:
                drums.add(hat(s, seed=n), at, gain=0.13 if step % 2 == 0 else 0.07, pan=0.3)
        for step, length in STABS:
            n = bar * 16 + step
            if n < FINAL_STEP:
                room.add(stab(s, CHORDS[bar], length * STEP), n * STEP, gain=0.16, pan=-0.35)

    song = s.Mix(seconds)
    song.add(bass.buf)
    song.add(drums.buf)
    song.add(s.reverb(room.buf, seconds=1.1, mix=0.25, damp=6000))
    return song.buf
