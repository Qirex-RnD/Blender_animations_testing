"""Your 2026 Wrapped: a year-in-music recap in the style of a streaming
service's year-end "Wrapped" stories, for a made-up listener.

Seven story cards cut on downbeats of the soundtrack (see music.CARDS):
intro, minutes listened, top genres, top songs, a top-artist trading card,
listening age and a shareable summary. Story progress bars run along the top,
and the topographic contour lines (this year's Wrapped motif) pulse with the
kick drum of the actual soundtrack. Colour wipes lead from card to card.

All names and numbers are invented; the artists are nods to this repo's
earlier videos.
"""

import importlib.util
import math
import os

import numpy as np

from motionkit import W, H, art
from motionkit.anim import (count_up, in_cubic, in_out_cubic, lerp, out_back, out_cubic, out_expo,
                            progress, pulse)
from motionkit.art import color, mix
from ps1kit import synth

_here = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


music = _load("wrapped_music", os.path.join(_here, "music.py"))

SETTINGS = dict(
    title="Your 2026 Wrapped",
    kit="motionkit",
    seconds=music.END,
    fps=30,
    resolution=(1080, 1920),
    upscale=1,
    antialias="8",
    background="#1b1046",
    music_fade_out=1.0,
    video_filter="noise=alls=3:allf=t",     # a little moving film grain
    crf=20,                                 # grain is costly to encode; 20 keeps the MP4 ~17 MB
)
FPS = SETTINGS["fps"]

# ------------------------------------------------------------------ palette
INK, CREAM = "#121116", "#f6f1e7"
LIME, PINK, PURPLE, DEEP = "#c8f53c", "#ff4fa3", "#4a22c4", "#1b1046"
ORANGE, BLUE, YELLOW, GREY = "#ff6b2c", "#2f4cff", "#ffd23f", "#a9a6b3"

# card: (background, colour of the progress bars and brand on top of it)
STYLE = {"intro": (DEEP, CREAM), "minutes": (PINK, INK), "genres": (LIME, INK), "songs": (INK, CREAM),
         "artist": (BLUE, CREAM), "age": (ORANGE, INK), "summary": (PURPLE, CREAM)}

# ------------------------------------------------------------- the listener
MINUTES = 52846
GENRES = [("Funk", 31), ("Synthwave", 22), ("City Pop", 17), ("Lo-fi Beats", 12), ("Indie Folk", 9)]
SONGS = [("Funky Platform", "The Low-Poly Band", "sunset"),
         ("Torii at Midnight", "Night Forest", "torii"),
         ("Slap on the Downbeat", "Dance Interrupted", "halftone"),
         ("Neon Tram", "Kiko Mirage", "grid"),
         ("Paper Moons", "Juniper & the Echo", "moons")]
ARTISTS = ["The Low-Poly Band", "Night Forest", "Dance Interrupted", "Kiko Mirage", "Juniper & the Echo"]
TOP_PLAYS = 318
AGE = 64

NAMES = [c[0] for c in music.CARDS]
START = dict(music.CARDS)
END = {n: (music.CARDS[i + 1][1] if i + 1 < len(NAMES) else music.END) for i, n in enumerate(NAMES)}

AUDIO = music.analyse(synth, music.END, FPS)


# ------------------------------------------------------------ small helpers
def tag(node, ident):
    """Give a text object its ID ("5E", "4C3"), as listed in docs/text-ids/wrapped-2026.md."""
    if ident:
        node.obj["text_id"] = ident


def text(kit, body, size, fill, font="bold", x=0.0, y=0.0, parent=None, layer=2, align="LEFT", fit=None,
         ident=None):
    n = kit.text(body, size, fill, font=font, align=align, x=x, y=y, parent=parent, layer=layer)
    tag(n, ident)
    if fit:
        kit.fit(n, fit)
    n.bx, n.by = x, y
    return n


def centered(kit, body, size, fill, font="display", x=0.0, y=0.0, parent=None, layer=2, fit=None, ident=None):
    """Text in a group centred on (x, y), so it scales and turns about its middle."""
    g = kit.group(x, y, layer=layer, parent=parent)
    n = kit.text(body, size, fill, font=font, align="CENTER", parent=g, layer=0)
    tag(n, ident)
    if fit:
        kit.fit(n, fit)
    _, y0, _, y1 = kit.bounds(n)
    n.y = -(y0 + y1) / 2
    g.text, g.bx, g.by = n, x, y
    return g


def pill(kit, body, w, h, fill, ink, size, x, y, parent, layer=4, font="bold", ident=None):
    g = kit.group(x, y, layer=layer, parent=parent)
    kit.rect(w, h, fill, radius=h / 2, parent=g, layer=0)
    centered(kit, body, size, ink, font, parent=g, layer=1, ident=ident)
    g.bx, g.by = x, y
    return g


