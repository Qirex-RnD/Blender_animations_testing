"""Your 2026 Wrapped: a year-in-music recap in the style of a streaming
service's year-end "Wrapped" stories, here for VitaminSounds, a band playing
farmers markets.

Eight story cards cut on downbeats of the soundtrack (see music.CARDS):
intro, hours performed, top collaborators, top audience reactions (with a
dancing grandma and a vendor's low-poly head grooving in 3D), a top-venues
trading card, the number one song, a shareable summary and a "2027 is
loading" teaser. Story progress bars run along the top, and the topographic
contour lines (this year's Wrapped motif) pulse with the kick drum of the
actual soundtrack. Colour wipes lead from card to card.

On top of it all a low-poly b-boy (motionkit.dancer; his moves for this song
are in routine.py) breaks to the beat: bounces, footwork, backspins, windmills
and freezes, one open spot per card (SPOTS, clear of the text and of what
Instagram's Reels screen covers), leaping to the next spot through each wipe.
In the drumroll his Panama hat flies off in a headspin and lands back on his
head on the reveal.

Emoji pictures are Noto Emoji (see emoji/README.md).
"""

import importlib.util
import math
import os

import numpy as np

from motionkit import W, H, art
from motionkit.anim import (count_up, in_cubic, in_out_cubic, lerp, out_back, out_cubic, out_expo,
                            progress, pulse)
from motionkit.art import color, mix
from motionkit.dancer import Dancer
from ps1kit import synth

_here = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


music = _load("wrapped_music", os.path.join(_here, "music.py"))
routine = _load("wrapped_routine", os.path.join(_here, "routine.py"))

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
STYLE = {"intro": (DEEP, CREAM), "hours": (PINK, INK), "crew": (LIME, INK), "reactions": (INK, CREAM),
         "venues": (BLUE, CREAM), "song": (ORANGE, INK), "summary": (PURPLE, CREAM), "teaser": (DEEP, CREAM)}

# --------------------------------------------------------------- the band's year
HOURS, MARKETS = 34, 10
# (name, emoji after the name, note, emoji after the note)
CREW = [("Alejandra", None, "my lovely girlfriend", "kiss.png"),
        ("Felipe", "sunglasses.png", "badass bass wizard", None),
        ("Assorted friends\nand neighbors", None, None, None)]
# (words, emoji after them)
REACTIONS = [("Dancing toddlers", "child.png"),
             ("Dancing parents", "parent_baby.png"),
             ("Dancing geriatrics", None),                           # + a dancing grandma
             ("Vendors vibin'", None),                               # + a grooving low-poly head
             ("\u201cYou guys know the right kind\nof music for Farmer's Markets\u201d", "cap_face.png")]
# cap_face.png: a grinning face with a cap on sideways, made from two emoji (see emoji/README.md)
VENUES = ["Union Market", "Monroe Street Market", "H Street Market", "The living room"]
TEASER = [("New recordings", "mic.png", "To be published online, with\nplatform and other details TBD"),
          ("More gigs", "pin.png", "More markets, more living rooms\nand new venues altogether"),
          ("New web presence", "globe.png", "Find us on Mixcloud")]


# Where the dancer's feet go on each card: open floor clear of the text and of what
# Instagram's Reels screen covers (caption along the bottom, buttons up the right side).
SPOTS = {"intro": (0.7, -4.25), "hours": (-3.15, -4.2), "crew": (2.25, -1.37), "reactions": (3.1, 0.55),
         "venues": (2.3, -4.0), "song": (-2.0, -4.15), "summary": (1.5, 2.85), "teaser": (3.0, 0.7)}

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
         leading=1.0, ident=None):
    n = kit.text(body, size, fill, font=font, align=align, x=x, y=y, parent=parent, layer=layer, leading=leading)
    tag(n, ident)
    if fit:
        kit.fit(n, fit)
    n.bx, n.by = x, y
    return n


