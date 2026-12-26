"""Kitchen Reflex Ball: a young man and an older woman, in sweatpants, box with
rubber balls hung on elastic from canvas belts around their heads. PS1 style.

They stand side by side in a sunny kitchen that is mostly windows. First each
punches to their own rhythm, then they fall into unison. Beats come from
music.py (HITS); the angles of every punch are in the tables below.

How the ball works: each punch meets the ball at the end of a real arm reach.
The elastic then acts as a spring, so between two punches the ball swings out
and back over half a sine wave, arriving where the next fist will be. When it
is nearer than the elastic's resting length, the string goes slack and sags.
"""

import importlib.util
import math
import os

from mathutils import Matrix, Vector

from ps1kit.figure import Figure, Footwork, Pose, euler, rot, smooth

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("reflex_ball_music", os.path.join(_here, "music.py"))
music = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(music)

SETTINGS = {
    "title": "Kitchen Reflex Ball",
    "seconds": 10,
    "fps": 24,
    "resolution": (216, 384),
    "upscale": 5,
    "seed": 23,
    "music_fade_out": 0.4,
}

BEAT = music.BEAT
BALL_R = 0.043
STRING_PARTS = 9
STRING_LEN = 0.84                          # at rest, forehead to waist (base figure height)
ANCHOR = Vector((0, -0.15, 0.305))         # ring on the front of the head belt, in head space
WRIST_TO_FIST = 0.055
SPOTS = {"man": Vector((0.45, 0.12, 0)), "woman": Vector((-0.45, -0.08, 0))}
OUTWARD = -0.05                            # how far off to their own side balls may fly (keeps them in frame)

# One row per punch: (body yaw, punch (x, z), ball flies off (x, z), distance in m).
# x is toward the person's own left, z is up; forward is 1. Fists alternate R, L.
MAN_SOLO = [
    (0.0, None, (0.1, 1.0), 0.75),         # None: scoop up the ball hanging at the waist
    (0.35, (0.1, 0.05), (0.7, 0.35), 0.8),
    (0.5, (0.15, 0.3), (0.3, 1.1), 0.8),
    (0.1, (-0.2, -0.1), (-0.5, 0.1), 0.5),
    (-0.15, (0.1, 0.25), (0.1, 0.6), 0.5),
    (-0.4, (-0.2, 0.0), (-0.7, 0.3), 0.8),
    (-0.3, (0.1, 0.45), (0.0, 1.3), 0.8),
    (0.1, (-0.1, 0.0), (0.2, 0.3), 0.8),
]
WOMAN_SOLO = [
    (0.0, None, (-0.2, 1.1), 0.75),
    (-0.4, (-0.1, 0.1), (-0.8, 0.4), 0.75),
    (-0.5, (0.1, 0.3), (-0.2, 0.9), 0.5),
    (-0.15, (-0.15, 0.0), (0.4, 0.2), 0.5),
    (0.2, (0.1, 0.2), (0.5, 0.6), 0.7),
    (0.1, (-0.1, 0.4), (-0.1, 1.2), 0.95),
]
UNISON = [
    (0.0, (0.15, 0.1), (0.0, 0.5), 0.85),      # 8
    (0.45, (0.0, 0.05), (0.8, 0.3), 0.8),      # 9   both turn to their left
    (0.55, (0.1, 0.2), (0.2, 0.7), 0.5),       # 10
    (0.4, (-0.05, 0.1), (0.3, 0.3), 0.5),      # 10.5
    (0.1, (0.1, 0.45), (0.0, 1.4), 0.85),      # 11  high
    (-0.4, (-0.1, 0.05), (-0.8, 0.3), 0.8),    # 12  both turn to their right
    (-0.55, (0.1, 0.1), (-0.5, 0.6), 0.8),     # 13
    (-0.4, (-0.1, 0.2), (0.0, 0.5), 0.5),      # 14  flurry
    (-0.15, (0.1, 0.1), (0.2, 0.3), 0.45),     # 14.5
    (0.1, (-0.1, 0.2), (-0.2, 0.5), 0.45),     # 15
    (0.2, (0.1, 0.1), (0.2, 0.4), 0.45),       # 15.5
    (0.1, (-0.05, 0.3), (0.0, 0.9), 0.85),     # 16
    (0.0, (0.1, 0.1), (0.5, 0.5), 0.8),        # 17
    (0.0, (-0.05, 0.5), (0.0, 1.5), 1.0),      # 18  the big finish
]
ANGLES = {"man": MAN_SOLO + UNISON, "woman": WOMAN_SOLO + UNISON}


