"""Night Forest soundtrack: a slow, moody synth piece in A minor.

96 BPM, four bars (Am - F - Dm - E): a warm detuned pad, a soft bass, a
plucky arpeggio with ping-pong echo, night wind, and a bell as the gate
comes into view. Everything goes through a big hall reverb.
"""

import numpy as np

BPM = 96
CHORDS = [
    ("A1", ["A3", "C4", "E4"], ["A4", "C5", "E5", "A5"]),
    ("F1", ["F3", "A3", "C4"], ["F4", "A4", "C5", "F5"]),
    ("D2", ["D3", "F3", "A3"], ["D4", "F4", "A4", "D5"]),
    ("E2", ["E3", "G#3", "B3"], ["E4", "G#4", "B4", "E5"]),
]


def compose(s, seconds):
    beat = 60 / BPM
    bar = 4 * beat
    song = s.Mix(seconds)
    rng = np.random.default_rng(1)

    # Pad: three slightly detuned saws per chord note, slow swell.
    pad = s.Mix(seconds)
    for i, (_, notes, _) in enumerate(CHORDS):
        t0 = i * bar
        length = bar + 0.9
        env = s.adsr(length, attack=0.9, decay=0.6, sustain=0.8, release=0.9)
        for note in notes:
            for cents, pan in ((-9, -0.6), (0, 0.0), (9, 0.6)):
                f = s.hz(note) * 2 ** (cents / 1200)
                pad.add(s.saw(f, length, phase=rng.random()) * env, t0, gain=0.05, pan=pan)
    song.add(s.lowpass(pad.buf, 1100))

    # Bass: root notes on beats 1 and 3, a sine with a little saw for bite.
    bass = s.Mix(seconds)
    for i, (root, _, _) in enumerate(CHORDS):
        for b in (0, 2):
            f = s.hz(root) * 2
            d = beat * 2
            tone = 0.85 * s.sine(f, d) + 0.25 * s.saw(f, d) + 0.4 * s.sine(f / 2, d)
            bass.add(tone * s.adsr(d, 0.01, 0.5, 0.45, 0.2), i * bar + b * beat, gain=0.32)
    song.add(s.lowpass(bass.buf, 500))

    # Arpeggio: 8th-note pulse-wave plucks from bar 2, echoing left and right.
    arp = s.Mix(seconds)
    pattern = [0, 1, 2, 3, 2, 1, 2, 1]
    for i, (_, _, tones) in enumerate(CHORDS):
        if i == 0:
            continue
        for k, idx in enumerate(pattern):
            d = beat * 0.5
            f = s.hz(tones[idx])
            pluck = s.square(f, d, duty=0.25) * s.adsr(d, 0.003, 0.12, 0.0, 0.05)
            arp.add(pluck, i * bar + k * d, gain=0.07 * (0.8 + 0.2 * (k % 2 == 0)))
    arp_buf = s.echo(s.lowpass(arp.buf, 3200), seconds=beat * 0.75, feedback=0.5, mix=0.6)
    song.add(arp_buf)

    # Bell as the torii comes into view (bar 3 and 4).
    for at, note in ((2 * bar, "A5"), (3 * bar, "E5"), (3 * bar + 2 * beat, "B5")):
        song.add(s.bell(s.hz(note), 3.0) * s.adsr(3.0, 0.002, 0.9, 0.0, 0.3), at, gain=0.1, pan=0.3)

    # Night wind: band-passed noise that swells and fades.
    wind = s.bandpass(s.noise(seconds, seed=3), 250, 1400)
    t = np.arange(len(wind)) / s.SR
    wind *= 0.5 + 0.5 * np.sin(2 * np.pi * t / 7.0 - 1.2)
    song.add(np.column_stack([wind, np.roll(wind, 900)]), gain=0.07)

    return s.reverb(song.buf, seconds=3.2, mix=0.45, damp=4500)