def centered(kit, body, size, fill, font="display", x=0.0, y=0.0, parent=None, layer=2, fit=None, leading=1.0,
             ident=None):
    """Text in a group centred on (x, y), so it scales and turns about its middle."""
    g = kit.group(x, y, layer=layer, parent=parent)
    n = kit.text(body, size, fill, font=font, align="CENTER", parent=g, layer=0, leading=leading)
    tag(n, ident)
    if fit:
        kit.fit(n, fit)
    _, y0, _, y1 = kit.bounds(n)
    n.y = -(y0 + y1) / 2
    g.text, g.bx, g.by = n, x, y
    return g


def pill(kit, body, w, h, fill, ink, size, x, y, parent, layer=4, font="bold", ident=None):
    """Text on a rounded label; w=None sizes the label to the text."""
    g = kit.group(x, y, layer=layer, parent=parent)
    t = centered(kit, body, size, ink, font, parent=g, layer=1, ident=ident)
    kit.rect(w if w is not None else kit.width(t.text) + 1.1 * h, h, fill, radius=h / 2, parent=g, layer=0)
    g.bx, g.by = x, y
    return g


def bar(kit, length, height, fill, x, y, parent, layer=3):
    """A rounded bar anchored at its left end (x, y): grow it with .sx."""
    g = kit.group(x, y, layer=layer, parent=parent)
    kit.rect(length, height, fill, radius=height / 2, parent=g, x=length / 2)
    return g


def emoji(kit, name, size, **kw):
    """One of the emoji pictures in emoji/, size units wide."""
    return kit.picture(os.path.join(_here, "emoji", name), size, **kw)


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
def market(w, h):
    """Card art for the top venue: a striped market awning over a fruit stall at sunset."""
    W2, H2 = 2 * w, 2 * h
    img = art.lowpoly(W2, H2, ["#1b1046", "#4a22c4", "#ff4fa3", "#ff8a3d", "#ffd23f"], cols=8, rows=6, seed=3)
    art.circle(img, W2 * 0.72, H2 * 0.5, H2 * 0.13, YELLOW)
    n, low = 7, H2 * 0.7
    sw = W2 / n
    for i in range(n):
        stripe = ORANGE if i % 2 == 0 else CREAM
        art.rect(img, i * sw, low, (i + 1) * sw + 1, H2, stripe)
        art.circle(img, (i + 0.5) * sw, low, sw / 2, stripe)
    art.rect(img, 0, H2 * 0.27, W2, H2 * 0.31, "#8a4d2c")
    art.rect(img, 0, 0, W2, H2 * 0.27, "#6b3b22")
    fruit = ["#e23b3b", "#ffd23f", "#ff8a3d", "#7fcf3a"]
    for k in range(10):
        art.circle(img, W2 * (0.06 + 0.098 * k), H2 * 0.36, H2 * 0.065, fruit[k % 4])
    return art.downsample(img, 2)