def bar(kit, length, height, fill, x, y, parent, layer=3):
    """A rounded bar anchored at its left end (x, y): grow it with .sx."""
    g = kit.group(x, y, layer=layer, parent=parent)
    kit.rect(length, height, fill, radius=height / 2, parent=g, x=length / 2)
    return g


def sparkle(kit, x, y, r, fill, parent, layer=3):
    s = kit.star(4, r, r * 0.28, fill, parent=parent, layer=layer, x=x, y=y)
    s.bx, s.by, s.r0 = x, y, 1.0
    return s


def rise(node, t, t0, dy=0.6, dur=0.55):
    """Fade in while sliding up into place."""
    u = progress(t, t0, t0 + dur)
    node.alpha = out_cubic(min(u * 2.0, 1.0))
    node.y = node.by - dy * (1 - out_expo(u))


def slide(node, t, t0, dx=6.0, dur=0.6):
    u = progress(t, t0, t0 + dur)
    node.alpha = 1.0 if u > 0 else 0.0
    node.x = node.bx + dx * (1 - out_expo(u))


def pop(node, t, t0, dur=0.55, s0=0.0, curve=out_back):
    u = progress(t, t0, t0 + dur)
    node.alpha = 1.0 if t >= t0 else 0.0
    node.scale = s0 + (1 - s0) * curve(u)


def twinkle(s, t, kick, speed=2.0):
    s.rot = 0.6 * t
    s.scale = (0.75 + 0.25 * math.sin(speed * t + s.bx * 3)) * (1 + 0.5 * kick)


class Contours:
    """Topographic contour lines: nested wobbly loops that pulse with the kick."""

    def __init__(self, kit, cx, cy, n, r0, step, width, fill, parent, layer=1, seed=0, squash=1.0):
        self.cx, self.cy, self.r0, self.step, self.seed, self.squash = cx, cy, r0, step, seed, squash
        self.th = np.linspace(0, 2 * np.pi, 160, endpoint=False)
        self.lines = [kit.line(self._pts(i, 0.0, 0.0), width, fill, closed=True, parent=parent, layer=layer)
                      for i in range(n)]

    def _pts(self, i, t, amp):
        th, s = self.th, self.seed
        r = (self.r0 + self.step * i) * (1 + 0.035 * amp)
        wob = (0.13 * np.sin(3 * th + s + 0.18 * i + 0.45 * t)
               + 0.07 * np.sin(5 * th + 2 * s - 0.12 * i - 0.7 * t)
               + 0.05 * np.sin(2 * th + 3 * s + 0.3 * i)) * (1 + 0.8 * amp)
        rr = r * (1 + wob)
        cx = self.cx + 0.06 * i * math.cos(s + 0.3 * i)
        cy = self.cy + 0.06 * i * math.sin(s + 0.3 * i)
        return np.column_stack([cx + rr * np.cos(th), cy + rr * np.sin(th) * self.squash])

    def update(self, t, amp, reveal=1.0):
        n = len(self.lines)
        for i, ln in enumerate(self.lines):
            a = min(max(reveal * (n + 2) - i, 0.0), 1.0)
            ln.alpha = a
            if a > 0:
                ln.points(self._pts(i, t, amp))


