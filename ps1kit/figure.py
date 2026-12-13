"""Low-poly people for PS1 scenes.

``Figure`` builds a person from rigid parts (pelvis, torso, head, upper arms,
forearms with hands, thighs, shins, feet, plus an optional skirt and a mouth
that can open). Each frame the scene describes a ``Pose`` and calls
``figure.apply(pose)``:

* ``root``: where the person stands (a matrix on the floor, facing -Y locally)
* body angles: ``hips_rot``, ``spine``, ``head`` (Euler XYZ, radians) and
  ``hip_drop`` (bend the knees) / ``hip_shift``
* ``feet``: world matrices of the ankles; legs reach them with two-bone IK
* ``hands``: world positions for the wrists (None = arm hangs relaxed); arms
  use two-bone IK, with optional elbow ``poles``

``Footwork`` turns a list of steps into planted, lifting and landing feet, so
feet don't slide when a character turns, walks or jumps.

Sizes are for a figure about 1.99 m tall; ``height`` scales everything.
"""

import math

from mathutils import Euler, Matrix, Vector

BASE_HEIGHT = 1.99
ANKLE_H = 0.09
SHIN, THIGH = 0.43, 0.44
UPPER_ARM, FOREARM = 0.28, 0.26
HIP_JOINT = Vector((0.095, 0.0, -0.06))
HIP_HEIGHT = 1.0          # hips above the floor when standing tall
WAIST = 0.09              # torso pivot above the hips
NECK = 0.52               # head pivot above the torso pivot
FACE_Y = -0.1             # front of the face, in head space


def rot(angle, axis):
    return Matrix.Rotation(angle, 4, axis)


def euler(angles):
    return Euler(angles, "XYZ").to_matrix().to_4x4()


def orient(origin, direction, side):
    """Frame at origin whose -Z axis runs along direction and X axis leans toward side."""
    z = -direction.normalized()
    x = side - z * side.dot(z)
    if x.length < 1e-6:
        x = Vector((0, 1, 0)).cross(z) if abs(z.y) < 0.9 else Vector((1, 0, 0))
        x = x - z * x.dot(z)
    x.normalize()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = origin
    return m


def two_bone(root, target, l1, l2, pole):
    """Middle joint (knee/elbow) and end point for a limb reaching toward target."""
    d = target - root
    dist = max(d.length, 1e-6)
    reach = min(dist, (l1 + l2) * 0.999)
    axis = d / dist
    along = (l1 * l1 - l2 * l2 + reach * reach) / (2 * reach)
    up = math.sqrt(max(l1 * l1 - along * along, 0.0))
    p = pole - root
    p -= axis * p.dot(axis)
    if p.length < 1e-6:
        p = Vector((0, 0, 1)) - axis * axis.z
    p.normalize()
    return root + axis * along + p * up, root + axis * reach


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def blend(a, b, u):
    """Blend two matrices (location and rotation)."""
    la, ra, _ = a.decompose()
    lb, rb, _ = b.decompose()
    m = ra.slerp(rb, u).to_matrix().to_4x4()
    m.translation = la.lerp(lb, u)
    return m


class Pose:
    def __init__(self, root, feet, hands=None, poles=None, hip_drop=0.0, hip_shift=(0, 0, 0),
                 hips_rot=(0, 0, 0), spine=(0, 0, 0), head=(0, 0, 0), skirt_flare=0.0, mouth=0.0):
        self.root = root
        self.feet = feet
        self.hands = hands or {}
        self.poles = poles or {}
        self.hip_drop = hip_drop
        self.hip_shift = Vector(hip_shift)
        self.hips_rot = hips_rot
        self.spine = spine
        self.head = head
        self.skirt_flare = skirt_flare
        self.mouth = mouth


