"""Dance Interrupted: a couple dances on the sunset stage until a blonde woman
leaps up and slaps the man. PS1 style.

Same stage, sunset and funk groove as Bass Player (its scene builds the world
here; its bassist is removed). A tall dark-haired man and a black-haired woman
in a yellow dress dance in a closed hold, she twirls under his arm, and they
sway on. At eight seconds a blonde woman runs in, jumps up onto the stage and
slaps him. He reels and holds his cheek, his partner covers her mouth, and the
blonde puts her hands on her hips.

The timeline (music.TIMES) is shared with music.py, which adds the jump,
landing and slap sounds to the groove.
"""

import importlib.util
import math
import os

import bpy
from mathutils import Matrix, Vector

from ps1kit.figure import Figure, Footwork, Pose, rot, smooth

_here = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


stage = _load("dance_stage", os.path.join(_here, "..", "bass-player", "scene.py"))
music = _load("dance_music", os.path.join(_here, "music.py"))

SETTINGS = dict(stage.SETTINGS)
SETTINGS.update(title="Dance Interrupted")

PH = stage.PH
BEAT = 60 / music.BPM
T = music.TIMES
CENTER = Vector((-0.05, 0.05, PH))


# ----------------------------------------------------------------- helpers
def keyed(t, keys):
    """Blend between keyed values: keys = [(time, value or callable), ...]."""
    def val(v):
        return v() if callable(v) else v
    if t <= keys[0][0]:
        return val(keys[0][1])
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            u = smooth((t - t0) / max(t1 - t0, 1e-6))
            va, vb = val(a), val(b)
            return va + (vb - va) * u
    return val(keys[-1][1])


def placed(pos, yaw):
    return Matrix.Translation(pos) @ rot(yaw, "Z")


def facing(direction):
    """Yaw that turns a figure (which faces -Y) toward direction."""
    return math.atan2(direction.y, direction.x) + math.pi / 2


def ease_in_out(t, t0, t1):
    return smooth((t - t0) / (t1 - t0))


# ------------------------------------------------------------- the couple
def phi(t):
    """Direction from the man to the woman; the couple turns slowly as they dance."""
    return -1.2 + 1.2 * smooth(t / 7.6)


def half_gap(t):
    return 0.24 + 0.12 * (ease_in_out(t, 3.75, 4.1) - ease_in_out(t, 5.3, 5.6))


def couple_axis(t):
    a = phi(t)
    return Vector((math.cos(a), math.sin(a), 0))


def dancing(t):
    return 1 - smooth((t - T["land"]) / 0.15)


def spin(t):
    return smooth((t - 4.15) / 1.2)


MAN_SPOT = CENTER - couple_axis(T["land"]) * 0.24
TO_BLONDE = Vector((-0.42, -0.9, 0)).normalized()
LANDING = MAN_SPOT + TO_BLONDE * 0.52
SLAP_SPOT = MAN_SPOT + TO_BLONDE * 0.4
RUN_FROM = Vector((-2.3, -1.6, 0.0))
TAKEOFF = Vector((-1.45, -1.05, 0.0))


def man_pos(t):
    if t < T["land"]:
        return CENTER - couple_axis(t) * half_gap(t)
    return MAN_SPOT - TO_BLONDE * (0.24 * ease_in_out(t, T["slap"] + 0.03, T["slap"] + 0.35))


def man_yaw(t):
    return (phi(t) + math.pi / 2 - 1.05 * ease_in_out(t, T["land"] + 0.02, T["land"] + 0.22)
            - 0.2 * ease_in_out(t, T["slap"], T["slap"] + 0.3))


def man_root(t):
    return placed(man_pos(t), man_yaw(t))


def woman_pos(t):
    p = CENTER + couple_axis(t) * half_gap(t)
    return p + Vector((0.12, 0.06, 0)) * ease_in_out(t, T["slap"] + 0.08, T["slap"] + 0.4)


def woman_yaw(t):
    return (phi(t) - math.pi / 2 + 2 * math.pi * spin(t)
            + 0.5 * ease_in_out(t, T["slap"] + 0.05, T["slap"] + 0.4))


def woman_root(t):
    return placed(woman_pos(t), woman_yaw(t))


# ------------------------------------------------------------ the blonde
def blonde_pos(t):
    if t < T["run"]:
        return RUN_FROM.copy()
    if t < T["jump"]:
        return RUN_FROM.lerp(TAKEOFF, (t - T["run"]) / (T["jump"] - T["run"]))
    if t < T["land"]:
        u = (t - T["jump"]) / (T["land"] - T["jump"])
        p = TAKEOFF.lerp(LANDING, u)
        p.z = PH * u + 0.5 * 4 * u * (1 - u)
        return p
    return LANDING.lerp(SLAP_SPOT, ease_in_out(t, T["land"] + 0.03, T["land"] + 0.15))