# ------------------------------------------------------------------ artwork
def cover(kind, n=200):
    S = 2 * n
    if kind == "sunset":
        img = art.gradient(S, S, [(0, ORANGE), (1, PINK)])
        art.circle(img, S * 0.5, S * 0.42, S * 0.28, YELLOW)
        for k in range(5):
            y0 = S * (0.2 + 0.05 * k)
            art.rect(img, 0, y0, S, y0 + S * 0.01 * (k + 1), "#ff7a52")
        art.rect(img, 0, 0, S, S * 0.2, PURPLE)
    elif kind == "torii":
        img = art.gradient(S, S, [(0, "#0b1030"), (1, "#2c1f6e")])
        art.circle(img, S * 0.74, S * 0.76, S * 0.12, CREAM)
        red = "#e23b3b"
        art.rect(img, S * 0.3, S * 0.18, S * 0.36, S * 0.64, red)
        art.rect(img, S * 0.64, S * 0.18, S * 0.7, S * 0.64, red)
        art.rect(img, S * 0.24, S * 0.53, S * 0.76, S * 0.58, red)
        art.polygon(img, [(S * 0.15, S * 0.66), (S * 0.85, S * 0.66), (S * 0.9, S * 0.74), (S * 0.1, S * 0.74)], red)
        art.rect(img, 0, 0, S, S * 0.18, "#07070f")
    elif kind == "halftone":
        img = art.canvas(S, S, YELLOW)
        art.stripes(img, S * 0.12, S * 0.045, PINK, angle=45)
        art.circle(img, S * 0.58, S * 0.45, S * 0.3, INK)
        art.circle(img, S * 0.58, S * 0.45, S * 0.12, YELLOW)
        art.circle(img, S * 0.25, S * 0.78, S * 0.1, BLUE)
    elif kind == "grid":
        hz = S * 0.42
        img = art.gradient(S, S, [(0, DEEP), (0.42, DEEP), (0.43, PINK), (1, "#2a0f5c")])
        art.circle(img, S * 0.5, hz, S * 0.24, YELLOW)
        for k in range(4):
            y0 = hz + S * 0.03 + k * S * 0.045
            art.rect(img, 0, y0, S, y0 + S * 0.008 * (k + 1), "#ff7a52")
        art.rect(img, 0, 0, S, hz, DEEP)
        line = "#ff4fd8"
        for k in range(7):
            y = hz * (1 - 1 / (1 + 0.45 * (k + 1)) ** 1.6)
            art.rect(img, 0, hz - y - 2, S, hz - y + 2, line)
        for k in range(-6, 7):
            x_far, x_near = S * 0.5 + k * S * 0.05, S * 0.5 + k * S * 0.32
            art.polygon(img, [(x_far - 1.5, hz), (x_far + 1.5, hz), (x_near + 4, 0), (x_near - 4, 0)], line)
    else:  # moons
        img = art.canvas(S, S, CREAM)
        art.circle(img, S * 0.38, S * 0.52, S * 0.26, BLUE)
        art.circle(img, S * 0.62, S * 0.42, S * 0.22, ORANGE)
        art.circle(img, S * 0.55, S * 0.74, S * 0.1, PINK)
        for k in range(9):
            art.circle(img, S * (0.12 + 0.1 * k), S * 0.12, S * 0.015, INK)
    return art.downsample(img, 2)


def mosaic(w, h, palette, seed, cols, rows, sun=None):
    img = art.lowpoly(2 * w, 2 * h, palette, cols=cols, rows=rows, seed=seed)
    if sun:
        art.circle(img, 2 * w * sun[0], 2 * h * sun[1], 2 * h * sun[2], sun[3])
    return art.downsample(img, 2)


# -------------------------------------------------------------------- cards
class Card:
    def __init__(self, kit, name):
        self.name = name
        self.start, self.end = START[name], END[name]
        self.bg, self.ui = STYLE[name]
        self.root = kit.group()
        kit.rect(W + 1.5, H + 1.5, self.bg, parent=self.root, layer=0)
        self.update = None


def build_intro(kit, c):
    p = c.root
    lines = Contours(kit, 3.4, -6.0, 10, 0.5, 0.48, 0.05, LIME, p, seed=1)
    star = kit.star(12, 1.3, 0.95, ORANGE, parent=p, layer=2, x=3.6, y=5.6)
    blob = kit.circle(2.5, PINK, parent=p, layer=2, x=-3.6, y=-6.7)
    your = text(kit, "VitaminSounds", 1.3, CREAM, "display", -4.0, 3.3, p, 4, fit=8.0, ident="1A")
    year = centered(kit, "2026", 3.0, LIME, "display", 0.0, 1.35, p, 4, fit=8.0, ident="1B")
    wrapped = centered(kit, "WRAPPED", 1.6, PINK, "display", 0.0, -0.75, p, 5, fit=8.0, ident="1C")
    sub = text(kit, "your year in VitaminSounds is ready", 0.44, CREAM, "semibold", -4.0, -2.25, p, 4,
               ident="1D")
    sparks = [sparkle(kit, -3.4, 5.6, 0.35, LIME, p), sparkle(kit, 1.6, -3.4, 0.25, CREAM, p)]
    drop = music.TIMES["drop"]

    def update(t, lv):
        lines.update(t, lv["kick"], progress(t, 0.0, 1.4))
        pop(star, t, 0.1, 0.8)
        star.rot = -0.35 * t
        star.scale *= 1 + 0.08 * lv["kick"]
        pop(blob, t, drop, 0.6)
        blob.scale *= 1 + 0.05 * lv["kick"]
        rise(your, t, 0.25)
        pop(year, t, 0.75, 0.6, s0=0.4)
        u = progress(t, drop, drop + 0.35)
        wrapped.alpha = 1.0 if t >= drop else 0.0
        wrapped.scale = lerp(1.9, 1.0, out_expo(u))
        rise(sub, t, drop + 0.6)
        for s in sparks:
            twinkle(s, t, lv["kick"])
            s.alpha = progress(t, 1.0, 1.3)
        k = math.exp(-(t - drop) / 0.12) * 0.12 if t >= drop else 0.0
        p.x, p.y = k * math.sin(t * 91), k * math.cos(t * 73)
    c.update = update


