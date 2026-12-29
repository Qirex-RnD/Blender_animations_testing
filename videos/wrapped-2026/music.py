"""Soundtrack for Wrapped 2026: a funky hip-hop beat at 96 BPM in A minor.

A swung boom-bap groove (punchy kick and snare, swung hi-hats, vinyl crackle)
under a slap-style funk bass, electric-piano chords, a clavinet riff and a
gliding synth whistle on the hook. DJ scratches lead into the cards.

One bar is 2.5 seconds and every story card starts on a downbeat. The intro
plays filtered keys for a bar and drops at 2.5 s. Before the top-venues card
the beat cuts out under a long scratch and slams back in on an impact; under
the number-one-song drumroll only the keys play, and the beat returns with
the reveal; a snare fill leads into the summary. The hours counter gets a
rising zip and the reveal gets a roll of ticks. On the 2027 teaser a zip and
three rising dings (one a beat) follow its loading bar, the hook comes back at
100%, and the song ends with a stop on beat 3: the hook's last note lands on
that final hit and rings out with the chord.

``analyse`` gives per-frame loudness of the kick, bass and hats, so the
graphics can move with the actual audio.
"""

import numpy as np

BPM = 96
BEAT = 60 / BPM
BAR = 4 * BEAT
SIXTEENTH = BEAT / 4
SWING = 0.6               # where the off sixteenth of each eighth lands (0.5 is straight)

# Story cards: (name, start time), each on a downbeat. Each lasts until the next one starts.
CARDS = [(name, bar * BAR) for name, bar in (("intro", 0), ("hours", 2), ("crew", 4), ("reactions", 6),
                                              ("venues", 9), ("song", 12), ("summary", 14), ("teaser", 17))]
END = 20 * BAR
_AT = dict(CARDS)
TIMES = {
    "drop": BAR,                                                         # intro drop: WRAPPED slams in
    "count": (_AT["hours"] + 1.2 * BEAT, _AT["hours"] + 4 * BEAT),       # hours counter runs
    "venues": _AT["venues"],                                             # impact: trading card spins in
    "reveal_roll": (_AT["song"] + 1.25 * BEAT, _AT["song"] + 4 * BEAT),  # ticks, then the reveal
    "summary": _AT["summary"],                                           # impact: summary card
    "loading": (_AT["teaser"] + BEAT, _AT["teaser"] + 4 * BEAT),         # 2027 loading bar fills
}

# A dorian funk vamp, four bars: per bar, (sixteenth where a chord starts, (bass root, keys voicing))
AM9 = ("A1", ["C4", "E4", "G4", "B4"])
D9 = ("D2", ["C4", "E4", "F#4", "A4"])
FMAJ9 = ("F1", ["A3", "C4", "E4", "G4"])
E7S9 = ("E1", ["G#3", "D4", "G4", "B4"])
PROG = [[(0, AM9)], [(0, D9)], [(0, AM9)], [(0, FMAJ9), (8, E7S9)]]

# Bass: (sixteenth, interval above the root or "a"/"b" for a chromatic walk up to the next
# bar's root, length in sixteenths, velocity; under 0.5 is a ghost note)
_FULL = [(0, 0, 3, 1.0), (3, 0, 1, 0.4), (6, 12, 1, 0.85), (7, 10, 1, 0.7), (8, 0, 2, 0.95),
         (10, 7, 1, 0.75), (12, 12, 1, 0.85), (14, "a", 1, 0.75), (15, "b", 1, 0.8)]
_SPLIT = [(0, 0, 3, 1.0), (3, 0, 1, 0.4), (6, 12, 1, 0.85), (8, 0, 3, 1.0), (11, 0, 1, 0.4),
          (12, 12, 1, 0.85), (14, "a", 1, 0.75), (15, "b", 1, 0.8)]
BASS = [_FULL, _FULL, _FULL, _SPLIT]

