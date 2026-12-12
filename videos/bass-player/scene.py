"""Bass Player: a low-poly bassist at an outdoor sunset gig, PS1 style.

A figure in black jeans, a leather jacket and cowboy boots plays a sunburst
bass on a small wooden stage in a meadow, under string lights, while the camera
circles once around them. The body grooves on the beat, and the hands follow
the bass line in music.py: the fretting hand slides to each note's fret, and
the plucking hand picks every note.

The figure is a set of rigid parts (thighs, shins, boots, arms...). Each frame,
pose() places them with a small hand-written skeleton: legs and arms use
two-bone IK so the boots stay planted and the hands stay on the bass.
"""

import importlib.util
import math
import os

from mathutils import Matrix, Vector

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("bass_player_music", os.path.join(_here, "music.py"))
music = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(music)

SETTINGS = {
    "title": "Bass Player",
    "seconds": 10,
    "fps": 24,
    "resolution": (216, 384),
    "upscale": 5,
    "seed": 11,
    "music_fade_out": 0.4,
}

BEAT = 60 / music.BPM
PH = 0.4                                   # platform height

# Body measurements (metres). The figure faces -Y; its left is +X.
THIGH, SHIN = 0.44, 0.43
UPPER_ARM, FOREARM = 0.28, 0.26
HIP = Vector((0.095, 0.0, -0.06))          # hip joint, in the hips frame (left side)
SHOULDER = Vector((0.205, 0.0, 0.46))      # shoulder joint, in the torso frame (left side)
ANKLE_HEIGHT = 0.09
HEEL = Vector((0.0, 0.06, -ANKLE_HEIGHT))  # boot pivot for toe taps, in the boot frame

# The bass hangs from the torso: body at the right hip, neck rising to the left.
BASS = (Matrix.Translation((-0.06, -0.2, -0.03)) @ Matrix.Rotation(-0.3, 4, "Z")
        @ Matrix.Rotation(-0.45, 4, "Y"))
NUT_X, SCALE_LEN = 0.70, 0.86              # bass frame: nut position, 34" scale
OPEN_STRINGS = (("G", 43), ("D", 38), ("A", 33), ("E", 28))


def rot(angle, axis):
    return Matrix.Rotation(angle, 4, axis)


def at(x, y, z):
    return Matrix.Translation((x, y, z))


def orient(origin, direction, side):
    """Frame at origin whose -Z axis runs along direction and X axis leans toward side."""
    z = -direction.normalized()
    x = side - z * side.dot(z)
    if x.length < 1e-6:
        x = Vector((1, 0, 0)) - z * z.x
    x.normalize()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = origin
    return m


def two_bone(root, target, l1, l2, pole):
    """Joint position for a two-segment limb reaching from root toward target."""
    d = target - root
    dist = max(d.length, 1e-6)
    reach = min(dist, (l1 + l2) * 0.999)
    axis = d / dist
    along = (l1 * l1 - l2 * l2 + reach * reach) / (2 * reach)
    up = math.sqrt(max(l1 * l1 - along * along, 0.0))
    p = pole - root
    p -= axis * p.dot(axis)
    if p.length < 1e-6:
        p = Vector((0, 0, 1))
    p.normalize()
    return root + axis * along + p * up, root + axis * reach


# ------------------------------------------------------------- bass line
def fret_position(note):
    """Where along the neck (bass frame X) the fretting hand sits for a note."""
    m = music.midi(note)
    for _, open_note in OPEN_STRINGS:
        fret = m - open_note
        if fret >= 0:
            if fret == 0:
                return None                 # open string: the hand can stay put
            x = NUT_X - SCALE_LEN * (1 - 2 ** (-(fret - 0.4) / 12))
            return max(x, 0.38)
    return None


EVENTS = music.events()
_FRET_KEYS = []
_x = 0.52
for _e in EVENTS:
    if not _e["ghost"]:
        _fx = fret_position(_e["note"])
        if _fx is not None:
            _FRET_KEYS.append((_e["t"], _x, _fx))
            _x = _fx


def fret_hand_x(t):
    x = 0.52
    for t0, x_from, x_to in _FRET_KEYS:
        start = t0 - 0.07                 # slide just ahead of the note
        if t < start:
            break
        u = min((t - start) / 0.07, 1.0)
        x = x_from + (x_to - x_from) * (u * u * (3 - 2 * u))
    return x


