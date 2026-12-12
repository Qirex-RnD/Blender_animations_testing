"""PS1-style scene toolkit for Blender (written for Blender 4.5 LTS).

A scene script builds its world with the helpers on ``Kit``. Then every frame,
before Cycles renders, ``Kit`` reproduces the original PlayStation's quirks:

* vertex lighting (Gouraud shading) and per-vertex depth fog, worked out here
  in Python instead of by Blender's lights
* vertices snapped to the screen's pixel grid, for the familiar polygon wobble
* affine texture mapping (no perspective correction), so textures swim
* low resolution, no anti-aliasing, nearest-neighbour textures
* 15-bit colour with the PS1's own 4x4 ordered-dither table

Because every surface is an unlit emission shader, Cycles needs only one sample
per pixel and no light bounces, so frames render quickly on a CPU-only machine.
"""

import contextlib
import math
import os
import random
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

# The PS1 GPU added this table to 8-bit colours before cutting them to 5 bits.
PS1_DITHER = np.array(
    [[-4, 0, -3, 1],
     [2, -2, 3, -1],
     [-3, 1, -4, 0],
     [3, -1, 2, -2]],
    dtype=np.int32,
)

NEAR = 0.05  # vertices closer than this to the camera plane are left alone


def color(c):
    """sRGB colour as '#rrggbb' or (r, g, b) in 0-1, returned as linear RGB."""
    if isinstance(c, str):
        h = c.lstrip("#")
        c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3])


def _srgb_tuple(c):
    if isinstance(c, str):
        h = c.lstrip("#")
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(c[:3])


def _socket(sockets, name, kind):
    for s in sockets:
        if s.name == name and s.type == kind:
            return s
    raise KeyError(f"{name} ({kind})")


def _tile_noise(rng, size, cells_x, cells_y):
    """Smooth value noise that tiles seamlessly, shape (size, size), 0-1."""
    grid = rng.random((cells_y, cells_x))
    xs = np.arange(size) * cells_x / size
    ys = np.arange(size) * cells_y / size
    x0 = np.floor(xs).astype(int)
    y0 = np.floor(ys).astype(int)
    fx = xs - x0
    fy = ys - y0
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    x1 = (x0 + 1) % cells_x
    y1 = (y0 + 1) % cells_y
    top = grid[y0][:, x0] * (1 - fx) + grid[y0][:, x1] * fx
    bot = grid[y1][:, x0] * (1 - fx) + grid[y1][:, x1] * fx
    return top * (1 - fy[:, None]) + bot * fy[:, None]


@contextlib.contextmanager
def _quiet_stdout():
    """Hide Blender's per-frame render log (errors still go to stderr)."""
    sys.stdout.flush()
    saved = os.dup(1)
    null = os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 1)
    try:
        yield
    finally:
        sys.stdout.flush()
        os.dup2(saved, 1)
        os.close(saved)
        os.close(null)