class Footwork:
    """Feet that stay planted between steps.

    root_at(t) gives the character's floor frame at time t. Each step is
    (side, start, end, lift, follow, offset): the foot lifts at start and lands
    at end under the root of that moment, moved by offset (x, y, z) in the
    root's frame: (0, -0.2, 0) is a step forward, since figures face -Y.
    follow=True keeps the foot glued to the moving root during the step
    (spins, jumps) instead of arcing. With pivot=True a planted foot turns on
    the spot as the body turns, as dancers do on the balls of their feet.
    """

    def __init__(self, root_at, stance, steps=(), pivot=False):
        self.root_at = root_at
        self.stance = stance            # side -> local foot matrix under the root
        self.pivot = pivot
        self.steps = {"L": [], "R": []}
        for s in steps:
            self.add(*s)

    def add(self, side, start, end, lift=0.06, follow=False, offset=(0, 0, 0)):
        self.steps[side].append((start, end, lift, follow, Vector(offset)))
        self.steps[side].sort(key=lambda s: s[0])

    def _planted(self, m, side, t):
        if not self.pivot:
            return m
        out = (self.root_at(t) @ self.stance[side]).to_3x3().to_4x4()
        out.translation = m.translation
        return out

    def foot(self, side, t):
        planted = self.root_at(0.0) @ self.stance[side]
        for start, end, lift, follow, offset in self.steps[side]:
            if t < start:
                break
            land = Matrix.Translation(offset) @ self.stance[side]
            if t <= end:
                u = (t - start) / max(end - start, 1e-6)
                base = self._planted(planted, side, start)
                if follow:   # ease off the planted spot, then ride along with the root
                    m = blend(base, self.root_at(t) @ land, smooth(u / 0.3))
                else:
                    m = blend(base, self.root_at(end) @ land, smooth(u))
                return Matrix.Translation((0, 0, lift * math.sin(math.pi * u))) @ m
            planted = self.root_at(end) @ land
        return self._planted(planted, side, t)

    def feet(self, t):
        return {"L": self.foot("L", t), "R": self.foot("R", t)}