YAW_RUN = facing(LANDING - RUN_FROM)
YAW_FACE = facing(MAN_SPOT - LANDING)


def blonde_yaw(t):
    return YAW_RUN + (YAW_FACE - YAW_RUN) * ease_in_out(t, T["jump"] + 0.1, T["land"] + 0.05)


def blonde_root(t):
    return placed(blonde_pos(t), blonde_yaw(t))


# -------------------------------------------------------------- build
def build(kit):
    stage.build(kit)                          # the Bass Player world, camera included
    for obj in kit.parts.values():            # ... without its bassist
        bpy.data.objects.remove(obj, do_unlink=True)

    man = Figure(kit, "Man", height=1.99, skin="#c48e6c", hair="#17100b", hair_style="short",
                 top="#7c2230", sleeves="long", legs="#2a2c33", shoes="#141414")
    woman = Figure(kit, "Woman", height=1.68, female=True, skin="#c99474", hair="#0b0b0d",
                   hair_style="long", top="#f2c230", sleeves="none", legs=None, skirt="#f2c230",
                   skirt_length=0.6, shoes="#a8231c", lips="#a32a2a", top_pattern="noise")
    blonde = Figure(kit, "Blonde", height=1.72, female=True, skin="#e0ad8c", hair="#f0d27a",
                    hair_style="ponytail", top="#d8456a", sleeves="short", legs="#5a7fb0",
                    shoes="#f2f2f2", lips="#b03a3a", hair_pattern="grain")

    kit.cast = {"man": man, "woman": woman, "blonde": blonde}

    # Footwork: dancers step in place on the beat until the blonde lands.
    man_feet = Footwork(man_root, man.stance(0.14, 0.12))
    woman_feet = Footwork(woman_root, woman.stance(0.11, 0.1))
    i = 0
    while i * BEAT + 0.25 < T["land"]:
        tb = i * BEAT
        man_feet.add("L" if i % 2 == 0 else "R", tb, tb + 0.25, 0.05)
        if not 4.0 < tb < 5.45:
            woman_feet.add("R" if i % 2 == 0 else "L", tb, tb + 0.25, 0.045)
        i += 1
    for side in ("L", "R"):                                   # the twirl: pivot in place
        woman_feet.add(side, 4.1, 5.4, 0.0, follow=True)
    man_feet.add("R", T["land"] + 0.03, T["land"] + 0.17, 0.05)   # turn toward her
    man_feet.add("L", T["land"] + 0.1, T["land"] + 0.24, 0.05)
    man_feet.add("L", T["slap"] + 0.04, T["slap"] + 0.2, 0.06)     # stagger back
    man_feet.add("R", T["slap"] + 0.14, T["slap"] + 0.34, 0.06)
    woman_feet.add("L", T["slap"] + 0.1, T["slap"] + 0.26, 0.05)   # step back in shock
    woman_feet.add("R", T["slap"] + 0.2, T["slap"] + 0.38, 0.05)

    blonde_feet = Footwork(blonde_root, blonde.stance(0.12, 0.1))
    blonde_feet.add("R", T["run"], T["run"] + 0.15, 0.12)
    blonde_feet.add("L", T["run"] + 0.1, T["jump"], 0.12)
    for side in ("L", "R"):
        blonde_feet.add(side, T["jump"], T["land"], 0.28, follow=True)
    blonde_feet.add("R", T["land"] + 0.04, T["land"] + 0.12, 0.04)
    blonde_feet.add("L", T["land"] + 0.08, T["land"] + 0.16, 0.04)
    kit.feet = {"man": man_feet, "woman": woman_feet, "blonde": blonde_feet}