class MeshBuilder:
    """Collects primitives into one mesh object (fast to process each frame)."""

    def __init__(self, kit, name):
        self.kit = kit
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.materials = []

    # -- internals -------------------------------------------------------
    def _slot(self, material):
        if material is None:
            material = self.kit.default_material()
        if material not in self.materials:
            self.materials.append(material)
        return self.materials.index(material)

    @staticmethod
    def _matrix(location, rotation, scale, frame):
        m = Matrix.LocRotScale(Vector(location), Euler(rotation), Vector(scale))
        return frame @ m if frame is not None else m

    def _finish_new(self, verts, material, smooth, uv_scale):
        faces = {f for v in verts for f in v.link_faces}
        slot = self._slot(material)
        su, sv = (uv_scale, uv_scale) if isinstance(uv_scale, (int, float)) else uv_scale
        for f in faces:
            f.material_index = slot
            f.smooth = smooth
            if su != 1 or sv != 1:
                for loop in f.loops:
                    u, v = loop[self.uv].uv
                    loop[self.uv].uv = (u * su, v * sv)
        return faces

    # -- primitives ------------------------------------------------------
    def box(self, size=(1, 1, 1), location=(0, 0, 0), rotation=(0, 0, 0), material=None,
            uv_scale=1, smooth=False, frame=None):
        """Box of the given full size, centred on location."""
        m = self._matrix(location, rotation, size, frame)
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m, calc_uvs=True)
        self._finish_new(res["verts"], material, smooth, uv_scale)

    def cylinder(self, radius=0.5, depth=1.0, segments=6, location=(0, 0, 0), rotation=(0, 0, 0),
                 material=None, radius_top=None, caps=True, uv_scale=1, smooth=False, frame=None,
                 scale=(1, 1, 1)):
        """Cylinder (or truncated cone) standing on the Z axis, centred on location.

        radius is the bottom radius; radius_top the top one (defaults to radius).
        """
        m = self._matrix(location, rotation, scale, frame)
        res = bmesh.ops.create_cone(
            self.bm, cap_ends=caps, cap_tris=False, segments=segments,
            radius1=radius, radius2=radius if radius_top is None else radius_top,
            depth=depth, matrix=m, calc_uvs=True)
        self._finish_new(res["verts"], material, smooth, uv_scale)

    def cone(self, radius=0.5, depth=1.0, segments=6, **kw):
        """Cone with its tip pointing up (+Z), centred on location."""
        self.cylinder(radius=radius, depth=depth, segments=segments, radius_top=0.0, **kw)

    def ico(self, radius=0.5, subdivisions=1, location=(0, 0, 0), rotation=(0, 0, 0),
            scale=(1, 1, 1), material=None, roughness=0.0, uv_scale=1, smooth=False, frame=None):
        """Icosphere; roughness > 0 pushes vertices in and out for rocks."""
        m = self._matrix(location, rotation, scale, frame)
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=subdivisions, radius=radius,
                                         matrix=Matrix.Identity(4), calc_uvs=True)
        rng = self.kit.rng
        for v in res["verts"]:
            if roughness:
                v.co *= 1 + rng.uniform(-roughness, roughness)
            v.co = m @ v.co
        self._finish_new(res["verts"], material, smooth, uv_scale)

    def disc(self, radius=1.0, segments=12, location=(0, 0, 0), rotation=(0, 0, 0),
             material=None, frame=None):
        """Flat filled circle in the local XY plane (faces +Z)."""
        m = self._matrix(location, rotation, (1, 1, 1), frame)
        verts = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            verts.append(self.bm.verts.new(m @ Vector((math.cos(a) * radius, math.sin(a) * radius, 0))))
        face = self.bm.faces.new(verts)
        for loop, i in zip(face.loops, range(segments)):
            a = 2 * math.pi * i / segments
            loop[self.uv].uv = (0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a))
        self._finish_new(verts, material, False, 1)

    def surface(self, xs, ys, height, material=None, uv_tile=2.0, smooth=True):
        """Height-field grid. xs, ys are lists of coordinates; height(x, y) -> z.

        UVs are world-space, repeating every ``uv_tile`` metres.
        """
        grid = [[self.bm.verts.new((x, y, height(x, y))) for x in xs] for y in ys]
        new = []
        for j in range(len(ys) - 1):
            for i in range(len(xs) - 1):
                quad = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
                f = self.bm.faces.new(quad)
                for loop in f.loops:
                    co = loop.vert.co
                    loop[self.uv].uv = (co.x / uv_tile, co.y / uv_tile)
                new.append(f)
        slot = self._slot(material)
        for f in new:
            f.material_index = slot
            f.smooth = smooth

    def ribbon(self, points, width, material=None, uv_tile=2.0, segments=2, smooth=True):
        """Flat strip following a list of (x, y, z) centre points (paths, roads, rivers)."""
        rows = []
        for k, p in enumerate(points):
            a = Vector(points[max(k - 1, 0)])
            b = Vector(points[min(k + 1, len(points) - 1)])
            t = (b - a)
            t.z = 0
            t.normalize()
            side = Vector((t.y, -t.x, 0))
            row = []
            for s in range(segments + 1):
                off = (s / segments - 0.5) * width
                row.append(self.bm.verts.new(Vector(p) + side * off))
            rows.append(row)
        dist = [0.0]
        for k in range(1, len(points)):
            dist.append(dist[-1] + (Vector(points[k]) - Vector(points[k - 1])).length)
        new = []
        for k in range(len(rows) - 1):
            for s in range(segments):
                f = self.bm.faces.new((rows[k][s], rows[k][s + 1], rows[k + 1][s + 1], rows[k + 1][s]))
                for loop, (kk, ss) in zip(f.loops, ((k, s), (k, s + 1), (k + 1, s + 1), (k + 1, s))):
                    loop[self.uv].uv = (ss / segments * width / uv_tile, dist[kk] / uv_tile)
                new.append(f)
        slot = self._slot(material)
        for f in new:
            f.material_index = slot
            f.smooth = smooth

    def prism(self, outline, depth, location=(0, 0, 0), rotation=(0, 0, 0), material=None,
              side_material=None, frame=None, uv_tile=0.25):
        """Extrude a flat 2-D outline [(x, z), ...] by depth along Y.

        Good for guitar bodies, signs and cut-out shapes. The outline may be
        concave. Front and back faces get UVs spanning the outline's bounds.
        """
        m = self._matrix(location, rotation, (1, 1, 1), frame)
        xs = [p[0] for p in outline]
        zs = [p[1] for p in outline]
        x0, z0 = min(xs), min(zs)
        w, h = max(max(xs) - x0, 1e-6), max(max(zs) - z0, 1e-6)
        front = [self.bm.verts.new(m @ Vector((x, -depth / 2, z))) for x, z in outline]
        back = [self.bm.verts.new(m @ Vector((x, depth / 2, z))) for x, z in outline]
        caps = [self.bm.faces.new(front), self.bm.faces.new(list(reversed(back)))]
        for f in caps:
            for loop in f.loops:
                i = (front.index(loop.vert) if loop.vert in front else back.index(loop.vert))
                loop[self.uv].uv = ((outline[i][0] - x0) / w, (outline[i][1] - z0) / h)
        sides = []
        dist = 0.0
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            seg = (Vector(outline[j]) - Vector(outline[i])).length
            f = self.bm.faces.new((front[i], front[j], back[j], back[i]))
            for loop, uv in zip(f.loops, ((dist, 0), (dist + seg, 0), (dist + seg, 1), (dist, 1))):
                loop[self.uv].uv = (uv[0] / uv_tile, uv[1] * depth / uv_tile)
            dist += seg
            sides.append(f)
        bmesh.ops.recalc_face_normals(self.bm, faces=caps + sides)
        cap_slot = self._slot(material)
        side_slot = self._slot(side_material or material)
        for f in caps:
            f.material_index = cap_slot
            f.smooth = False
        for f in sides:
            f.material_index = side_slot
            f.smooth = False

    def beam(self, start, end, width=0.03, thickness=None, material=None, frame=None, uv_scale=1):
        """Square-section bar from start to end: straps, wires, rails, planks."""
        a, b = Vector(start), Vector(end)
        d = b - a
        length = max(d.length, 1e-6)
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        m = Matrix.Translation((a + b) / 2) @ rot @ Matrix.Diagonal(
            (width, thickness or width, length, 1.0))
        if frame is not None:
            m = frame @ m
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m, calc_uvs=True)
        self._finish_new(res["verts"], material, False, uv_scale)

    def finish(self):
        """Turn what was built into a scene object and return it."""
        mesh = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in self.materials:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


