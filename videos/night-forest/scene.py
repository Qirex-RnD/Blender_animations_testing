"""Night Forest: a foggy walk down a forest path to a torii gate, PS1 style.

The camera walks along a winding dirt path between low-poly pines, past
flickering stone lanterns and drifting fireflies, and stops in front of a red
torii gate with a small shrine glowing beyond it.
"""

import math

from mathutils import Matrix, Vector

SETTINGS = {
    "title": "Night Forest",
    "seconds": 10,
    "fps": 24,
    "resolution": (216, 384),   # internal PS1-like resolution, 9:16 vertical
    "upscale": 5,               # 216x384 -> 1080x1920 with hard pixels
    "seed": 7,
}

WALK = 16.0          # metres the camera walks
TORII_Y = 24.0
SHRINE_Y = 32.0
LANTERN_YS = (19.5, 21.5)


def path_x(y):
    return 1.4 * math.sin(y * 0.11) + 0.5 * math.sin(y * 0.27 + 1.0)


def path_dir(y):
    return math.atan2(path_x(y + 0.5) - path_x(y - 0.5), 1.0)


def ground(x, y):
    d = abs(x - path_x(y))
    hills = 0.45 * math.sin(x * 0.31 + 0.5) * math.cos(y * 0.19) + 0.22 * math.sin(x * 0.83 + y * 0.57)
    return hills * min(1.0, max(d - 1.2, 0) / 4) + 0.012 * max(d - 4, 0) ** 2


def frame_at(x, y, angle=0.0):
    """Matrix placing local geometry at (x, y) on the ground, turned by angle."""
    return Matrix.Translation((x, y, ground(x, y))) @ Matrix.Rotation(angle, 4, "Z")


def pine(b, x, y, height, turn, bark, needles):
    z = ground(x, y)
    trunk = height * 0.32
    b.cylinder(radius=0.09 + height * 0.012, depth=trunk, segments=5,
               location=(x, y, z + trunk / 2), rotation=(0, 0, turn), material=bark, uv_scale=(2, 2))
    base = trunk * 0.7
    tiers = 3
    for i in range(tiers):
        r = height * (0.27 - i * 0.06)
        h = height * (0.42 - i * 0.07)
        b.cone(radius=r, depth=h, segments=7, location=(x, y, z + base + h / 2),
               rotation=(0, 0, turn + i * 0.7), material=needles, uv_scale=(3, 2))
        base += h * 0.55


def torii(b, frame, red, black):
    for side in (-1, 1):
        b.cylinder(radius=0.2, depth=4.3, segments=8, location=(side * 1.7, 0, 2.15),
                   material=red, frame=frame, uv_scale=(2, 3))
        b.cylinder(radius=0.27, depth=0.45, segments=8, location=(side * 1.7, 0, 0.22),
                   material=black, frame=frame)
    b.box(size=(4.6, 0.24, 0.32), location=(0, 0, 3.3), material=red, frame=frame, uv_scale=(4, 1))
    b.box(size=(0.26, 0.2, 0.62), location=(0, 0, 3.75), material=black, frame=frame)
    b.box(size=(4.9, 0.36, 0.26), location=(0, 0, 4.15), material=red, frame=frame, uv_scale=(4, 1))
    b.box(size=(3.6, 0.5, 0.26), location=(0, 0, 4.42), material=black, frame=frame)
    for side in (-1, 1):
        b.box(size=(1.5, 0.5, 0.26), location=(side * 2.45, 0, 4.5), rotation=(0, -side * 0.13, 0),
              material=black, frame=frame)


def stone_lantern(b, frame, stone, glow):
    b.box(size=(0.6, 0.6, 0.22), location=(0, 0, 0.11), material=stone, frame=frame)
    b.cylinder(radius=0.13, depth=0.75, segments=6, location=(0, 0, 0.6), material=stone, frame=frame)
    b.box(size=(0.55, 0.55, 0.12), location=(0, 0, 1.03), material=stone, frame=frame)
    b.box(size=(0.34, 0.34, 0.32), location=(0, 0, 1.25), material=glow, frame=frame)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(size=(0.07, 0.07, 0.34), location=(sx * 0.18, sy * 0.18, 1.25), material=stone, frame=frame)
    b.cone(radius=0.52, depth=0.32, segments=4, location=(0, 0, 1.57), rotation=(0, 0, math.pi / 4),
           material=stone, frame=frame)
    b.ico(radius=0.08, subdivisions=0, location=(0, 0, 1.76), material=stone, frame=frame)


