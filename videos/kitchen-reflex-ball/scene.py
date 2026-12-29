"""Kitchen Reflex Ball: a young man and an older woman, in sweatpants, box with
rubber balls hung on elastic from canvas belts around their heads. PS1 style.

They stand side by side in a sunny kitchen that is mostly windows. First each
punches to their own rhythm, then they fall into unison. Beats come from
music.py (HITS); the angles of every punch are in the tables below.

How the ball works: each punch meets the ball at the end of a real arm reach.
The elastic then acts as a spring, so between two punches the ball swings out
and back over half a sine wave, arriving where the next fist will be. When it
is nearer than the elastic's resting length, the string goes slack and sags.

On the beats in music.MISSES the fist goes wide and the ball lands on the
person's nose: head snaps back, eyes screw shut, mouth opens.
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
    "seconds": 11,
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
BRIM_Y, BRIM_RX, BRIM_RY, BRIM_Z = -0.1, 0.105, 0.125, 0.283   # her cap's brim, an ellipse in head space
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
    (-0.1, (0.45, 0.1), (-0.3, 0.0), 0.6),    # 5: misses, bonk
    (-0.3, (0.1, 0.45), (0.0, 1.3), 0.8),
    (0.1, (-0.1, 0.0), (0.2, 0.3), 0.8),
]
WOMAN_SOLO = [
    (0.0, None, (-0.2, 0.3), 0.75),
    (0.0, (0.5, 0.1), (-0.1, 0.0), 0.65),     # 3.5: misses, bonk
    (-0.5, (0.1, 0.3), (-0.2, 0.9), 0.5),
    (-0.15, (-0.15, 0.0), (0.4, 0.2), 0.5),
    (0.0, (0.1, 0.2), (0.3, 0.1), 0.7),
    (0.0, (0.5, 0.15), (-0.1, 0.0), 0.7),     # 6.5: misses, bonk
]
UNISON = [
    (0.0, (0.15, 0.1), (0.0, 0.5), 0.85),      # 8
    (0.45, (0.0, 0.05), (0.8, 0.3), 0.8),      # 9   both turn to their left
    (0.55, (0.1, 0.2), (0.2, 0.7), 0.5),       # 10
    (0.4, (-0.05, 0.1), (0.3, 0.3), 0.5),      # 10.5
    (0.1, (0.1, 0.45), (0.0, 1.4), 0.85),      # 11  high
    (-0.4, (-0.1, 0.05), (-0.8, 0.1), 0.8),    # 12  both turn to their right
    (-0.2, (-0.5, 0.15), (0.0, 0.0), 0.6),     # 13  both miss: a double bonk
    (-0.4, (-0.1, 0.2), (0.0, 0.5), 0.5),      # 14  flurry
    (-0.15, (0.1, 0.1), (0.2, 0.3), 0.45),     # 14.5
    (0.1, (-0.1, 0.2), (-0.2, 0.5), 0.45),     # 15
    (0.2, (0.1, 0.1), (0.2, 0.4), 0.45),       # 15.5
    (0.1, (-0.05, 0.3), (0.0, 0.9), 0.85),     # 16
    (0.0, (0.1, 0.1), (0.5, 0.5), 0.8),        # 17
    (0.0, (-0.05, 0.5), (0.0, 0.9), 1.0),      # 18  the big finish
]
ENCORE = [(0.0, (-0.5, 0.0), (0.0, 0.0), 0.35)]  # 19  the man alone: one last bonk
ANGLES = {"man": MAN_SOLO + UNISON + ENCORE, "woman": WOMAN_SOLO + UNISON}


# --------------------------------------------------------------- the people
class Boxer(Figure):
    """A Figure in sweatpants and trainers, with fists and a canvas belt around the head."""

    def __init__(self, kit, name, pants, stripe, cap=None, bald=False, **kw):
        self.bald = bald
        self.has_kit = dict(
            pants=kit.material(f"{name} pants", texture=kit.texture(f"{name} pants", pants, "fine", 16)),
            stripe=kit.material(f"{name} stripe", stripe),
            canvas=kit.material(f"{name} canvas", texture=kit.texture(
                f"{name} canvas", ["#a08650", "#c9ae74", "#e3cd98"], "checker", 16)),
            metal=kit.material(f"{name} buckle", "#e6e8ee"),
            dark=kit.material(f"{name} dark", "#2a2630"),
            cap=kit.material(f"{name} cap", cap) if cap else None,
            beard=kit.material(f"{name} beard", texture=kit.texture(    # thin: skin shows through
                f"{name} beard", ["#432818", "#643e29", "#8c5b3b"], "fine", 16, seed=5)) if bald else None,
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
            # torso and pelvis are drawn from scratch here, and so is a bald head
            if kind not in ("torso", "pelvis") and not (kind == "head" and self.bald):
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
        if self.bald:
            self._bald_head(b)
        if h["cap"]:                                  # baseball cap; the belt goes around it
            for r0, r1, z0, z1 in ((0.123, 0.121, 0.283, 0.35), (0.121, 0.095, 0.35, 0.395),
                                   (0.095, 0.035, 0.395, 0.425)):
                b.cylinder(radius=r0, radius_top=r1, depth=z1 - z0, segments=8, location=(0, 0.004, (z0 + z1) / 2),
                           rotation=(0, 0, math.pi / 8), scale=(1, 1.12, 1), material=h["cap"])
            b.box((0.03, 0.03, 0.014), (0, 0.004, 0.428), material=h["stripe"])
            b.cylinder(radius=1, depth=0.014, segments=12, location=(0, BRIM_Y, BRIM_Z - 0.007),
                       scale=(BRIM_RX, BRIM_RY, 1), material=h["cap"])
        # the belt: canvas webbing right around the head, with a ring in front
        b.cylinder(radius=0.128, depth=0.046, segments=8, location=(0, 0.004, 0.31),
                   rotation=(0, 0, math.pi / 8), scale=(1, 1.12, 1), material=h["canvas"], uv_scale=(6, 1))
        b.box((0.05, 0.014, 0.056), (0.0, -0.133, 0.31), material=h["metal"])
        b.box((0.026, 0.016, 0.026), (0.0, -0.135, 0.31), material=h["dark"])
        b.box((0.02, 0.055, 0.03), (0.122, 0.04, 0.255), rotation=(0.5, 0, 0), material=h["canvas"])  # loose end


    def _bald_head(self, b):
        """Bare scalp, a little cropped hair at the back and sides, short beard and moustache."""
        skin, hair, turn = self.m["skin"], self.m["hair"], (0, 0, math.pi / 8)
        beard = self.has_kit["beard"]
        b.cylinder(radius=0.05, depth=0.09, segments=6, location=(0, 0, 0.045), material=skin)
        for r0, r1, z0, z1 in ((0.085, 0.105, 0.08, 0.32), (0.105, 0.088, 0.32, 0.365), (0.088, 0.045, 0.365, 0.395)):
            b.cylinder(radius=r0, radius_top=r1, depth=z1 - z0, segments=8, location=(0, 0, (z0 + z1) / 2),
                       rotation=turn, scale=(1, 1.1, 1), material=skin)
        for sx in (-1, 1):
            b.box((0.03, 0.012, 0.02), (sx * 0.04, -0.098, 0.245), material=self.m["eyes"])
            b.box((0.042, 0.012, 0.01), (sx * 0.04, -0.1, 0.272), material=hair)
            b.box((0.02, 0.04, 0.06), (sx * 0.103, 0, 0.22), material=skin)                  # ear
            b.box((0.012, 0.07, 0.07), (sx * 0.095, 0.05, 0.25), material=hair)              # cropped sides
            b.box((0.01, 0.026, 0.085), (sx * 0.0885, -0.026, 0.16), material=beard)         # sideburn to jaw
        b.box((0.15, 0.02, 0.09), (0, 0.1, 0.235), material=hair)
        b.box((0.024, 0.03, 0.045), (0, -0.105, 0.2), material=skin)                         # nose
        b.cylinder(radius=0.0865, radius_top=0.091, depth=0.045, segments=8, location=(0, -0.007, 0.104),
                   rotation=turn, scale=(1, 1.1, 1), material=beard)                         # beard
        b.box((0.066, 0.012, 0.011), (0, -0.099, 0.173), material=beard)                     # moustache


# ---------------------------------------------------------- one performance
class Act:
    """Everything one person does: body, footwork, fists, ball and string."""

    def __init__(self, kit, name, fig, stoop=0.0, bounce=1.0):
        self.name, self.fig, self.stoop, self.bounce = name, fig, stoop, bounce
        self.spot = SPOTS[name]
        self.brim = fig.has_kit["cap"] is not None
        self.string_len = (STRING_LEN + (0.1 if self.brim else 0)) * fig.k   # some of hers lies on the brim
        self.hits = []
        for i, (beat, row) in enumerate(zip(music.HITS[name], ANGLES[name], strict=True)):
            yaw, punch, out, dist = row
            if yaw * self.spot.x > 0:                # turn less toward the edge of the picture
                yaw *= 0.7
            self.hits.append(dict(t=beat * BEAT, side="R" if i % 2 == 0 else "L", yaw=yaw,
                                  punch=punch, out=out, dist=dist, miss=beat in music.MISSES[name]))
            h = self.hits[-1]
            h["swing"] = h["t"] - (0.07 if h["miss"] else 0)      # a miss swings too early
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
            _, torso, head = fig.body(self.pose(t, head=(0, 0, 0)))
            sh = fig.shoulder(torso, h["side"])
            if h["miss"]:                            # the ball gets through, onto the nose
                h["arm"] = (turn @ Vector((h["punch"][0], -1, h["punch"][1]))).normalized()
                h["wide"] = sh + h["arm"] * 0.52 * k
                h["ball"] = head @ Vector((0, -0.118 * k - BALL_R, 0.195 * k))
            elif h["punch"] is None:
                h["ball"] = self.rest(t)
                knuckles = h["dir"] * (BALL_R + 0.045 * k)
                reach = h["ball"] - knuckles - sh     # if it hangs too far off, meet it a little nearer
                h["ball"] = sh + reach.normalized() * min(reach.length, (0.535 + WRIST_TO_FIST) * k) + knuckles
                h["arm"] = reach.normalized()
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
        t -= h["swing"]
        return smooth((t + 0.13) / 0.13) if t <= 0 else 1 - smooth((t - 0.045) / 0.2)

    def knock(self, t):
        """How far a ball to the face has knocked the head back: a sharp snap, then recovery."""
        return max((smooth((t - h["t"]) / 0.06) * (1 - smooth((t - h["t"] - 0.12) / 0.33))
                    for h in self.hits if h["miss"]), default=0.0)

    def facing_ball(self, t):
        """1 while the face is square on to an incoming miss, so the ball lands on the nose."""
        return max((smooth((t - h["t"] + 0.17) / 0.14) * (1 - smooth((t - h["t"] - 0.12) / 0.33))
                    for h in self.hits if h["miss"]), default=0.0)

    def glance(self, t):
        """After his last bonk she turns her head to look at him."""
        return 0.75 * smooth((t - 9.75) / 0.3) if self.name == "woman" else 0.0

    def active(self, t):
        return smooth((t - self.first + 0.45) / 0.3) * (1 - smooth((t - self.last - 0.35) / 0.5))

    def pose(self, t, head=None):
        head = head or (0.1, 0, self.glance(t))
        a, kn = self.active(t), self.knock(t)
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
            hip_drop=0.025 + a * (0.055 + 0.035 * bob * self.bounce) + 0.05 * low - 0.03 * up + 0.03 * kn,
            hip_shift=(shift, -0.03 * abs(twist) + 0.05 * kn, 0),
            hips_rot=(0, 0, 0.2 * twist),
            spine=(self.stoop + 0.1 * a + 0.05 * abs(twist) + 0.14 * low - 0.1 * up - 0.24 * kn, -0.05 * twist,
                   0.38 * twist),
            head=head, mouth=1.6 * kn,
        )

    # -- ball ----------------------------------------------------------
    def rest(self, t):
        """Where the ball hangs, still, below the forehead."""
        _, _, head = self.fig.body(self.pose(t))
        k = self.fig.k
        p = head @ (ANCHOR * k)
        if self.brim:                                 # it hangs off the front edge of the brim
            edge = head @ (Vector((0, BRIM_Y - BRIM_RY, BRIM_Z)) * k)
            return edge - Vector((0, 0, self.string_len - (edge - p).length))
        return p - Vector((0, 0, self.string_len))

    def over_brim(self, head, ball):
        """Where the elastic leaves the brim: on the straight line to the ball, or lifted by the brim's edge."""
        k = self.fig.k
        to = head.inverted() @ ball / k - ANCHOR
        # walk out along the horizontal direction until the brim's ellipse ends
        ax, ay = to.x / BRIM_RX, to.y / BRIM_RY
        oy = (ANCHOR.y - BRIM_Y) / BRIM_RY
        aa, bb, cc = ax * ax + ay * ay, 2 * oy * ay, oy * oy - 1
        s = min((-bb + math.sqrt(bb * bb - 4 * aa * cc)) / (2 * aa), 1.0) if aa > 1e-9 else 0.0
        p = ANCHOR + to * s
        p.z = max(p.z, BRIM_Z + 0.006)
        return head @ (p * k)

    def ball(self, t):
        if t < self.first:
            p = self.rest(t).lerp(self.hits[0]["ball"], smooth((t - self.first + 0.25) / 0.25))
            return p + Vector((0.025 * math.sin(4.2 * t), 0, 0.012 * math.sin(11 * t))) * (1 - t / self.first)
        i = max(j for j, h in enumerate(self.hits) if h["t"] <= t + 1e-6)
        h = self.hits[i]
        if i + 1 < len(self.hits):
            n = self.hits[i + 1]
            end, span = n["ball"], n["t"] - h["t"]
        else:
            end, span = self.rest(t), (0.9 if h["miss"] else 1.1) * BEAT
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
        w, kn = 1 - self.facing_ball(t), self.knock(t)
        pose.head = ((0.1 + (pitch - 0.1) * (0.25 + 0.75 * a)) * w - 0.6 * kn, 0, yaw * a * w + self.glance(t))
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
                    if h["miss"]:
                        hand = hand.lerp(h["wide"], p)
                        continue
                    knuckles = h["ball"] - (h["arm"] if h["punch"] else h["dir"]) * (BALL_R + 0.045 * k)
                    wrist = knuckles - h["arm"] * WRIST_TO_FIST * k + h["dir"] * follow
                    hand = hand.lerp(wrist, p)
            pose.hands[side] = hand
            pose.poles[side] = sh + t3 @ (Vector((sx * 0.4, 0.1, -0.45)) * k)
        fig.apply(pose)
        self.wince.matrix_world = head @ Matrix.Scale(k if kn > 0.25 else 1e-4, 4)

        self.ball_obj.matrix_world = Matrix.Translation(ball) @ euler((t * 9, t * 6, 0))
        self.string(head @ (ANCHOR * k), ball, self.over_brim(head, ball) if self.brim else None)
        self.shadow.matrix_world = Matrix.Translation((self.spot.x, self.spot.y - 0.02, 0.006))
        height = max(0.4, 1 - 0.3 * ball.z)
        self.ball_shadow.matrix_world = (Matrix.Translation((ball.x, ball.y, 0.009))
                                         @ Matrix.Diagonal((height, height, 1, 1)))

    def string(self, a, b, edge=None):
        """Straight while stretched, sagging when the ball is closer than the resting length."""
        length = self.string_len
        parts, pts = STRING_PARTS, []
        if edge is not None:                          # one straight piece along the brim, the rest beyond it
            length -= (edge - a).length
            parts, pts, a = STRING_PARTS - 1, [a], edge
        slack = max(length - (b - a).length, 0.0)
        sag = min(math.sqrt(max(length ** 2 - (b - a).length ** 2, 0)) * 0.4, 0.22) if slack > 0 else 0.0
        pts += [a.lerp(b, i / parts) - Vector((0, 0, 4 * sag * (i / parts) * (1 - i / parts)))
                for i in range(parts + 1)]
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
    b = kit.builder(f"{name} wince")                  # eyes screwed shut: > <
    for sx in (-1, 1):
        b.box((0.052, 0.01, 0.036), (sx * 0.041, -0.1, 0.247), material=fig.m["skin"])
        for dz in (-0.009, 0.009):
            b.beam((sx * 0.024, -0.108, 0.247), (sx * 0.058, -0.108, 0.247 + 1.6 * dz), width=0.011,
                   material=fig.m["eyes"])
    act.wince = b.finish()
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
    ceiling = tex("Ceiling", ["#f0e9d6", "#fbf5e6"], "noise")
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
    tile, grout = kit.material("Tile", "#d8b88c"), kit.material("Grout", "#c0a077")
    shadow = kit.material("Shadow", "#8f7452")
    lawn = tex("Lawn", ["#5f9a3c", "#71ad47", "#86bf55"], "noise")
    bark = tex("Bark", ["#4a3324", "#604430"], "bark")
    leaves = [tex(f"Leaves {i}", c, "fine", 16) for i, c in enumerate((
        ["#2f7034", "#3f8a3e", "#57a24b"], ["#4f8f35", "#66a843", "#80bf55"]))]
    hedge = tex("Hedge", ["#2c6132", "#39783c", "#4a8f49"], "fine", 16)
    cloud = kit.material("Cloud", "#ffffff", emit=True, fog=False)

    # Floor: plain tan tiles with thin, slightly darker grout lines ----------------
    b = kit.builder("Floor")
    s, gap = 0.41, 0.022
    grid(b, (X0, Y1 - 17 * s, -0.12), (X1 - X0, 0, 0), (0, 17 * s, 0), grout, step=s)   # so no lawn shows in the cracks
    for i in range(round((X1 - X0) / s)):
        for j in range(17):
            x, y = X0 + i * s, Y1 - (j + 1) * s
            grid(b, (x + gap, y + gap, 0), (s - gap, 0, 0), (0, s - gap, 0), tile, step=s)
            grid(b, (x, y, 0), (s, 0, 0), (0, gap, 0), grout, step=s)
            grid(b, (x, y + gap, 0), (gap, 0, 0), (0, s - gap, 0), grout, step=s)
    b.finish()

    # Walls of windows, and a ceiling with beams ------------------------------
    b = kit.builder("Walls")
    window_wall(b, (X0, Y1, 0), (X1 - X0, 0, 0), (0, -1, 0), 4, wall, trim)
    window_wall(b, (X0, Y0, 0), (0, Y1 - Y0, 0), (1, 0, 0), 6, wall, trim, sill=0.55)
    window_wall(b, (X1, Y0, 0), (0, Y1 - Y0, 0), (-1, 0, 0), 6, wall, trim)
    b.finish()
    b = kit.builder("Ceiling")
    grid(b, (X0, Y1, TOP), (X1 - X0, 0, 0), (0, Y0 - Y1, 0), ceiling)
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
    man = Boxer(kit, "Man", pants=["#6d727c", "#868c97", "#9ba1ab"], stripe="#f0f0f0", height=1.84, bald=True,
                skin="#c98f68", hair="#3a2114", top="#e8702a", sleeves="short", legs="#868c97",
                shoes="#f1f1ee")
    woman = Boxer(kit, "Woman", pants=["#5b4a96", "#6f5cae", "#8571c2"], stripe="#f2e8ff", cap="#2b3f8f",
                  height=1.62, female=True, skin="#e2b496", hair="#dfe0e6", hair_style="long", top="#f3b7c6", sleeves="long",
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