def build_minutes(kit, c):
    p = c.root
    th = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    circ = np.column_stack([np.cos(th), np.sin(th)])
    waves = [kit.line(circ, 0.07, "#ff7cc0", closed=True, parent=p, layer=1) for _ in range(9)]
    head = centered(kit, "This year you listened to", 0.5, INK, "semibold", 0.0, 4.35, p, 4, ident="2A")
    counter = centered(kit, f"{MINUTES:,}", 3.0, INK, "display", 0.0, 1.0, p, 5, fit=8.2, ident="2B")
    unit = centered(kit, "minutes", 0.95, INK, "bold", 0.0, -1.25, p, 5, ident="2C")
    badge = pill(kit, "Top 3% of listeners", 5.9, 1.0, LIME, INK, 0.46, 0.0, -3.25, p, 6, ident="2D")
    days = centered(kit, "That's 36 days of nonstop music.", 0.42, INK, "semibold", 0.0, -5.0, p, 4, fit=8.0,
                    ident="2E")
    sparks = [sparkle(kit, -3.6, 3.05, 0.3, CREAM, p), sparkle(kit, 3.75, -0.4, 0.38, CREAM, p),
              sparkle(kit, -3.3, -1.95, 0.22, CREAM, p)]
    c0, c1 = music.TIMES["count"]
    s0 = c.start

    def update(t, lv):
        for i, w in enumerate(waves):
            r = 0.8 + ((t - s0) * 1.1 + i * 1.0) % 9.0
            w.points(circ * r + np.array([0.0, 1.0]))
            w.alpha = (0.75 * (1 - r / 9.8) + 0.25 * lv["kick"]) * progress(t, s0, s0 + 0.3)
        rise(head, t, s0 + 0.15)
        pop(counter, t, s0 + 0.35, 0.5, s0=0.6)
        counter.text.body = f"{count_up(t, c0, c1 - c0, MINUTES):,}"
        counter.scale *= 1 + 0.07 * pulse(t, [c1], 0.18)
        rise(unit, t, s0 + 0.5)
        pop(badge, t, c1 + 0.1, 0.5)
        badge.rot = -0.06
        rise(days, t, c1 + 0.6)
        for s in sparks:
            twinkle(s, t, lv["kick"])
            s.alpha = progress(t, c1, c1 + 0.2)
    c.update = update


def build_genres(kit, c):
    p = c.root
    lines = Contours(kit, 3.6, -6.2, 9, 0.5, 0.5, 0.045, "#a6d41c", p, seed=4)
    head = text(kit, "Your top genre was", 0.48, INK, "semibold", -4.0, 6.0, p, 4, ident="3A")
    big = centered(kit, "FUNK", 3.0, INK, "display", 0.0, 3.75, p, 4, fit=8.0, ident="3B")
    rows = []
    top = GENRES[0][1]
    colours = [INK, PURPLE, PINK, BLUE, ORANGE]
    for i, (name, share) in enumerate(GENRES):
        y = 0.75 - i * 1.5
        label = text(kit, f"{i + 1}   {name}", 0.42, INK, "bold", -4.0, y, p, 4, ident=f"3C{i + 1}")
        pct = text(kit, f"{share}%", 0.4, INK, "semibold", 4.0, y, p, 4, align="RIGHT", ident=f"3D{i + 1}")
        track = kit.rect(8.0, 0.36, color(INK, 0.1), radius=0.18, parent=p, layer=2, x=0.0, y=y - 0.5)
        fill = bar(kit, 8.0 * share / top, 0.36, colours[i], -4.0, y - 0.5, p, 3)
        rows.append((label, pct, track, fill, share))
    s0 = c.start

    def update(t, lv):
        lines.update(t, lv["kick"], progress(t, s0, s0 + 1.2))
        rise(head, t, s0 + 0.15)
        pop(big, t, s0 + 0.4, 0.6, s0=0.3)
        big.scale *= 1 + 0.04 * lv["kick"] * (t > s0 + 1.0)
        for i, (label, pct, track, fill, share) in enumerate(rows):
            ti = s0 + 1.0 + i * 0.25
            slide(label, t, ti, dx=-1.2, dur=0.5)
            label.alpha = progress(t, ti, ti + 0.2)
            track.alpha = progress(t, ti, ti + 0.3)
            fill.sx = out_cubic(progress(t, ti + 0.05, ti + 0.7))
            pct.body = f"{count_up(t, ti + 0.05, 0.65, share, out_cubic)}%"
            pct.alpha = progress(t, ti, ti + 0.2)
    c.update = update


