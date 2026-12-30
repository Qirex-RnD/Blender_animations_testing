"""A low-poly b-boy for any motionkit video: Panama hat, sunglasses, a tan-striped
short-sleeve shirt, baggy brown corduroys and big white sneakers, with a thin dark
outline. First seen breaking across the cards of videos/wrapped-2026.

Fifteen rigid parts (hips, shirt, head, hat, upper arms, forearms, thighs, shins and
sneakers), each a Kit.solid with a rim, posed every frame by forward kinematics: a
move gives joint angles, the figure is dropped onto its floor so its lowest point
touches it, then the whole body is tipped back a little so the camera looks down onto
the floor and spins read as spins.

Use it in a scene:

    from motionkit.dancer import Dancer, Routine, toprock, backspin, footwork, freeze

    r = Routine(beat=60 / 96, spots={"left": (-2.5, -4.0), "right": (2.5, 1.0)}, start="left")
    r.move(0.0, 5.0, toprock)                  # toprock in his spot from the start
    r.move(5.0, 6.25, backspin)                # a backspin, two turns
    r.move(6.25, 9.375, toprock)
    r.leave(10.0, "left", "right")             # crouch, leap, land on the right spot at 10 s
    r.move(10.0, 12.0, footwork)
    r.move(12.0, 99.0, freeze, 0.1)            # freeze on a hit and hold it
    kit.dancer = Dancer(kit, r)                # in build(kit)
    kit.dancer.update(t)                       # in on_frame(kit, frame, t)

A spot is where his feet go on screen (x, y in screen units); keep about 1.8 units of
clear space above it and 1.3 either side for spins. Moves blend into each other.
Rhythmic moves (bounce, toprock, footwork) follow the beat from t = 0, so start the song on a
downbeat. Routine.hat_trick makes his hat fly off and land back on his head.
Dancer(look={...}) recolours him (see LOOK), scale= sizes him, depth= sets the plane
he dances on (in front of everything else in the scene).

Dancer space: units before scale, y up, z toward the camera, x to screen right; the
floor is y = 0 and the figure stands over x = z = 0, facing the camera.
"""
import math

import numpy as np

from .kit import CAM_Z, matrix_euler

LOOK = dict(
    skin="#f7d5bc", hair="#6b4a2e", mouth="#b45c55",
    shades="#141218", glint="#5a5878",                          # sunglasses and the shine on them
    straw="#f3e8cb", straw_under="#d8c69c", band="#3a2a22",     # the Panama hat
    stripes=("#ead8b2", "#c9a676", "#ddc395", "#ab8656"),       # the shirt's vertical stripes
    placket="#f3e6c8",                                          # collar and button strip
    pants="#7d5636", rib="#64432a",                             # brown corduroy and its ribs
    sneaker="#ffffff", sole="#e4e2dc", sole_under="#bdbab2",
    outline="#16141c",
)

SCALE = 0.85            # screen units per dancer unit: about 1.75 tall in the hat
TILT = 0.3              # how far the floor is tipped toward the camera (radians)
RIM = 0.03              # outline width, dancer units
DEPTH = 9.6             # the Kit.plane he dances on: in front of anything up to about 8.4
FLAT = 0.5              # his depth squashed toward that plane: the camera is close, and parts
                        # nearer to it would spread across the screen

SIDE = (-1, 1)          # index 0 is the limb on screen left, 1 on screen right
WAIST = np.array([0.0, 0.08, 0.0])      # pelvis -> bottom of the shirt's pivot
NECK = np.array([0.0, 0.58, 0.0])       # torso -> neck
SHOULDER = (0.215, 0.50)                # torso -> shoulders (x, y)
HIP = (0.105, -0.03)                    # pelvis -> hips (x, y)
UPPER, FORE, THIGH, SHIN = 0.30, 0.27, 0.42, 0.41


# -------------------------------------------------------------------- meshes
def loft(rings, k, fills, phase=0.5, caps=None):
    """A k-sided tube through rings (y, half-width, half-depth[, x, z]). Side faces come
    column by column, so k colours cycled around it make vertical stripes."""
    v = []
    for ring in rings:
        y, rx, rz = ring[:3]
        cx, cz = (ring[3], ring[4]) if len(ring) > 3 else (0.0, 0.0)
        for i in range(k):
            a = 2 * math.pi * (i + phase) / k
            v.append((cx + rx * math.sin(a), y, cz + rz * math.cos(a)))
    f, fl = [], []
    for j in range(len(rings) - 1):
        for i in range(k):
            i1 = (i + 1) % k
            f.append((j * k + i, j * k + i1, (j + 1) * k + i1, (j + 1) * k + i))
            fl.append(fills[i % len(fills)])
    f += [tuple(range(k - 1, -1, -1)), tuple((len(rings) - 1) * k + i for i in range(k))]
    fl += list(caps) if caps else [fills[0], fills[0]]
    return v, f, fl