def shrine(b, frame, stone, wood, black, paper):
    b.box(size=(2.4, 2.0, 0.4), location=(0, 0, 0.2), material=stone, frame=frame, uv_scale=(2, 1))
    b.box(size=(1.6, 1.3, 1.3), location=(0, 0, 1.05), material=wood, frame=frame, uv_scale=(2, 2))
    b.box(size=(0.9, 0.05, 0.9), location=(0, -0.66, 1.05), material=paper, frame=frame)
    for side in (-1, 1):
        b.box(size=(1.15, 2.0, 0.1), location=(side * 0.52, 0, 2.0), rotation=(0, side * 0.62, 0),
              material=black, frame=frame, uv_scale=(1, 2))
    b.box(size=(0.12, 2.05, 0.14), location=(0, 0, 2.36), material=black, frame=frame)


def build(kit):
    fog = "#33415a"
    kit.fog(fog, start=4.0, end=30.0)
    kit.sky(top="#070b18")
    kit.ambient("#3a4766", 1.0)
    moon_dir = Vector((0.16, 1.0, 0.62)).normalized()
    kit.sun(-moon_dir, "#b8c8ff", 0.9, name="Moonlight")

    grass = kit.texture("grass", ["#14281a", "#21402a", "#2f5634", "#3f6b3e"], "noise")
    dirt = kit.texture("dirt", ["#2c2219", "#46372a", "#5e4b38", "#73604a"], "noise")
    bark = kit.texture("bark", ["#1f1610", "#33241a", "#4a3626"], "bark")
    needles = kit.texture("needles", ["#0c1d14", "#16301e", "#21432a", "#2e5634"], "fine")
    stone_t = kit.texture("stone", ["#3d4146", "#55595e", "#6e7378", "#878c90"], "noise")
    lacquer = kit.texture("lacquer", ["#7d1c14", "#a32a1b", "#bf3a24"], "grain")
    blackwood = kit.texture("blackwood", ["#0f0f10", "#1b1b1d", "#29292b"], "grain")
    planks = kit.texture("planks", ["#2e2117", "#45321f", "#5c4429"], "planks")

    m_grass = kit.material("Grass", texture=grass)
    m_dirt = kit.material("Dirt", texture=dirt)
    m_bark = kit.material("Bark", texture=bark)
    m_needles = kit.material("Needles", texture=needles)
    m_stone = kit.material("Stone", texture=stone_t)
    m_red = kit.material("Torii red", texture=lacquer)
    m_black = kit.material("Torii black", texture=blackwood)
    m_wood = kit.material("Shrine wood", texture=planks)
    m_glow = kit.material("Lantern glow", "#ffb860", emit=True)
    m_paper = kit.material("Shrine paper", "#ffcf8a", emit=True)
    m_fly = kit.material("Firefly", "#dcff7a", emit=True)
    m_moon = kit.material("Moon", "#e9eeff", emit=True, fog=False)
    m_star = kit.material("Star", "#b9c6ff", emit=True, fog=False)

    # Ground and path ---------------------------------------------------
    b = kit.builder("Ground")
    xs = [x * 1.5 for x in range(-20, 21)]
    ys = [y * 1.5 for y in range(-6, 45)]
    b.surface(xs, ys, ground, m_grass, uv_tile=2.5)
    pts = [(path_x(y * 0.75), y * 0.75, 0.04) for y in range(-10, 88)]
    b.ribbon(pts, 2.4, m_dirt, uv_tile=2.0)
    b.finish()

    # Forest --------------------------------------------------------------
    rng = kit.rng
    b = kit.builder("Forest")
    placed = []
    clearings = [(path_x(TORII_Y), TORII_Y, 3.5), (path_x(SHRINE_Y), SHRINE_Y, 4.0)]
    tries = 0
    while len(placed) < 230 and tries < 20000:
        tries += 1
        x, y = rng.uniform(-29, 29), rng.uniform(-8, 64)
        if abs(x - path_x(y)) < 2.3 + rng.random() * 1.5:
            continue
        if any((x - cx) ** 2 + (y - cy) ** 2 < r * r for cx, cy, r in clearings):
            continue
        if any((x - px) ** 2 + (y - py) ** 2 < 1.9 ** 2 for px, py in placed):
            continue
        placed.append((x, y))
        pine(b, x, y, rng.uniform(4.0, 8.0), rng.uniform(0, 6.3), m_bark, m_needles)
    for _ in range(45):
        y = rng.uniform(-6, 50)
        x = path_x(y) + rng.choice((-1, 1)) * rng.uniform(1.4, 9)
        r = rng.uniform(0.18, 0.6)
        b.ico(radius=r, subdivisions=1, location=(x, y, ground(x, y) + r * 0.3),
              scale=(1, rng.uniform(0.8, 1.3), rng.uniform(0.5, 0.9)),
              rotation=(0, 0, rng.uniform(0, 6.3)), material=m_stone, roughness=0.25)
    b.finish()

    # Torii, lanterns, shrine ----------------------------------------------
    b = kit.builder("Shrine area")
    torii(b, frame_at(path_x(TORII_Y), TORII_Y, -path_dir(TORII_Y)), m_red, m_black)
    kit.lanterns = []
    for i, ly in enumerate(LANTERN_YS):
        for side in (-1, 1):
            lx = path_x(ly) + side * 1.9
            stone_lantern(b, frame_at(lx, ly, -path_dir(ly)), m_stone, m_glow)
            kit.lanterns.append(kit.point_light((lx, ly, ground(lx, ly) + 1.25), "#ffa04a",
                                                1.3, radius=7.0, name=f"Lantern {i}{side}"))
    sx = path_x(SHRINE_Y)
    shrine(b, frame_at(sx, SHRINE_Y, -path_dir(SHRINE_Y)), m_stone, m_wood, m_black, m_paper)
    kit.point_light((sx, SHRINE_Y - 1.6, ground(sx, SHRINE_Y) + 1.2), "#ff8a3d", 1.4, radius=6.0,
                    name="Shrine light")
    b.finish()

    # Sky: moon and stars ---------------------------------------------------
    b = kit.builder("Sky")
    moon_pos = moon_dir * 140
    b.disc(radius=9, segments=14, location=moon_pos,
           rotation=(-moon_dir).to_track_quat("Z", "Y").to_euler(), material=m_moon)
    for _ in range(140):
        az = rng.uniform(-1.2, 1.2) + math.pi / 2
        el = rng.uniform(0.25, 1.3)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * 120
        b.ico(radius=rng.uniform(0.35, 0.7), subdivisions=0, location=d, material=m_star)
    sky = b.finish()
    sky["ps1_jitter"] = False

    # Fireflies (separate objects so they can drift) ------------------------
    kit.fireflies = []
    for i in range(28):
        y = rng.uniform(6, 30)
        x = path_x(y) + rng.uniform(-3.5, 3.5)
        fb = kit.builder(f"Firefly {i}")
        fb.ico(radius=0.045, subdivisions=0, material=m_fly)
        obj = fb.finish()
        home = Vector((x, y, ground(x, y) + rng.uniform(0.5, 2.4)))
        obj.location = home
        light = None
        if i < 4:
            light = kit.point_light(home, "#c8ff6a", 0.7, radius=2.5, name=f"Firefly light {i}")
        kit.fireflies.append((obj, light, home, rng.uniform(0, 6.3), rng.uniform(0.5, 1.1)))

    cam = kit.camera(lens=24)
    kit.cam = cam