def lowpoly_head(skin="#e0a878", cap=PINK, brim="#d93d8a", hair="#3a2416", shades=INK, mouth="#7a2b2b", seed=5):
    """A market vendor's head for Kit.solid: low-poly, in a cap and sunglasses, facing +z.
    About 1.4 units tall from the bottom of the neck to the top of the cap."""
    def box(x0, x1, y0, y1, z0, z1):
        v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        return v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

    rng = np.random.default_rng(seed)
    seg, rings = 9, 7
    ax, ay, az = 0.40, 0.50, 0.44
    v = [(0.0, -ay, 0.0)]
    for j in range(1, rings):
        lat = -math.pi / 2 + math.pi * j / rings
        for i in range(seg):
            lon = 2 * math.pi * (i + 0.5 * (j % 2)) / seg
            r = 1 + rng.uniform(-0.05, 0.05)
            v.append((ax * r * math.cos(lat) * math.sin(lon), ay * r * math.sin(lat),
                      az * r * math.cos(lat) * math.cos(lon)))
    v.append((0.0, ay, 0.0))
    f = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    for j in range(rings - 2):
        a, b = 1 + j * seg, 1 + (j + 1) * seg
        for i in range(seg):
            i1 = (i + 1) % seg
            if j % 2 == 0:
                f += [(a + i, a + i1, b + i), (a + i1, b + i1, b + i)]
            else:
                f += [(a + i, b + i1, b + i), (a + i, a + i1, b + i1)]
    last = 1 + (rings - 2) * seg
    f += [(len(v) - 1, last + (i + 1) % seg, last + i) for i in range(seg)]
    vv = np.array(v)
    fills = []
    for face in f:
        cx, cy, cz = vv[list(face)].mean(axis=0)
        fills.append(cap if cy > 0.14 else hair if cy > -0.22 and abs(math.atan2(cx, cz)) > 1.75 else skin)
    parts = [(v, f, fills),
             (*box(-0.36, 0.36, 0.12, 0.17, 0.12, 0.74), brim),
             (*box(-0.34, 0.34, -0.03, 0.12, 0.32, 0.49), shades),
             (*box(-0.09, 0.09, -0.32, -0.27, 0.31, 0.40), mouth)]
    for sgn in (-1, 1):
        parts.append((*box(sgn * 0.36, sgn * 0.46, -0.12, 0.06, -0.07, 0.08), skin))
    nose = [(0.0, -0.17, 0.56), (-0.07, -0.03, 0.42), (0.07, -0.03, 0.42), (0.07, -0.21, 0.40), (-0.07, -0.21, 0.40)]
    parts.append((nose, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (1, 4, 3, 2)], skin))
    ring = [(0.17 * math.cos(2 * math.pi * i / 6), 0.17 * math.sin(2 * math.pi * i / 6)) for i in range(6)]
    neck = [(x, y, z) for x, z in ring for y in (-0.80, -0.36)]
    neck_f = [(2 * i, 2 * ((i + 1) % 6), 2 * ((i + 1) % 6) + 1, 2 * i + 1) for i in range(6)]
    neck_f += [tuple(range(0, 12, 2)), tuple(range(1, 12, 2))]
    parts.append((neck, neck_f, skin))
    return parts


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
        for s in sparks:
            twinkle(s, t, lv["kick"])
            s.alpha = progress(t, 1.0, 1.3)
        k = math.exp(-(t - drop) / 0.12) * 0.12 if t >= drop else 0.0
        p.x, p.y = k * math.sin(t * 91), k * math.cos(t * 73)
    c.update = update


def build_hours(kit, c):
    p = c.root
    th = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    circ = np.column_stack([np.cos(th), np.sin(th)])
    waves = [kit.line(circ, 0.07, "#ff7cc0", closed=True, parent=p, layer=1) for _ in range(9)]
    head = centered(kit, "Performed", 0.6, INK, "semibold", 0.0, 4.5, p, 4, ident="2A")
    counter = centered(kit, str(HOURS), 4.6, INK, "display", 0.0, 1.45, p, 5, fit=8.2, ident="2B")
    unit = centered(kit, "hours of music", 0.95, INK, "bold", 0.0, -1.5, p, 5, fit=8.0, ident="2C")
    badge = pill(kit, f"at {MARKETS} Farmer's Markets!", None, 1.05, LIME, INK, 0.5, 0.0, -3.55, p, 6,
                 ident="2D")
    sparks = [sparkle(kit, -3.6, 3.4, 0.3, CREAM, p), sparkle(kit, 3.7, 0.0, 0.38, CREAM, p),
              sparkle(kit, 3.3, -5.3, 0.3, CREAM, p), sparkle(kit, -3.2, -5.0, 0.22, CREAM, p)]
    c0, c1 = music.TIMES["count"]
    s0 = c.start

    def update(t, lv):
        for i, w in enumerate(waves):
            r = 0.8 + ((t - s0) * 1.1 + i * 1.0) % 9.0
            w.points(circ * r + np.array([0.0, 1.45]))
            w.alpha = (0.75 * (1 - r / 9.8) + 0.25 * lv["kick"]) * progress(t, s0, s0 + 0.3)
        rise(head, t, s0 + 0.15)
        pop(counter, t, s0 + 0.35, 0.5, s0=0.6)
        counter.text.body = str(count_up(t, c0, c1 - c0, HOURS))
        counter.scale *= 1 + 0.07 * pulse(t, [c1], 0.18)
        rise(unit, t, s0 + 0.5)
        pop(badge, t, c1 + 0.1, 0.5)
        badge.rot = -0.06
        for s in sparks:
            twinkle(s, t, lv["kick"])
            s.alpha = progress(t, c1, c1 + 0.2)
    c.update = update