# Drums, two bars (A then B): kicks, ghost snares (sixteenth, gain). Snares hit beats 2 and 4.
KICKS = ([0, 7, 10], [0, 3, 10, 13])
GHOSTS = ([(15, 0.2)], [(7, 0.18), (14, 0.15)])
# Electric piano comping: (sixteenth, length in sixteenths, velocity)
COMP = [(0, 6, 1.0), (7, 2, 0.6), (10, 5, 0.85)]
# Clavinet: (sixteenth, velocity, muted)
CLAV = [(2, 1.0, False), (3, 0.6, True), (5, 0.5, True), (6, 0.9, False), (9, 0.5, True),
        (10, 0.9, False), (11, 0.5, True), (14, 0.8, False)]
CLAV_BARS = {4, 5, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19}
# Whistle hook (A minor pentatonic), two bars from each start bar: (sixteenth, note, length)
HOOK = [(0, "A5", 3), (3, "C6", 3), (6, "A5", 2), (8, "G5", 4), (12, "E5", 4),
        (16, "G5", 3), (19, "A5", 3), (22, "G5", 2), (24, "E5", 3), (27, "D5", 2), (29, "E5", 3)]
HOOK_BARS = (6, 10, 14, 18)


def at16(pos):
    """Seconds from a bar's start to sixteenth ``pos`` (may run past 15), swung."""
    bar, i = divmod(pos, 16)
    return bar * BAR + i * SIXTEENTH + (i % 2) * (2 * SWING - 1) * SIXTEENTH


def roll_ticks():
    """Times of the reveal roll's ticks: fast at first, slowing to a stop."""
    a0, a1 = TIMES["reveal_roll"]
    ticks, tt, gap = [], a0, 0.035
    while tt < a1 - 0.05:
        ticks.append(tt)
        tt += gap
        gap *= 1.12
    return ticks


def _bars():
    return int(round(END / BAR))


# ----------------------------------------------------------------- drums
def kick(s):
    t = np.arange(s.samples(0.5)) / s.SR
    f = 48 + 110 * np.exp(-t / 0.025)
    body = np.sin(2 * np.pi * np.cumsum(f) / s.SR) * np.exp(-t / 0.28)
    click = s.lowpass(s.noise(0.5, 3), 3000) * np.exp(-t / 0.004) * 0.6
    return np.tanh(2.0 * (body + click))


def snare(s, seed=0):
    t = np.arange(s.samples(0.4)) / s.SR
    f = 180 + 60 * np.exp(-t / 0.02)
    tone = np.sin(2 * np.pi * np.cumsum(f) / s.SR) * np.exp(-t / 0.06)
    rattle = s.bandpass(s.noise(0.4, seed), 1200, 9000) * np.exp(-t / 0.13)
    return np.tanh(1.8 * (0.55 * tone + 0.9 * rattle)) * 0.8


def hat(s, length=0.05, seed=0):
    t = np.arange(s.samples(length * 4)) / s.SR
    return s.highpass(s.noise(length * 4, seed), 7500) * np.exp(-t / length)


def crash(s, seed=0):
    t = np.arange(s.samples(1.6)) / s.SR
    return s.highpass(s.noise(1.6, seed), 5000) * np.exp(-t / 0.5) * 0.7


def crackle(s, seconds, seed=3):
    """Vinyl surface noise: sparse clicks over a faint hiss."""
    n = s.samples(seconds)
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    k = int(seconds * 14)
    x[rng.integers(0, n, k)] = rng.uniform(0.1, 1, k) ** 3 * rng.choice([-1, 1], k)
    clicks = s.highpass(s.lowpass(x, 5000), 700)
    return clicks / (np.max(np.abs(clicks)) or 1) + s.bandpass(s.noise(seconds, seed + 1), 2000, 9000) * 0.03


# --------------------------------------------------------------- instruments
def bass(s, note, length, vel=1.0):
    """Funk bass: a bright pluck on top of a round body and a sine sub."""
    f = s.hz(note)
    raw = s.saw(f, length) * 0.6 + s.square(f, length, 0.35) * 0.4
    t = np.arange(len(raw)) / s.SR
    pluck = s.lowpass(raw, 2400) * np.exp(-t / 0.05) * vel
    x = s.lowpass(raw, 500, order=3) + 0.8 * pluck + 0.9 * s.sine(f, length)
    return np.tanh(1.4 * x) * s.adsr(length, 0.003, 0.15, 0.6, 0.025) * vel


