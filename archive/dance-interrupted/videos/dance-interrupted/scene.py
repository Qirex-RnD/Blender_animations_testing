"""Dance Interrupted: a couple dances salsa on the sunset stage until a blonde
woman leaps up and slaps the man. PS1 style.

Same stage, sunset and funk groove as Bass Player (its scene builds the world
here; its bassist is removed). A tall dark-haired man and a black-haired woman
in a yellow dress dance salsa "on 1" along a slot, counting eighth notes of the
groove (one 8-count per bar): a basic in closed hold with Cuban hip motion, a
cross-body lead that swaps their places, a basic and a right turn under his
arm, then another basic. On count 4 of the fourth 8-count a blonde woman lands
on the stage after a running jump and slaps him. He reels and holds his cheek,
his partner covers her mouth, and the blonde puts her hands on her hips.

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
# Salsa counts are eighth notes of the groove: one 8-count per bar. Steps fall
# on 1 2 3 and 5 6 7; 4 and 8 are pauses. The couple dances along a slot on
# the X axis, 0.4 m apart. Before the cross-body lead the man is at the +X end facing -X;
# after it they have swapped ends and he faces +X, as the slap needs.
COUNT = BEAT / 2


def count(bar, n):
    return bar * 8 * COUNT + (n - 1) * COUNT


def dancing(t):
    return 1 - smooth((t - T["land"]) / 0.15)


def spin(t):
    """Her right turn under his arm, in the second half of the third 8-count."""
    return smooth((t - 6.15) / 0.75)


MAN_SPOT = Vector((-0.29, 0.05, PH))
TO_BLONDE = Vector((-0.42, -0.9, 0)).normalized()
LANDING = MAN_SPOT + TO_BLONDE * 0.52
SLAP_SPOT = MAN_SPOT + TO_BLONDE * 0.4
RUN_FROM = Vector((-2.3, -1.6, 0.0))
TAKEOFF = Vector((-1.45, -1.05, 0.0))


def man_pos(t):
    if t < T["land"]:      # out of the slot and back during the cross-body lead
        return MAN_SPOT + Vector((0, 0.18 * (ease_in_out(t, 2.98, 3.17) - ease_in_out(t, 3.85, 4.42)), 0))
    return MAN_SPOT - TO_BLONDE * (0.24 * ease_in_out(t, T["slap"] + 0.03, T["slap"] + 0.35))


def man_yaw(t):
    lead = math.pi / 2 * (ease_in_out(t, 2.98, 3.17) + ease_in_out(t, 3.61, 4.415))
    return (-math.pi / 2 + lead - 1.05 * ease_in_out(t, T["land"] + 0.02, T["land"] + 0.22)
            - 0.2 * ease_in_out(t, T["slap"], T["slap"] + 0.3))


def man_root(t):
    return placed(man_pos(t), man_yaw(t))


def woman_pos(t):
    x = keyed(t, [(3.0, -0.69), (3.14, -0.56), (3.61, -0.56), (3.79, -0.3), (4.1, -0.06), (4.42, 0.11)])
    y = keyed(t, [(3.0, 0.05), (3.79, -0.08), (4.1, -0.05), (4.42, 0.05)])
    return Vector((x, y, PH)) + Vector((0.12, 0.06, 0)) * ease_in_out(t, T["slap"] + 0.08, T["slap"] + 0.4)


def woman_yaw(t):
    return (math.pi / 2 + math.pi * ease_in_out(t, 3.7, 4.3) - 2 * math.pi * spin(t)
            + 0.5 * ease_in_out(t, T["slap"] + 0.05, T["slap"] + 0.4))


def woman_root(t):
    return placed(woman_pos(t), woman_yaw(t))


def look(yaw, pos, target, limit):
    """Head turn (relative to the body) toward target, clamped."""
    a = facing(target - pos) - yaw
    a = (a + math.pi) % (2 * math.pi) - math.pi
    return max(-limit, min(limit, a))


# The routine: (8-count, count, foot, offset). Offsets are in the dancer's own
# frame at base height (figures face -Y: (0, -0.18) is a step forward);
# None is a travelling step that lands where the body is heading.
LEAD_BASIC = {1: ("L", (0, -0.18)), 2: ("R", (0, 0)), 3: ("L", (0, 0)),
              5: ("R", (0, 0.18)), 6: ("L", (0, 0)), 7: ("R", (0, 0))}
FOLLOW_BASIC = {1: ("R", (0, 0.18)), 2: ("L", (0, 0)), 3: ("R", (0, 0)),
                5: ("L", (0, -0.18)), 6: ("R", (0, 0)), 7: ("L", (0, 0))}
SIX = (1, 2, 3, 5, 6, 7)
ROUTINE = {
    "man": ([(0, n, *LEAD_BASIC[n]) for n in SIX]                                   # basic
            + [(1, 1, "L", (0, -0.18)), (1, 2, "R", (0, 0)), (1, 3, "L", None),     # cross-body lead
               (1, 5, "R", None), (1, 6, "L", None), (1, 7, "R", None)]
            + [(2, n, *LEAD_BASIC[n]) for n in SIX]                                 # basic, her turn
            + [(3, n, *LEAD_BASIC[n]) for n in (1, 2, 3)]),                         # basic...
    "woman": ([(0, n, *FOLLOW_BASIC[n]) for n in SIX]
              + [(1, 1, "R", (0, 0.18)), (1, 2, "L", (0, 0)), (1, 3, "R", None),
                 (1, 5, "L", None), (1, 6, "R", None), (1, 7, "L", None)]
              + [(2, n, *FOLLOW_BASIC[n]) for n in (1, 2, 3)]                       # then the spin
              + [(3, n, *FOLLOW_BASIC[n]) for n in (1, 2, 3)]),
}


def dance_steps(feet, root, k, routine):
    """Add the routine to a Footwork; return hip keys (time, (weight side, forward)) for Cuban motion."""
    keys = [(0.0, Vector((0, 0, 0)))]
    for bar, n, side, offset in routine:
        tc = count(bar, n)
        start, end = tc - 0.13, tc + 0.03
        if offset is None:             # travelling: a longer swing
            start = tc - 0.22
            local = (root(end).inverted() @ root(end + 0.15)).translation
            local.z = 0
            fwd = 0.0
        else:
            local = Vector((offset[0], offset[1], 0)) * k
            fwd = offset[1]
        feet.add(side, start, end, 0.035, offset=local)
        keys += [(start, keys[-1][1]), (end, Vector((1 if side == "L" else -1, fwd, 0)))]
    return keys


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

    # Footwork: the salsa routine until the blonde lands.
    man_feet = Footwork(man_root, man.stance(0.11, 0.12), pivot=True)
    woman_feet = Footwork(woman_root, woman.stance(0.08, 0.1), pivot=True)
    kit.hips = {"man": dance_steps(man_feet, man_root, man.k, ROUTINE["man"]),
                "woman": dance_steps(woman_feet, woman_root, woman.k, ROUTINE["woman"])}
    woman_feet.add("R", 6.12, 6.92, 0.0, follow=True, offset=(0.08 * woman.k, 0, 0))   # her right turn,
    woman_feet.add("L", 6.12, 6.45, 0.04, follow=True)                                  # spinning on the
    woman_feet.add("L", 6.47, 6.92, 0.03, follow=True)                                  # ball of her right foot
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
    d = dancing(t)
    ts = T["slap"]
    hit = 0.0 if t < ts else (1 - math.exp(-(t - ts) / 0.03))
    recover = ease_in_out(t, ts + 0.25, ts + 0.9)
    land = ease_in_out(t, T["land"], T["land"] + 0.2)

    # Cuban motion: hips settle out over whichever foot has the weight
    twirling = ease_in_out(t, 6.0, 6.2) - ease_in_out(t, 6.85, 7.05)
    mw = keyed(t, kit.hips["man"]) * d
    ww = keyed(t, kit.hips["woman"]) * (d * (1 - twirling))

    # --- bodies first (hands depend on where the others are) ---
    man_p = Pose(
        man_root(t), kit.feet["man"].feet(t),
        hip_drop=0.03 + 0.025 * d + 0.04 * hit * (1 - recover),
        hip_shift=(0.035 * mw.x, 0.45 * mw.y, 0),
        hips_rot=(0, -0.08 * mw.x, 0.1 * mw.x),
        spine=(0.06 + 0.05 * d + 0.08 * land - 0.1 * hit,
               0.06 * mw.x + 0.1 * hit * (1 - recover),
               -0.08 * mw.x - 0.4 * land - 0.25 * hit + 0.15 * recover),
        head=(0.16 + 0.12 * land - 0.15 * hit,
              0.25 * hit * (1 - recover),
              look(man_yaw(t), man_pos(t), woman_pos(t), 0.6) * d
              - 0.55 * ease_in_out(t, T["land"], T["land"] + 0.18) - 0.75 * hit + 0.4 * recover),
        mouth=0.5 * hit,
    )
    twirl = spin(t)
    turning = 6.15 < t < 6.9
    u = (t - 6.15) / 0.75
    spot = max(-1.1, min(1.1, 2 * math.pi * (smooth(u) - smooth((u - 0.55) / 0.3)))) if turning else 0.0
    woman_p = Pose(
        woman_root(t), kit.feet["woman"].feet(t),
        hip_drop=0.02 + 0.035 * d + 0.03 * (ease_in_out(t, 3.0, 3.3) - ease_in_out(t, 4.3, 4.6)),
        hip_shift=(0.045 * ww.x, 0.45 * ww.y, 0),
        hips_rot=(0, -0.12 * ww.x, 0.16 * ww.x),
        spine=(-0.03 - 0.06 * hit, 0.09 * ww.x, -0.12 * ww.x),
        head=(-0.14 * d - 0.12 * hit, -0.05 * ww.x,
              look(woman_yaw(t), woman_pos(t), man_pos(t), 0.6) * d * (1 - twirling) + spot
              + 0.4 * land - 0.25 * recover),
        skirt_flare=(math.sin(math.pi * twirl) if turning else 0.0) + 0.1 * abs(ww.x),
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
    def relaxed(fig, torso, side):
        sx = 1 if side == "L" else -1
        return fig.shoulder(torso, side) + torso.to_3x3() @ (Vector((sx * 0.07, -0.03, -0.55)) * fig.k)

    # His left hand holds her right: out to the side in closed hold, low as he
    # leads her across, raised above her head for her turn.
    low = ease_in_out(t, 2.85, 3.35) - ease_in_out(t, 4.2, 4.6)
    lift = ease_in_out(t, 5.75, 6.12) - ease_in_out(t, 6.85, 7.15)
    m_left = m3 @ Vector((1, 0, 0))
    m_left.z = 0
    m_left.normalize()
    joined = ((man.shoulder(m_torso, "L") + woman.shoulder(w_torso, "R")) / 2
              + Vector((0, 0, -0.1 - 0.2 * low)) + m_left * (0.22 * (1 - low)))
    to_man = man_pos(t) - woman_pos(t)
    to_man.z = 0
    above_her = woman_pos(t) + to_man.normalized() * 0.06 + Vector((0, 0, 1.64))
    held = joined.lerp(above_her, lift)

    # His right hand on her back, her left on his shoulder; both let go to style
    # during the cross-body lead and the turn.
    closed = (1 - ease_in_out(t, 3.5, 3.75) + ease_in_out(t, 4.45, 4.69)
              - ease_in_out(t, 5.7, 5.95) + ease_in_out(t, 6.95, 7.19))
    her_back = w_torso @ (Vector((0.17, 0.03, 0.3)) * woman.k)      # his hand wraps her shoulder blade
    his_shoulder = m_torso @ (Vector((-0.19, -0.03, 0.47)) * man.k)
    his_styling = m_torso @ (Vector((-0.5, -0.12, 0.28)) * man.k)
    her_styling = keyed(t, [(5.0, w_torso @ (Vector((0.6, -0.1, 0.55)) * woman.k)),     # arm out
                            (5.3, w_torso @ (Vector((0.1, -0.25, 0.32)) * woman.k))])   # tucked to spin
    hold = 1 - ease_in_out(t, T["land"] + 0.02, T["land"] + 0.25)

    m_cheek_hand = man.face_point(m_head, x=0.11, y=0.06, z=0.08)
    man_hands = {
        "L": keyed(t, [(T["land"], lambda: held), (T["land"] + 0.25, lambda: relaxed(man, m_torso, "L")),
                       (ts + 0.05, lambda: relaxed(man, m_torso, "L")), (ts + 0.3, lambda: m_cheek_hand)]),
        "R": relaxed(man, m_torso, "R").lerp(his_styling.lerp(her_back, closed), hold),
    }
    man_poles = {
        "L": man.shoulder(m_torso, "L") + m3 @ Vector((0.4, 0.1, -0.3)),
        "R": man.shoulder(m_torso, "R") + m3 @ Vector((-0.4, 0.0, -0.25)),
    }

    mouth_l = woman.face_point(w_head, x=0.035, y=-0.05, z=0.05)
    mouth_r = woman.face_point(w_head, x=-0.035, y=-0.05, z=0.05)
    woman_hands = {
        "R": keyed(t, [(T["land"], lambda: held), (ts + 0.05, lambda: relaxed(woman, w_torso, "R")),
                       (ts + 0.3, lambda: mouth_r)]),
        "L": keyed(t, [(T["land"], lambda: her_styling.lerp(his_shoulder, closed)),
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
    couple = Vector((-0.49, 0.05, PH + 1.08)).lerp(Vector((-0.09, 0.05, PH + 1.08)), ease_in_out(t, 2.9, 4.7))
    end_target = Vector((-0.25, -0.12, PH + 1.15))
    target = couple.lerp(end_target, ease_in_out(t, 7.4, 8.4))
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