def build_crew(kit, c):
    p = c.root
    lines = Contours(kit, 3.6, -6.4, 9, 0.5, 0.5, 0.045, "#a6d41c", p, seed=4)
    big = centered(kit, "COLLABORATORS", 1.5, INK, "display", 0.0, 4.25, p, 4, fit=8.0, ident="3B")
    top = centered(kit, "TOP THREE", big.text.obj.data.size, INK, "display", 0.0, 5.5, p, 4, ident="3A")
    colours, lengths = [INK, PURPLE, PINK], [8.0, 6.2, 4.4]
    rows = []
    for i, (name, name_emo, note, emo) in enumerate(CREW):
        y = 2.55 - i * 2.75
        g = kit.group(0.0, y, layer=4, parent=p)
        g.bx, g.by = 0.0, y
        text(kit, str(i + 1), 1.1, INK, "display", -4.0, -0.5, g, 1, ident=f"3C{i + 1}")
        nm = text(kit, name, 0.62, INK, "bold", -2.85, 0.05, g, 1, leading=0.9, ident=f"3D{i + 1}")
        e = []
        if name_emo:
            e.append(emoji(kit, name_emo, 0.62, parent=g, layer=2, x=-2.85 + kit.width(nm) + 0.42, y=0.2))
        if note:
            nt = text(kit, note, 0.42, color(INK, 0.72), "semibold", -2.85, -0.62, g, 1, ident=f"3E{i + 1}")
            if emo:
                e.append(emoji(kit, emo, 0.62, parent=g, layer=2, x=-2.85 + kit.width(nt) + 0.42, y=-0.47))
        track = kit.rect(8.0, 0.36, color(INK, 0.1), radius=0.18, parent=g, layer=0, y=-1.35)
        fill = bar(kit, lengths[i], 0.36, colours[i], -4.0, -1.35, g, 0.5)
        rows.append((g, track, fill, e))
    s0 = c.start

    def update(t, lv):
        lines.update(t, lv["kick"], progress(t, s0, s0 + 1.2))
        rise(top, t, s0 + 0.15)
        pop(big, t, s0 + 0.4, 0.6, s0=0.3)
        big.scale *= 1 + 0.04 * lv["kick"] * (t > s0 + 1.0)
        for i, (g, track, fill, e) in enumerate(rows):
            ti = s0 + 1.0 + i * 0.35
            slide(g, t, ti, dx=-1.2, dur=0.5)
            g.alpha = progress(t, ti, ti + 0.25)
            fill.sx = out_cubic(progress(t, ti + 0.1, ti + 0.8))
            for j, ej in enumerate(e):
                pop(ej, t, ti + 0.6 + 0.12 * j, 0.45)
                ej.scale *= 1 + 0.12 * lv["kick"]
                ej.rot = 0.12 * math.sin(3.0 * t + 1.7 * j)
    c.update = update


