"""Soundtrack for Wrapped 2026: bright pop-house at 120 BPM in A minor.

One bar is two seconds and every story card starts on a downbeat. The intro
builds for a bar and drops at 2 s; whooshes lead into each new card; the
top-venues card and the summary land on impacts after short build-ups. The
hours counter gets a rising zip and the number-one-song reveal gets a roll of
ticks.

``analyse`` gives per-frame loudness of the kick, bass and hats, so the
graphics can move with the actual audio.
"""

import numpy as np

BPM = 120
BEAT = 60 / BPM
BAR = 4 * BEAT
SIXTEENTH = BEAT / 4

# Story cards: (name, start time). Each lasts until the next one starts.
CARDS = [("intro", 0.0), ("hours", 4.0), ("crew", 8.0), ("reactions", 12.0),
         ("venues", 18.0), ("song", 24.0), ("summary", 28.0)]
END = 34.0
TIMES = {
    "drop": 2.0,              # intro drop: WRAPPED slams in
    "count": (4.6, 6.0),      # hours counter runs
    "venues": 18.0,           # impact: trading card spins in
    "reveal_roll": (24.7, 25.9),  # ticks build up to the number one song
    "summary": 28.0,          # impact: summary card
}

# Am - F - C - G: (bass root, chord voicing)
PROG = [("A1", ["A3", "C4", "E4", "A4"]), ("F1", ["F3", "A3", "C4", "F4"]),
        ("C2", ["G3", "C4", "E4", "G4"]), ("G1", ["G3", "B3", "D4", "G4"])]

# Lead hook (A minor pentatonic), two bars: (sixteenth, note, length in sixteenths)
HOOK = [(0, "E5", 2), (2, "G5", 2), (4, "A5", 3), (8, "G5", 2), (10, "E5", 2), (12, "D5", 2), (14, "C5", 2),
        (16, "D5", 2), (18, "E5", 4), (24, "C5", 2), (26, "A4", 2), (28, "C5", 2), (30, "D5", 2)]


def roll_ticks():
    """Times of the reveal roll's ticks: fast at first, slowing to a stop."""
    a0, a1 = TIMES["reveal_roll"]
    ticks, tt, gap = [], a0, 0.035
    while tt < a1 - 0.05:
        ticks.append(tt)
        gap *= 1.12
        tt += gap
    return ticks


def _bars():
    return int(round(END / BAR))


def _kick_bars(bar):
    """Which beats of a bar have a kick (the build-ups drop it)."""
    if bar == 0:
        return []
    if bar == 8:            # break before the top-venues card
        return [0, 1]
    if bar == 13:           # snare build before the summary
        return [0, 1, 2]
    return [0, 1, 2, 3]


# ----------------------------------------------------------------- sounds
def kick(s):
    n = s.samples(0.45)
    t = np.arange(n) / s.SR
    f = 46 + 120 * np.exp(-t / 0.03)
    x = np.sin(2 * np.pi * np.cumsum(f) / s.SR) * np.exp(-t / 0.22)
    x[: int(0.003 * s.SR)] += 0.5
    return np.tanh(1.6 * x)


def clap(s, seed=0):
    n = s.samples(0.3)
    t = np.arange(n) / s.SR
    env = np.exp(-t / 0.09)
    for d in (0.0, 0.011, 0.022):
        env += 0.8 * np.exp(-np.maximum(t - d, 0) / 0.006) * (t >= d)
    return s.bandpass(s.noise(0.3, seed), 900, 4200) * env * 0.9


def hat(s, length=0.05, seed=0):
    t = np.arange(s.samples(length * 4)) / s.SR
    return s.highpass(s.noise(length * 4, seed), 7500) * np.exp(-t / length)


def crash(s, seed=0):
    t = np.arange(s.samples(1.6)) / s.SR
    return s.highpass(s.noise(1.6, seed), 5000) * np.exp(-t / 0.5) * 0.7


def stab(s, notes, length=0.22, cutoff=3800):
    x = 0
    for nt in notes:
        f = s.hz(nt)
        for detune in (-0.12, 0.0, 0.12):
            x = x + s.saw(f * 2 ** (detune / 12), length, phase=np.random.default_rng(len(nt)).random())
    x = s.lowpass(x, cutoff) * s.adsr(length, 0.004, 0.09, 0.25, 0.06)
    return x / (3 * len(notes))