def ellipsoid(c, r, seg, rings, fill):
    v = [(c[0], c[1] - r[1], c[2])]
    for j in range(1, rings):
        lat = -math.pi / 2 + math.pi * j / rings
        for i in range(seg):
            lon = 2 * math.pi * (i + 0.5 * (j % 2)) / seg
            v.append((c[0] + r[0] * math.cos(lat) * math.sin(lon), c[1] + r[1] * math.sin(lat),
                      c[2] + r[2] * math.cos(lat) * math.cos(lon)))
    v.append((c[0], c[1] + r[1], c[2]))
    f = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
    for j in range(rings - 2):
        a, b = 1 + j * seg, 1 + (j + 1) * seg
        for i in range(seg):
            i1 = (i + 1) % seg
            if j % 2 == 0:
                f += [(a + i, a + i1, b + i), (a + i1, b + i1, b + i)]
            else:
                f += [(a + i, b + i1, b + i), (a + i, a + i1, b + i1)]
    last = 1 + (rings - 2) * seg
    f += [(len(v) - 1, last + i, last + (i + 1) % seg) for i in range(seg)]
    return v, f, fill if isinstance(fill, list) else [fill] * len(f)


def box(x0, x1, y0, y1, z0, z1, fill, rim=True):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, f, fill, rim


def prism(poly, y0, top, fills):
    """A solid on a footprint (x, z) from height y0 up to top(x, z), a plane."""
    n = len(poly)
    v = [(x, y0, z) for x, z in poly] + [(x, top(x, z), z) for x, z in poly]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    f += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    return v, f, fills


def shirt(c):
    stripes = list(c["stripes"])
    rings = [(-0.10, 0.178, 0.12), (0.10, 0.172, 0.114), (0.36, 0.196, 0.122), (0.52, 0.206, 0.116),
             (0.585, 0.15, 0.09)]
    parts = [loft(rings, 16, stripes, phase=0.0, caps=[stripes[1], stripes[0]])]
    # open collar: a V of skin with a light collar each side, and the placket below it
    parts.append(([(0.0, 0.45, 0.112), (-0.06, 0.585, 0.087), (0.06, 0.585, 0.087),
                   (0.0, 0.45, 0.125), (-0.06, 0.585, 0.1), (0.06, 0.585, 0.1)],
                  [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], c["skin"], False))
    for sg in (-1, 1):
        parts.append(([(sg * 0.012, 0.44, 0.124), (sg * 0.065, 0.59, 0.096), (sg * 0.1, 0.56, 0.1),
                       (sg * 0.012, 0.44, 0.134), (sg * 0.065, 0.59, 0.108), (sg * 0.1, 0.56, 0.11)],
                      [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], c["placket"], False))
    parts.append(box(-0.014, 0.014, -0.09, 0.45, 0.112, 0.128, c["placket"], rim=False))
    return parts


def pelvis(c):
    rib = [c["pants"], c["pants"], c["rib"]]
    return [loft([(-0.16, 0.192, 0.128), (0.0, 0.192, 0.126), (0.1, 0.182, 0.12)], 12, rib)]


def head(c):
    seg, rings = 8, 6
    v, f, _ = ellipsoid((0.0, 0.24, 0.0), (0.125, 0.15, 0.135), seg, rings, c["skin"])
    vv = np.array(v)
    fills = []
    for face in f:
        cx, cy, cz = vv[list(face)].mean(axis=0)
        fills.append(c["hair"] if cy > 0.34 or (cy > 0.2 and abs(math.atan2(cx, cz)) > 1.7) else c["skin"])
    parts = [(v, f, fills),
             loft([(-0.05, 0.056, 0.056), (0.14, 0.052, 0.052)], 6, [c["skin"]]),          # neck
             box(-0.128, 0.128, 0.232, 0.29, 0.07, 0.148, c["shades"]),                      # sunglasses
             box(0.035, 0.095, 0.255, 0.278, 0.148, 0.152, c["glint"], rim=False),
             box(-0.035, 0.035, 0.152, 0.167, 0.112, 0.124, c["mouth"], rim=False)]
    for sg in (-1, 1):
        parts.append(box(sg * 0.112, sg * 0.148, 0.19, 0.26, -0.03, 0.025, c["skin"]))      # ears
    nose = [(0.0, 0.2, 0.17), (-0.03, 0.235, 0.135), (0.03, 0.235, 0.135), (0.03, 0.19, 0.13),
            (-0.03, 0.19, 0.13)]
    parts.append((nose, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (1, 4, 3, 2)], c["skin"], False))
    return parts