def build_reactions(kit, c):
    p = c.root
    head = text(kit, "Top five\naudience reactions", 0.95, CREAM, "display", -4.0, 5.95, p, 4, fit=7.4,
                leading=0.85, ident="4A")
    star = kit.star(4, 0.6, 0.17, LIME, parent=p, layer=3, x=3.6, y=6.2)
    head_plane = kit.plane(2.0, parent=p, layer=6)        # the 3D head turns in front of the flat rows
    rows, extras = [], {}
    for i, (words, emo) in enumerate(REACTIONS):
        g = kit.group(0.0, 3.45 - i * 1.8, layer=3, parent=p)
        g.bx, g.by = g.x, g.y
        hl = None
        if i == 0:
            hl = kit.group(-4.4, 0.0, layer=0, parent=g)
            kit.rect(8.8, 1.66, LIME, radius=0.3, parent=hl, x=4.4)
        rank = text(kit, str(i + 1), 0.9, CREAM, "display", -4.05, -0.33, g, 2, ident=f"4B{i + 1}")
        two = "\n" in words
        tt = text(kit, words, 0.56, CREAM, "bold", -3.0, 0.08 if two else -0.2, g, 2, fit=7.0, leading=0.9,
                  ident=f"4C{i + 1}")
        end = -3.0 + kit.width(tt)
        if emo:                                             # centred on the line, or on both lines
            w = 0.62 if two else 0.72
            pic = emoji(kit, emo, w, parent=g, layer=3, x=end + 0.2 + w / 2, y=-0.12 if two else -0.08)
            extras.setdefault("emoji", []).append(pic)
        if i == 2:
            gm = emoji(kit, "grandma.png", 1.05, parent=g, layer=3, x=end + 0.8, y=0.0)
            gm.bx = gm.x
            extras["grandma"] = gm
        if i == 3:
            h = kit.solid(lowpoly_head(), ambient=0.55, parent=head_plane)
            h.scale = 0.95
            extras["head"], extras["head_at"] = h, end + 0.85
        rows.append((g, hl, rank, tt))
    s0 = c.start
    t_hl = s0 + 3.0

    def update(t, lv):
        rise(head, t, s0 + 0.1)
        pop(star, t, s0 + 0.3, 0.5)
        star.rot = 0.8 * t
        for i, (g, hl, rank, tt) in enumerate(rows):
            slide(g, t, s0 + 0.5 + i * 0.25, dx=7.0, dur=0.7)
            if hl is not None:
                u = out_expo(progress(t, t_hl, t_hl + 0.45))
                hl.sx = u
                rank.tint(mix(color(CREAM), color(INK), u))
                tt.tint(mix(color(CREAM), color(INK), u))
        beat = (t - s0) / music.BEAT
        gm = extras["grandma"]                              # grandma dances: sway, hop on every beat
        gm.rot = 0.3 * math.sin(math.pi * beat)
        gm.x = gm.bx + 0.1 * math.sin(math.pi * beat)
        gm.y = 0.14 * abs(math.sin(math.pi * beat))
        gm.scale = 1 + 0.08 * lv["kick"]
        for j, pic in enumerate(extras["emoji"]):          # the other emoji bob along on the kick
            pic.scale = 1 + 0.1 * lv["kick"]
            pic.rot = 0.12 * math.sin(math.pi * beat + 2.1 * j)
        h, g4 = extras["head"], rows[3][0]                  # vendor's head: turns all the way round, nods on the kick
        h.x, h.y = g4.x + extras["head_at"], g4.y + 0.1 + 0.05 * lv["kick"]
        h.alpha = g4.alpha
        h.ry = 2 * math.pi * (t - s0) / 2.4
        h.rx = 0.06 + 0.32 * lv["kick"]
    c.update = update