def pluck(t):
    """How far the plucking hand is pulled, and whether it was a pop."""
    last = None
    for e in EVENTS:
        if e["t"] <= t:
            last = e
        else:
            break
    if last is None:
        return 0.0, False
    return math.exp(-(t - last["t"]) / 0.07), last["pop"]


# ------------------------------------------------------------------ pose
def pose(t):
    ph = t / BEAT
    dip = (0.5 + 0.5 * math.cos(2 * math.pi * ph)) ** 2     # knees bend on the beat
    sway = math.sin(math.pi * ph)                           # side to side, one side per beat
    slow = math.sin(math.pi * ph * 0.5)

    parts = {}
    root = at(0, 0, PH)
    hips = root @ at(0.03 * sway, 0, 1.015 - 0.03 * dip) @ rot(0.05 * sway, "Y") @ rot(0.05 * slow, "Z")
    torso = (hips @ at(0, 0, 0.09) @ rot(0.05 + 0.04 * dip, "X") @ rot(-0.08 * sway, "Y")
             @ rot(0.06 * math.sin(math.pi * ph * 0.5 + 0.4), "Z"))
    nod = 0.08 + 0.16 * (0.5 + 0.5 * math.cos(2 * math.pi * ph - 0.9))
    head = torso @ at(0, 0, 0.52) @ rot(nod, "X") @ rot(0.18 * math.sin(2 * math.pi * t / 5.0), "Z")
    bass = torso @ BASS
    parts.update(Pelvis=hips, Torso=torso, Head=head, Bass=bass)

    root3 = root.to_3x3()
    for side, sx in (("L", 1), ("R", -1)):
        toe_out = sx * 0.16
        pitch = 0.0 if side == "L" else -0.32 * (0.5 - 0.5 * math.cos(2 * math.pi * ph))
        ankle_rest = Vector((sx * 0.15, -0.02 if side == "L" else 0.04, ANKLE_HEIGHT))
        boot = (root @ Matrix.Translation(ankle_rest) @ rot(toe_out, "Z") @ Matrix.Translation(HEEL)
                @ rot(pitch, "X") @ Matrix.Translation(-HEEL))
        hip = hips @ Vector((sx * HIP.x, HIP.y, HIP.z))
        pole = hip + root3 @ Vector((sx * 0.1, -0.6, -0.2))
        knee, ankle = two_bone(hip, boot.translation, THIGH, SHIN, pole)
        sideways = root3 @ Vector((1, 0, 0))
        parts["Thigh " + side] = orient(hip, knee - hip, sideways)
        parts["Shin " + side] = orient(knee, ankle - knee, sideways)
        parts["Boot " + side] = boot

    amount, pop = pluck(t)
    torso3 = torso.to_3x3()
    targets = {
        # plucking hand: over the strings by the pickup, pulled up and out on each note
        "R": bass @ Vector((-0.03, -0.085 - (0.02 if pop else 0.006) * amount, 0.07 + 0.014 * amount)),
        # fretting hand: under the neck at the current note's fret
        "L": bass @ Vector((fret_hand_x(t), 0.012, -0.072)),
    }
    poles = {"L": Vector((0.3, 0.1, -0.35)), "R": Vector((-0.3, 0.35, -0.2))}
    for side, sx in (("L", 1), ("R", -1)):
        shoulder = torso @ Vector((sx * SHOULDER.x, SHOULDER.y, SHOULDER.z))
        pole = shoulder + torso3 @ poles[side]
        elbow, wrist = two_bone(shoulder, targets[side], UPPER_ARM, FOREARM, pole)
        sideways = torso3 @ Vector((1, 0, 0))
        parts["Upper arm " + side] = orient(shoulder, elbow - shoulder, sideways)
        parts["Forearm " + side] = orient(elbow, wrist - elbow, sideways)
    return parts