# -------------------------------------------------------------- posing
def poses(kit, t):
    man, woman, blonde = (kit.cast[n] for n in ("man", "woman", "blonde"))
    ph = t / BEAT
    d = dancing(t)
    dip = (0.5 + 0.5 * math.cos(2 * math.pi * ph)) ** 2 * d
    sway = math.sin(math.pi * ph) * d
    ts = T["slap"]
    hit = 0.0 if t < ts else (1 - math.exp(-(t - ts) / 0.03))
    recover = ease_in_out(t, ts + 0.25, ts + 0.9)

    # --- bodies first (hands depend on where the others are) ---
    man_p = Pose(
        man_root(t), kit.feet["man"].feet(t),
        hip_drop=0.03 + 0.035 * dip + 0.04 * hit * (1 - recover),
        hips_rot=(0, 0.04 * sway, 0.05 * sway),
        spine=(0.06 + 0.03 * dip + 0.08 * ease_in_out(t, T["land"], T["land"] + 0.2) - 0.1 * hit,
               -0.04 * sway + 0.1 * hit * (1 - recover),
               -0.4 * ease_in_out(t, T["land"], T["land"] + 0.2) - 0.25 * hit + 0.15 * recover),
        head=(0.16 + 0.06 * math.cos(2 * math.pi * ph - 0.9) * d + 0.12 * ease_in_out(t, T["land"], T["land"] + 0.2)
              - 0.15 * hit,
              0.25 * hit * (1 - recover),
              0.08 * math.sin(math.pi * ph * 0.5) * d - 0.55 * ease_in_out(t, T["land"], T["land"] + 0.18)
              - 0.75 * hit + 0.4 * recover),
        mouth=0.5 * hit,
    )
    twirl = spin(t)
    flare = math.sin(math.pi * twirl) if 4.15 < t < 5.35 else 0.0
    woman_p = Pose(
        woman_root(t), kit.feet["woman"].feet(t),
        hip_drop=0.02 + 0.03 * dip,
        hips_rot=(0, -0.05 * sway, -0.06 * sway),
        spine=(-0.03 - 0.06 * hit, 0.05 * sway, 0.0),
        head=(-0.14 * d - 0.12 * hit, -0.05 * sway,
              0.4 * ease_in_out(t, T["land"], T["land"] + 0.2) - 0.25 * recover),
        skirt_flare=flare + 0.12 * abs(sway),
        mouth=hit,
    )
    windup = ease_in_out(t, T["land"] + 0.1, ts - 0.06)
    swing = ease_in_out(t, ts - 0.06, ts + 0.1)
    settle = ease_in_out(t, ts + 0.15, ts + 0.6)
    blonde_p = Pose(
        blonde_root(t), kit.feet["blonde"].feet(t),
        hip_drop=keyed(t, [(T["run"], 0.02), (T["jump"] - 0.06, 0.16), (T["jump"] + 0.04, 0.02),
                           (T["land"], 0.04), (T["land"] + 0.06, 0.2), (T["land"] + 0.2, 0.03)]),
        hip_shift=(0.04 * settle, 0, 0),
        hips_rot=(0, -0.06 * settle, 0),
        spine=(keyed(t, [(T["run"], 0.0), (T["run"] + 0.1, 0.28), (T["land"] + 0.1, 0.18),
                         (T["land"] + 0.25, -0.05), (ts + 0.4, 0.0)]),
               0.0,
               -0.4 * windup + 0.8 * swing - 0.4 * settle),
        head=(-0.28 * ease_in_out(t, T["land"] - 0.1, T["land"] + 0.1), 0.18 * settle, 0.0),
        mouth=0.4 * windup * (1 - settle),
    )

    m_hips, m_torso, m_head = man.body(man_p)
    w_hips, w_torso, w_head = woman.body(woman_p)
    b_hips, b_torso, b_head = blonde.body(blonde_p)
    m3, w3, b3 = m_torso.to_3x3(), w_torso.to_3x3(), b_torso.to_3x3()

    # --- hands ---
    ax = couple_axis(t)
    left_of_man = Vector((-ax.y, ax.x, 0))
    side_hold = CENTER + left_of_man * 0.32 + Vector((0, 0, 1.3))    # joined hands, out to the side
    above_her = woman_pos(t) + Vector((0, 0, 1.92))                    # raised for the twirl
    held = keyed(t, [(3.85, side_hold), (4.15, above_her), (5.3, above_her), (5.6, side_hold)])

    def relaxed(fig, torso, side):
        sx = 1 if side == "L" else -1
        return fig.shoulder(torso, side) + torso.to_3x3() @ (Vector((sx * 0.07, -0.03, -0.55)) * fig.k)

    hold = 1 - ease_in_out(t, T["land"] + 0.02, T["land"] + 0.25)
    closed = 1 - (ease_in_out(t, 3.75, 3.95) - ease_in_out(t, 5.4, 5.6))
    her_back = w_torso @ (Vector((0.09, 0.12, 0.27)) * woman.k)
    his_shoulder = m_torso @ (Vector((-0.19, -0.03, 0.47)) * man.k)

    m_cheek_hand = man.face_point(m_head, x=0.11, y=0.06, z=0.08)
    man_hands = {
        "L": keyed(t, [(T["land"], lambda: held), (T["land"] + 0.25, lambda: relaxed(man, m_torso, "L")),
                       (ts + 0.05, lambda: relaxed(man, m_torso, "L")), (ts + 0.3, lambda: m_cheek_hand)]),
        "R": relaxed(man, m_torso, "R").lerp(her_back, closed * hold),
    }
    man_poles = {
        "L": man.shoulder(m_torso, "L") + m3 @ Vector((0.4, 0.1, -0.3)),
        "R": man.shoulder(m_torso, "R") + m3 @ Vector((-0.4, 0.0, -0.25)),
    }

    her_free = w_torso @ (Vector((0.5, -0.05, 0.2)) * woman.k)       # arm out during the twirl
    mouth_l = woman.face_point(w_head, x=0.035, y=-0.05, z=0.05)
    mouth_r = woman.face_point(w_head, x=-0.035, y=-0.05, z=0.05)
    woman_hands = {
        "R": keyed(t, [(T["land"], lambda: held), (ts + 0.05, lambda: relaxed(woman, w_torso, "R")),
                       (ts + 0.3, lambda: mouth_r)]),
        "L": keyed(t, [(T["land"], lambda: his_shoulder.lerp(her_free, 1 - closed)),
                       (ts + 0.05, lambda: relaxed(woman, w_torso, "L")), (ts + 0.3, lambda: mouth_l)]),
    }
    woman_poles = {
        side: woman.shoulder(w_torso, side) + w3 @ Vector((sx * 0.35, 0.05, -0.4))
        for side, sx in (("L", 1), ("R", -1))
    }

    cheek = man.face_point(m_head, x=0.1, y=0.03, z=0.19)
    b_right = b3 @ Vector((-1, 0, 0))
    b_left = -b_right
    arms_up = {side: blonde.shoulder(b_torso, side) + b3 @ (Vector((sx * 0.25, -0.15, 0.32)) * blonde.k)
               for side, sx in (("L", 1), ("R", -1))}
    arms_out = {side: blonde.shoulder(b_torso, side) + b3 @ (Vector((sx * 0.4, -0.1, -0.15)) * blonde.k)
                for side, sx in (("L", 1), ("R", -1))}
    on_hips = {side: b_torso @ (Vector((sx * 0.19, 0.01, 0.1)) * blonde.k) for side, sx in (("L", 1), ("R", -1))}
    wind = blonde.shoulder(b_torso, "R") + b3 @ (Vector((-0.3, 0.2, 0.22)) * blonde.k)
    blonde_hands = {
        "R": keyed(t, [(T["run"], lambda: relaxed(blonde, b_torso, "R")), (T["run"] + 0.15, lambda: arms_up["R"]),
                       (T["land"], lambda: arms_up["R"]), (T["land"] + 0.1, lambda: arms_out["R"]),
                       (ts - 0.08, lambda: wind), (ts, lambda: cheek + b_right * 0.05),
                       (ts + 0.12, lambda: cheek + b_left * 0.3 - Vector((0, 0, 0.18))),
                       (ts + 0.6, lambda: on_hips["R"])]),
        "L": keyed(t, [(T["run"], lambda: relaxed(blonde, b_torso, "L")), (T["run"] + 0.15, lambda: arms_up["L"]),
                       (T["land"], lambda: arms_up["L"]), (T["land"] + 0.1, lambda: arms_out["L"]),
                       (ts - 0.05, lambda: relaxed(blonde, b_torso, "L")), (ts + 0.55, lambda: on_hips["L"])]),
    }
    hips_pole = {side: blonde.shoulder(b_torso, side) + b3 @ Vector((sx * 0.7, 0.05, -0.2))
                 for side, sx in (("L", 1), ("R", -1))}
    blonde_poles = {
        "L": keyed(t, [(ts, lambda: blonde.shoulder(b_torso, "L") + b3 @ Vector((0.3, 0.3, -0.2))),
                       (ts + 0.5, lambda: hips_pole["L"])]),
        "R": keyed(t, [(ts + 0.1, lambda: blonde.shoulder(b_torso, "R") + b3 @ Vector((-0.4, 0.2, -0.3))),
                       (ts + 0.5, lambda: hips_pole["R"])]),
    }

    man_p.hands, man_p.poles = man_hands, man_poles
    woman_p.hands, woman_p.poles = woman_hands, woman_poles
    blonde_p.hands, blonde_p.poles = blonde_hands, blonde_poles
    return {"man": man_p, "woman": woman_p, "blonde": blonde_p}


# -------------------------------------------------------------- camera
def camera(kit, t):
    ts = T["slap"]
    angle = -math.pi / 2 - 0.45 + 0.57 * smooth(t / 8.3)
    radius = 3.4 - 0.55 * ease_in_out(t, ts + 0.1, 10.0)
    start_target = Vector((CENTER.x, CENTER.y, PH + 1.08))
    end_target = Vector((-0.25, -0.12, PH + 1.15))
    target = start_target.lerp(end_target, ease_in_out(t, 7.4, 8.4))
    pos = Vector((radius * math.cos(angle), radius * math.sin(angle), 1.62))
    if t > ts:
        k = math.exp(-(t - ts) / 0.12) * 0.03
        pos += Vector((math.sin((t - ts) * 113), 0, math.sin((t - ts) * 89))) * k
    kit.cam.location = pos
    kit.look_at(kit.cam, target)


def on_frame(kit, frame, t):
    for name, pose in poses(kit, t).items():
        kit.cast[name].apply(pose)
    camera(kit, t)