def build_venues(kit, c):
    p = c.root
    lines = Contours(kit, 0.0, -0.4, 13, 0.9, 0.62, 0.05, "#5a72ff", p, seed=7)
    head = centered(kit, "Your top venues", 0.55, CREAM, "semibold", 0.0, 6.15, p, 4, ident="5A")
    card = kit.group(0.0, -0.45, parent=kit.plane(4.0, parent=p))      # room to spin in 3D
    # front: ink border, cream face
    kit.rect(6.4, 9.0, INK, radius=0.42, parent=card, layer=0)
    kit.rect(6.08, 8.68, CREAM, radius=0.3, parent=card, layer=0.5)
    # back (seen while it spins): purple with a lime emblem
    kit.rect(6.4, 9.0, PURPLE, radius=0.42, parent=card, layer=-1)
    kit.ring(1.7, 0.28, LIME, parent=card, layer=-2)
    kit.star(4, 1.05, 0.3, LIME, parent=card, layer=-2)
    for k in range(6):
        kit.circle(0.12, CREAM, parent=card, layer=-2, x=2.3 * math.cos(k * math.pi / 3),
                   y=2.3 * math.sin(k * math.pi / 3) * 1.5)
    # front contents
    pill(kit, "#1 VENUE", 2.35, 0.6, INK, CREAM, 0.3, -1.7, 3.72, card, 2, ident="5B")
    kit.image(5.5, 4.0, market(330, 240), radius=0.22, parent=card, y=1.2, layer=1.5)
    centered(kit, VENUES[0], 0.7, INK, "display", 0.0, -1.35, card, 2, fit=5.5, ident="5C")
    centered(kit, "LEGENDARY CARD", 0.28, ORANGE, "display", 0.0, -1.95, card, 2, ident="5D")
    kit.rect(5.5, 0.03, color(INK, 0.25), parent=card, y=-2.32, layer=1.5)
    couch = None
    for k, name in enumerate(VENUES[1:]):
        rank, y = k + 2, -2.88 - k * 0.57
        text(kit, f"#{rank}", 0.34, "#5a5860", "bold", -2.75, y, card, 2, ident=f"5E{rank}")
        nm = text(kit, name, 0.4, INK, "bold", -2.0, y, card, 2, fit=4.6, ident=f"5F{rank}")
        if name == "The living room":
            couch = emoji(kit, "couch.png", 0.55, parent=card, layer=2.5, x=-2.0 + kit.width(nm) + 0.38, y=y + 0.13)
    sparks = [sparkle(kit, -3.7, 4.4, 0.34, CREAM, p, 12), sparkle(kit, 3.8, -4.9, 0.4, LIME, p, 12),
              sparkle(kit, -3.9, -3.6, 0.22, CREAM, p, 12)]
    s0 = music.TIMES["venues"]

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
        if couch is not None:
            couch.scale = 1 + 0.1 * lv["kick"]
        for s in sparks:
            twinkle(s, t, lv["kick"])
            s.alpha = progress(t, s0 + 1.2, s0 + 1.5)
    c.update = update


def build_song(kit, c):
    p = c.root
    lines = Contours(kit, -3.3, 4.6, 10, 0.5, 0.5, 0.05, "#ff8d5a", p, seed=9)
    head = centered(kit, "Number one song\nof 2026 is...", 0.62, INK, "semibold", 0.0, 5.1, p, 4, leading=0.9,
                    ident="6A")
    mystery = centered(kit, "?", 4.6, INK, "display", 0.0, 1.45, p, 5, ident="6B")
    reveal = centered(kit, "(it was all\nimprovised)", 1.5, INK, "display", 0.0, 1.3, p, 5, fit=7.6, leading=0.85,
                      ident="6C")
    vinyl = kit.group(2.9, -5.6, layer=3, parent=p)
    vinyl.bx, vinyl.by = vinyl.x, vinyl.y
    kit.circle(2.3, INK, parent=vinyl, layer=0, segments=96)
    for k in range(7):
        kit.ring(0.98 + 0.18 * k, 0.025, "#2e2c35", parent=vinyl, layer=0.5)
    kit.circle(0.8, YELLOW, parent=vinyl, layer=1)
    kit.rect(1.0, 0.16, ORANGE, parent=vinyl, layer=1.5, y=0.35)
    kit.circle(0.08, ORANGE, parent=vinyl, layer=1.5)
    ticks = music.roll_ticks()
    a0, a1 = music.TIMES["reveal_roll"]
    s0 = c.start

    def update(t, lv):
        lines.update(t, lv["kick"], progress(t, s0, s0 + 1.2))
        rise(head, t, s0 + 0.15)
        pop(mystery, t, s0 + 0.45, 0.5, s0=0.5)
        k = sum(1 for tt in ticks if tt <= t)              # the ? jolts on every tick of the roll
        mystery.scale *= 1 + 0.14 * pulse(t, ticks, 0.07)
        mystery.rot = 0.12 * (1 if k % 2 else -1) if k else 0.0
        if t >= a1:                                        # ...then gives way to the answer
            u = progress(t, a1, a1 + 0.15)
            mystery.scale *= 1 - u
            mystery.alpha = 1 - u
        pop(reveal, t, a1, 0.55, s0=0.2)
        reveal.scale *= 1 + 0.1 * pulse(t, [a1], 0.15)
        reveal.rot = -0.04
        vinyl.x = vinyl.bx + 5.5 * (1 - out_expo(progress(t, s0 + 0.3, s0 + 1.0)))
        vinyl.rot = -3.2 * t
        vinyl.alpha = 1.0 if t >= s0 + 0.3 else 0.0
    c.update = update