# ------------------------------------------------------------- the figure
def build_figure(kit, m):
    parts = {}

    def part(name, fn):
        b = kit.builder(name)
        fn(b)
        parts[name] = b.finish()

    def pelvis(b):
        b.box((0.34, 0.2, 0.2), (0, 0, -0.04), material=m["denim"], uv_scale=2)
        b.box((0.35, 0.212, 0.045), (0, 0, 0.07), material=m["belt"])
        b.box((0.07, 0.014, 0.05), (0, -0.11, 0.07), material=m["buckle"])

    def torso(b):
        b.box((0.36, 0.21, 0.33), (0, 0, 0.115), material=m["leather"], uv_scale=2)
        b.box((0.42, 0.23, 0.24), (0, 0, 0.40), material=m["leather"], uv_scale=2)
        b.box((0.13, 0.012, 0.24), (0, -0.118, 0.40), material=m["tee"])
        b.box((0.11, 0.012, 0.2), (0, -0.108, 0.17), material=m["tee"])
        for sx in (-1, 1):
            b.box((0.05, 0.016, 0.22), (sx * 0.085, -0.122, 0.40), rotation=(0, sx * 0.3, 0),
                  material=m["leather_dark"])
            b.box((0.11, 0.24, 0.07), (sx * 0.2, 0, 0.5), material=m["leather"])
            b.box((0.014, 0.012, 0.3), (sx * 0.062, -0.112, 0.16), material=m["zip"])
        b.box((0.24, 0.07, 0.08), (0, 0.075, 0.55), material=m["leather_dark"])
        # bass strap: over the left shoulder, across the back
        horn = BASS @ Vector((0.21, 0.0, 0.16))
        tail = BASS @ Vector((-0.30, 0.0, 0.0))
        b.beam((0.13, -0.125, 0.52), horn, 0.05, 0.012, material=m["strap"])
        b.beam((0.13, 0.125, 0.52), (-0.19, 0.12, 0.02), 0.05, 0.012, material=m["strap"])
        b.beam((-0.19, 0.12, 0.02), tail, 0.05, 0.012, material=m["strap"])

    def head(b):
        b.cylinder(radius=0.05, depth=0.09, segments=6, location=(0, 0, 0.045), material=m["skin"])
        b.cylinder(radius=0.085, radius_top=0.105, depth=0.24, segments=8, location=(0, 0, 0.2),
                   rotation=(0, 0, math.pi / 8), scale=(1, 1.1, 1), material=m["skin"])
        b.cylinder(radius=0.112, depth=0.06, segments=8, location=(0, 0.004, 0.335),
                   rotation=(0, 0, math.pi / 8), scale=(1, 1.1, 1), material=m["hair"])
        b.box((0.2, 0.07, 0.17), (0, 0.085, 0.25), material=m["hair"])
        for sx in (-1, 1):
            b.box((0.068, 0.02, 0.042), (sx * 0.045, -0.108, 0.245), material=m["shades"])
            b.box((0.012, 0.012, 0.012), (sx * 0.084, -0.1, 0.25), material=m["shades"])
        b.box((0.024, 0.012, 0.01), (0, -0.112, 0.255), material=m["shades"])
        b.box((0.03, 0.03, 0.05), (0, -0.112, 0.19), material=m["skin"])
        for sx in (-1, 1):
            b.box((0.02, 0.04, 0.06), (sx * 0.103, 0, 0.22), material=m["skin"])

    def thigh(b):
        b.cylinder(radius=0.078, radius_top=0.098, depth=THIGH, segments=7,
                   location=(0, 0, -THIGH / 2), material=m["denim"], uv_scale=(2, 2))

    def shin(b):
        b.cylinder(radius=0.09, radius_top=0.074, depth=0.37, segments=7,
                   location=(0, 0, -0.185), material=m["denim"], uv_scale=(2, 2))

    def boot(b):
        b.cylinder(radius=0.062, radius_top=0.066, depth=0.2, segments=7, location=(0, 0.005, 0.05),
                   material=m["boot"])
        b.box((0.1, 0.17, 0.07), (0, -0.06, -0.055), material=m["boot"])
        b.cone(radius=0.052, depth=0.1, segments=6, location=(0, -0.19, -0.06),
               rotation=(math.pi / 2, 0, 0), scale=(1, 0.65, 1), material=m["boot"])
        b.box((0.07, 0.06, 0.05), (0, 0.035, -0.065), rotation=(0.15, 0, 0), material=m["heel"])

    def upper_arm(b):
        b.cylinder(radius=0.055, radius_top=0.064, depth=UPPER_ARM, segments=7,
                   location=(0, 0, -UPPER_ARM / 2), material=m["leather"])

    def forearm(b):
        b.cylinder(radius=0.048, radius_top=0.055, depth=FOREARM - 0.02, segments=7,
                   location=(0, 0, -(FOREARM - 0.02) / 2), material=m["leather"])
        b.cylinder(radius=0.053, depth=0.03, segments=7, location=(0, 0, -FOREARM + 0.015),
                   material=m["leather_dark"])
        b.box((0.08, 0.04, 0.1), (0, 0, -FOREARM - 0.05), material=m["skin"])

    def bass(b):
        body = [(0.14, 0.03), (0.17, 0.08), (0.24, 0.13), (0.21, 0.165), (0.12, 0.16), (0.05, 0.12),
                (-0.03, 0.14), (-0.13, 0.175), (-0.22, 0.16), (-0.28, 0.10), (-0.30, 0.0),
                (-0.28, -0.10), (-0.22, -0.16), (-0.13, -0.175), (-0.03, -0.15), (0.05, -0.13),
                (0.12, -0.15), (0.17, -0.12), (0.16, -0.07), (0.14, -0.03)]
        b.prism(body, 0.045, material=m["sunburst"], side_material=m["bass_edge"])
        guard = [(0.13, 0.03), (0.15, 0.08), (0.08, 0.125), (-0.03, 0.12), (-0.11, 0.06),
                 (-0.12, -0.05), (-0.04, -0.09), (0.13, -0.03)]
        b.prism(guard, 0.004, location=(0, -0.0245, 0), material=m["guard"])
        b.box((0.035, 0.012, 0.085), (-0.06, -0.029, 0.0), material=m["pickup"])
        b.box((0.045, 0.012, 0.075), (-0.2, -0.027, 0.0), material=m["metal"])
        for x, z in ((-0.2, -0.1), (-0.14, -0.125)):
            b.cylinder(radius=0.014, depth=0.02, segments=6, location=(x, -0.03, z),
                       rotation=(math.pi / 2, 0, 0), material=m["pickup"])
        neck_len = NUT_X - 0.13
        b.box((neck_len, 0.026, 0.046), ((0.13 + NUT_X) / 2, 0.003, 0), material=m["maple"])
        b.box((neck_len, 0.008, 0.046), ((0.13 + NUT_X) / 2, -0.014, 0), material=m["rosewood"])
        b.box((0.17, 0.02, 0.075), (NUT_X + 0.085, 0.004, 0.012), material=m["maple"])
        for k in range(4):
            x = NUT_X + 0.035 + k * 0.035
            b.cylinder(radius=0.008, depth=0.035, segments=5, location=(x, 0.004, 0.06),
                       material=m["metal"])
        for z in (-0.016, -0.0055, 0.0055, 0.016):
            b.beam((-0.2, -0.021, z), (NUT_X, -0.021, z), 0.004, material=m["metal"])

    part("Pelvis", pelvis)
    part("Torso", torso)
    part("Head", head)
    for side in ("L", "R"):
        part("Thigh " + side, thigh)
        part("Shin " + side, shin)
        part("Boot " + side, boot)
        part("Upper arm " + side, upper_arm)
        part("Forearm " + side, forearm)
    part("Bass", bass)
    return parts