def build_songs(kit, c):
    p = c.root
    head = text(kit, "Your top songs", 1.0, CREAM, "display", -4.0, 5.6, p, 4, fit=7.4, ident="4A")
    star = kit.star(4, 0.6, 0.17, LIME, parent=p, layer=3, x=3.75, y=5.95)
    rows = []
    for i, (title, artist, kind) in enumerate(SONGS):
        g = kit.group(0.0, 3.3 - i * 1.85, layer=3, parent=p)
        g.bx, g.by = g.x, g.y
        hl = None
        if i == 0:
            hl = kit.group(-4.4, 0.0, layer=0, parent=g)
            kit.rect(8.8, 1.66, LIME, radius=0.3, parent=hl, x=4.4)
        rank = text(kit, str(i + 1), 0.9, CREAM, "display", -4.05, -0.33, g, 2, ident=f"4B{i + 1}")
        img = kit.image(1.4, 1.4, cover(kind), radius=0.12, parent=g, x=-2.3, layer=2)
        tt = text(kit, title, 0.46, CREAM, "bold", -1.35, 0.08, g, 2, fit=5.6, ident=f"4C{i + 1}")
        aa = text(kit, artist, 0.34, GREY, "medium", -1.35, -0.48, g, 2, fit=5.6, ident=f"4D{i + 1}")
        rows.append((g, hl, rank, img, tt, aa))
    call1 = text(kit, "You played Funky Platform", 0.42, CREAM, "semibold", -4.0, -6.05, p, 4, ident="4E")
    call2 = text(kit, f"{TOP_PLAYS} times this year.", 0.62, LIME, "display", -4.0, -6.95, p, 4, fit=8.0,
                 ident="4F")
    s0 = c.start
    t_hl = s0 + 3.0

    def update(t, lv):
        rise(head, t, s0 + 0.1)
        pop(star, t, s0 + 0.3, 0.5)
        star.rot = 0.8 * t
        for i, (g, hl, rank, img, tt, aa) in enumerate(rows):
            slide(g, t, s0 + 0.5 + i * 0.25, dx=7.0, dur=0.7)
            img.scale = 1 + 0.06 * lv["kick"]
            img.rot = 0.04 * math.sin(2 * t + i)
            if hl is not None:
                u = out_expo(progress(t, t_hl, t_hl + 0.45))
                hl.sx = u
                rank.tint(mix(color(CREAM), color(INK), u))
                tt.tint(mix(color(CREAM), color(INK), u))
                aa.tint(mix(color(GREY), color("#3a3940"), u))
        rise(call1, t, t_hl + 0.5)
        rise(call2, t, t_hl + 0.7)
    c.update = update