def hat(c):
    """A Panama hat in the head's frame, as worn. The brim's rim only grows outward and up:
    hung below it, it would hide the face."""
    brim = loft([(0.312, 0.24, 0.22), (0.328, 0.24, 0.22)], 14, [c["straw_under"]],
                caps=[c["straw_under"], c["straw"]])
    edge = [(x * (0.24 + RIM) / 0.24, y + (RIM if y > 0.32 else 0.0), z * (0.22 + RIM) / 0.22)
            for x, y, z in brim[0]]
    return [(*brim, edge),
            loft([(0.325, 0.132, 0.122), (0.37, 0.13, 0.12)], 10, [c["band"]]),
            loft([(0.368, 0.13, 0.12), (0.45, 0.112, 0.1)], 10, [c["straw"]])]


def upper_arm(c):
    return [loft([(0.05, 0.088, 0.086), (-0.06, 0.092, 0.09), (-0.17, 0.086, 0.082)], 8, list(c["stripes"])),
            loft([(-0.15, 0.048, 0.048), (-0.31, 0.043, 0.043)], 6, [c["skin"]])]


def forearm(c):
    return [ellipsoid((0.0, 0.0, 0.0), (0.046, 0.046, 0.046), 6, 4, c["skin"]),
            loft([(0.0, 0.043, 0.043), (-0.25, 0.035, 0.035)], 6, [c["skin"]]),
            box(-0.036, 0.036, -0.335, -0.235, -0.028, 0.034, c["skin"])]


def thigh(c):
    rib = [c["pants"], c["pants"], c["rib"]]
    return [loft([(0.04, 0.116, 0.12), (-0.2, 0.122, 0.126), (-0.43, 0.112, 0.116)], 12, rib)]


def shin(c):
    rib = [c["pants"], c["pants"], c["rib"]]
    return [ellipsoid((0.0, 0.0, 0.0), (0.114, 0.114, 0.118), 8, 4, c["pants"]),
            loft([(0.02, 0.11, 0.115), (-0.25, 0.122, 0.127), (-0.40, 0.138, 0.142)], 12, rib)]


def sneaker(c):
    foot = [(-0.07, -0.1), (0.07, -0.1), (0.09, -0.06), (0.092, 0.19), (0.06, 0.275), (-0.06, 0.275),
            (-0.092, 0.19), (-0.09, -0.06)]
    upper = [(x * 0.93, z * 0.96) for x, z in foot]
    return [prism(foot, -0.12, lambda x, z: -0.072, [c["sole"]] * 8 + [c["sole_under"], c["sole"]]),
            prism(upper, -0.075, lambda x, z: 0.05 - 0.22 * (z + 0.1), [c["sneaker"]] * 10)]


PARTS = [("pelvis", pelvis), ("torso", shirt), ("head", head), ("hat", hat)]
for _i in (0, 1):
    PARTS += [(f"upper{_i}", upper_arm), (f"fore{_i}", forearm), (f"thigh{_i}", thigh), (f"shin{_i}", shin),
              (f"foot{_i}", sneaker)]


# -------------------------------------------------------------------- rotations
def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def joint(a, b, c):
    """Twist b about the bone, then swing a about x, then c about z (parent frame)."""
    return rz(c) @ rx(a) @ ry(b)