class Figure:
    """A low-poly person. Colours are sRGB hex strings.

    hair_style: short, long or ponytail. sleeves: long, short or none.
    legs: trousers colour, or None for bare legs (with a skirt).
    skirt: dress/skirt colour or None. top_pattern / legs_pattern: texture
    pattern names for kit.texture (or None for flat colour).
    """

    def __init__(self, kit, name, height=1.8, female=False, skin="#c48e6c", hair="#1b120c",
                 hair_style="short", top="#7a1f2b", sleeves="long", legs="#2b2d33", skirt=None,
                 skirt_length=0.58, shoes="#151515", eyes="#15100e", lips="#7a3030",
                 top_pattern="fine", legs_pattern="fine", hair_pattern="bark"):
        self.kit = kit
        self.name = name
        self.k = height / BASE_HEIGHT
        self.female = female
        self.skirt_length = skirt_length
        self.shoulder_x = 0.18 if female else 0.205

        def mat(label, colour, pattern=None, size=16):
            shades = _shades(colour)
            tex = kit.texture(f"{name} {label}", shades, pattern, size) if pattern else None
            return kit.material(f"{name} {label}", "#ffffff" if tex else colour, texture=tex)

        m = {
            "skin": mat("skin", skin),
            "hair": mat("hair", hair, hair_pattern),
            "top": mat("top", top, top_pattern),
            "legs": mat("legs", legs, legs_pattern) if legs else None,
            "skirt": mat("skirt", skirt, top_pattern) if skirt else None,
            "shoes": mat("shoes", shoes),
            "eyes": kit.material(f"{name} eyes", eyes),
            "lips": kit.material(f"{name} lips", lips),
        }
        if m["legs"] is None:
            m["legs"] = m["skin"]
        self.parts = {}
        self._build(m, hair_style, sleeves, skirt is not None)

    # ----------------------------------------------------------- building
    def _part(self, label, fn):
        b = self.kit.builder(f"{self.name} {label}")
        fn(b)
        self.parts[label] = b.finish()

    def _build(self, m, hair_style, sleeves, has_skirt):
        f = self.female

        def pelvis(b):
            b.box((0.33 if f else 0.34, 0.2, 0.2), (0, 0, -0.04),
                  material=m["skirt"] if has_skirt else m["legs"], uv_scale=2)
            if not has_skirt:
                b.box((0.34 if f else 0.35, 0.212, 0.04), (0, 0, 0.07), material=m["shoes"])

        def torso(b):
            if f:
                b.box((0.27, 0.18, 0.32), (0, 0, 0.13), material=m["top"], uv_scale=2)
                b.box((0.33, 0.2, 0.22), (0, 0, 0.39), material=m["top"], uv_scale=2)
                b.box((0.08, 0.18, 0.05), (-0.155, 0, 0.485), material=m["top"])
                b.box((0.08, 0.18, 0.05), (0.155, 0, 0.485), material=m["top"])
                b.box((0.12, 0.012, 0.07), (0, -0.101, 0.465), material=m["skin"])
            else:
                b.box((0.34, 0.2, 0.33), (0, 0, 0.115), material=m["top"], uv_scale=2)
                b.box((0.42, 0.23, 0.24), (0, 0, 0.40), material=m["top"], uv_scale=2)
                for sx in (-1, 1):
                    b.box((0.1, 0.22, 0.06), (sx * 0.2, 0, 0.5), material=m["top"])
                    b.box((0.06, 0.014, 0.08), (sx * 0.04, -0.118, 0.49), rotation=(0, sx * 0.5, 0),
                          material=m["top"])
                b.box((0.07, 0.012, 0.06), (0, -0.112, 0.49), material=m["skin"])
                b.box((0.012, 0.012, 0.42), (0, -0.117, 0.24), material=m["shoes"])

        def head(b):
            b.cylinder(radius=0.045 if f else 0.05, depth=0.09, segments=6, location=(0, 0, 0.045),
                       material=m["skin"])
            r0, r1 = (0.078, 0.098) if f else (0.085, 0.105)
            b.cylinder(radius=r0, radius_top=r1, depth=0.24, segments=8, location=(0, 0, 0.2),
                       rotation=(0, 0, math.pi / 8), scale=(1, 1.1, 1), material=m["skin"])
            for sx in (-1, 1):
                b.box((0.03, 0.012, 0.02), (sx * 0.04, -0.098, 0.245), material=m["eyes"])
                b.box((0.042, 0.012, 0.01), (sx * 0.04, -0.1, 0.272), material=m["hair"])
            b.box((0.024, 0.03, 0.045), (0, -0.105, 0.2), material=m["skin"])
            cap_r = 0.11 if f else 0.112
            b.cylinder(radius=cap_r, depth=0.065, segments=8, location=(0, 0.004, 0.335),
                       rotation=(0, 0, math.pi / 8), scale=(1, 1.1, 1), material=m["hair"])
            if hair_style == "long":
                b.box((0.22, 0.06, 0.44), (0, 0.085, 0.13), material=m["hair"], uv_scale=(1, 2))
                for sx in (-1, 1):
                    b.box((0.035, 0.12, 0.3), (sx * 0.1, 0.02, 0.17), material=m["hair"])
                b.box((0.19, 0.03, 0.05), (0, -0.09, 0.31), material=m["hair"])
            elif hair_style == "ponytail":
                b.box((0.2, 0.07, 0.16), (0, 0.085, 0.26), material=m["hair"])
                b.box((0.19, 0.03, 0.05), (0, -0.09, 0.31), material=m["hair"])
                for sx in (-1, 1):
                    b.box((0.03, 0.1, 0.1), (sx * 0.1, 0.02, 0.27), material=m["hair"])
                b.cylinder(radius=0.022, radius_top=0.045, depth=0.32, segments=6,
                           location=(0, 0.16, 0.17), rotation=(-0.3, 0, 0), material=m["hair"])
            else:
                b.box((0.2, 0.07, 0.15), (0, 0.085, 0.26), material=m["hair"])
                for sx in (-1, 1):
                    b.box((0.02, 0.04, 0.06), (sx * 0.103, 0, 0.22), material=m["skin"])

        def mouth(b):
            b.box((0.05, 0.012, 0.012), (0, 0, 0), material=m["lips"])

        def thigh(b):
            r0, r1 = (0.07, 0.095) if f else (0.078, 0.098)
            b.cylinder(radius=r0, radius_top=r1, depth=THIGH, segments=7, location=(0, 0, -THIGH / 2),
                       material=m["legs"], uv_scale=2)

        def shin(b):
            if has_skirt or m["legs"] is m["skin"]:
                b.cylinder(radius=0.045, radius_top=0.062, depth=SHIN, segments=6,
                           location=(0, 0, -SHIN / 2), material=m["legs"])
            else:
                b.cylinder(radius=0.072, radius_top=0.074, depth=SHIN - 0.02, segments=7,
                           location=(0, 0, -(SHIN - 0.02) / 2), material=m["legs"], uv_scale=2)

        def foot(b):
            if f:
                b.cylinder(radius=0.04, depth=0.09, segments=6, location=(0, 0, 0.0), material=m["legs"])
                b.box((0.075, 0.2, 0.05), (0, -0.045, -0.065), material=m["shoes"])
                b.box((0.05, 0.05, 0.06), (0, 0.04, -0.06), material=m["shoes"])
            else:
                b.cylinder(radius=0.06, depth=0.1, segments=6, location=(0, 0, 0.0), material=m["shoes"])
                b.box((0.1, 0.25, 0.075), (0, -0.05, -0.052), material=m["shoes"])

        def upper_arm(b):
            r0, r1 = (0.045, 0.055) if f else (0.055, 0.064)
            if sleeves == "long":
                b.cylinder(radius=r0, radius_top=r1, depth=UPPER_ARM, segments=7,
                           location=(0, 0, -UPPER_ARM / 2), material=m["top"])
            else:
                b.cylinder(radius=r0 * 0.92, radius_top=r1 * 0.92, depth=UPPER_ARM, segments=6,
                           location=(0, 0, -UPPER_ARM / 2), material=m["skin"])
                if sleeves == "short":
                    b.cylinder(radius=r1 * 1.05, radius_top=r1 * 1.15, depth=0.12, segments=7,
                               location=(0, 0, -0.06), material=m["top"])

        def forearm(b):
            r0, r1 = (0.038, 0.045) if f else (0.048, 0.055)
            arm = m["top"] if sleeves == "long" else m["skin"]
            b.cylinder(radius=r0, radius_top=r1, depth=FOREARM, segments=6,
                       location=(0, 0, -FOREARM / 2), material=arm)
            b.box((0.07 if f else 0.08, 0.035 if f else 0.04, 0.09 if f else 0.1),
                  (0, 0, -FOREARM - 0.045), material=m["skin"])

        def skirt(b):
            b.cylinder(radius=0.3, radius_top=0.15, depth=self.skirt_length, segments=10,
                       location=(0, 0, 0.07 - self.skirt_length / 2), material=m["skirt"], caps=False)

        self._part("pelvis", pelvis)
        self._part("torso", torso)
        self._part("head", head)
        self._part("mouth", mouth)
        for side in ("L", "R"):
            self._part("thigh " + side, thigh)
            self._part("shin " + side, shin)
            self._part("foot " + side, foot)
            self._part("upper arm " + side, upper_arm)
            self._part("forearm " + side, forearm)
        if has_skirt:
            self._part("skirt", skirt)

    # ------------------------------------------------------------- posing
    def stance(self, width=0.14, toe_out=0.12):
        """Local foot matrices for a natural standing stance."""
        k = self.k
        return {side: Matrix.Translation((sx * width * k, 0, ANKLE_H * k)) @ rot(sx * toe_out, "Z")
                for side, sx in (("L", 1), ("R", -1))}

    def body(self, pose):
        """World frames of hips, torso and head for a pose (before arms and legs)."""
        k = self.k
        hips = (pose.root @ Matrix.Translation(pose.hip_shift * k + Vector((0, 0, (HIP_HEIGHT - pose.hip_drop) * k)))
                @ euler(pose.hips_rot))
        torso = hips @ Matrix.Translation((0, 0, WAIST * k)) @ euler(pose.spine)
        head = torso @ Matrix.Translation((0, 0, NECK * k)) @ euler(pose.head)
        return hips, torso, head

    def shoulder(self, torso, side):
        sx = 1 if side == "L" else -1
        return torso @ (Vector((sx * self.shoulder_x, 0, 0.46)) * self.k)

    def face_point(self, head, x=0.0, y=0.0, z=0.2):
        """A point on or near the face, in world space (x: +left cheek, z: height in head)."""
        return head @ (Vector((x, FACE_Y + y, z)) * self.k)

    def apply(self, pose):
        k = self.k
        S = Matrix.Scale(k, 4)
        hips, torso, head = self.body(pose)
        P = self.parts
        P["pelvis"].matrix_world = hips @ S
        P["torso"].matrix_world = torso @ S
        P["head"].matrix_world = head @ S
        mouth = (head @ Matrix.Translation(Vector((0, FACE_Y - 0.002, 0.15)) * k)
                 @ Matrix.Diagonal((1 + 0.3 * pose.mouth, 1, 1 + 3.5 * pose.mouth, 1)))
        P["mouth"].matrix_world = mouth @ S
        if "skirt" in P:
            fl = pose.skirt_flare
            P["skirt"].matrix_world = hips @ Matrix.Diagonal((1 + 0.55 * fl, 1 + 0.55 * fl, 1 - 0.2 * fl, 1)) @ S

        root3 = pose.root.to_3x3()
        for side, sx in (("L", 1), ("R", -1)):
            foot = pose.feet[side]
            hip = hips @ (Vector((sx * HIP_JOINT.x, HIP_JOINT.y, HIP_JOINT.z)) * k)
            fwd = foot.to_3x3() @ Vector((0, -1, 0))
            pole = hip + (fwd * 0.6 + root3 @ Vector((sx * 0.1, 0, -0.2))) * k
            knee, ankle = two_bone(hip, foot.translation, THIGH * k, SHIN * k, pole)
            sideways = root3 @ Vector((1, 0, 0))
            P["thigh " + side].matrix_world = orient(hip, knee - hip, sideways) @ S
            P["shin " + side].matrix_world = orient(knee, ankle - knee, sideways) @ S
            P["foot " + side].matrix_world = foot @ S

        torso3 = torso.to_3x3()
        for side, sx in (("L", 1), ("R", -1)):
            sh = self.shoulder(torso, side)
            target = pose.hands.get(side)
            if target is None:
                target = sh + torso3 @ (Vector((sx * 0.07, -0.03, -0.55)) * k)
            pole = pose.poles.get(side)
            if pole is None:
                pole = sh + torso3 @ (Vector((sx * 0.25, 0.35, -0.2)) * k)
            elbow, wrist = two_bone(sh, Vector(target), UPPER_ARM * k, FOREARM * k, Vector(pole))
            sideways = torso3 @ Vector((1, 0, 0))
            P["upper arm " + side].matrix_world = orient(sh, elbow - sh, sideways) @ S
            P["forearm " + side].matrix_world = orient(elbow, wrist - elbow, sideways) @ S


def _shades(hex_colour):
    """Three close shades of a colour, for small cloth and hair textures."""
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    out = []
    for f in (0.78, 1.0, 1.18):
        out.append("#%02x%02x%02x" % tuple(min(int(c * f), 255) for c in (r, g, b)))
    return out