def pad(s, notes, length):
    x = 0
    for nt in notes:
        x = x + s.saw(s.hz(nt) * 0.5 * 2 ** (0.08 / 12), length) + s.saw(s.hz(nt) * 0.5, length)
    return s.lowpass(x, 900) * s.adsr(length, 0.25, 0.4, 0.8, 0.3) / (2 * len(notes))


def bass(s, note, length):
    f = s.hz(note)
    x = s.lowpass(s.saw(f, length) * 0.7 + s.square(f, length, 0.5) * 0.3, 700, order=3)
    x += s.sine(f, length) * 0.8
    return x * s.adsr(length, 0.004, 0.12, 0.55, 0.03)


def pluck(s, note, length):
    f = s.hz(note)
    x = s.square(f, length + 0.2, 0.3) * 0.6 + s.saw(f * 2, length + 0.2) * 0.2
    return s.lowpass(x, 3200) * s.adsr(length + 0.2, 0.003, 0.16, 0.25, 0.12)


def whoosh(s, length=0.9, seed=5):
    """Filtered noise that swells up to its end (lands on a card change)."""
    n = s.samples(length)
    u = np.linspace(0, 1, n)
    src = s.noise(length, seed)
    out = np.zeros(n)
    bands = [(300, 900), (600, 1800), (1200, 3600), (2400, 7200), (4800, 12000)]
    for i, (lo, hi) in enumerate(bands):
        c = i / (len(bands) - 1)
        w = np.clip(1 - np.abs(u - c) * (len(bands) - 1), 0, 1)
        out += s.bandpass(src, lo, hi) * w
    return out * u ** 2


def riser(s, length):
    n = s.samples(length)
    u = np.linspace(0, 1, n)
    f = 180 * 2 ** (3 * u)
    tone = np.sin(2 * np.pi * np.cumsum(f) / s.SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / s.SR)
    return (tone * 0.5 + s.highpass(s.noise(length, 9), 2000) * 0.6) * u ** 2


def impact(s):
    t = np.arange(s.samples(2.0)) / s.SR
    f = 34 + 70 * np.exp(-t / 0.08)
    boom = np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f) / s.SR) * np.exp(-t / 0.6)) * 0.9
    cr = crash(s, 11)
    boom[: len(cr)] += cr * 0.8
    return boom


def zip_up(s, length):
    """Rising blip-sweep for a number counting up."""
    n = s.samples(length)
    u = np.linspace(0, 1, n)
    f = 400 * 2 ** (2.2 * (1 - (1 - u) ** 3))
    gate = (np.sin(2 * np.pi * np.cumsum(28 * (1 - u) + 6) / s.SR) > 0).astype(float)
    return np.sin(2 * np.pi * np.cumsum(f) / s.SR) * (0.4 + 0.6 * gate) * (1 - u) ** 0.3 * 0.35


def ding(s, note="A5"):
    return s.bell(s.hz(note), 1.2, 0.8) * np.exp(-np.arange(s.samples(1.2)) / s.SR / 0.35) * 0.5


def tick(s):
    t = np.arange(s.samples(0.03)) / s.SR
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.006) * 0.5