# -------------------------------------------------------------- the world
def terrain(x, y):
    r = math.hypot(x, y)
    s = min(max((r - 9) / 20, 0), 1)
    s = s * s * (3 - 2 * s)
    return s * (1.6 * math.sin(0.06 * x + 1.0) * math.cos(0.05 * y) + 0.8 * math.sin(0.13 * x + 0.11 * y) + 1.2)


def build(kit):
    horizon = "#f2a878"
    kit.fog(horizon, start=14, end=125)
    kit.sky(top="#363b84")
    kit.ambient("#6a6294", 0.9)
    sun_dir = Vector((-0.25, -1.0, 0.11)).normalized()
    kit.sun(-sun_dir, "#ffc890", 1.25, name="Sunset")

    tex = kit.texture
    m = {
        "denim": kit.material("Black denim", texture=tex("denim", ["#0f1015", "#171920", "#20232c", "#2b2f3a"], "fine", 16)),
        "leather": kit.material("Leather", texture=tex("leather", ["#15100e", "#211915", "#2f241e", "#3f3027"], "noise", 16)),
        "leather_dark": kit.material("Leather trim", "#100c0b"),
        "tee": kit.material("T-shirt", "#e6e1d8"),
        "zip": kit.material("Zip", "#8d9098"),
        "skin": kit.material("Skin", "#c08a68"),
        "hair": kit.material("Hair", texture=tex("hair", ["#150e0a", "#24180f", "#352517"], "bark", 16)),
        "shades": kit.material("Sunglasses", "#08080a"),
        "belt": kit.material("Belt", "#1a1412"),
        "buckle": kit.material("Buckle", "#d9b35c"),
        "strap": kit.material("Strap", "#121010"),
        "boot": kit.material("Boot leather", texture=tex("boot", ["#3a2215", "#57351f", "#744a2c", "#8a5d38"], "grain", 16)),
        "heel": kit.material("Boot heel", "#24160e"),
        "sunburst": kit.material("Sunburst", texture=tex("sunburst", ["#140904", "#4e200c", "#a8481a", "#e59a34", "#f2c45a"], "radial", 32, levels=10)),
        "bass_edge": kit.material("Bass edge", "#1a0c06"),
        "guard": kit.material("Pickguard", "#ece5d6"),
        "pickup": kit.material("Pickup", "#101010"),
        "metal": kit.material("Chrome", "#c3c7cf"),
        "maple": kit.material("Maple", texture=tex("maple", ["#a87a42", "#bf904f", "#d2a463"], "grain", 16)),
        "rosewood": kit.material("Rosewood", texture=tex("rosewood", ["#21130c", "#2f1d15", "#3d281c"], "fine", 16)),
    }
    kit.parts = build_figure(kit, m)

    planks = kit.material("Stage planks", texture=tex("planks", ["#3f2b1c", "#56402c", "#6e553b", "#806546"], "planks"))
    tolex = kit.material("Tolex", texture=tex("tolex", ["#121212", "#1b1b1b", "#242424"], "fine", 16))
    grille = kit.material("Grille", texture=tex("grille", ["#2a2a2c", "#3a3a3e", "#4a4a50"], "checker", 16))
    panel = kit.material("Amp panel", "#a7abb3")
    led = kit.material("Amp light", "#ff3b2a", emit=True)
    grass = kit.material("Grass", texture=tex("grass", ["#3a5428", "#4b6830", "#5d7d3a", "#728f45"], "noise"))
    wood = kit.material("Pole wood", texture=tex("pole", ["#33251a", "#463324", "#5a432f"], "bark", 16))
    wire = kit.material("Wire", "#1c1a18")
    bulb = kit.material("Bulb", "#ffe3a3", emit=True)
    needles = kit.material("Needles", texture=tex("needles", ["#1d3524", "#28462d", "#345636"], "fine", 16))
    leaves = kit.material("Leaves", texture=tex("leaves", ["#33502a", "#426434", "#53773d"], "noise", 16))
    bark = kit.material("Bark", texture=tex("bark", ["#2a1d14", "#3b2a1d", "#4c3727"], "bark", 16))
    rock = kit.material("Mountain", texture=tex("mountain", ["#4a4868", "#585676", "#666385"], "noise"))
    sun_m = kit.material("Sun", "#ffe6a6", emit=True, fog=False)
    halo = kit.material("Sun halo", "#ffbe84", emit=True, fog=False)
    clouds = [kit.material(f"Cloud {i}", c, emit=True, fog=False)
              for i, c in enumerate(("#f39a8c", "#c98aac", "#f7b886", "#a680b6"))]

    # Stage and amp ------------------------------------------------------
    b = kit.builder("Stage")
    b.cylinder(radius=1.35, depth=PH, segments=8, location=(0, 0, PH / 2), rotation=(0, 0, math.pi / 8),
               material=planks, uv_scale=3)
    b.box((0.9, 0.35, PH / 2), (0, -1.45, PH / 4), material=planks, uv_scale=(2, 1))
    amp = at(0.82, 0.78, PH) @ rot(-0.6, "Z")     # small combo amp at the back of the stage
    b.box((0.46, 0.28, 0.42), (0, 0, 0.21), material=tolex, frame=amp)
    b.box((0.38, 0.02, 0.28), (0, -0.14, 0.17), material=grille, frame=amp, uv_scale=2)
    b.box((0.4, 0.02, 0.06), (0, -0.14, 0.36), material=panel, frame=amp)
    b.box((0.022, 0.02, 0.022), (0.15, -0.152, 0.36), material=led, frame=amp)
    b.box((0.16, 0.05, 0.03), (0, 0, 0.435), material=tolex, frame=amp)
    b.finish()

    # Ground -------------------------------------------------------------
    steps = [0, 2, 4, 6, 9, 12, 16, 21, 27, 35, 45, 58, 75, 95, 120, 150]
    coords = sorted({-s for s in steps} | set(steps))
    b = kit.builder("Ground")
    b.surface(coords, coords, terrain, grass, uv_tile=2.5)
    b.finish()

    # String lights on four poles ------------------------------------------
    b = kit.builder("String lights")
    tops = []
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        x, y = 5.6 * math.cos(a), 5.6 * math.sin(a)
        b.cylinder(radius=0.06, depth=3.3, segments=6, location=(x, y, 1.65), material=wood, uv_scale=(1, 3))
        tops.append(Vector((x, y, 3.2)))
    for k in range(4):
        p0, p1 = tops[k], tops[(k + 1) % 4]
        pts = []
        for i in range(13):
            s = i / 12
            p = p0.lerp(p1, s)
            p.z -= 0.65 * 4 * s * (1 - s)
            pts.append(p)
        for i in range(12):
            b.beam(pts[i], pts[i + 1], 0.012, material=wire)
        for p in pts[1:-1]:
            b.ico(radius=0.05, subdivisions=0, location=p - Vector((0, 0, 0.05)), material=bulb)
        mid = pts[6]
        kit.point_light(mid, "#ffcf80", 0.8, radius=9.0, name=f"String light {k}")
    b.finish()

    # Trees and mountains -----------------------------------------------------
    rng = kit.rng
    b = kit.builder("Trees")
    for _ in range(46):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(13, 48)
        x, y = r * math.cos(a), r * math.sin(a)
        z = terrain(x, y)
        h = rng.uniform(4, 9)
        if rng.random() < 0.5:
            b.cylinder(radius=0.15, depth=h * 0.3, segments=5, location=(x, y, z + h * 0.15), material=bark)
            for i in range(3):
                rr, hh = h * (0.25 - i * 0.055), h * (0.4 - i * 0.07)
                b.cone(radius=rr, depth=hh, segments=7, location=(x, y, z + h * (0.22 + i * 0.2) + hh / 2),
                       rotation=(0, 0, rng.uniform(0, 6)), material=needles)
        else:
            b.cylinder(radius=0.18, depth=h * 0.45, segments=5, location=(x, y, z + h * 0.22), material=bark)
            b.ico(radius=h * 0.32, subdivisions=1, location=(x, y, z + h * 0.62),
                  scale=(1, 1, 0.85), material=leaves, roughness=0.15)
    for k in range(14):
        a = k * 2 * math.pi / 14 + rng.uniform(-0.15, 0.15)
        r = rng.uniform(100, 135)
        b.cone(radius=rng.uniform(28, 46), depth=rng.uniform(18, 34), segments=7,
               location=(r * math.cos(a), r * math.sin(a), rng.uniform(5, 10)),
               rotation=(0, 0, rng.uniform(0, 6)), material=rock, uv_scale=6)
    b.finish()

    # Sky: sun with a halo, and long sunset clouds ------------------------------
    b = kit.builder("Sky")
    face_in = (-sun_dir).to_track_quat("Z", "Y").to_euler()
    b.disc(radius=11, segments=16, location=sun_dir * 175, rotation=face_in, material=sun_m)
    b.disc(radius=18, segments=16, location=sun_dir * 178, rotation=face_in, material=halo)
    for k in range(11):
        az = rng.uniform(0, 2 * math.pi)
        el = rng.uniform(0.12, 0.38)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        frame = Matrix.Translation(d * 165) @ rot(az + math.pi / 2, "Z")
        for j in range(rng.randint(2, 3)):
            b.box((rng.uniform(18, 38), 3, rng.uniform(1.6, 3.2)),
                  (rng.uniform(-6, 6), rng.uniform(-2, 2), j * 2.2 - 1),
                  material=clouds[rng.randrange(len(clouds))], frame=frame)
    sky = b.finish()
    sky["ps1_jitter"] = False

    kit.cam = kit.camera(lens=32)


def on_frame(kit, frame, t):
    for name, matrix in pose(t).items():
        kit.parts[name].matrix_world = matrix

    u = t / kit.seconds
    angle = -math.pi / 2 + 2 * math.pi * u          # one full circle, starting in front
    radius = 2.9 + 0.2 * math.cos(4 * math.pi * u)
    height = 1.55 + 0.3 * math.sin(2 * math.pi * u + 0.6)
    kit.cam.location = (radius * math.cos(angle), radius * math.sin(angle), height)
    kit.look_at(kit.cam, (0, 0, 1.4 + 0.05 * math.sin(2 * math.pi * u)))