def walk_distance(t, total):
    """Constant walking pace that eases to a stop over the last 40% of the shot."""
    u = min(max(t / total, 0), 1)
    k = 0.6
    v = 1 / (k + (1 - k) / 2)
    if u < k:
        return v * u
    s = (u - k) / (1 - k)
    return v * (k + (1 - k) * (s - s * s / 2))


def on_frame(kit, frame, t):
    total = kit.seconds
    dist = WALK * walk_distance(t, total)
    speed = WALK * (walk_distance(t + 0.05, total) - walk_distance(t - 0.05, total)) / 0.1
    y = dist
    x = path_x(y)
    bob = 0.035 * math.sin(dist / 0.7 * math.pi) * min(speed / 1.5, 1)
    cam = kit.cam
    cam.location = (x, y, ground(x, y) + 1.6 + bob)

    ahead = Vector((path_x(y + 7), y + 7, 1.45))
    gate = Vector((path_x(TORII_Y), TORII_Y, 2.3))
    u = min(max((t / total - 0.45) / 0.45, 0), 1)
    u = u * u * (3 - 2 * u)
    kit.look_at(cam, ahead.lerp(gate, u), roll=0.012 * math.sin(dist / 1.4 * math.pi))

    for i, lamp in enumerate(kit.lanterns):
        lamp.data.energy = 1.25 + 0.18 * math.sin(t * 11 + i * 1.7) + 0.1 * math.sin(t * 23 + i * 4.1)

    for obj, light, home, phase, speed_f in kit.fireflies:
        p = home + Vector((math.sin(t * 0.7 * speed_f + phase) * 0.7,
                           math.cos(t * 0.5 * speed_f + phase * 1.3) * 0.7,
                           math.sin(t * 1.1 * speed_f + phase * 0.7) * 0.3))
        obj.location = p
        if light is not None:
            light.location = p
            light.data.energy = 0.5 + 0.35 * math.sin(t * 3 + phase)
