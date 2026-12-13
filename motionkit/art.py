"""Colours and small numpy drawings (album covers, artwork, gradients).

Images are float arrays shaped (height, width, 4) of linear RGBA, with row 0
at the bottom (Blender's pixel order). Shapes are drawn hard-edged; draw at
2x and call ``downsample`` for smooth edges.
"""

import numpy as np


def _to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def color(c, alpha=None):
    """'#rrggbb' (or an sRGB tuple 0..1) -> linear RGBA tuple, as Blender wants."""
    if isinstance(c, str):
        h = c.lstrip("#")
        rgb, a = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], 1.0
    else:
        rgb, a = list(c[:3]), (c[3] if len(c) > 3 else 1.0)
    if alpha is not None:
        a = alpha
    return tuple(_to_linear(v) for v in rgb) + (a,)


def mix(a, b, u):
    """Blend two linear RGBA colours."""
    return tuple(x + (y - x) * u for x, y in zip(a, b))


# --------------------------------------------------------------------- images
def canvas(w, h, fill="#000000"):
    img = np.zeros((h, w, 4), np.float32)
    img[:] = color(fill)
    return img


def _grid(img):
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    return x + 0.5, y + 0.5


def gradient(w, h, stops, angle=90.0):
    """Linear gradient. stops: [(0..1, colour), ...]; angle in degrees (90 = bottom to top)."""
    img = canvas(w, h)
    x, y = _grid(img)
    a = np.radians(angle)
    d = (x / w - 0.5) * np.cos(a) + (y / h - 0.5) * np.sin(a)
    span = abs(np.cos(a)) / 2 + abs(np.sin(a)) / 2
    u = np.clip((d + span) / (2 * span), 0, 1)
    pos = np.array([s[0] for s in stops])
    cols = np.array([color(s[1]) for s in stops])
    for ch in range(4):
        img[..., ch] = np.interp(u, pos, cols[:, ch])
    return img


def paint(img, mask, fill):
    img[mask] = color(fill) if isinstance(fill, str) else fill
    return img


def circle(img, cx, cy, r, fill, inner=0.0):
    x, y = _grid(img)
    d = np.hypot(x - cx, y - cy)
    return paint(img, (d <= r) & (d >= inner), fill)


def rect(img, x0, y0, x1, y1, fill):
    x, y = _grid(img)
    return paint(img, (x >= x0) & (x < x1) & (y >= y0) & (y < y1), fill)


def polygon(img, pts, fill):
    """Fill a polygon (any simple outline) by the even-odd rule."""
    h, w = img.shape[:2]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    bx0, bx1 = max(int(min(xs)), 0), min(int(np.ceil(max(xs))) + 1, w)
    by0, by1 = max(int(min(ys)), 0), min(int(np.ceil(max(ys))) + 1, h)
    if bx0 >= bx1 or by0 >= by1:
        return img
    y, x = np.mgrid[by0:by1, bx0:bx1] + 0.5
    inside = np.zeros(x.shape, bool)
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        if y0 == y1:
            continue
        cond = (y0 > y) != (y1 > y)
        xc = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
        inside ^= cond & (x < xc)
    paint(img[by0:by1, bx0:bx1], inside, fill)
    return img


def stripes(img, period, width, fill, angle=0.0, offset=0.0):
    x, y = _grid(img)
    a = np.radians(angle)
    d = x * np.cos(a) + y * np.sin(a) + offset
    return paint(img, (d % period) < width, fill)


def lowpoly(w, h, palette, cols=6, rows=5, seed=1, jitter=0.35):
    """A mosaic of jittered triangles shaded across a palette (bottom to top)."""
    rng = np.random.default_rng(seed)
    img = canvas(w, h, palette[0])
    gx = np.linspace(0, w, cols + 1)
    gy = np.linspace(0, h, rows + 1)
    pts = np.zeros((rows + 1, cols + 1, 2))
    for j in range(rows + 1):
        for i in range(cols + 1):
            px, py = gx[i], gy[j]
            if 0 < i < cols:
                px += rng.uniform(-jitter, jitter) * w / cols
            if 0 < j < rows:
                py += rng.uniform(-jitter, jitter) * h / rows
            pts[j, i] = px, py
    cols_lin = np.array([color(c) for c in palette])
    for j in range(rows):
        for i in range(cols):
            a, b, c, d = pts[j, i], pts[j, i + 1], pts[j + 1, i + 1], pts[j + 1, i]
            tris = ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d))
            for tri in tris:
                cy = np.mean([p[1] for p in tri]) / h
                k = np.clip(cy * (len(palette) - 1) + rng.uniform(-0.6, 0.6), 0, len(palette) - 1)
                lo = int(k)
                hi = min(lo + 1, len(palette) - 1)
                col = cols_lin[lo] + (cols_lin[hi] - cols_lin[lo]) * (k - lo)
                polygon(img, tri, col * rng.uniform(0.9, 1.08))
    img[..., 3] = 1.0
    return img


def grain(img, amount=0.04, seed=3):
    rng = np.random.default_rng(seed)
    img[..., :3] *= 1 + rng.normal(0, amount, img.shape[:2])[..., None]
    return img


def downsample(img, k=2):
    h, w = img.shape[:2]
    return img[: h - h % k, : w - w % k].reshape(h // k, k, w // k, k, 4).mean(axis=(1, 3))