# ------------------------------------------------------------------- song
def _render(s, seconds):
    rng = np.random.default_rng(7)
    drums, music, fx = s.Mix(seconds), s.Mix(seconds), s.Mix(seconds)
    stems = {"kick": s.Mix(seconds), "bass": s.Mix(seconds), "hats": s.Mix(seconds)}
    k, cl = kick(s), clap(s)
    kicks = []
    for bar in range(_bars()):
        t0 = bar * BAR
        root, chord = PROG[bar % 4]
        for b in _kick_bars(bar):
            drums.add(k, t0 + b * BEAT, 0.95)
            stems["kick"].add(k, t0 + b * BEAT)
            kicks.append(t0 + b * BEAT)
        # claps on 2 and 4 (the intro and builds roll faster)
        if bar == 0:
            for i in range(8):
                drums.add(clap(s, i), t0 + i * BEAT / 2, 0.25 + 0.5 * i / 7)
        elif bar == 13:     # snare build: eighths, then sixteenths
            hits = [t0 + j * BEAT / 2 for j in range(4)] + [t0 + BAR / 2 + j * SIXTEENTH for j in range(8)]
            for i, at in enumerate(hits):
                drums.add(clap(s, i), at, 0.3 + 0.5 * i / (len(hits) - 1))
        else:
            for b in (1, 3):
                drums.add(cl, t0 + b * BEAT, 0.6)
        # hats: offbeat open-ish hats and quiet sixteenth ticks
        if bar > 0:
            for i in range(16):
                if i % 4 == 2:
                    h = hat(s, 0.09, int(rng.integers(1000)))
                    drums.add(h, t0 + i * SIXTEENTH, 0.32, pan=0.2)
                    stems["hats"].add(h, t0 + i * SIXTEENTH)
                elif i % 2 == 1:
                    drums.add(hat(s, 0.025, int(rng.integers(1000))), t0 + i * SIXTEENTH, 0.12, pan=-0.25)
        # bass: offbeat roots with octave pickups (stops halfway through the break)
        if bar > 0:
            octave = root[:-1] + str(int(root[-1]) + 1)
            for pos, note, ln in ((2, root, 2), (6, root, 2), (7, octave, 1), (10, root, 2), (14, root, 1),
                                  (15, octave, 1)):
                if bar == 8 and pos >= 8:
                    break
                x = bass(s, note, ln * SIXTEENTH * 0.9)
                music.add(x, t0 + pos * SIXTEENTH, 0.6)
                stems["bass"].add(x, t0 + pos * SIXTEENTH)
        # chords: offbeat stabs over a soft pad (filtered in the intro)
        cutoff = 1200 + 2600 * (bar > 0)
        for i in (2, 6, 10, 14):
            if bar == 8 and i > 6:
                break
            music.add(stab(s, chord, 0.2, cutoff), t0 + i * SIXTEENTH, 0.5)
        music.add(pad(s, chord, BAR), t0, 0.35)
        # lead hook in the busier sections
        if 4 <= bar <= 7 or 9 <= bar <= 11 or bar >= 14:
            for pos, note, ln in HOOK:
                if (pos >= 16) != (bar % 2 == 1):
                    continue
                at = t0 + (pos % 16) * SIXTEENTH
                music.add(pluck(s, note, ln * SIXTEENTH), at, 0.22, pan=0.15)

    # side-chain: duck the music under each kick
    t = np.arange(len(music.buf)) / s.SR
    duck = np.ones(len(t))
    for kt in kicks:
        m = t >= kt
        duck[m] = np.minimum(duck[m], 1 - 0.55 * np.exp(-(t[m] - kt) / 0.11))
    music.buf *= duck[:, None]
    music.buf = s.echo(music.buf, seconds=3 * SIXTEENTH, feedback=0.3, mix=0.18, taps=4)

    # transitions and effects
    for name, start in CARDS[1:]:
        fx.add(whoosh(s), start - 0.9, 0.35)
        fx.add(crash(s, int(start)), start, 0.3)
    fx.add(riser(s, BAR - 0.25), TIMES["drop"] - BAR + 0.25, 0.25)
    fx.add(impact(s), TIMES["drop"], 0.6)
    fx.add(riser(s, BAR), TIMES["venues"] - BAR, 0.3)
    fx.add(impact(s), TIMES["venues"], 0.75)
    fx.add(riser(s, BAR), TIMES["summary"] - BAR, 0.3)
    fx.add(impact(s), TIMES["summary"], 0.75)
    c0, c1 = TIMES["count"]
    fx.add(zip_up(s, c1 - c0), c0, 0.5)
    fx.add(ding(s, "E6"), c1, 0.6)
    for tt in roll_ticks():
        fx.add(tick(s), tt, 0.35)
    fx.add(ding(s, "A5"), TIMES["reveal_roll"][1], 0.6)

    mix = s.reverb(music.buf, 1.4, mix=0.18) + drums.buf + s.reverb(fx.buf, 2.0, mix=0.25)
    return mix, {name: m.buf.mean(axis=1) for name, m in stems.items()}


def compose(s, seconds):
    return _render(s, seconds)[0]


def analyse(s, seconds, fps):
    """Per-frame loudness (0..1) of the kick, bass and hats stems."""
    _, stems = _render(s, seconds)
    hop = s.SR / fps
    out = {}
    for name, x in stems.items():
        n = int(seconds * fps)
        rms = np.array([np.sqrt(np.mean(x[int(i * hop): int((i + 1) * hop)] ** 2) + 1e-12) for i in range(n)])
        out[name] = rms / (rms.max() or 1)
    return out
