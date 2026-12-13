"""Timing and easing helpers for motion graphics (pure Python, no Blender).

Most helpers take a time ``t`` in seconds and a window ``t0..t1`` and return
an eased progress from 0 to 1.
"""

import math


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def lerp(a, b, u):
    return a + (b - a) * u


def progress(t, t0, t1):
    """Linear 0..1 progress of t through t0..t1 (clamped)."""
    return clamp((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t0)


# --------------------------------------------------------------- easing curves
def smooth(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def out_cubic(u):
    u = clamp(u)
    return 1 - (1 - u) ** 3


def in_cubic(u):
    u = clamp(u)
    return u ** 3


def in_out_cubic(u):
    u = clamp(u)
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def out_expo(u):
    u = clamp(u)
    return 1.0 if u >= 1 else 1 - 2 ** (-10 * u)


def in_expo(u):
    u = clamp(u)
    return 0.0 if u <= 0 else 2 ** (10 * u - 10)


def out_back(u, s=1.70158):
    """Overshoots a little, then settles: a snappy pop."""
    u = clamp(u) - 1
    return 1 + (s + 1) * u ** 3 + s * u ** 2


def in_back(u, s=1.70158):
    u = clamp(u)
    return (s + 1) * u ** 3 - s * u ** 2


def spring(u, bounces=2.5, damping=5.0):
    """Springy settle from 0 to 1 (overshoots and wobbles)."""
    u = clamp(u)
    return 1 - math.exp(-damping * u) * math.cos(bounces * 2 * math.pi * u)


# ------------------------------------------------------------- common moves
def ease(t, t0, dur, curve=out_cubic):
    """Eased 0..1 for an animation starting at t0 and lasting dur."""
    return curve(progress(t, t0, t0 + dur))


def window(t, t_in, t_out, fade_in=0.25, fade_out=0.25, curve=out_cubic):
    """1 while t_in..t_out, easing in at the start and out at the end."""
    a = curve(progress(t, t_in, t_in + fade_in))
    b = 1 - in_cubic(progress(t, t_out - fade_out, t_out)) if fade_out > 0 else float(t < t_out)
    return min(a, b)


def pulse(t, times, decay=0.12):
    """Sharp attack, exponential decay after each time in ``times``."""
    v = 0.0
    for tt in times:
        if tt <= t:
            v = max(v, math.exp(-(t - tt) / decay))
    return v


def count_up(t, t0, dur, value, curve=out_expo):
    """An integer counting from 0 up to value."""
    return int(round(value * curve(progress(t, t0, t0 + dur))))