def quat(m):
    t = np.trace(m)
    if t > 0:
        s = 2 * math.sqrt(t + 1)
        q = [0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = 2 * math.sqrt(1 + m[i, i] - m[j, j] - m[k, k])
        q = [0.0] * 4
        q[0] = (m[k, j] - m[j, k]) / s
        q[1 + i] = 0.25 * s
        q[1 + j] = (m[j, i] + m[i, j]) / s
        q[1 + k] = (m[k, i] + m[i, k]) / s
    return np.array(q)


def mat(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def slerp(q0, q1, u):
    d = float(np.dot(q0, q1))
    if d < 0:
        q1, d = -q1, -d
    if d > 0.9995:
        q = q0 + u * (q1 - q0)
        return q / np.linalg.norm(q)
    th = math.acos(d)
    return (math.sin((1 - u) * th) * q0 + math.sin(u * th) * q1) / math.sin(th)


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


# -------------------------------------------------------------------- poses
class Pose:
    """Joint angles. Limbs: index 0 is screen left. A limb hanging straight down is 0;
    fwd swings it toward the camera, out away from the body, twist turns it about itself."""

    def __init__(self):
        self.rot = np.array([1.0, 0.0, 0.0, 0.0])     # the hips' orientation (quaternion)
        self.off = np.zeros(3)                         # move the figure across the floor (x, z)
        self.pivot = None                              # or a body point to keep over x = z = 0
        self.spine = np.zeros(3)                       # (lean forward, twist, lean to screen left)
        self.neck = np.zeros(3)
        self.sh = np.zeros((2, 3))
        self.el = np.zeros(2)
        self.hip = np.zeros((2, 3))
        self.kn = np.zeros(2)
        self.an = np.zeros(2)
        self.spin = 0.0                                # turned about the vertical on top of rot: a plain
                                                       # angle, so a spin blends in smoothly
        self.lift = 0.0                                # off the floor (dancer units)
        self.flip = 0.0                                # turned in the screen plane about its middle

    def orient(self, m):
        self.rot = quat(m)
        return self

    def arm(self, i, fwd=0.0, out=0.0, twist=0.0, elbow=0.0):
        s = SIDE[i]
        self.sh[i] = (-fwd, s * twist, s * out)
        self.el[i] = elbow
        return self

    def leg(self, i, fwd=0.0, out=0.0, twist=0.0, knee=0.0, ankle=0.0):
        s = SIDE[i]
        self.hip[i] = (-fwd, s * twist, s * out)
        self.kn[i] = knee
        self.an[i] = ankle
        return self


def blend(a, b, u):
    if u <= 0.0:
        return a
    if u >= 1.0:
        return b
    p = Pose()
    p.rot = slerp(a.rot, b.rot, u)
    for k in ("off", "spine", "neck", "sh", "el", "hip", "kn", "an"):
        setattr(p, k, getattr(a, k) * (1 - u) + getattr(b, k) * u)
    p.lift = a.lift * (1 - u) + b.lift * u
    p.spin = a.spin * (1 - u) + b.spin * u
    p.flip = a.flip * (1 - u) + b.flip * u
    if a.pivot is not None or b.pivot is not None:
        if a.pivot is None or b.pivot is None:
            p.pivot = a.pivot if b.pivot is None else b.pivot
        else:
            p.pivot = a.pivot * (1 - u) + b.pivot * u
        p.pivot_w = getattr(a, "pivot_w", 1.0) * (a.pivot is not None) * (1 - u) + \
            getattr(b, "pivot_w", 1.0) * (b.pivot is not None) * u
    return p


def fk(p):
    """Each part's (position, rotation) in dancer space, before grounding."""
    r0 = ry(p.spin) @ mat(p.rot)
    out = {"pelvis": (np.zeros(3), r0)}
    rt = r0 @ joint(*p.spine)
    pt = r0 @ WAIST
    out["torso"] = (pt, rt)
    rh = rt @ joint(*p.neck)
    out["head"] = out["hat"] = (pt + rt @ NECK, rh)
    for i, s in enumerate(SIDE):
        ru = rt @ joint(*p.sh[i])
        pu = pt + rt @ np.array([s * SHOULDER[0], SHOULDER[1], 0.0])
        out[f"upper{i}"] = (pu, ru)
        out[f"fore{i}"] = (pu + ru @ np.array([0.0, -UPPER, 0.0]), ru @ rx(-p.el[i]))
        rth = r0 @ joint(*p.hip[i])
        pth = r0 @ np.array([s * HIP[0], HIP[1], 0.0])
        out[f"thigh{i}"] = (pth, rth)
        rs = rth @ rx(p.kn[i])
        ps = pth + rth @ np.array([0.0, -THIGH, 0.0])
        out[f"shin{i}"] = (ps, rs)
        out[f"foot{i}"] = (ps + rs @ np.array([0.0, -SHIN, 0.0]), rs @ rx(p.an[i]))
    return out


# -------------------------------------------------------------------- moves
# A move is f(t, t0, t1, beat) -> Pose for its stretch [t0, t1) of the timeline; beat is
# the song's beat length in seconds. Extra settings go to Routine.move as keywords.
# rest, crouch, tuck and cart are single poses, for Routine.hold.

def rest():
    p = Pose()
    p.arm(0, 0.1, 0.12, 0, 0.2).arm(1, 0.1, 0.12, 0, 0.2)
    p.leg(0, 0, 0.06, 0.3).leg(1, 0, 0.06, 0.3)
    return p


def crouch(depth=1.0):
    """Knees bent, arms back: getting ready to jump, or landing."""
    p = Pose()
    p.orient(rx(0.25 * depth))
    p.spine[:] = (0.35 * depth, 0, 0)
    p.neck[:] = (-0.45 * depth, 0, 0)
    for i in (0, 1):
        p.arm(i, -0.6 * depth, 0.25, 0, 0.5 * depth)
        p.leg(i, 0.9 * depth, 0.15, 0, 1.6 * depth, -0.3 * depth)
    return p


def tuck():
    p = Pose()
    p.spine[:] = (0.5, 0, 0)
    p.neck[:] = (0.25, 0, 0)
    for i in (0, 1):
        p.arm(i, 1.1, 0.25, -0.4, 1.5)
        p.leg(i, 1.9, 0.12, 0, 2.3, 0.3)
    return p


def cart(side):
    """Sideways halfway through a cartwheel (side +1: head to screen left): hold it on the
    way to and from upside down (a headspin), so the turn always goes the same way round."""
    p = Pose()
    p.orient(rz(side * math.pi / 2))
    for i in (0, 1):
        p.arm(i, 0.1, 2.5, 0, 0.3)
        p.leg(i, 0.0, 0.55, 0, 0.15, 0.2)
    return p


def toprock(t, t0, t1, beat, flair=0.0):
    """Indian step: one foot kicks out and crosses over each beat, the arms swing against
    it, the body dips on the beat and the head nods. flair=1 throws one arm out wide."""
    ph = t / beat
    k = math.floor(ph)
    w = ph - k
    s = 1 if k % 2 == 0 else 0           # which leg kicks this beat
    o = 1 - s
    bump = math.sin(math.pi * w)
    dip = 0.5 + 0.5 * math.cos(2 * math.pi * w)
    p = Pose()
    p.orient(ry(0.3 * math.sin(math.pi * ph / 2) + 0.12 * SIDE[s] * bump))
    p.spine[:] = (0.06 - 0.1 * bump, -0.3 * SIDE[s] * bump, 0.05 * SIDE[s] * bump)
    p.neck[:] = (0.16 * dip - 0.05, 0.15 * SIDE[s] * bump, 0)
    p.leg(s, 0.95 * bump, -0.22 * bump, 0.2 * bump, 0.25 + 0.65 * bump * (1 - 0.6 * w), -0.15 * bump)
    p.leg(o, 0.12 * dip, 0.1, 0, 0.18 + 0.28 * dip, 0)
    p.arm(s, -0.25 * bump + 0.15, 0.3, 0.2, 1.2 + 0.2 * bump)
    p.arm(o, 0.75 * bump + 0.25 + 0.6 * flair, 0.3 + 0.5 * flair * bump, 0.2, 1.4 - 0.5 * bump - 0.5 * flair)
    p.off[0] = 0.06 * SIDE[s] * bump
    return p


def bounce(t, t0, t1, beat, swing=1.0):
    """Standing in one place, knees dipping on every beat, arms swinging loosely from side
    to side (to one side on one beat, the other side on the next), the body and head going
    along with them. swing scales the arm swing."""
    ph = t / beat
    w = ph - math.floor(ph)
    dip = math.exp(-((w if w < 0.5 else w - 1.0) / 0.26) ** 2)     # 1 on the beat: knees bent
    sw = math.cos(math.pi * (ph - 0.08))                # +1: arms over to screen left; trails the dip a little
    a = 0.55 * swing * sw
    k = 0.15 + 0.75 * dip
    p = Pose()
    p.orient(ry(0.14 * sw))
    p.spine[:] = (0.05 + 0.12 * dip, -0.12 * sw, 0.07 * sw)
    p.neck[:] = (0.18 * dip - 0.06, 0.1 * sw, -0.06 * sw)
    for i in (0, 1):
        s = SIDE[i]
        p.leg(i, 0.5 * k, 0.08, 0.3, k, -0.5 * k)       # feet flat: thigh, shin and foot angles cancel
        across = max(0.0, s * a)                        # this arm swinging over in front of the body
        p.arm(i, 0.22 + 0.6 * across, 0.15 - s * a, 0.0, 0.5 + 0.2 * dip)
    p.off[0] = -0.03 * sw
    return p


def footwork(t, t0, t1, beat):
    """Down on one hand, legs kicking out to alternate sides each beat, swaying round."""
    ph = t / beat
    k = math.floor(ph)
    w = ph - k
    c = smooth(w / 0.45)

    def state(s):
        o = 1 - s
        p = Pose()
        p.orient(ry(0.45 * SIDE[s]) @ rx(0.3))
        p.spine[:] = (0.55, 0.2 * SIDE[s], 0)
        p.neck[:] = (-0.65, -0.15 * SIDE[s], 0)
        p.arm(o, 1.05, 0.2, 0, 0.15)                     # the hand on the floor
        p.arm(s, 0.3, 1.25, 0.4, 0.5)                    # the free arm out for balance
        p.leg(s, 0.35, 1.15, 0.3, 0.15, 0.3)             # kicked out to the side
        p.leg(o, 1.7, 0.25, 0, 2.3, 0.2)                 # squatting on the other
        return p

    s = k % 2
    return blend(state(1 - s), state(s), c)


def backspin(t, t0, t1, beat, turns=2):
    """On the upper back, knees hugged: whipped up to speed, then spinning down."""
    u = (t - t0) / (t1 - t0)
    u = min(max(u, 0.0), 1.0)
    th = 2 * math.pi * turns * (1 - (1 - u) ** 3 * (1 + 3 * u))       # fastest a third of the way in
    p = Pose()
    p.orient(rx(-1.25))
    p.spin = th if u < 1 else 0.0                       # whole turns: done, it faces front again
    p.pivot = np.array([0.0, 0.42, -0.12])
    p.spine[:] = (0.35, 0, 0)
    p.neck[:] = (0.5, 0, 0)
    opening = smooth((u - 0.55) / 0.45)                 # legs open out as it slows
    for i in (0, 1):
        p.arm(i, 1.0, 0.25 + 0.6 * opening, -0.3, 1.5 - 0.8 * opening)
        p.leg(i, 1.9 - 0.5 * opening, 0.15 + 0.35 * opening, 0, 2.2 - 1.3 * opening, 0.3)
    return p


def windmill(t, t0, t1, beat, turns=3):
    """Rolling over the shoulders with the legs in a wide V (give it a beat a turn)."""
    d = t1 - t0
    e = 0.18 * d
    x = min(max(t - t0, 0.0), d)
    # constant speed with eased ends, scaled to land on whole turns
    if x < e:
        s = x * x / (2 * e)
    elif x > d - e:
        s = d - e - (d - x) ** 2 / (2 * e)
    else:
        s = x - e / 2
    th = 2 * math.pi * turns * s / (d - e)
    p = Pose()
    p.orient(rx(-math.pi / 2 - 0.45) @ ry(th))
    p.spin = th if x < d else 0.0
    p.pivot = np.array([0.0, 0.5, 0.0])
    p.spine[:] = (0.15, 0, 0)
    p.neck[:] = (0.35, 0, 0)
    for i in (0, 1):
        p.arm(i, 0.7, 0.35, -0.3, 1.7)
        p.leg(i, 0.25, 0.78, 0, 0.08, 0.2)
    return p


def headspin(t, t0, t1, beat, turns=3):
    """Upside down on the head, legs in a V, speeding up. Hold cart(1) just before it and
    cart(-1) just after it, and use Routine.hat_trick: the hat can't stay on."""
    u = min(max((t - t0) / (t1 - t0), 0.0), 1.0)
    th = 2 * math.pi * turns * (0.35 * u + 0.65 * u * u)
    p = Pose()
    p.orient(rz(math.pi))
    p.spin = th if u < 1 else 0.0
    tight = smooth(u / 0.4)
    for i in (0, 1):
        p.arm(i, 0.2, 2.7 - 1.2 * tight, 0, 0.9 * (1 - tight) + 1.6 * tight)
        p.leg(i, 0.0, 0.5 - 0.15 * tight, 0, 0.05, 0.3)
    p.neck[:] = (-0.15, 0, 0)
    return p


def stance(t, t0, t1, beat):
    """The b-boy stance: arms folded, leaning back, chin up, nodding on the half beat."""
    nod = 0.08 * math.sin(2 * math.pi * (t - t0) / (beat / 2)) * smooth((t - t0) / 0.15)
    p = Pose()
    p.orient(ry(-0.4))
    p.spine[:] = (-0.14, 0.1, 0.06)
    p.neck[:] = (-0.25 + nod, 0.25, 0.1)
    for i in (0, 1):
        p.arm(i, 0.55, 0.32, -1.25, 1.95 + 0.1 * i)
        p.leg(i, 0.0, 0.2, 0.15, 0.08)
    return p


def tada(t, t0, t1, beat):
    """Arms flung out wide (in the Wrapped video, as the hat lands back on his head)."""
    w = smooth((t - t0) / 0.12)
    p = Pose()
    p.spine[:] = (-0.12 * w, 0, 0)
    p.neck[:] = (-0.12 * w, 0, 0)
    for i in (0, 1):
        p.arm(i, 0.35, 0.9 + 0.75 * w, 0.6, 0.35)
        p.leg(i, 0.0, 0.22, 0.1, 0.1 + 0.25 * (1 - w))
    return p


def freeze(t, t0, t1, beat):
    """A low freeze on one hand, body tipped sideways, legs folded up; it settles with a
    small wobble. Give it a short blend (0.1) to snap into it on a hit."""
    settle = math.exp(-(t - t0) / 0.12) * math.sin((t - t0) * 30) * 0.05
    p = Pose()
    p.orient(rz(1.2 + settle) @ ry(0.25))
    p.spine[:] = (0.2, 0, -0.15)
    p.neck[:] = (-0.2, 0.2, -0.75)
    p.arm(0, 0.2, 1.05, 0, 0.2)                          # the hand on the floor
    p.arm(1, 0.35, 1.7, 0.7, 0.4)                        # the other one flung up
    p.leg(0, 1.35, 0.35, 0, 2.0, 0.3)
    p.leg(1, 0.7, 0.7, 0, 0.5, 0.2)
    return p


def still(pose):
    return lambda t, t0, t1, beat: pose


# -------------------------------------------------------------------- the routine
class Routine:
    """Moves and jumps on a timeline. Each move blends in from whatever came before it.

    beat: the song's beat in seconds (60 / BPM). spots: named floor points (x, y) on
    screen. start: the spot he is standing on before his first jump; without one he is
    hidden until a jump lands him somewhere (as in the Wrapped video's leap in)."""

    def __init__(self, beat, spots=None, start=None):
        self.beat = beat
        self.spots = dict(spots or {})
        self.start = start
        self.moves = []          # (t0, t1, f, blend)
        self.jumps = []          # (t0, t1, a, b, apex, spin)
        self.hat_off = None      # (time the hat flies off, time it lands back on the head)

    def spot(self, a):
        return self.spots[a] if isinstance(a, str) else a

    def move(self, t0, t1, f, blend=0.15, **kw):
        """Do move f from t0 to t1, blending into it over `blend` seconds."""
        self.moves.append((t0, t1, (lambda t, a, b, bt: f(t, a, b, bt, **kw)) if kw else f, blend))

    def hold(self, t0, t1, pose, blend=0.12):
        """Hold a single pose (rest(), crouch(), cart(1) ...) from t0 to t1."""
        self.move(t0, t1, still(pose), blend)

    def jump(self, t0, t1, a, b, rise=1.0):
        """From spot a to spot b (names, or (x, y) floor points), landing at t1: an aerial
        turning in the screen plane when it goes across, a twisting leap when it goes up or
        down. rise: how far above the higher spot it goes, in screen units."""
        pa, pb = self.spot(a), self.spot(b)
        dx = pb[0] - pa[0]
        spin = ("flip", -1.0 if dx > 0 else 1.0) if abs(dx) > 1.5 or isinstance(a, tuple) else ("twist", 1.0)
        self.jumps.append((t0, t1, pa, pb, max(pa[1], pb[1]) + rise, spin))
        self.move(t0, t1, self._air(t0, t1, spin), 0.08)

    def leave(self, t, a, b, beats=1.0):
        """Crouch, then jump from a to b, in the air for `beats` beats and landing at t."""
        up = t - beats * self.beat
        self.hold(up - 0.13, up, crouch())
        self.jump(up, t, a, b)

    def hat_trick(self, t_off, t_on):
        """The hat flies off his head at t_off and lands back on it at t_on (a headspin in
        between is the natural reason; have him upright by t_on)."""
        self.hat_off = (t_off, t_on)

    @staticmethod
    def _air(t0, t1, spin):
        def f(t, a, b, beat):
            u = (t - t0) / (t1 - t0)
            p = blend(blend(crouch(), tuck(), smooth(u / 0.3)), crouch(0.6), smooth((u - 0.72) / 0.28))
            if u < 1.0:
                turn = 2 * math.pi * smooth(u * 1.1 - 0.05)
                if spin[0] == "flip":
                    p.flip = spin[1] * turn
                else:
                    p.spin = turn
            return p
        return f

    def pose(self, t):
        cur = None
        for k, m in enumerate(self.moves):
            if m[0] <= t:
                cur = k
        if cur is None:
            return None
        t0, t1, f, b = self.moves[cur]
        p = f(t, t0, t1, self.beat)
        if cur > 0 and t < t0 + b:
            q0, q1, g, _ = self.moves[cur - 1]
            p = blend(g(t, q0, q1, self.beat), p, smooth((t - t0) / b))
        return p

    def floor(self, t):
        """Where the feet are on screen, and how far through a jump (None on the ground)."""
        home = None if self.start is None else self.spot(self.start)
        for t0, t1, pa, pb, apex, _ in self.jumps:
            if t < t0:
                break
            if t < t1:
                T, a, b = t1 - t0, apex - pa[1], apex - pb[1]
                g = 2 * (math.sqrt(a) + math.sqrt(b)) ** 2 / T ** 2
                v = math.sqrt(2 * g * a)
                x = t - t0
                return (pa[0] + (pb[0] - pa[0]) * x / T, pa[1] + v * x - g * x * x / 2), x / T
            home = pb
        return home, None


# -------------------------------------------------------------------- the dancer
class Dancer:
    """Builds the figure in its own Kit.plane, with a shadow on a plane just behind it;
    update(t) poses it for time t (hidden before his first move or first landing);
    show(pose, floor) puts one pose anywhere, for stills.

    look: colours to change from LOOK, e.g. {"pants": "#2f3a56"}. scale: screen units
    per dancer unit (0.85: about 1.75 tall in the hat). depth: his Kit.plane; it has to
    be in front of everything he should cover, his shadow's plane sits 1.3 behind it."""

    def __init__(self, kit, routine, look=None, scale=SCALE, depth=DEPTH):
        self.kit, self.routine = kit, routine
        self.scale, self.depth = scale, depth
        c = dict(LOOK, **(look or {}))
        self.plane = kit.plane(depth)
        self.root = kit.group(parent=self.plane)
        self.root.scale = scale
        self.root.sz = FLAT
        self.shadow = kit.circle(1.0, "#000000", parent=kit.plane(depth - 1.3), segments=40)
        self.parts, self.verts = {}, {}
        for name, build in PARTS:
            parts = build(c)
            node = kit.solid(parts, light=(-0.35, 0.5, 0.8), ambient=0.6, parent=self.root,
                             outline=(RIM, c["outline"]))
            self.parts[name] = node
            self.verts[name] = np.array([v for part in parts for v in part[0]], float)
        self.body = [n for n, _ in PARTS if n != "hat"]
        self.hat_path = None

    def ground(self, p):
        """Every part's (position, rotation) with the figure's lowest point on the floor."""
        tf = fk(p)
        lo = min(float((self.verts[n] @ tf[n][1].T + tf[n][0])[:, 1].min()) for n in self.body)
        shift = np.array([p.off[0], p.lift - lo, p.off[2]])
        if p.pivot is not None:                     # keep this body point over the spin axis
            c = ry(p.spin) @ mat(p.rot) @ p.pivot
            k = getattr(p, "pivot_w", 1.0)
            shift[0] -= k * c[0]
            shift[2] -= k * c[2]
        return {n: (pos + shift, rot) for n, (pos, rot) in tf.items()}

    def view(self, tf, flip):
        """Tip the floor toward the camera, and turn the figure in the screen plane about its middle."""
        tilt, turn = rx(TILT), rz(flip)
        mid = tilt @ np.array([0.0, 0.75, 0.0])
        return {n: (turn @ (tilt @ pos - mid) + mid, turn @ tilt @ rot) for n, (pos, rot) in tf.items()}

    def hat_at(self, t):
        """Where the hat is while it is off the head (dancer space), or None."""
        t_off, t_on = self.routine.hat_off or (None, None)
        if t_off is None or not t_off <= t < t_on:
            return None
        if self.hat_path is None:                   # from the head as it leaves to the head as it lands
            p0, r0 = self.ground(self.routine.pose(t_off))["head"]
            p1, r1 = self.ground(self.routine.pose(t_on))["head"]
            self.hat_path = (p0, quat(r0), p1, quat(r1), max(p0[1], p1[1]) + 2.6)
        p0, q0, p1, q1, top = self.hat_path
        T = t_on - t_off
        a, b = top - p0[1], top - p1[1]
        g = 2 * (math.sqrt(a) + math.sqrt(b)) ** 2 / T ** 2
        x = t - t_off
        u = x / T
        pos = p0 + (p1 - p0) * u
        pos[1] = p0[1] + math.sqrt(2 * g * a) * x - g * x * x / 2
        rot = mat(slerp(q0, q1, u)) @ rx(0.7 * math.sin(math.pi * u)) @ ry(4 * math.pi * u)
        return pos, rot

    def update(self, t):
        """Pose him for time t from his routine."""
        p = self.routine.pose(t)
        floor, air = self.routine.floor(t)
        self.root.visible = self.shadow.visible = p is not None and floor is not None
        if self.root.visible:
            self.show(p, floor, air, self.hat_at(t))

    def show(self, p, floor, air=None, hat=None):
        """Put pose p (a Pose, e.g. rest() or toprock(t, 0, 1, beat)) with his feet at floor
        (x, y on screen). air: how far through a jump (fades the shadow). hat: (position,
        rotation) in dancer space while it is off his head, or False to leave it off."""
        self.root.visible = self.shadow.visible = True
        tf = self.ground(p)
        self.parts["hat"].visible = hat is not False
        if hat is not None and hat is not False:
            tf["hat"] = hat
        placed = self.view(tf, p.flip)
        self.root.x, self.root.y = floor
        eye = np.array([-floor[0] / self.scale, -floor[1] / self.scale, (CAM_Z - self.depth) / FLAT])
        for name, (q, r) in placed.items():
            n = self.parts[name]
            n.x, n.y, n.z = q
            n.rx, n.ry, n.rot = matrix_euler(r)
            n.outline.eye = eye
        # the shadow: as wide as the body over the floor, gone while it is in the air
        xs = [tf[n][0][0] for n in self.body]
        w = min(max(0.5 * (max(xs) - min(xs)) + 0.32, 0.42), 1.2) * self.scale
        self.shadow.x, self.shadow.y = floor[0] + self.scale * 0.5 * (max(xs) + min(xs)), floor[1]
        self.shadow.sx, self.shadow.sy = w, w * math.sin(TILT)
        k = 1.0 if air is None else max(1 - smooth(air / 0.15), smooth((air - 0.85) / 0.15))
        self.shadow.alpha = 0.2 * k