# --------------------------------------------------------------- the people
class Boxer(Figure):
    """A Figure in sweatpants and trainers, with fists and a canvas belt around the head."""

    def __init__(self, kit, name, pants, stripe, elder=False, **kw):
        self.elder = elder
        self.has_kit = dict(
            pants=kit.material(f"{name} pants", texture=kit.texture(f"{name} pants", pants, "fine", 16)),
            stripe=kit.material(f"{name} stripe", stripe),
            canvas=kit.material(f"{name} canvas", texture=kit.texture(
                f"{name} canvas", ["#a08650", "#c9ae74", "#e3cd98"], "checker", 16)),
            metal=kit.material(f"{name} buckle", "#e6e8ee"),
            dark=kit.material(f"{name} dark", "#2a2630"),
        )
        super().__init__(kit, name, **kw)

    def _build(self, m, *args):
        self.m = m
        super()._build(m, *args)

    def _part(self, label, fn):
        kind = label.split()[0] if not label.startswith("upper") else "upper"
        sx = 1 if label.endswith(" L") else -1
        extra = getattr(self, "_add_" + kind, None)

        def both(b):
            if kind not in ("torso", "pelvis"):    # those two are drawn from scratch here
                fn(b)
            if extra:
                extra(b, sx)
        super()._part(label, both)

    def _add_pelvis(self, b, sx):
        h = self.has_kit
        b.box((0.37, 0.245, 0.22), (0, 0, -0.045), material=h["pants"], uv_scale=2)
        b.box((0.38, 0.255, 0.045), (0, 0, 0.075), material=h["stripe"])          # elastic waistband
        for x, dz in ((-0.02, 0.0), (0.022, 0.02)):                               # drawstring
            b.box((0.014, 0.014, 0.12 - dz), (x, -0.133, 0.0 + dz / 2), material=h["stripe"])

    def _add_torso(self, b, sx):
        top, w = self.m["top"], 0.36 if self.female else 0.40
        b.box((w - 0.09, 0.18, 0.3), (0, 0, 0.145), material=top, uv_scale=2)
        b.box((w, 0.225, 0.24), (0, 0, 0.39), material=top, uv_scale=2)
        for s in (-1, 1):
            b.box((0.1, 0.2, 0.06), (s * (w / 2 - 0.02), 0, 0.485), material=top)
        b.box((0.14, 0.012, 0.04), (0, -0.114, 0.495), material=self.m["skin"])

    def _add_thigh(self, b, sx):
        h = self.has_kit
        b.cylinder(radius=0.094, radius_top=0.112, depth=0.45, segments=7, location=(0, 0, -0.215),
                   material=h["pants"], uv_scale=2)
        b.box((0.012, 0.035, 0.4), (sx * 0.103, 0, -0.22), rotation=(0, sx * 0.03, 0), material=h["stripe"])

    def _add_shin(self, b, sx):
        h = self.has_kit
        b.ico(radius=0.096, subdivisions=1, material=h["pants"])                   # knee
        b.cylinder(radius=0.088, radius_top=0.093, depth=0.34, segments=7, location=(0, 0, -0.17),
                   material=h["pants"], uv_scale=2)
        b.cylinder(radius=0.066, radius_top=0.09, depth=0.05, segments=7, location=(0, 0, -0.365),
                   material=h["pants"])                                            # gathered ankle
        b.cylinder(radius=0.064, depth=0.035, segments=7, location=(0, 0, -0.4), material=h["stripe"])
        b.box((0.012, 0.035, 0.32), (sx * 0.09, 0, -0.17), material=h["stripe"])

    def _add_foot(self, b, sx):
        b.box((0.108, 0.262, 0.022), (0, -0.048, -0.08), material=self.has_kit["dark"])   # sole
        b.box((0.104, 0.2, 0.05), (0, -0.045, -0.05), material=self.m["shoes"])

    def _add_forearm(self, b, sx):
        b.box((0.092, 0.088, 0.09), (0, 0, -0.26 - 0.055), material=self.m["skin"])       # fist
        b.box((0.03, 0.03, 0.065), (-sx * 0.05, -0.02, -0.26 - 0.045), material=self.m["skin"])  # thumb

    def _add_head(self, b, sx):
        h, m = self.has_kit, self.m
        if self.elder:
            b.ico(radius=0.078, subdivisions=1, location=(0, 0.1, 0.4), material=m["hair"])   # bun
            for s in (-1, 1):
                b.box((0.03, 0.1, 0.11), (s * 0.1, 0.045, 0.24), material=m["hair"])
                # round-ish glasses, and a crease beside the mouth
                for dx, dz, w, t in ((0, 0.021, 0.056, 0.009), (0, -0.021, 0.056, 0.009),
                                     (0.026, 0, 0.009, 0.045), (-0.026, 0, 0.009, 0.045)):
                    b.box((w, 0.01, t), (s * 0.042 + dx, -0.112, 0.243 + dz), material=h["dark"])
                b.box((0.008, 0.11, 0.009), (s * 0.1, -0.06, 0.25), material=h["dark"])
                b.box((0.007, 0.01, 0.035), (s * 0.04, -0.094, 0.165), rotation=(0, -s * 0.4, 0),
                      material=m["lips"])
        else:
            for x, y, r in ((-0.06, -0.05, 0.35), (0.0, -0.06, -0.2), (0.06, -0.03, 0.3),
                            (-0.03, 0.04, -0.3), (0.05, 0.05, 0.2)):                         # tousled hair
                b.box((0.075, 0.08, 0.07), (x, y, 0.375), rotation=(r, r, r), material=m["hair"])
        # the belt: canvas webbing right around the head, with a ring in front
        b.cylinder(radius=0.128, depth=0.046, segments=8, location=(0, 0.004, 0.31),
                   rotation=(0, 0, math.pi / 8), scale=(1, 1.12, 1), material=h["canvas"], uv_scale=(6, 1))
        b.box((0.05, 0.014, 0.056), (0.0, -0.133, 0.31), material=h["metal"])
        b.box((0.026, 0.016, 0.026), (0.0, -0.135, 0.31), material=h["dark"])
        b.box((0.02, 0.055, 0.03), (0.122, 0.04, 0.255), rotation=(0.5, 0, 0), material=h["canvas"])  # loose end