def build_artist(kit, c):
    p = c.root
    lines = Contours(kit, 0.0, -0.4, 13, 0.9, 0.62, 0.05, "#5a72ff", p, seed=7)
    head = centered(kit, "Your top artist", 0.55, CREAM, "semibold", 0.0, 6.15, p, 4, ident="5A")
    card = kit.group(0.0, -0.45, parent=kit.plane(4.0, parent=p))      # room to spin in 3D
    # front: ink border, cream face
    kit.rect(6.4, 9.0, INK, radius=0.42, parent=card, layer=0)
    kit.rect(6.08, 8.68, CREAM, radius=0.3, parent=card, layer=0.5)
    # back (seen while it spins): purple with a lime emblem
    kit.rect(6.4, 9.0, PURPLE, radius=0.42, parent=card, layer=-1)
    kit.ring(1.7, 0.28, LIME, parent=card, layer=-2)
    kit.star(4, 1.05, 0.3, LIME, parent=card, layer=-2)
    for k in range(6):
        kit.circle(0.12, CREAM, parent=card, layer=-2, x=2.3 * math.cos(k * math.pi / 3), y=2.3 * math.sin(k * math.pi / 3) * 1.5)
    # front contents
    chip = pill(kit, "#1 ARTIST", 2.35, 0.6, INK, CREAM, 0.3, -1.7, 3.72, card, 2, ident="5B")
    kit.image(5.5, 4.0, mosaic(330, 240, ["#1b1046", "#4a22c4", "#ff4fa3", "#ff8a3d", "#ffd23f"], 3, 8, 6,
                               sun=(0.66, 0.66, 0.2, YELLOW)), radius=0.22, parent=card, y=1.2, layer=1.5)
    centered(kit, "The Low-Poly Band", 0.7, INK, "display", 0.0, -1.35, card, 2, fit=5.5, ident="5D")
    centered(kit, "LEGENDARY CARD", 0.28, ORANGE, "display", 0.0, -1.95, card, 2, ident="5E")
    kit.rect(5.5, 0.03, color(INK, 0.25), parent=card, y=-2.32, layer=1.5)
    for k, (label, value) in enumerate((("Minutes listened", "9,312"), ("Songs played", "214"),
                                        ("Streak", "41 days"))):
        y = -2.88 - k * 0.57
        text(kit, label, 0.32, "#5a5860", "medium", -2.75, y, card, 2, ident=f"5F{k + 1}")
        text(kit, value, 0.42, INK, "bold", 2.75, y, card, 2, align="RIGHT", ident=f"5G{k + 1}")
    stamp = kit.group(2.45, 3.9, layer=4, parent=card)
    kit.circle(1.0, LIME, parent=stamp, layer=0)
    kit.ring(0.86, 0.04, INK, parent=stamp, layer=0.5)
    centered(kit, "TOP", 0.34, INK, "display", 0.0, 0.25, stamp, 1, ident="5C")
    centered(kit, "0.5%", 0.5, INK, "display", 0.0, -0.22, stamp, 1, ident="5C")
    foot = centered(kit, "You're in the top 0.5% of their listeners.", 0.4, CREAM, "semibold",
                    0.0, -6.75, p, 4, fit=8.0, ident="5H")
    sparks = [sparkle(kit, -3.7, 4.4, 0.34, CREAM, p, 12), sparkle(kit, 3.8, -4.9, 0.4, LIME, p, 12),
              sparkle(kit, -3.9, -3.6, 0.22, CREAM, p, 12)]
    s0 = music.TIMES["artist"]

    def update(t, lv):
        lines.update(t, lv["kick"], progress(t, s0, s0 + 1.0))
        rise(head, t, s0 + 0.1)
        u = progress(t, s0, s0 + 1.15)
        idle = progress(t, s0 + 1.0, s0 + 1.6)
        card.ry = 3 * math.pi * (1 - out_cubic(u)) + idle * 0.17 * math.sin(1.9 * (t - s0 - 1.0))
        card.rx = idle * 0.07 * math.sin(1.3 * (t - s0 - 1.0) + 0.5)
        card.scale = lerp(0.4, 1.0, out_back(u, 1.2))
        card.y = -0.45 - 8.5 * (1 - out_expo(progress(t, s0, s0 + 0.7))) + 0.08 * idle * math.sin(2.2 * t)
        card.alpha = 1.0 if t >= s0 else 0.0
        v = progress(t, s0 + 2.0, s0 + 2.3)
        stamp.alpha = 1.0 if v > 0 else 0.0
        stamp.scale = lerp(2.6, 1.0, out_expo(v))
        stamp.rot = -0.28
        rise(foot, t, s0 + 2.6)
        for s in sparks:
            twinkle(s, t, lv["kick"])
            s.alpha = progress(t, s0 + 1.2, s0 + 1.5)
    c.update = update


def build_age(kit, c):
    p = c.root
    lines = Contours(kit, -3.3, 4.6, 10, 0.5, 0.5, 0.05, "#ff8d5a", p, seed=9)
    head = centered(kit, "Your listening age is", 0.55, INK, "semibold", 0.0, 5.3, p, 4, ident="6A")
    num = centered(kit, str(AGE), 4.6, INK, "display", 0.0, 1.45, p, 5, fit=6.4, ident="6B")
    l1 = text(kit, "Thanks to all that", 0.6, INK, "bold", -4.0, -2.3, p, 4, ident="6C")
    l2 = text(kit, "'70s funk.", 0.6, INK, "bold", -4.0, -3.1, p, 4, ident="6D")
    l3 = text(kit, "Born in 1962, at heart.", 0.38, color(INK, 0.75), "medium", -4.0, -4.05, p, 4, ident="6E")
    vinyl = kit.group(2.9, -5.6, layer=3, parent=p)
    vinyl.bx, vinyl.by = vinyl.x, vinyl.y
    kit.circle(2.3, INK, parent=vinyl, layer=0, segments=96)
    for k in range(7):
        kit.ring(0.98 + 0.18 * k, 0.025, "#2e2c35", parent=vinyl, layer=0.5)
    kit.circle(0.8, YELLOW, parent=vinyl, layer=1)
    kit.rect(1.0, 0.16, ORANGE, parent=vinyl, layer=1.5, y=0.35)
    kit.circle(0.08, ORANGE, parent=vinyl, layer=1.5)
    ticks = music.age_ticks()
    a0, a1 = music.TIMES["age_roll"]
    s0 = c.start

    def update(t, lv):
        lines.update(t, lv["kick"], progress(t, s0, s0 + 1.2))
        rise(head, t, s0 + 0.15)
        pop(num, t, s0 + 0.45, 0.5, s0=0.5)
        if t < a1:
            k = sum(1 for tt in ticks if tt <= t)
            num.text.body = str(18 + (k * 37) % 79)
        else:
            num.text.body = str(AGE)
        num.scale *= 1 + 0.1 * pulse(t, [a1], 0.15)
        vinyl.x = vinyl.bx + 5.5 * (1 - out_expo(progress(t, s0 + 0.3, s0 + 1.0)))
        vinyl.rot = -3.2 * t
        vinyl.alpha = 1.0 if t >= s0 + 0.3 else 0.0
        rise(l1, t, a1 + 0.25)
        rise(l2, t, a1 + 0.4)
        rise(l3, t, a1 + 0.75)
    c.update = update