class Kit:
    """Builds and renders a PS1-looking scene. See videos/*/scene.py for use."""

    def __init__(self, settings):
        self.settings = settings
        self.resolution = tuple(settings.get("resolution", (216, 384)))
        self.fps = int(settings.get("fps", 24))
        self.seconds = float(settings.get("seconds", 10))
        self.frame_count = int(round(self.fps * self.seconds))
        self.rng = random.Random(settings.get("seed", 1))
        self.np_rng = np.random.default_rng(settings.get("seed", 1))

        self.jitter = settings.get("jitter", True)        # snap vertices to pixels
        self.affine = settings.get("affine", True)        # affine texture warping
        self.dither = settings.get("dither", True)        # PS1 ordered dither
        self.color_bits = int(settings.get("color_bits", 5))
        self.jitter_px = float(settings.get("jitter_px", 1.0))

        self.fog_color = color("#000000")
        self.fog_start, self.fog_end = 1e6, 2e6
        self.sky_top = None
        self.ambient_color = np.array(color("#404040"))

        self._materials = []
        self._default_mat = None
        self._cache = {}
        self.scene = bpy.context.scene
        self._clear()

    # ------------------------------------------------------------------ setup
    def _clear(self):
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
                     bpy.data.cameras, bpy.data.images, bpy.data.worlds):
            for block in list(coll):
                coll.remove(block)

    def fog(self, fog_color, start, end):
        """Depth-cue fog, as PS1 games did it: blend to fog_color from start to end metres."""
        self.fog_color = color(fog_color)
        self.fog_start, self.fog_end = float(start), float(max(end, start + 1e-3))

    def sky(self, top, horizon=None):
        """Background gradient; the horizon colour defaults to the fog colour."""
        self.sky_top = color(top)
        if horizon is not None:
            self.fog_color = color(horizon)

    def ambient(self, ambient_color, strength=1.0):
        """Light that reaches every surface from every side."""
        self.ambient_color = np.array(color(ambient_color)) * strength

    def sun(self, direction, light_color="#ffffff", strength=1.0, name="Sun"):
        """Directional light. direction points from the light into the scene."""
        data = bpy.data.lights.new(name, "SUN")
        data.color = color(light_color)
        data.energy = strength
        obj = bpy.data.objects.new(name, data)
        obj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
        obj.hide_render = True
        self.scene.collection.objects.link(obj)
        return obj

    def point_light(self, location, light_color="#ffffff", strength=1.0, radius=5.0, name="Light"):
        """Point light that fades to nothing at ``radius`` metres. Animate .data.energy to flicker."""
        data = bpy.data.lights.new(name, "POINT")
        data.color = color(light_color)
        data.energy = strength
        obj = bpy.data.objects.new(name, data)
        obj.location = location
        obj["ps1_radius"] = float(radius)
        obj.hide_render = True
        self.scene.collection.objects.link(obj)
        return obj

    def camera(self, lens=24.0, name="Camera"):
        data = bpy.data.cameras.new(name)
        data.lens = lens
        data.sensor_fit = "AUTO"
        data.clip_start = 0.05
        data.clip_end = 1000
        obj = bpy.data.objects.new(name, data)
        self.scene.collection.objects.link(obj)
        self.scene.camera = obj
        return obj

    @staticmethod
    def look_at(obj, target, roll=0.0):
        """Point an object's -Z axis (a camera's view) at target."""
        d = Vector(target) - obj.location
        q = d.to_track_quat("-Z", "Y")
        if roll:
            q = q @ Euler((0, 0, roll)).to_quaternion()
        obj.rotation_euler = q.to_euler()

    def builder(self, name):
        return MeshBuilder(self, name)

    # ------------------------------------------------------------- textures
    def texture(self, name, colors, pattern="noise", size=32, seed=None, levels=8):
        """Small palette texture, like the PS1's 4-bit CLUT textures.

        colors: 2+ sRGB colours, darkest to lightest. pattern: noise, fine,
        bark, planks, bricks, grain, radial (bright centre, like a sunburst),
        checker or plain.
        """
        rng = np.random.default_rng(self.rng.randrange(1 << 30) if seed is None else seed)
        s = size
        if pattern == "noise":
            v = (0.5 * _tile_noise(rng, s, 4, 4) + 0.3 * _tile_noise(rng, s, 8, 8)
                 + 0.2 * _tile_noise(rng, s, 16, 16))
        elif pattern == "fine":
            v = 0.4 * _tile_noise(rng, s, 8, 8) + 0.6 * rng.random((s, s))
        elif pattern == "bark":
            v = 0.7 * _tile_noise(rng, s, 12, 2) + 0.3 * rng.random((s, s))
        elif pattern == "grain":
            v = 0.7 * _tile_noise(rng, s, 2, 12) + 0.3 * _tile_noise(rng, s, 4, 32)
        elif pattern == "planks":
            v = 0.6 * _tile_noise(rng, s, 2, 16) + 0.3 * rng.random((s, s))
            v[(np.arange(s) % max(s // 4, 1)) == 0, :] *= 0.35
        elif pattern == "bricks":
            v = 0.5 + 0.3 * _tile_noise(rng, s, 8, 8) + 0.2 * rng.random((s, s))
            rows = s // 4
            y = np.arange(s)[:, None]
            x = np.arange(s)[None, :]
            mortar = (y % rows == 0) | (((x + (y // rows % 2) * rows) % (rows * 2)) == 0)
            v = np.where(mortar, 0.08, v)
        elif pattern == "radial":
            y, x = np.mgrid[0:s, 0:s] + 0.5
            r = np.hypot(x - s / 2, y - s / 2) / (s / 2)
            v = 1 - np.clip(r, 0, 1) ** 1.6 + 0.08 * rng.random((s, s))
        elif pattern == "checker":
            q = max(s // 8, 1)
            v = (((np.arange(s)[:, None] // q) + (np.arange(s)[None, :] // q)) % 2) * 0.8 + 0.1
        else:
            v = np.full((s, s), 0.5)
        v = (v - v.min()) / max(v.max() - v.min(), 1e-6)
        v = np.floor(v * levels).clip(0, levels - 1) / max(levels - 1, 1)
        pal = np.array([_srgb_tuple(c) for c in colors])
        pos = v * (len(pal) - 1)
        i0 = np.floor(pos).astype(int).clip(0, len(pal) - 2) if len(pal) > 1 else np.zeros_like(pos, int)
        f = (pos - i0)[..., None]
        rgb = pal[i0] * (1 - f) + pal[np.minimum(i0 + 1, len(pal) - 1)] * f
        rgba = np.concatenate([rgb, np.ones((s, s, 1))], axis=2).astype(np.float32)
        img = bpy.data.images.new(name, s, s, alpha=False)
        img.pixels.foreach_set(rgba.ravel())
        img.pack()
        return img

    # ------------------------------------------------------------ materials
    def material(self, name, base_color="#ffffff", texture=None, emit=False, fog=True, strength=1.0):
        """PS1 surface: texture x colour x vertex light, then fog.

        emit=True ignores lighting (lamps, windows, the moon). fog=False keeps
        a surface clear of fog (sky objects).
        """
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nodes, links = nt.nodes, nt.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        out.location = (800, 0)
        em = nodes.new("ShaderNodeEmission")
        em.location = (600, 0)
        em.inputs["Strength"].default_value = strength
        links.new(em.outputs["Emission"], out.inputs["Surface"])

        rgb = nodes.new("ShaderNodeRGB")
        rgb.location = (-400, 200)
        rgb.outputs[0].default_value = (*color(base_color), 1.0)
        cur = rgb.outputs[0]

        def multiply(a, b, x):
            n = nodes.new("ShaderNodeVectorMath")
            n.operation = "MULTIPLY"
            n.location = (x, 0)
            links.new(a, n.inputs[0])
            links.new(b, n.inputs[1])
            return n.outputs[0]

        if texture is not None:
            uvw = nodes.new("ShaderNodeAttribute")
            uvw.attribute_type = "GEOMETRY"
            uvw.attribute_name = "ps1_uvw"
            uvw.location = (-800, -100)
            sep = nodes.new("ShaderNodeSeparateXYZ")
            sep.location = (-600, -100)
            links.new(uvw.outputs["Vector"], sep.inputs[0])
            comb = nodes.new("ShaderNodeCombineXYZ")
            comb.location = (-300, -100)
            for axis, socket in (("X", 0), ("Y", 1)):
                div = nodes.new("ShaderNodeMath")
                div.operation = "DIVIDE"
                div.location = (-450, -60 - socket * 120)
                links.new(sep.outputs[axis], div.inputs[0])
                links.new(sep.outputs["Z"], div.inputs[1])
                links.new(div.outputs[0], comb.inputs[socket])
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = texture
            tex.interpolation = "Closest"
            tex.extension = "REPEAT"
            tex.location = (-150, -100)
            links.new(comb.outputs[0], tex.inputs["Vector"])
            cur = multiply(cur, tex.outputs["Color"], 100)

        if not emit:
            light = nodes.new("ShaderNodeAttribute")
            light.attribute_type = "GEOMETRY"
            light.attribute_name = "ps1_light"
            light.location = (100, -250)
            cur = multiply(cur, light.outputs["Color"], 300)

        if fog:
            fac = nodes.new("ShaderNodeAttribute")
            fac.attribute_type = "GEOMETRY"
            fac.attribute_name = "ps1_fog"
            fac.location = (250, -300)
            mix = nodes.new("ShaderNodeMix")
            mix.name = "ps1_fogmix"
            mix.data_type = "RGBA"
            mix.blend_type = "MIX"
            mix.location = (450, 0)
            links.new(fac.outputs["Fac"], _socket(mix.inputs, "Factor", "VALUE"))
            links.new(cur, _socket(mix.inputs, "A", "RGBA"))
            cur = _socket(mix.outputs, "Result", "RGBA")

        links.new(cur, em.inputs["Color"])
        self._materials.append(m)
        return m

    def default_material(self):
        if self._default_mat is None:
            self._default_mat = self.material("PS1 Default", "#9a9a9a")
        return self._default_mat

    # ------------------------------------------------------- render set-up
    def _setup_render(self):
        sc = self.scene
        r = sc.render
        r.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = 1
        sc.cycles.use_adaptive_sampling = False
        sc.cycles.use_denoising = False
        sc.cycles.max_bounces = 0
        sc.cycles.diffuse_bounces = 0
        sc.cycles.glossy_bounces = 0
        sc.cycles.transmission_bounces = 0
        sc.cycles.volume_bounces = 0
        sc.cycles.transparent_max_bounces = 0
        sc.cycles.caustics_reflective = False
        sc.cycles.caustics_refractive = False
        sc.cycles.filter_width = 0.01           # no anti-aliasing
        sc.cycles.pixel_filter_type = "BOX"
        sc.cycles.seed = 0
        r.use_persistent_data = True
        r.resolution_x, r.resolution_y = self.resolution
        r.resolution_percentage = 100
        r.pixel_aspect_x = r.pixel_aspect_y = 1
        r.fps = self.fps
        r.film_transparent = False
        r.dither_intensity = 0.0
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGB"
        r.image_settings.color_depth = "8"
        r.image_settings.compression = 15
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = 0
        sc.view_settings.gamma = 1
        sc.frame_start = 1
        sc.frame_end = self.frame_count

        world = bpy.data.worlds.new("PS1 Sky")
        sc.world = world
        world.use_nodes = True
        nodes, links = world.node_tree.nodes, world.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputWorld")
        bg = nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = 1.0
        links.new(bg.outputs[0], out.inputs["Surface"])
        if self.sky_top is None:
            bg.inputs["Color"].default_value = (*self.fog_color, 1)
        else:
            coord = nodes.new("ShaderNodeTexCoord")
            sep = nodes.new("ShaderNodeSeparateXYZ")
            links.new(coord.outputs["Generated"], sep.inputs[0])
            ramp = nodes.new("ShaderNodeMapRange")
            ramp.inputs["From Min"].default_value = 0.0
            ramp.inputs["From Max"].default_value = 0.6
            ramp.clamp = True
            links.new(sep.outputs["Z"], ramp.inputs["Value"])
            mix = nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            links.new(ramp.outputs["Result"], _socket(mix.inputs, "Factor", "VALUE"))
            _socket(mix.inputs, "A", "RGBA").default_value = (*self.fog_color, 1)
            _socket(mix.inputs, "B", "RGBA").default_value = (*self.sky_top, 1)
            links.new(_socket(mix.outputs, "Result", "RGBA"), bg.inputs["Color"])
        # Sky and lights must not light anything in Cycles: we light per vertex.
        world.cycles_visibility.diffuse = False
        world.cycles_visibility.glossy = False
        world.cycles_visibility.transmission = False
        world.cycles_visibility.scatter = False

        for m in self._materials:
            node = m.node_tree.nodes.get("ps1_fogmix")
            if node is not None:
                _socket(node.inputs, "B", "RGBA").default_value = (*self.fog_color, 1)

    def _prepare_meshes(self):
        self._cache = {}
        for obj in self.scene.objects:
            if obj.type != "MESH" or not obj.data.polygons:
                continue
            me = obj.data
            nv, nl = len(me.vertices), len(me.loops)
            rest = np.empty(nv * 3, np.float64)
            me.vertices.foreach_get("co", rest)
            loop_vi = np.empty(nl, np.int64)
            me.loops.foreach_get("vertex_index", loop_vi)
            cn = np.empty(nl * 3, np.float64)
            me.corner_normals.foreach_get("vector", cn)
            uv = np.zeros((nl, 2))
            if me.uv_layers:
                buf = np.empty(nl * 2, np.float64)
                me.uv_layers[0].data.foreach_get("uv", buf)
                uv = buf.reshape(nl, 2)
            for name, kind in (("ps1_light", "FLOAT_COLOR"), ("ps1_fog", "FLOAT"), ("ps1_uvw", "FLOAT_VECTOR")):
                if name in me.attributes:
                    me.attributes.remove(me.attributes[name])
                me.attributes.new(name, kind, "CORNER")
            self._cache[obj.name] = dict(
                rest=rest.reshape(nv, 3), loop_vi=loop_vi, normals=cn.reshape(nl, 3), uv=uv,
                jitter=bool(obj.get("ps1_jitter", True)),
            )

    def prepare(self):
        """Called once after the scene is built, before the first frame."""
        self._setup_render()
        self._prepare_meshes()

    # ------------------------------------------------------- per frame pass
    def _gather_lights(self, depsgraph):
        suns, points = [], []
        for obj in self.scene.objects:
            if obj.type != "LIGHT":
                continue
            ev = obj.evaluated_get(depsgraph)
            col = np.array(ev.data.color) * ev.data.energy
            mw = ev.matrix_world
            if ev.data.type == "SUN":
                d = -(mw.to_3x3() @ Vector((0, 0, -1))).normalized()   # towards the light
                suns.append((np.array(d), col))
            else:
                points.append((np.array(mw.translation), col, float(obj.get("ps1_radius", 5.0))))
        return suns, points

    def ps1_pass(self):
        """Light, fog, snap and texture-warp every mesh for the current frame."""
        depsgraph = bpy.context.evaluated_depsgraph_get()
        cam = self.scene.camera.evaluated_get(depsgraph)
        C = np.array(cam.matrix_world)
        Ci = np.linalg.inv(C)
        cam_pos = C[:3, 3]
        rx, ry = self.resolution
        cd = cam.data
        fit = cd.sensor_fit
        if fit == "AUTO":
            sensor_px = max(rx, ry)
            sensor = cd.sensor_width
        elif fit == "HORIZONTAL":
            sensor_px, sensor = rx, cd.sensor_width
        else:
            sensor_px, sensor = ry, cd.sensor_height
        fpx = cd.lens / sensor * sensor_px
        suns, points = self._gather_lights(depsgraph)
        fog_span = self.fog_end - self.fog_start

        for name, c in self._cache.items():
            obj = self.scene.objects.get(name)
            if obj is None:
                continue
            ev = obj.evaluated_get(depsgraph)
            M = np.array(ev.matrix_world)
            M3 = M[:3, :3]
            P = c["rest"] @ M3.T + M[:3, 3]
            Pc = P @ Ci[:3, :3].T + Ci[:3, 3]
            depth = -Pc[:, 2]

            if self.jitter and c["jitter"]:
                ok = depth > NEAR
                step = self.jitter_px
                d = depth[ok]
                sx = Pc[ok, 0] / d * fpx + rx / 2
                sy = Pc[ok, 1] / d * fpx + ry / 2
                sx = np.round(sx / step) * step
                sy = np.round(sy / step) * step
                Pc[ok, 0] = (sx - rx / 2) * d / fpx
                Pc[ok, 1] = (sy - ry / 2) * d / fpx
                P = Pc @ C[:3, :3].T + C[:3, 3]
                local = (P - M[:3, 3]) @ np.linalg.inv(M3).T
                obj.data.vertices.foreach_set("co", local.astype(np.float32).ravel())

            vi = c["loop_vi"]
            Pl = P[vi]
            nmat = np.linalg.inv(M3).T
            N = c["normals"] @ nmat.T
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

            light = np.broadcast_to(self.ambient_color, Pl.shape).copy()
            for d, col in suns:
                light += np.clip(N @ d, 0, None)[:, None] * col
            for pos, col, radius in points:
                L = pos - Pl
                dist = np.linalg.norm(L, axis=1)
                lam = np.clip(np.einsum("ij,ij->i", N, L) / np.maximum(dist, 1e-6), 0, None)
                att = np.clip(1 - dist / radius, 0, 1) ** 2
                light += (lam * att)[:, None] * col
            np.clip(light, 0, 2, out=light)

            dist = np.linalg.norm(Pl - cam_pos, axis=1)
            fogv = np.clip((dist - self.fog_start) / fog_span, 0, 1)

            w = np.maximum(depth[vi], 0.1) if self.affine else np.ones(len(vi))
            uvw = np.column_stack([c["uv"] * w[:, None], w])

            attrs = obj.data.attributes
            rgba = np.column_stack([light, np.ones(len(vi))])
            attrs["ps1_light"].data.foreach_set("color", rgba.astype(np.float32).ravel())
            attrs["ps1_fog"].data.foreach_set("value", fogv.astype(np.float32))
            attrs["ps1_uvw"].data.foreach_set("vector", uvw.astype(np.float32).ravel())
            obj.data.update()

    # --------------------------------------------------------- post process
    def postprocess(self, path):
        """Cut colours to 15-bit with the PS1 dither pattern, in place."""
        if self.color_bits >= 8:
            return
        img = bpy.data.images.load(path, check_existing=False)
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)
        v = np.round(px[..., :3] * 255).astype(np.int32)
        if self.dither:
            ys = (h - 1 - np.arange(h)) % 4         # row 0 of pixels is the bottom
            xs = np.arange(w) % 4
            v += PS1_DITHER[ys[:, None], xs[None, :]][..., None]
        b = self.color_bits
        v = np.clip(v, 0, 255) >> (8 - b)
        v = (v << (8 - b)) | (v >> max(2 * b - 8, 0))
        px[..., :3] = v / 255.0
        img.pixels.foreach_set(px.ravel())
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        bpy.data.images.remove(img)

    # --------------------------------------------------------------- render
    def render(self, out_dir, on_frame=None, frames=None, log=print):
        """Render frames (all by default) as PNGs into out_dir. Returns the file list."""
        os.makedirs(out_dir, exist_ok=True)
        frames = list(frames or range(1, self.frame_count + 1))
        paths = []
        t0 = time.time()
        for k, f in enumerate(frames):
            self.scene.frame_set(f)
            if on_frame is not None:
                on_frame(self, f, (f - 1) / self.fps)
                bpy.context.view_layer.update()
            self.ps1_pass()
            path = os.path.join(out_dir, f"{f:04d}.png")
            self.scene.render.filepath = path
            with _quiet_stdout():
                bpy.ops.render.render(write_still=True)
            self.postprocess(path)
            paths.append(path)
            if k == 0 or (k + 1) % 24 == 0 or k + 1 == len(frames):
                el = time.time() - t0
                log(f"  frame {k + 1}/{len(frames)}  ({el:.0f}s elapsed, "
                    f"{el / (k + 1):.2f}s per frame)")
        return paths