def rhodes(s, notes, length, vel=1.0):
    """Electric piano: FM bark that softens into a sine, with a slow tremolo."""
    t = np.arange(s.samples(length)) / s.SR
    x = 0
    for nt in notes:
        f = s.hz(nt)
        index = (0.6 + 1.2 * vel) * np.exp(-t / 0.12)
        x = x + np.sin(2 * np.pi * f * t + index * np.sin(2 * np.pi * f * t)) * np.exp(-t / 1.4)
        x = x + 0.12 * np.sin(2 * np.pi * f * 7 * t) * np.exp(-t / 0.015)      # the tine's ping
    trem = 1 + 0.2 * np.sin(2 * np.pi * 4.5 * t)
    return x * trem * s.adsr(length, 0.003, 0.3, 0.75, 0.08) * vel / len(notes)


def clav(s, note, length):
    f = s.hz(note)
    t = np.arange(s.samples(length)) / s.SR
    x = s.highpass(s.lowpass(s.square(f, length, 0.18), 3500), 300)
    return x * np.exp(-t / 0.07) * s.adsr(length, 0.002, 0.06, 0.4, 0.02)


def muted(s, seed=0):
    """A dead 'chk' on the clavinet strings."""
    t = np.arange(s.samples(0.04)) / s.SR
    return s.bandpass(s.noise(0.04, seed), 900, 4000) * np.exp(-t / 0.008) * 0.8


def whistle(s, notes, length):
    """A legato synth whistle that glides between notes, with delayed vibrato.

    notes: [(start seconds, note, duration seconds)] inside a phrase ``length`` long.
    """
    n = s.samples(length)
    t = np.arange(n) / s.SR
    f, gate, prev = np.zeros(n), np.zeros(n), None
    for st, note, d in notes:
        a, b = s.samples(st), min(s.samples(st + d), n)
        target, tt = s.hz(note), t[a:b] - st
        start = prev if prev else target * 2 ** (-1 / 12)            # glide, or scoop up a semitone
        vib = 1 + 0.012 * np.sin(2 * np.pi * 5.5 * tt) * np.clip((tt - 0.12) / 0.2, 0, 1)
        f[a:b] = target * (start / target) ** np.exp(-tt / 0.035) * vib
        gate[a:b] = 1
        prev = target
    held = np.maximum.accumulate(np.where(f > 0, np.arange(n), 0))     # gaps keep the last pitch
    f = f[held]
    f[f <= 0] = s.hz(notes[0][1])
    win = s.samples(0.015)
    gate = np.convolve(gate, np.ones(win) / win, mode="same")
    ph = np.cumsum(f) / s.SR
    return (np.sin(2 * np.pi * ph) + 0.2 * np.sin(4 * np.pi * ph) + 0.08 * np.sin(6 * np.pi * ph)) * gate