def build_summary(kit, c):
    p = c.root
    lines = Contours(kit, -3.9, -7.0, 8, 0.5, 0.5, 0.045, "#5d36d6", p, seed=12)
    artwork = kit.group(0.0, 4.6, layer=3, parent=p)
    kit.image(8.2, 4.1, mosaic(492, 246, [PURPLE, PINK, ORANGE, YELLOW, LIME], 5, 10, 5,
                               sun=(0.78, 0.62, 0.26, CREAM)), radius=0.35, parent=artwork)
    tag = text(kit, "2026", 1.25, CREAM, "display", -3.75, 2.85, p, 4, ident="7A")
    cols = []
    crew = [name.replace("\n", "\n     ") for name, _, _, _ in CREW]       # indent a wrapped name's second line
    for x, label, items, ids in ((-4.0, "Top Collaborators", crew, "7B 7C"),
                                 (0.35, "Top Venues", VENUES, "7D 7E")):
        head_id, row_id = ids.split()
        cols.append(text(kit, label, 0.36, LIME, "bold", x, 1.8, p, 4, ident=head_id))
        for k, item in enumerate(items):
            two = "\n" in item
            row = text(kit, f"{k + 1}  {item}", 0.34, CREAM, "semibold", x, 1.18 - k * 0.55, p, 4,
                       fit=None if two else 4.05, leading=1.6 if two else 1.0, ident=f"{row_id}{k + 1}")
            if item == "The living room":
                emoji(kit, "couch.png", 0.42, parent=row, layer=1, x=kit.width(row) + 0.3, y=0.11)
            cols.append(row)
    stats = [text(kit, "Hours Performed", 0.34, LIME, "bold", -4.0, -1.65, p, 4, ident="7F"),
             text(kit, str(HOURS), 0.95, CREAM, "display", -4.0, -2.7, p, 4, ident="7G"),
             text(kit, "Farmer's Markets", 0.34, LIME, "bold", 0.35, -1.65, p, 4, ident="7H"),
             text(kit, str(MARKETS), 0.95, CREAM, "display", 0.35, -2.7, p, 4, ident="7I")]
    rule = kit.rect(8.0, 0.03, color(CREAM, 0.3), parent=p, y=-3.4, layer=3)
    thanks = centered(kit, "Thanks for listening.", 0.62, CREAM, "display", 0.0, -4.0, p, 4, fit=7.6, ident="7J")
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
        rise(thanks, t, s0 + 2.6)
        for s in sparks:
            twinkle(s, t, lv["kick"])
            s.alpha = progress(t, s0 + 2.6, s0 + 2.9)
    c.update = update