def build_summary(kit, c):
    p = c.root
    lines = Contours(kit, -3.9, -7.0, 8, 0.5, 0.5, 0.045, "#5d36d6", p, seed=12)
    artwork = kit.group(0.0, 4.6, layer=3, parent=p)
    kit.image(8.2, 4.1, mosaic(492, 246, [PURPLE, PINK, ORANGE, YELLOW, LIME], 5, 10, 5,
                               sun=(0.78, 0.62, 0.26, CREAM)), radius=0.35, parent=artwork)
    tag = text(kit, "2026", 1.25, CREAM, "display", -3.75, 2.85, p, 4, ident="7A")
    cols = []
    for x, label, items, ids in ((-4.0, "Top Artists", ARTISTS, "7B 7C"),
                                 (0.35, "Top Songs", [s[0] for s in SONGS], "7D 7E")):
        head_id, row_id = ids.split()
        cols.append(text(kit, label, 0.36, LIME, "bold", x, 1.8, p, 4, ident=head_id))
        for k, item in enumerate(items):
            cols.append(text(kit, f"{k + 1}  {item}", 0.34, CREAM, "semibold", x, 1.18 - k * 0.55, p, 4, fit=4.1,
                             ident=f"{row_id}{k + 1}"))
    stats = [text(kit, "Minutes Listened", 0.34, LIME, "bold", -4.0, -1.95, p, 4, ident="7F"),
             text(kit, f"{MINUTES:,}", 0.95, CREAM, "display", -4.0, -3.05, p, 4, ident="7G"),
             text(kit, "Top Genre", 0.34, LIME, "bold", 0.35, -1.95, p, 4, ident="7H"),
             text(kit, "Funk", 0.95, CREAM, "display", 0.35, -3.05, p, 4, ident="7I")]
    rule = kit.rect(8.0, 0.03, color(CREAM, 0.3), parent=p, y=-3.95, layer=3)
    bye = centered(kit, "See you in 2027.", 0.7, CREAM, "display", 0.0, -5.1, p, 4, ident="7J")
    thanks = centered(kit, "Thanks for listening.", 0.38, color(CREAM, 0.75), "medium", 0.0, -5.95, p, 4, ident="7K")
    sparks = [sparkle(kit, 3.7, -6.6, 0.4, LIME, p), sparkle(kit, -3.6, -6.9, 0.28, CREAM, p)]
    s0 = c.start

    def update(t, lv):
        lines.update(t, lv["kick"], progress(t, s0, s0 + 1.0))
        pop(artwork, t, s0, 0.6, s0=0.8)
        artwork.scale *= 1 + 0.015 * lv["kick"]
        rise(tag, t, s0 + 0.3)
        for k, node in enumerate(cols):
            rise(node, t, s0 + 0.45 + 0.07 * k, dy=0.35, dur=0.45)
        for k, node in enumerate(stats):
            rise(node, t, s0 + 1.4 + 0.12 * k, dy=0.35)
        rule.alpha = progress(t, s0 + 1.8, s0 + 2.1) * 1.0
        rise(bye, t, s0 + 2.6)
        rise(thanks, t, s0 + 3.0)
        for s in sparks:
            twinkle(s, t, lv["kick"])
            s.alpha = progress(t, s0 + 2.6, s0 + 2.9)
    c.update = update


BUILDERS = {"intro": build_intro, "minutes": build_minutes, "genres": build_genres, "songs": build_songs,
            "artist": build_artist, "age": build_age, "summary": build_summary}