# ------------------------------------------------------------------ effects
def scratch(s, length, strokes=4, seed=0, cuts=False):
    """A DJ scratch: a buzzy 'ahh' pushed back and forth under the needle."""
    src_len = 0.5
    buzz = s.saw(165, src_len) + 0.5 * s.square(330, src_len, 0.3)
    src = (s.bandpass(buzz, 500, 1100) + 0.7 * s.bandpass(buzz, 1500, 2600)
           + 0.25 * s.bandpass(s.noise(src_len, seed), 800, 6000))
    n = s.samples(length)
    u = np.arange(n) / n
    pos = 0.06 + 0.16 * 0.5 * (1 - np.cos(np.pi * strokes * u))       # each stroke goes forward or back
    x = np.interp(pos * s.SR, np.arange(len(src)), src)
    speed = np.abs(np.gradient(pos))
    x *= (speed / (speed.max() or 1)) ** 0.6                            # a still record is silent
    if cuts:                                                            # crossfader cuts
        x *= s.lowpass((np.sin(2 * np.pi * strokes * u) > -0.3).astype(float), 300)
    return x / (np.max(np.abs(x)) or 1) * 0.8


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
    drums, music, lead, fx = (s.Mix(seconds) for _ in range(4))
    stems = {"kick": s.Mix(seconds), "bass": s.Mix(seconds), "hats": s.Mix(seconds)}
    k = kick(s)
    snares = [snare(s, i) for i in range(4)]
    closed = [hat(s, 0.035, i) for i in range(8)]
    open_hat = hat(s, 0.16, 99)
    dead = [muted(s, i) for i in range(6)]
    kicks = []

    def midi(note):
        return int(round(69 + 12 * np.log2(s.hz(note) / 440)))

    def hit(mix, x, bar, pos, gain, pan=0.0, stem=None):
        at = bar * BAR + at16(pos)
        mix.add(x, at, gain, pan)
        if stem:
            stems[stem].add(x, at, gain)
        return at

    last = _bars() - 1
    for bar in range(_bars()):
        loop = PROG[bar % 4]

        def chord_at(pos):
            return [c for p, c in loop if p <= pos][-1]

        # drums: none in the intro or under the drumroll; the break before the venues and the last
        # bar stop at beat 3
        if bar >= 1 and bar != 12:
            cut = 8 if bar == 8 else 7 if bar == last else 16      # (clear of the final hit)
            ab = bar % 2
            fill = bar == 13                    # snare fill into the summary on beat 4
            for p in KICKS[ab]:
                if p < cut:
                    kicks.append(hit(drums, k, bar, p, 0.95, stem="kick"))
            for p in (4, 12):
                if p < cut and not (fill and p == 12):
                    hit(drums, snares[(bar + p) % 4], bar, p, 0.75)
            for p, g in GHOSTS[ab]:
                if p < cut and not (fill and p >= 12):
                    hit(drums, snares[p % 4], bar, p, g)
            for p in range(0, 16, 2):
                if p < cut:
                    is_open = ab == 1 and p == 14
                    h = open_hat if is_open else closed[int(rng.integers(8))]
                    hit(drums, h, bar, p, 0.3 if is_open else (0.32 if p % 4 == 0 else 0.24), 0.2, "hats")
            for p in (3, 11):
                if p < cut:
                    hit(drums, closed[int(rng.integers(8))], bar, p, 0.12, -0.2, "hats")
            if fill:
                for j, p in enumerate((12, 13, 14, 15)):
                    hit(drums, snares[j], bar, p, 0.45 + 0.15 * j)
        if bar == 0:                            # hats creep in over the intro's second half
            for p in range(8, 16, 2):
                hit(drums, closed[p % 8], bar, p, 0.08 + 0.025 * (p - 8), 0.2, "hats")

        # bass follows the drums
        if bar >= 1 and bar != 12:
            nxt = midi(PROG[(bar + 1) % 4][0][1][0])
            for pos, iv, ln, vel in BASS[bar % 4]:
                if bar in (8, last) and pos >= 8:
                    break
                root = midi(chord_at(pos)[0])
                note = nxt - 2 if iv == "a" else nxt - 1 if iv == "b" else root + iv
                ghost = vel < 0.5
                x = bass(s, note, (0.6 if ghost else 0.92 * ln) * SIXTEENTH, vel)
                hit(music, x, bar, pos, 0.62, stem="bass")
        if bar == 12:                           # under the drumroll: one held root
            hit(music, bass(s, midi(chord_at(0)[0]), 0.97 * BAR, 0.7), bar, 0, 0.5, stem="bass")
        if bar == last:                         # the final hit on beat 3, left to ring
            kicks.append(hit(drums, k, bar, 8, 0.95, stem="kick"))
            hit(drums, crash(s, 21), bar, 8, 0.35)
            hit(music, bass(s, midi(AM9[0]), 2 * BEAT, 1.0), bar, 8, 0.62, stem="bass")
            hit(music, rhodes(s, AM9[1], 2 * BEAT, 0.9), bar, 8, 0.5, -0.1)

        # electric piano: comps all song; filtered in the intro; one held chord under the drumroll
        if bar == 12:
            hit(music, rhodes(s, chord_at(0)[1], BAR, 0.8), bar, 0, 0.8, -0.1)
        else:
            for pos, ln, vel in COMP:
                if bar == last and pos + ln > 8:
                    continue
                x = rhodes(s, chord_at(pos)[1], ln * SIXTEENTH, vel)
                if bar == 0:
                    hit(music, s.lowpass(x, 1400), bar, pos, 0.8, -0.1)
                else:
                    hit(music, x, bar, pos, 0.42, -0.1)

        # clavinet riff in the busier sections
        if bar in CLAV_BARS:
            for pos, vel, mute in CLAV:
                if bar == last and pos >= 8:
                    break
                if mute:
                    x = dead[int(rng.integers(6))]
                else:
                    x = sum(clav(s, nt, 0.9 * SIXTEENTH) for nt in chord_at(pos)[1][2:]) / 2
                hit(music, x, bar, pos, 0.22 * vel, 0.35)

        # whistle hook, then one long note to finish
        if bar in HOOK_BARS:
            notes = HOOK
            if bar + 1 == last:                 # the last phrase resolves on the final hit
                notes = [n for n in HOOK if n[0] < 24] + [(24, "A5", 8)]
            phrase = [(at16(p), nt, ln * SIXTEENTH) for p, nt, ln in notes]
            hit(lead, whistle(s, phrase, 2 * BAR), bar, 0, 0.2, 0.1)
        if bar == last and last - 1 not in HOOK_BARS:
            hit(lead, whistle(s, [(0.0, "A5", BAR)], BAR), bar, 0, 0.2, 0.1)

    # side-chain: duck the music a little under each kick
    t = np.arange(len(music.buf)) / s.SR
    duck = np.ones(len(t))
    for kt in kicks:
        m = t >= kt
        duck[m] = np.minimum(duck[m], 1 - 0.3 * np.exp(-(t[m] - kt) / 0.1))
    music.buf *= duck[:, None]
    lead.buf = s.echo(lead.buf, seconds=3 * SIXTEENTH, feedback=0.3, mix=0.25, taps=4)
    drums.add(crackle(s, seconds), 0.0, 0.1)

    # transitions and effects: scratches lead into the cards, impacts land the big ones
    for name, start in CARDS[1:]:
        fx.add(crash(s, int(start)), start, 0.22)
    fx.add(scratch(s, BEAT, 4, seed=1), TIMES["drop"] - BEAT, 0.4)
    for i, name in enumerate(("hours", "crew", "reactions", "song", "teaser")):
        fx.add(scratch(s, BEAT, (4, 6, 4, 6, 4)[i], seed=2 + i, cuts=i % 2 == 1), _AT[name] - BEAT, 0.32)
    fx.add(scratch(s, 2 * BEAT, 8, seed=7, cuts=True), TIMES["venues"] - 2 * BEAT, 0.4)
    fx.add(impact(s), TIMES["drop"], 0.6)
    fx.add(impact(s), TIMES["venues"], 0.75)
    fx.add(impact(s), TIMES["summary"], 0.7)
    c0, c1 = TIMES["count"]
    fx.add(zip_up(s, c1 - c0), c0, 0.5)
    fx.add(ding(s, "E6"), c1, 0.6)
    for tt in roll_ticks():
        fx.add(tick(s), tt, 0.35)
    fx.add(ding(s, "A5"), TIMES["reveal_roll"][1], 0.6)
    l0, l1 = TIMES["loading"]
    fx.add(zip_up(s, l1 - l0), l0, 0.25)
    for j, note in enumerate(("C6", "E6", "A6")):           # one ding per item ticked off
        fx.add(ding(s, note), l0 + (j + 1) * (l1 - l0) / 3, 0.45)

    mix = (s.reverb(music.buf, 1.2, mix=0.14) + s.reverb(lead.buf, 1.8, mix=0.25) + drums.buf
           + s.reverb(fx.buf, 2.0, mix=0.22))
    mix = s.highpass(mix, 22)                       # drop the kicks' DC offset and sub-rumble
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
