"""Kitchen Reflex Ball soundtrack: a playful pizzicato-and-marimba groove at 120 BPM.

HITS is the shared choreography: scene.py reads it, so every punch you see
lands with a rubbery thwack here. For the first two bars the man and the woman
punch to their own rhythms (the band is sparse); from beat 8 they are in
unison and the full kit comes in. They finish together on beat 18.

MISSES (three each) are the beats where a swing misses and the ball bonks its owner in the
face instead; the last one catches the man out just after the big finish.
"""

import numpy as np

BPM = 120
BEAT = 60 / BPM            # 12 frames at 24 fps, so punches land exactly on frames

# Beats on which each person's fist meets the ball. Fists alternate: right first.
UNISON = [8, 9, 10, 10.5, 11, 12, 13, 14, 14.5, 15, 15.5, 16, 17, 18]
HITS = {
    "man": [1, 2, 3, 4, 4.5, 5, 6, 7] + UNISON + [19],
    "woman": [2.5, 3.5, 4.5, 5, 5.5, 6.5] + UNISON,
}
MISSES = {"man": [5, 13, 19], "woman": [3.5, 6.5, 13]}
UNISON_BEAT, FINAL_BEAT = UNISON[0], UNISON[-1]

CHORDS = [("F2", "A3", "C4", "E4"), ("D2", "F3", "A3", "C4"), ("G2", "A#3", "D4", "F4"),
          ("C2", "A#3", "E4", "G4"), ("F2", "A3", "C4", "E4")]
# (beat in bar, chord tone or note) for the marimba tune, one list per bar
TUNE = [
    [(0, "C5"), (1.5, "A4"), (2, "C5"), (3, "E5")],
    [(0, "D5"), (1.5, "C5"), (2, "A4"), (3, "F4")],
    [(0, "D5"), (0.5, "D5"), (1, "F5"), (2, "D5"), (2.5, "A#4"), (3, "G4"), (3.5, "A4")],
    [(0, "A#4"), (0.5, "C5"), (1, "E5"), (2, "G5"), (2.5, "E5"), (3, "D5"), (3.5, "C5")],
    [(0, "A5"), (0.5, "G5"), (1, "E5"), (2, "F5")],
]


def tvec(s, d):
    return np.arange(s.samples(d)) / s.SR


def pizz(s, note, d=0.4):
    f, t = s.hz(note), tvec(s, d)
    x = 0.6 * s.triangle(f, d) + 0.4 * s.lowpass(s.saw(f, d), 1400)
    return x * np.exp(-t / 0.13) * s.adsr(d, 0.002, 0.1, 1.0, 0.05)


def marimba(s, note, d=0.5):
    f, t = s.hz(note), tvec(s, d)
    return (s.sine(f, d) * np.exp(-t / 0.16) + 0.35 * s.sine(f * 3.9, d) * np.exp(-t / 0.03)) * s.adsr(
        d, 0.001, 0.1, 1.0, 0.05)


def kick(s):
    t = tvec(s, 0.3)
    return s.sine(48 + 100 * np.exp(-t / 0.025), 0.3) * np.exp(-t / 0.12)


def clap(s):
    t = tvec(s, 0.2)
    env = np.exp(-t / 0.05) + 0.7 * np.exp(-np.abs(t - 0.012) / 0.003)
    return s.bandpass(s.noise(0.2, 4), 900, 5000) * env


def shaker(s, seed):
    t = tvec(s, 0.08)
    return s.highpass(s.noise(0.08, seed), 5500) * np.exp(-((t - 0.02) / 0.016) ** 2)


def thwack(s, pitch, seed):
    """A fist on a rubber ball: a short slap over a hollow, falling 'tonk'."""
    d = 0.22
    t = tvec(s, d)
    slap = s.bandpass(s.noise(d, seed), 700, 4200) * np.exp(-t / 0.011)
    body = s.sine(pitch * (1 + 0.9 * np.exp(-t / 0.014)), d) * np.exp(-t / 0.05)
    return 0.8 * slap + body