# ------------------------------------------------------- top bar and wipes
def build_ui(kit):
    g = kit.plane(9.0)
    n, x0, total, gap = len(NAMES), -4.2, 8.4, 0.1
    w = (total - gap * (n - 1)) / n
    segs = []
    for i in range(n):
        left = x0 + i * (w + gap)
        base = kit.rect(w, 0.065, CREAM, radius=0.032, parent=g, x=left + w / 2, y=7.62, layer=0)
        fill = bar(kit, w, 0.065, CREAM, left, 7.62, g, 1)
        segs.append((base, fill))
    brand = text(kit, "2026 WRAPPED", 0.3, CREAM, "bold", -4.2, 6.98, g, 2, ident="0A")
    eq = [bar(kit, 1.0, 0.085, CREAM, 3.72 + k * 0.15, 6.98, g, 2) for k in range(4)]
    for e in eq:
        e.rot = math.pi / 2            # bars grow upward from the baseline
    return {"segs": segs, "brand": brand, "eq": eq}


def update_ui(ui, t, lv, idx):
    ink = color(STYLE[NAMES[idx]][1])
    for i, (base, fill) in enumerate(ui["segs"]):
        base.tint(ink[:3] + (0.35,))
        fill.children[0].tint(ink)
        if i < idx:
            fill.sx = 1.0
        elif i == idx:
            fill.sx = progress(t, START[NAMES[i]], END[NAMES[i]])
        else:
            fill.sx = 0.0
    ui["brand"].tint(ink)
    levels = (lv["kick"], lv["bass"], lv["hats"], 0.5 * (lv["kick"] + lv["hats"]))
    for k, e in enumerate(ui["eq"]):
        e.children[0].tint(ink)
        e.sx = 0.12 + 0.3 * levels[k]


WIPES = ["circle", "bars", "circle", "slant", "bars", "circle"]
ORIGINS = [(3.8, -7.0), None, (-3.8, 7.2), None, None, (0.0, -8.5)]


def build_wipes(kit):
    wipes = []
    top = kit.plane(8.0)          # in front of everything but the top bar
    for k, (name, b) in enumerate(music.CARDS[1:]):
        fill = STYLE[name][0]
        g = kit.group(parent=top)
        style = WIPES[k]
        if style == "circle":
            g.x, g.y = ORIGINS[k]
            kit.circle(1.0, fill, segments=96, parent=g)
        elif style == "bars":
            for j in range(3):
                kit.rect(3.06, 17.0, fill, parent=g, x=-3.0 + 3.0 * j)
        else:
            kit.rect(16.0, 30.0, fill, parent=g)
            g.rot = 0.35
        wipes.append((b, style, g))
    return wipes


def update_wipes(wipes, t):
    for b, style, g in wipes:
        t0 = b - 0.42
        g.visible = t0 <= t < b
        if not g.visible:
            continue
        u = progress(t, t0, b)
        if style == "circle":
            g.scale = 0.001 + 19.0 * in_cubic(u)
        elif style == "bars":
            for j, r in enumerate(g.children):
                r.y = lerp(-17.0, 0.0, in_out_cubic(progress(t, t0 + 0.06 * j, b - 0.12 + 0.06 * j)))
        else:
            g.x = lerp(-17.0, 0.0, in_out_cubic(u))


# -------------------------------------------------------------------- text IDs
# Every piece of text has an ID: card number + letter, plus a row number in
# lists ("5E", "4C3"); 0A is the brand on every card. tools/text_ids.py draws
# them on one still per card into docs/text-ids/.
# (card title, card start, card end, moment the still is taken)
_TITLES = {"intro": "Intro", "minutes": "Minutes", "genres": "Genres", "songs": "Top songs",
           "artist": "Top artist", "age": "Listening age", "summary": "Summary"}
TEXT_ID_STILLS = [(_TITLES[n], START[n], END[n], END[n] - (2.0 if n == "summary" else 0.6)) for n in NAMES]
TEXT_ID_NOTES = ["2B counts up from 0.", "6B rolls through random ages before it lands.",
                 "The 4C1/4D1 row is highlighted."]


# ---------------------------------------------------------------- entry points
def build(kit):
    kit.cards = []
    for name in NAMES:
        card = Card(kit, name)
        BUILDERS[name](kit, card)
        kit.cards.append(card)
    kit.ui = build_ui(kit)
    kit.wipes = build_wipes(kit)


def on_frame(kit, frame, t):
    i = min(frame - 1, len(AUDIO["kick"]) - 1)
    lv = {k: float(v[i]) for k, v in AUDIO.items()}
    idx = max(k for k, n in enumerate(NAMES) if START[n] <= t + 1e-6)
    for k, card in enumerate(kit.cards):
        card.root.visible = k == idx
        if k == idx:
            card.update(t, lv)
    update_ui(kit.ui, t, lv, idx)
    update_wipes(kit.wipes, t)