def build_teaser(kit, c):
    p = c.root
    lines = Contours(kit, 4.3, -7.3, 9, 0.5, 0.48, 0.045, "#35257f", p, seed=21)
    title = centered(kit, "2027 is loading...", 1.0, CREAM, "display", 0.0, 5.75, p, 4, fit=7.8, ident="8A")
    track = kit.rect(7.6, 0.42, color(CREAM, 0.16), radius=0.21, parent=p, y=4.25, layer=3)
    fill = bar(kit, 7.6, 0.42, LIME, -3.8, 4.25, p, 4)
    pct = centered(kit, "0%", 0.5, LIME, "display", 3.2, 4.95, p, 4, ident="8B")
    rows = []
    for i, (head, emo, sub) in enumerate(TEASER):
        y = 2.75 - i * 2.2
        g = kit.group(0.0, y, layer=4, parent=p)
        g.bx, g.by = 0.0, y
        kit.rect(0.62, 0.62, color(CREAM, 0.22), radius=0.14, parent=g, x=-3.55, y=0.24, layer=0)
        tick = kit.group(-3.55, 0.24, layer=1, parent=g)
        kit.rect(0.62, 0.62, LIME, radius=0.14, parent=tick)
        kit.line([(-0.17, 0.01), (-0.05, -0.12), (0.18, 0.14)], 0.085, INK, parent=tick, layer=1)
        name = text(kit, head, 0.56, CREAM, "bold", -2.85, 0.08, g, 2, ident=f"8C{i + 1}")
        emoji(kit, emo, 0.58, parent=g, layer=2, x=-2.85 + kit.width(name) + 0.47, y=0.29)
        text(kit, sub, 0.39, color(CREAM, 0.72), "semibold", -2.85, -0.52, g, 2, leading=1.12, fit=7.1,
             ident=f"8D{i + 1}")
        rows.append((g, tick))
    bye = centered(kit, "See you in 2027.", 1.05, CREAM, "display", 0.0, -3.7, p, 4, fit=7.8, ident="8E")
    sparks = [sparkle(kit, 3.75, -2.55, 0.36, LIME, p), sparkle(kit, -3.8, -4.85, 0.26, CREAM, p)]
    l0, l1 = music.TIMES["loading"]
    checks = [l0 + (j + 1) * (l1 - l0) / 3 for j in range(3)]      # one item ticked off per third
    s0 = c.start

    def update(t, lv):
        lines.update(t, lv["kick"], progress(t, s0, s0 + 1.2))
        rise(title, t, s0 + 0.15)
        show = progress(t, s0 + 0.35, s0 + 0.65)
        u = progress(t, l0, l1)
        track.alpha = fill.alpha = pct.alpha = show
        fill.sx = max(u, 0.001)
        pct.text.body = f"{int(100 * u)}%"
        pct.scale = 1 + 0.25 * pulse(t, [l1], 0.2)
        for i, (g, tick) in enumerate(rows):
            ti = s0 + 0.6 + 0.3 * i
            slide(g, t, ti, dx=-1.2, dur=0.5)
            g.alpha = progress(t, ti, ti + 0.25) * (0.5 + 0.5 * progress(t, checks[i], checks[i] + 0.2))
            pop(tick, t, checks[i], 0.4)
        pop(bye, t, l1 + 0.15, 0.6, s0=0.4)
        bye.scale *= 1 + 0.03 * lv["kick"] * (t > l1 + 0.8)
        for sp in sparks:
            twinkle(sp, t, lv["kick"])
            sp.alpha = progress(t, l1, l1 + 0.3)
    c.update = update


BUILDERS = {"intro": build_intro, "hours": build_hours, "crew": build_crew, "reactions": build_reactions,
            "venues": build_venues, "song": build_song, "summary": build_summary, "teaser": build_teaser}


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


WIPES = ["circle", "bars", "circle", "slant", "bars", "circle", "slant"]
ORIGINS = [(3.8, -7.0), None, (-3.8, 7.2), None, None, (0.0, -8.5), None]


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
# (card title, card start, card end, moment the still is taken[, caption])
_TITLES = {"intro": "Intro", "hours": "Hours performed", "crew": "Collaborators", "reactions": "Audience reactions",
           "venues": "Top venues", "song": "Number one song", "summary": "Summary", "teaser": "Coming in 2027"}
TEXT_ID_STILLS = [(_TITLES[n], START[n], END[n], END[n] - (2.0 if n == "summary" else 0.6)) for n in NAMES]
# the ? (6B) and the answer (6C) are never on screen together: show card 6 twice
_k = NAMES.index("song")
TEXT_ID_STILLS[_k:_k + 1] = [(_TITLES["song"], START["song"], END["song"], music.TIMES["reveal_roll"][1] - 0.3,
                              "before reveal"),
                             (_TITLES["song"], START["song"], END["song"], END["song"] - 0.6, "after reveal")]
TEXT_ID_NOTES = ["2B counts up from 0.", "6B jolts with the drumroll, then 6C replaces it.",
                 "The 4B1/4C1 row is highlighted.",
                 "8B counts up to 100%; each 8C/8D row is ticked off as the bar passes it."]


# ---------------------------------------------------------------- entry points
def build(kit):
    kit.cards = []
    for name in NAMES:
        card = Card(kit, name)
        BUILDERS[name](kit, card)
        kit.cards.append(card)
    kit.ui = build_ui(kit)
    kit.wipes = build_wipes(kit)
    kit.dancer = Dancer(kit, routine.routine(music, SPOTS))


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
    kit.dancer.update(t)