def bonk(s, pitch, seed):
    """Rubber ball meets face: a round, hollow knock with a wobble and a small slap."""
    d = 0.4
    t = tvec(s, d)
    f = pitch * (1 + 1.2 * np.exp(-t / 0.02)) * (1 + 0.05 * np.sin(2 * np.pi * 13 * t))
    knock = s.sine(f, d) * np.exp(-t / 0.1) + 0.4 * s.sine(f * 2.7, d) * np.exp(-t / 0.03)
    return knock + 0.5 * s.bandpass(s.noise(d, seed), 500, 2500) * np.exp(-t / 0.012)


def whiff(s):
    """A fist going past the ball."""
    d = 0.16
    return s.bandpass(s.noise(d, 81), 600, 2600) * np.sin(np.pi * tvec(s, d) / d) ** 2


def womp(s, note, d):
    """Sad little trombone note, sliding down."""
    f = s.hz(note) * (1 - 0.06 * np.linspace(0, 1, s.samples(d)) ** 2)
    return s.lowpass(s.saw(f, d), 900) * s.adsr(d, 0.03, 0.2, 0.7, 0.12)


def twang(s, pitch, d):
    """The elastic stretching out and snapping back: pitch rises, then falls."""
    t = tvec(s, d)
    stretch = np.sin(np.pi * np.minimum(t / d, 1))
    f = pitch * (1 + 0.8 * stretch) * (1 + 0.03 * np.sin(2 * np.pi * 19 * t))
    return s.lowpass(s.triangle(f, d), 2200) * stretch ** 1.5


def compose(s, seconds):
    dry, room = s.Mix(seconds), s.Mix(seconds)
    for bar, chord in enumerate(CHORDS):
        full = bar * 4 >= UNISON_BEAT
        for i in range(8):
            beat = bar * 4 + i / 2
            if beat > FINAL_BEAT:
                break
            at = beat * BEAT
            if i in (0, 3, 4, 6) or beat == FINAL_BEAT:
                root = s.hz(chord[0]) * (1.5 if i in (3, 6) and beat != FINAL_BEAT else 1)
                dry.add(pizz(s, 69 + 12 * np.log2(root / 440), 0.45), at, 0.62)
            if i % 2 == 1:
                for k, n in enumerate(chord[1:]):
                    room.add(pizz(s, n, 0.2), at, 0.14, pan=-0.4 + 0.2 * k)
            dry.add(shaker(s, 40 + i), at, 0.12 if i % 2 else 0.07, pan=0.4)
            if full and (i in (0, 4) or i == 7):
                dry.add(kick(s), at, 0.55)
            if full and i in (2, 6):
                room.add(clap(s), at, 0.24, pan=0.1)
        for beat, note in TUNE[bar]:
            room.add(marimba(s, note), (bar * 4 + beat) * BEAT, 0.32, pan=0.2)
    room.add(marimba(s, "F5", 0.9), (FINAL_BEAT + 1) * BEAT, 0.3)
    dry.add(pizz(s, "F2", 0.6), (FINAL_BEAT + 1) * BEAT, 0.6)

    for who, pitch, pan in (("man", 210, 0.45), ("woman", 290, -0.45)):
        hits = HITS[who]
        for i, beat in enumerate(hits):
            gap = (hits[i + 1] - beat if i + 1 < len(hits) else 1.2) * BEAT
            if beat in MISSES[who]:
                room.add(whiff(s), beat * BEAT - 0.14, 0.3, pan=pan)
                room.add(bonk(s, pitch * 0.8, 70 + i % 5), beat * BEAT, 0.85, pan=pan * 0.6)
            else:
                room.add(thwack(s, pitch, 60 + i % 5), beat * BEAT, 0.62, pan=pan)
            dry.add(twang(s, pitch * 1.5, gap * 0.9), beat * BEAT + 0.02, 0.05, pan=pan)

    room.add(womp(s, "C3", 0.3), 20 * BEAT, 0.3)
    room.add(womp(s, "B2", 0.55), 20.75 * BEAT, 0.3)

    song = s.Mix(seconds)
    song.add(dry.buf)
    song.add(s.reverb(room.buf, seconds=0.6, mix=0.18, damp=6000))
    return song.buf