# ---------------------------------------------------------- one performance
class Act:
    """Everything one person does: body, footwork, fists, ball and string."""

    def __init__(self, kit, name, fig, stoop=0.0, bounce=1.0):
        self.name, self.fig, self.stoop, self.bounce = name, fig, stoop, bounce
        self.spot = SPOTS[name]
        self.hits = []
        for i, (beat, row) in enumerate(zip(music.HITS[name], ANGLES[name], strict=True)):
            yaw, punch, out, dist = row
            if yaw * self.spot.x > 0:                # turn less toward the edge of the picture
                yaw *= 0.7
            self.hits.append(dict(t=beat * BEAT, side="R" if i % 2 == 0 else "L", yaw=yaw,
                                  punch=punch, out=out, dist=dist))
        self.first, self.last = self.hits[0]["t"], self.hits[-1]["t"]

        self.feet = Footwork(self.root, fig.stance(0.15, 0.2), pivot=True)
        k = fig.k
        for i, h in enumerate(self.hits):            # a small step into every full-beat punch
            before = self.hits[i - 1]["t"] if i else 0.0
            if h["t"] - before > 0.4 * BEAT + 0.1:
                lead = "L" if h["side"] == "R" else "R"
                fwd = -0.1 if i % 4 < 2 else 0.03
                self.feet.add(lead, h["t"] - 0.17, h["t"] - 0.01, 0.05, offset=(0, fwd * k, 0))
        for h in self.hits:                          # where knuckles meet ball
            t = h["t"]
            turn = rot(h["yaw"], "Z").to_3x3()
            out = turn @ Vector((h["out"][0], -1, h["out"][1] + 0.2))
            edge = 1 if self.spot.x > 0 else -1
            out.x = edge * max(-0.38, min(OUTWARD, 0.6 * out.x * edge))
            h["dir"] = out.normalized()
            _, torso, _ = fig.body(self.pose(t))
            sh = fig.shoulder(torso, h["side"])
            if h["punch"] is None:
                h["ball"] = self.rest(t)
                h["arm"] = (h["ball"] - h["dir"] * 0.08 - sh).normalized()
            else:
                h["arm"] = (turn @ Vector((h["punch"][0], -1, h["punch"][1]))).normalized()
                h["ball"] = sh + h["arm"] * (0.53 + WRIST_TO_FIST + 0.045) * k + h["arm"] * BALL_R

    # -- body ----------------------------------------------------------
    def yaw(self, t):
        a = 0.0
        prev = 0.0
        for h in self.hits:
            start = max(h["t"] - 0.32, prev)
            a += (h["yaw"] - a) * smooth((t - start) / (h["t"] - start))
            prev = h["t"]
        return a

    def root(self, t):
        return Matrix.Translation(self.spot) @ rot(self.yaw(t), "Z")

    def punch_amount(self, h, t):
        """0 on guard, 1 at contact: fast out, slower back."""
        return smooth((t - h["t"] + 0.13) / 0.13) if t <= h["t"] else 1 - smooth((t - h["t"] - 0.045) / 0.2)

    def active(self, t):
        return smooth((t - self.first + 0.45) / 0.3) * (1 - smooth((t - self.last - 0.35) / 0.5))

    def pose(self, t, head=(0.1, 0, 0)):
        a = self.active(t)
        twist = low = up = 0.0
        for h in self.hits:
            p = self.punch_amount(h, t)
            twist += p * (1 if h["side"] == "R" else -1)
            if h["punch"] is None:
                low += p
            elif h["punch"][1] > 0.25:
                up += p
        beat = t / BEAT
        bob = 0.5 - 0.5 * math.cos(2 * math.pi * beat)          # sinks between beats
        shift = 0.03 * math.sin(math.pi * beat) * a
        return Pose(
            self.root(t), self.feet.feet(t),
            hip_drop=0.025 + a * (0.055 + 0.035 * bob * self.bounce) + 0.05 * low - 0.03 * up,
            hip_shift=(shift, -0.03 * abs(twist), 0),
            hips_rot=(0, 0, 0.2 * twist),
            spine=(self.stoop + 0.1 * a + 0.05 * abs(twist) + 0.14 * low - 0.1 * up, -0.05 * twist,
                   0.38 * twist),
            head=head,
        )

    # -- ball ----------------------------------------------------------
    def rest(self, t):
        """Where the ball hangs, still, below the forehead."""
        _, _, head = self.fig.body(self.pose(t))
        p = head @ (ANCHOR * self.fig.k)
        return p - Vector((0, 0, STRING_LEN * self.fig.k))

    def ball(self, t):
        if t < self.first:
            p = self.rest(t)
            return p + Vector((0.025 * math.sin(4.2 * t), 0, 0.012 * math.sin(11 * t))) * (1 - t / self.first)
        i = max(j for j, h in enumerate(self.hits) if h["t"] <= t + 1e-6)
        h = self.hits[i]
        if i + 1 < len(self.hits):
            n = self.hits[i + 1]
            end, span = n["ball"], n["t"] - h["t"]
        else:
            end, span = self.rest(t), 1.1 * BEAT
        u = (t - h["t"]) / span
        if u >= 1:                                    # after the finish: bob on the elastic
            tau = t - h["t"] - span
            return end + Vector((0.04 * math.sin(6 * tau), 0, -0.17 * math.sin(15 * tau) * math.exp(-tau / 0.22)))
        side = h["dir"].cross(Vector((0, 0, 1))).normalized() * (0.1 if i % 2 else -0.1)
        return (h["ball"].lerp(end, smooth(u)) + h["dir"] * (h["dist"] * math.sin(math.pi * u))
                + side * math.sin(2 * math.pi * u))   # a loop, so it returns at a new angle

    # -- everything together ---------------------------------------------
    def apply(self, t):
        fig, k = self.fig, self.fig.k
        ball = self.ball(t)
        pose = self.pose(t)
        _, torso, head = fig.body(pose)
        d = torso.to_3x3().inverted() @ (ball - head @ (Vector((0, 0, 0.24)) * k))
        yaw = max(-0.6, min(0.6, 0.8 * math.atan2(d.x, max(-d.y, 0.15))))
        pitch = max(-0.45, min(0.4, -0.75 * math.atan2(d.z, math.hypot(d.x, d.y))))
        a = self.active(t)
        pose.head = (0.1 + (pitch - 0.1) * (0.25 + 0.75 * a), 0, yaw * a)
        _, torso, head = fig.body(pose)
        t3 = torso.to_3x3()

        for side, sx in (("L", 1), ("R", -1)):
            sh = fig.shoulder(torso, side)
            relaxed = sh + t3 @ (Vector((sx * 0.1, -0.06, -0.5)) * k)
            guard = torso @ (Vector((sx * 0.17, -0.27, 0.36)) * k)
            hand = relaxed.lerp(guard, a)
            for h in self.hits:
                if h["side"] != side:
                    continue
                p = self.punch_amount(h, t)
                if p > 0:
                    follow = 0.05 * smooth((t - h["t"]) / 0.045)
                    knuckles = h["ball"] - (h["arm"] if h["punch"] else h["dir"]) * (BALL_R + 0.045 * k)
                    wrist = knuckles - h["arm"] * WRIST_TO_FIST * k + h["dir"] * follow
                    hand = hand.lerp(wrist, p)
            pose.hands[side] = hand
            pose.poles[side] = sh + t3 @ (Vector((sx * 0.4, 0.1, -0.45)) * k)
        fig.apply(pose)

        self.ball_obj.matrix_world = Matrix.Translation(ball) @ euler((t * 9, t * 6, 0))
        self.string(head @ (ANCHOR * k), ball)
        self.shadow.matrix_world = Matrix.Translation((self.spot.x, self.spot.y - 0.02, 0.006))
        height = max(0.4, 1 - 0.3 * ball.z)
        self.ball_shadow.matrix_world = (Matrix.Translation((ball.x, ball.y, 0.009))
                                         @ Matrix.Diagonal((height, height, 1, 1)))

    def string(self, a, b):
        """Straight while stretched, sagging when the ball is closer than the resting length."""
        length = STRING_LEN * self.fig.k
        slack = max(length - (b - a).length, 0.0)
        sag = min(math.sqrt(max(length ** 2 - (b - a).length ** 2, 0)) * 0.4, 0.22) if slack > 0 else 0.0
        pts = [a.lerp(b, i / STRING_PARTS) - Vector((0, 0, 4 * sag * (i / STRING_PARTS) * (1 - i / STRING_PARTS)))
               for i in range(STRING_PARTS + 1)]
        thick = max(0.7, min(1.0, length / max((b - a).length, 0.01) * 1.05))        # thins as it stretches
        for obj, p, q in zip(self.string_objs, pts, pts[1:]):
            d = q - p
            obj.matrix_world = (Matrix.Translation((p + q) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
                                @ Matrix.Diagonal((thick, thick, d.length * 1.04, 1)))


def add_act(kit, name, fig, ball_colours, shadow_m, **kw):
    act = Act(kit, name, fig, **kw)
    b = kit.builder(f"{name} ball")
    b.ico(radius=BALL_R, subdivisions=2, smooth=True, material=kit.material(f"{name} ball", ball_colours))
    act.ball_obj = b.finish()
    m = kit.material(f"{name} string", "#231c2b", emit=True)
    act.string_objs = []
    for i in range(STRING_PARTS):
        b = kit.builder(f"{name} string {i}")
        b.box((0.0145, 0.0145, 1), material=m)
        obj = b.finish()
        obj["ps1_jitter"] = False                     # a wobbling string this thin would flicker out
        act.string_objs.append(obj)
    for attr, r in (("shadow", 0.3), ("ball_shadow", 0.05)):
        b = kit.builder(f"{name} {attr}")
        b.disc(radius=r, segments=10, material=shadow_m)
        setattr(act, attr, b.finish())
    return act


# ---------------------------------------------------------------- the kitchen
X0, X1, Y0, Y1, TOP = -2.05, 2.05, -4.4, 2.3, 2.75
SILL, HEAD = 1.02, 2.38                    # window bottom and top


def grid(b, origin, u, v, material, step=0.45, tile=1.0):
    """Flat panel split into small quads, so vertex light and textures behave."""
    origin, u, v = Vector(origin), Vector(u), Vector(v)
    nu, nv = max(1, round(u.length / step)), max(1, round(v.length / step))
    vs = [[b.bm.verts.new(origin + u * (i / nu) + v * (j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    slot = b._slot(material)
    for j in range(nv):
        for i in range(nu):
            f = b.bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            f.material_index = slot
            for loop, (a, c) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                loop[b.uv].uv = (a / nu * u.length / tile, c / nv * v.length / tile)


def window_wall(b, a, along, inward, panes, wall, trim, sill=SILL, head=HEAD):
    """A wall that is nearly all glass: low wall, lintel, posts and glazing bars."""
    a, along, inward = Vector(a), Vector(along), Vector(inward)
    up = Vector((0, 0, 1))
    if along.cross(up).dot(inward) < 0:       # make the panels face the room
        a, along = a + along, -along
    grid(b, a, along, up * sill, wall)
    grid(b, a + up * head, along, up * (TOP - head), wall)
    d = along.normalized()
    for z, w in ((sill, 0.07), (head, 0.09)):
        b.beam(a + up * z, a + along + up * z, width=w, thickness=0.12, material=trim)
    for i in range(panes + 1):
        p = a + along * (i / panes)
        b.beam(p + up * sill, p + up * head, width=0.1, material=trim)
        if i < panes:
            mid = p + along * (0.5 / panes)
            b.beam(mid + up * sill, mid + up * head, width=0.032, material=trim)
    z = sill + (head - sill) * 0.66
    b.beam(a + up * z, a + d * along.length + up * z, width=0.032, material=trim)


def build(kit):
    rng = kit.rng
    kit.fog("#cfe6ee", start=7.0, end=60.0)
    kit.sky(top="#5fa8e0")
    kit.ambient("#a7a3ad", 1.0)
    kit.sun((0.55, -0.62, -0.75), "#fff0cc", 0.55, name="Sun")          # in through the back windows
    kit.sun((-0.25, 0.9, -0.35), "#dfe6ff", 0.42, name="Bounce")        # fill, from the camera side
    kit.point_light((-1.7, 1.6, 1.9), "#ffe9b8", 0.5, 3.2, name="Window glow")

    def tex(name, colours, pattern, size=32, **kw):
        return kit.material(name, texture=kit.texture(name, colours, pattern, size), **kw)

    wall = tex("Wall", ["#e3cf98", "#ecdaa6", "#f2e3b5"], "noise")
    trim = kit.material("Trim", "#f7f4ea")
    ceiling = tex("Ceiling", ["#d9d3c4", "#e6e1d3"], "noise")
    wood = tex("Wood", ["#6d4526", "#875831", "#a06b3e"], "grain")
    worktop = tex("Worktop", ["#8a5a33", "#a87243", "#bd8752"], "grain")
    teal = tex("Cupboards", ["#22666b", "#2a777a", "#338789"], "fine", 16)
    teal_d = kit.material("Cupboard panels", "#3f979a")
    brass = kit.material("Brass", "#e0b354")
    white = kit.material("Enamel", "#eef0f0")
    steel = kit.material("Steel", "#aab4bd")
    black = kit.material("Iron", "#26262b")
    red = kit.material("Red enamel", "#c4372c")
    terracotta = kit.material("Terracotta", "#bd6238")
    leaf = tex("Herbs", ["#2d6b2c", "#3f8a38", "#5aa84a"], "fine", 16)
    orange = kit.material("Orange", "#f08a24")
    tile_a, tile_b = kit.material("Tile cream", "#e9ddc3"), kit.material("Tile rust", "#b8694a")
    sun_a, sun_b = kit.material("Sunlit cream", "#fff4d0"), kit.material("Sunlit rust", "#dd8b5e")
    shadow = kit.material("Shadow", "#6e4a40")
    lawn = tex("Lawn", ["#5f9a3c", "#71ad47", "#86bf55"], "noise")
    bark = tex("Bark", ["#4a3324", "#604430"], "bark")
    leaves = [tex(f"Leaves {i}", c, "fine", 16) for i, c in enumerate((
        ["#2f7034", "#3f8a3e", "#57a24b"], ["#4f8f35", "#66a843", "#80bf55"]))]
    hedge = tex("Hedge", ["#2c6132", "#39783c", "#4a8f49"], "fine", 16)
    cloud = kit.material("Cloud", "#ffffff", emit=True, fog=False)

    # Floor tiles; those in the light from the windows are brighter -------------
    b = kit.builder("Floor")
    s = 0.41

    def sunlit(x, y):
        # follow the sun back up from the floor to the back wall's windows
        rise = (Y1 - y) / 0.62 * 0.75
        sx = x - (Y1 - y) / 0.62 * 0.55
        return SILL < rise < HEAD and X0 < sx < X1 and abs(((sx - X0) / (X1 - X0) * 4) % 1 - 0.5) < 0.42
    for i in range(round((X1 - X0) / s)):
        for j in range(17):
            x, y = X0 + i * s, Y1 - (j + 1) * s
            lit = sunlit(x + s / 2, y + s / 2)
            odd = (i + j) % 2
            grid(b, (x, y, 0), (s, 0, 0), (0, s, 0), (sun_b if odd else sun_a) if lit else
                 (tile_b if odd else tile_a), step=s)
    b.finish()

    # Walls of windows, and a ceiling with beams and two skylights ---------------
    b = kit.builder("Walls")
    window_wall(b, (X0, Y1, 0), (X1 - X0, 0, 0), (0, -1, 0), 4, wall, trim)
    window_wall(b, (X0, Y0, 0), (0, Y1 - Y0, 0), (1, 0, 0), 6, wall, trim, sill=0.55)
    window_wall(b, (X1, Y0, 0), (0, Y1 - Y0, 0), (-1, 0, 0), 6, wall, trim)
    b.finish()
    b = kit.builder("Ceiling")
    sky_y0, sky_y1 = -0.5, 1.3                          # skylights sit between these
    for x0, x1, y0, y1 in ((X0, X1, Y0, sky_y0), (X0, X1, sky_y1, Y1), (X0, -1.5, sky_y0, sky_y1),
                           (-0.35, 0.35, sky_y0, sky_y1), (1.5, X1, sky_y0, sky_y1)):
        grid(b, (x0, y1, TOP), (x1 - x0, 0, 0), (0, y0 - y1, 0), ceiling)
    for x0, x1 in ((-1.5, -0.35), (0.35, 1.5)):
        for p, q in (((x0, sky_y0), (x1, sky_y0)), ((x0, sky_y1), (x1, sky_y1)), ((x0, sky_y0), (x0, sky_y1)),
                     ((x1, sky_y0), (x1, sky_y1)), (((x0 + x1) / 2, sky_y0), ((x0 + x1) / 2, sky_y1))):
            b.beam((*p, TOP), (*q, TOP), width=0.07, material=trim)
    for y in (-2.6, -0.65, 1.45):
        b.box((X1 - X0, 0.13, 0.15), (0, y, TOP - 0.08), material=wood, uv_scale=(1, 4))
    b.finish()

    # Counter along the back windows, with sink, cooker and clutter ---------------
    b = kit.builder("Counter")
    cy = Y1 - 0.32
    n = 6
    w = (X1 - X0) / n
    for i in range(n):
        x = X0 + (i + 0.5) * w
        if i == 4:                                      # the cooker
            b.box((w - 0.02, 0.62, 0.9), (x, cy, 0.45), material=white)
            b.box((w - 0.16, 0.02, 0.36), (x, cy - 0.32, 0.4), material=black)
            b.box((w - 0.14, 0.04, 0.03), (x, cy - 0.34, 0.65), material=steel)
            for j in range(4):
                b.box((0.05, 0.03, 0.05), (x - 0.21 + j * 0.14, cy - 0.32, 0.78), material=black)
            b.box((w - 0.06, 0.56, 0.03), (x, cy, 0.915), material=black)
            continue
        b.box((w, 0.56, 0.78), (x, cy + 0.03, 0.47), material=teal, uv_scale=2)
        for sx in (-1, 1):
            b.box((w / 2 - 0.05, 0.02, 0.62), (x + sx * w / 4, cy - 0.26, 0.5), material=teal_d)
            b.box((0.025, 0.03, 0.09), (x + sx * 0.05, cy - 0.28, 0.68), material=brass)
    for x0, x1 in ((X0, X0 + 4 * w), (X0 + 5 * w, X1)):
        b.box((x1 - x0, 0.66, 0.05), ((x0 + x1) / 2, cy, 0.905), material=worktop, uv_scale=(3, 1))
    b.box((0.56, 0.42, 0.012), (-0.35, cy - 0.02, 0.935), material=steel)                  # sink
    b.box((0.46, 0.32, 0.014), (-0.35, cy - 0.02, 0.937), material=black)
    b.beam((-0.35, cy + 0.22, 0.93), (-0.35, cy + 0.22, 1.22), width=0.03, material=steel)
    b.beam((-0.35, cy + 0.22, 1.22), (-0.35, cy + 0.02, 1.2), width=0.03, material=steel)
    b.finish()

    b = kit.builder("Clutter")
    kx, ky = X0 + 4.5 * w - 0.12, cy + 0.02                                                # red kettle
    b.cylinder(radius=0.12, radius_top=0.075, depth=0.16, segments=8, location=(kx, ky, 1.01), material=red)
    b.ico(radius=0.025, subdivisions=0, location=(kx, ky, 1.11), material=black)
    b.beam((kx + 0.08, ky, 1.03), (kx + 0.18, ky, 1.1), width=0.03, material=red)
    b.beam((kx - 0.07, ky, 1.09), (kx - 0.04, ky, 1.18), width=0.018, material=black)
    b.beam((kx + 0.07, ky, 1.09), (kx + 0.04, ky, 1.18), width=0.018, material=black)
    b.beam((kx - 0.05, ky, 1.18), (kx + 0.05, ky, 1.18), width=0.022, material=black)
    for x in (-1.75, -1.35, 0.25, 1.8):                                                    # herb pots
        b.cylinder(radius=0.055, radius_top=0.08, depth=0.13, segments=7, location=(x, cy + 0.17, 0.995),
                   material=terracotta)
        for _ in range(4):
            b.ico(radius=rng.uniform(0.05, 0.08), subdivisions=0, roughness=0.2, material=leaf,
                  location=(x + rng.uniform(-0.05, 0.05), cy + 0.17 + rng.uniform(-0.04, 0.04),
                            1.1 + rng.uniform(0, 0.13)))
    b.cylinder(radius=0.09, radius_top=0.17, depth=0.09, segments=9, location=(-1.0, cy - 0.08, 0.975), material=white)
    for x, y, z in ((-0.06, 0, 0), (0.05, 0.04, 0), (0.01, -0.06, 0), (0, 0, 0.07)):       # oranges
        b.ico(radius=0.052, subdivisions=1, location=(-1.0 + x, cy - 0.08 + y, 1.04 + z), material=orange)
    for x in (-0.9, 0.9):                                                                  # pendant lamps
        b.beam((x, 0.95, TOP), (x, 0.95, 2.36), width=0.016, material=black)
        b.cone(radius=0.17, depth=0.17, segments=8, location=(x, 0.95, 2.3), material=red)
    b.finish()

    # The garden outside ----------------------------------------------------------
    b = kit.builder("Garden")
    grid(b, (-26, -10, -0.25), (52, 0, 0), (0, 44, 0), lawn, step=2.6, tile=2.5)
    for x0, y0, x1, y1 in ((-9, 9, 9, 9), (-9, -8, -9, 9), (9, -8, 9, 9)):
        d = Vector((x1 - x0, y1 - y0, 0))
        for i in range(9):
            p = Vector((x0, y0, 0)) + d * ((i + 0.5) / 9)
            size = (d.length / 9 + 0.1, 0.8, 1.2) if d.x else (0.8, d.length / 9 + 0.1, 1.2)
            b.box(size, (p.x, p.y, 0.32 + rng.uniform(-0.05, 0.08)), material=hedge, uv_scale=3)
    for x, y, h in ((-3.4, 7.6, 3.4), (0.7, 11.5, 4.6), (3.6, 7.2, 3.0), (-6.5, 3.0, 3.6), (6.8, 2.2, 3.8),
                    (-7.2, -2.5, 3.2), (7.0, -3.2, 3.4), (-1.6, 13.5, 5.2), (5.8, 13, 5.0), (-7, 12, 4.8)):
        b.cylinder(radius=0.17, radius_top=0.1, depth=h * 0.6, segments=6, location=(x, y, h * 0.3 - 0.25),
                   material=bark, uv_scale=2)
        for _ in range(3):
            b.ico(radius=h * rng.uniform(0.22, 0.3), subdivisions=1, roughness=0.12, uv_scale=2,
                  location=(x + rng.uniform(-0.4, 0.4), y + rng.uniform(-0.4, 0.4), h * rng.uniform(0.6, 0.8)),
                  material=leaves[rng.randrange(2)])
    b.finish()
    b = kit.builder("Clouds")
    for x, z in ((-30, 34), (6, 46), (38, 30), (-8, 66), (22, 74)):
        for j in range(3):
            b.box((rng.uniform(12, 20), 2, 3), (x + rng.uniform(-5, 5), 95, z + j * 2.6), material=cloud)
    b.finish()["ps1_jitter"] = False

    # The two of them ----------------------------------------------------------
    man = Boxer(kit, "Man", pants=["#6d727c", "#868c97", "#9ba1ab"], stripe="#f0f0f0", height=1.84,
                skin="#c98f68", hair="#3a2114", top="#e8702a", sleeves="short", legs="#868c97",
                shoes="#f1f1ee")
    woman = Boxer(kit, "Woman", pants=["#5b4a96", "#6f5cae", "#8571c2"], stripe="#f2e8ff", elder=True,
                  height=1.62, female=True, skin="#e2b496", hair="#dfe0e6", top="#f3b7c6", sleeves="long",
                  legs="#6f5cae", shoes="#4fb3a5", lips="#b0605a", hair_pattern="fine")
    kit.acts = [add_act(kit, "man", man, "#2f6bff", shadow),
                add_act(kit, "woman", woman, "#e62e3c", shadow, stoop=0.08, bounce=0.8)]
    kit.cam = kit.camera(lens=30)


def on_frame(kit, frame, t):
    for act in kit.acts:
        act.apply(t)
    u = smooth(t / kit.seconds)
    angle = -math.pi / 2 - 0.24 + 0.48 * u                # drift from one side to the other
    radius = 3.75 - 0.15 * math.sin(math.pi * u)
    kit.cam.location = (radius * math.cos(angle), radius * math.sin(angle), 1.5)
    kit.look_at(kit.cam, (0, -0.1, 1.24))
