"""Flat 2D motion graphics in Blender, for vertical story-format videos.

Rendered with Blender's Workbench engine: flat colours with anti-aliased
edges, about a second per 1080x1920 frame on a 4-core machine, and no GPU
needed (Mesa's software OpenGL through EGL).

The screen is 9 x 16 units (120 px per unit at 1080 x 1920), origin in the
middle, +y up. Everything drawn is a ``Node`` (a shape, text, image or group).
The video's ``on_frame`` sets node fields (x, y, scale, rot, alpha, rgba,
body, ...) and ``Kit.render`` applies them and renders the frame. ``layer``
orders nodes front to back (higher is in front), relative to the parent;
``Kit.plane`` lifts a group well forward (for overlays, or things that turn
in 3D and would otherwise cut into the background).

The camera is a perspective camera framed so the z = 0 plane fills the
screen exactly, so nodes can also turn in 3D (``rx``, ``ry``) and look right.
"""

import contextlib
import math
import os
import sys
import time

import bpy
import numpy as np

from .art import color

W, H = 9.0, 16.0                    # screen size in units
LAYER = 0.004                       # depth between layers
LENS, SENSOR = 50.0, 36.0
CAM_Z = (H / 2) * LENS / (SENSOR / 2)
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
FONTS = {
    "display": "ArchivoBlack-Regular.ttf",
    "bold": "Poppins-Bold.ttf",
    "semibold": "Poppins-SemiBold.ttf",
    "medium": "Poppins-Medium.ttf",
}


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


def _rgba(fill):
    if fill is None:
        return None
    if isinstance(fill, str):
        return color(fill)
    return tuple(fill) if len(fill) == 4 else tuple(fill) + (1.0,)


class Node:
    """Something on screen. Set its fields each frame; the kit applies them."""

    def __init__(self, kit, obj, mat=None, parent=None, layer=0.0, x=0.0, y=0.0):
        self.kit, self.obj, self.mat = kit, obj, mat
        self.parent = parent
        self.children = []
        if parent is not None:
            parent.children.append(self)
            obj.parent = parent.obj
        self.x, self.y = x, y
        self.layer = layer
        self.z = 0.0                     # extra depth (units toward the camera)
        self.sx = self.sy = 1.0
        self.sz = 1.0                    # depth scale (flatten a 3D group toward its plane)
        self.rot = self.rx = self.ry = 0.0
        self.alpha = 1.0
        self.visible = True
        self.rgba = tuple(mat.diffuse_color) if mat is not None else None
        kit.nodes.append(self)

    # convenience ----------------------------------------------------------
    @property
    def pos(self):
        return self.x, self.y

    @pos.setter
    def pos(self, p):
        self.x, self.y = p

    @property
    def scale(self):
        return self.sx

    @scale.setter
    def scale(self, s):
        self.sx, self.sy = (s, s) if isinstance(s, (int, float)) else s

    def set(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        return self

    def tint(self, fill):
        self.rgba = _rgba(fill)
        return self

    # applied by the kit before each frame ---------------------------------
    def _apply(self, parent_alpha=1.0):
        a = self.alpha * parent_alpha
        show = self.visible and a > 0.003 and self.sx != 0 and self.sy != 0
        o = self.obj
        if show:
            o.location = (self.x, self.y, self.layer * LAYER + self.z)
            o.rotation_euler = (self.rx, self.ry, self.rot)
            o.scale = (self.sx, self.sy, self.sz)
            if self.mat is not None:
                r, g, b, base_a = self.rgba
                self.mat.diffuse_color = (r, g, b, base_a * a)
        if o.hide_render == show:
            o.hide_render = not show
        for c in self.children:
            c._apply(a if show else 0.0)


class TextNode(Node):
    @property
    def body(self):
        return self.obj.data.body

    @body.setter
    def body(self, text):
        if self.obj.data.body != text:
            self.obj.data.body = text


class LineNode(Node):
    """A polyline (or closed loop) of constant width; reshape it with ``points``."""

    def __init__(self, kit, obj, mat, parent, layer, width, closed):
        super().__init__(kit, obj, mat, parent, layer)
        self.width, self.closed = width, closed

    def points(self, pts):
        xy = _ribbon(np.asarray(pts, float), self.width, self.closed)
        co = np.zeros((len(xy), 3), np.float32)
        co[:, :2] = xy
        me = self.obj.data
        me.vertices.foreach_set("co", co.ravel())
        me.update()


def euler_matrix(rx, ry, rz):
    """The rotation Blender applies for rotation_euler (rx, ry, rz) in XYZ order: Rz @ Ry @ Rx."""
    cx, sx_ = math.cos(rx), math.sin(rx)
    cy, sy_ = math.cos(ry), math.sin(ry)
    cz, sz_ = math.cos(rz), math.sin(rz)
    return (np.array([[cz, -sz_, 0], [sz_, cz, 0], [0, 0, 1]])
            @ np.array([[cy, 0, sy_], [0, 1, 0], [-sy_, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx_], [0, sx_, cx]]))


def matrix_euler(m):
    """(rx, ry, rz) for a rotation matrix, the inverse of euler_matrix."""
    sy_ = -max(-1.0, min(1.0, m[2, 0]))
    ry = math.asin(sy_)
    if abs(sy_) < 0.99999:
        return math.atan2(m[2, 1], m[2, 2]), ry, math.atan2(m[1, 0], m[0, 0])
    return math.atan2(-m[1, 2], m[1, 1]), ry, 0.0            # gimbal lock: fold rz into rx


class SolidNode(Node):
    """A 3D object with its own lighting. Workbench's flat light shades nothing, so
    every face gets its colour darkened by how far it faces away from a fixed light,
    worked out again each frame from the node's rotation (rx, then ry, then rot)."""

    def __init__(self, kit, obj, mats, fills, normals, parent, layer, x, y, light, ambient):
        super().__init__(kit, obj, None, parent, layer, x, y)
        self.mats, self.fills, self.normals = mats, np.asarray(fills, float), np.asarray(normals, float)
        light = np.asarray(light, float)
        self.light = light / np.linalg.norm(light)
        self.ambient = ambient

    def _apply(self, parent_alpha=1.0):
        super()._apply(parent_alpha)
        o = self.obj
        if o.hide_render:
            return
        o.scale = (self.sx, self.sy, self.sx)
        n = self.normals @ euler_matrix(self.rx, self.ry, self.rot).T
        shade = self.ambient + (1 - self.ambient) * np.clip(n @ self.light, 0.0, 1.0)
        a = self.alpha * parent_alpha
        for mat, f, k in zip(self.mats, self.fills, shade):
            mat.diffuse_color = (f[0] * k, f[1] * k, f[2] * k, f[3] * a)


class OutlineNode(SolidNode):
    """The rim of a SolidNode (its parent): a slightly inflated copy that shows only the
    faces turned away from the camera, so it peeks out around the edges as a line.
    Faces count as turned away when their normal points away from +z, or, once ``eye`` is
    set (the camera, in the same space as the parent's x, y, z), away from the camera."""

    eye = None

    def _apply(self, parent_alpha=1.0):
        Node._apply(self, parent_alpha)
        if self.obj.hide_render:
            return
        p = self.parent
        rot = euler_matrix(p.rx, p.ry, p.rot)
        n = self.normals @ rot.T
        if self.eye is None:
            away = n[:, 2] < 0
        else:
            centres = np.array([p.x, p.y, p.z]) + self.centres @ rot.T
            away = np.einsum("ij,ij->i", n, np.asarray(self.eye) - centres) < 0
        a = self.alpha * parent_alpha
        for mat, f, k in zip(self.mats, self.fills, away):
            mat.diffuse_color = (f[0], f[1], f[2], f[3] * a if k else 0.0)


def _ribbon(p, width, closed):
    """Left/right outline points of a thick polyline (mitred joins), interleaved."""
    if closed:
        prev, nxt = np.roll(p, 1, 0), np.roll(p, -1, 0)
    else:
        prev = np.vstack([2 * p[0] - p[1], p[:-1]])
        nxt = np.vstack([p[1:], 2 * p[-1] - p[-2]])

    def unit(v):
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)

    d1, d2 = unit(p - prev), unit(nxt - p)
    t = unit(d1 + d2)
    n = np.column_stack([-t[:, 1], t[:, 0]])
    n1 = np.column_stack([-d1[:, 1], d1[:, 0]])
    miter = 1 / np.maximum(np.sum(n * n1, axis=1), 0.4)
    off = n * (width / 2 * miter)[:, None]
    out = np.empty((2 * len(p), 2))
    out[0::2], out[1::2] = p + off, p - off
    return out


def rounded_rect(w, h, r=0.0, seg=8):
    """Outline of a w x h rectangle centred on the origin, corners of radius r."""
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    pts = []
    for cx, cy, a0 in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0),
                       (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


class Kit:
    """Builds and renders a flat motion-graphics scene. See videos/*/scene.py."""

    def __init__(self, settings):
        self.settings = settings
        self.resolution = tuple(settings.get("resolution", (1080, 1920)))
        self.fps = int(settings.get("fps", 30))
        self.seconds = float(settings.get("seconds", 10))
        self.frame_count = int(round(self.fps * self.seconds))
        self.nodes = []
        self._fonts = {}
        self._count = 0
        self.scene = bpy.context.scene
        self._clear()
        self._setup(settings)

    # ---------------------------------------------------------------- setup
    def _clear(self):
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras,
                     bpy.data.images, bpy.data.worlds, bpy.data.lights):
            for block in list(coll):
                coll.remove(block)

    def _setup(self, settings):
        sc = self.scene
        r = sc.render
        r.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "FLAT"
        sh.color_type = "TEXTURE"
        for flag in ("show_object_outline", "show_cavity", "show_shadows", "show_xray",
                     "show_specular_highlight", "use_dof", "show_backface_culling"):
            setattr(sh, flag, False)
        sc.display.render_aa = str(settings.get("antialias", "8"))
        r.resolution_x, r.resolution_y = self.resolution
        r.resolution_percentage = 100
        r.fps = self.fps
        r.film_transparent = False
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGB"
        r.image_settings.color_depth = "8"
        r.image_settings.compression = 15
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = 0
        sc.view_settings.gamma = 1
        sc.frame_start, sc.frame_end = 1, self.frame_count

        world = bpy.data.worlds.new("Background")
        world.color = color(settings.get("background", "#000000"))[:3]
        sc.world = world

        cam = bpy.data.cameras.new("Camera")
        cam.lens, cam.sensor_width, cam.sensor_fit = LENS, SENSOR, "AUTO"
        cam.clip_start, cam.clip_end = 1.0, 100.0
        self.camera = bpy.data.objects.new("Camera", cam)
        self.camera.location = (0, 0, CAM_Z)
        sc.collection.objects.link(self.camera)
        sc.camera = self.camera

    def _name(self, kind):
        self._count += 1
        return f"{kind}.{self._count:03d}"

    def _material(self, fill, image=None):
        mat = bpy.data.materials.new(self._name("mat"))
        mat.diffuse_color = _rgba(fill) if fill is not None else (1, 1, 1, 1)
        if image is not None:
            mat.use_nodes = True
            tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
            tex.image = image
            tex.interpolation = "Linear"
            tex.extension = "EXTEND"
            mat.node_tree.nodes.active = tex
        return mat

    def _link(self, obj):
        self.scene.collection.objects.link(obj)
        return obj

    def font(self, name):
        path = os.path.join(FONT_DIR, FONTS.get(name, name))
        if path not in self._fonts:
            self._fonts[path] = bpy.data.fonts.load(path, check_existing=True)
        return self._fonts[path]

    # ---------------------------------------------------------------- nodes
    def group(self, x=0.0, y=0.0, layer=0.0, parent=None):
        """An empty that other nodes can hang from (move/scale/fade them together)."""
        obj = self._link(bpy.data.objects.new(self._name("group"), None))
        return Node(self, obj, None, parent, layer, x, y)

    def plane(self, depth, parent=None, layer=0.0):
        """A group lifted ``depth`` units toward the camera, scaled so its children still
        land at the same screen positions: things that turn in 3D inside it stay in
        front of everything nearer the back."""
        g = self.group(layer=layer, parent=parent)
        g.z = depth
        g.sx = g.sy = (CAM_Z - depth) / CAM_Z
        return g

    def mesh(self, verts, faces, fill, parent=None, layer=0.0, x=0.0, y=0.0, image=None, cls=Node, **kw):
        """A flat mesh from 2D vertices and faces (index lists); UVs span its bounds."""
        v = np.asarray(verts, float)
        me = bpy.data.meshes.new(self._name("mesh"))
        me.from_pydata([(a, b, 0.0) for a, b in v], [], [tuple(f) for f in faces])
        lo, hi = v.min(axis=0), v.max(axis=0)
        uv = (v - lo) / np.maximum(hi - lo, 1e-9)
        layer_uv = me.uv_layers.new(name="UVMap")
        idx = np.zeros(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", idx)
        layer_uv.data.foreach_set("uv", uv[idx].astype(np.float32).ravel())
        mat = self._material(fill if image is None else "#ffffff", image)
        me.materials.append(mat)
        obj = self._link(bpy.data.objects.new(me.name, me))
        if cls is Node:
            return Node(self, obj, mat, parent, layer, x, y)
        node = cls(self, obj, mat, parent, layer, **kw)
        node.x, node.y = x, y
        return node

    def shape(self, outline, fill, **kw):
        """A filled outline (any simple polygon)."""
        return self.mesh(outline, [range(len(outline))], fill, **kw)

    def rect(self, w, h, fill, radius=0.0, **kw):
        return self.shape(rounded_rect(w, h, radius), fill, **kw)

    def circle(self, r, fill, segments=64, **kw):
        pts = [(r * math.cos(2 * math.pi * i / segments), r * math.sin(2 * math.pi * i / segments))
               for i in range(segments)]
        return self.shape(pts, fill, **kw)

    def ring(self, r, width, fill, segments=96, start=0.0, end=2 * math.pi, **kw):
        """A ring (or an arc of one, from angle start to end, radians, CCW from +x)."""
        full = abs(end - start) >= 2 * math.pi - 1e-6
        n = segments if full else max(int(segments * abs(end - start) / (2 * math.pi)), 2) + 1
        verts = []
        for i in range(n):
            a = start + (end - start) * i / (segments if full else n - 1)
            for rr in (r + width / 2, r - width / 2):
                verts.append((rr * math.cos(a), rr * math.sin(a)))
        m = n if full else n - 1
        faces = [(2 * i, 2 * ((i + 1) % n), 2 * ((i + 1) % n) + 1, 2 * i + 1) for i in range(m)]
        return self.mesh(verts, faces, fill, **kw)

    def star(self, points, r_out, r_in, fill, **kw):
        pts = []
        for i in range(2 * points):
            a = math.pi / 2 + math.pi * i / points
            r = r_out if i % 2 == 0 else r_in
            pts.append((r * math.cos(a), r * math.sin(a)))
        return self.shape(pts, fill, **kw)

    def line(self, points, width, fill, closed=False, **kw):
        """A thick polyline; call node.points(new_points) to reshape it (same count)."""
        n = len(points)
        verts = _ribbon(np.asarray(points, float), width, closed)
        faces = [(2 * i, 2 * i + 1, 2 * ((i + 1) % n) + 1, 2 * ((i + 1) % n))
                 for i in range(n if closed else n - 1)]
        return self.mesh(verts, faces, fill, cls=LineNode, width=width, closed=closed, **kw)

    def image(self, w, h, pixels, radius=0.0, **kw):
        """A picture from a numpy array (rows bottom to top, linear RGBA) on a w x h card."""
        ph, pw = pixels.shape[:2]
        img = bpy.data.images.new(self._name("img"), pw, ph, alpha=True, float_buffer=True)
        img.pixels.foreach_set(np.ascontiguousarray(pixels, np.float32).ravel())
        return self.mesh(rounded_rect(w, h, radius), [range(len(rounded_rect(w, h, radius)))],
                         None, image=img, **kw)

    def picture(self, path, w, h=None, **kw):
        """A PNG file (with transparency) on a w x h card; h defaults to the picture's aspect."""
        src = bpy.data.images.load(path)
        pw, ph = src.size
        px = np.empty(pw * ph * 4, np.float32)
        src.pixels.foreach_get(px)
        bpy.data.images.remove(src)
        px = px.reshape(ph, pw, 4)
        rgb = px[..., :3]
        px[..., :3] = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)   # sRGB -> linear
        return self.image(w, h if h is not None else w * ph / pw, px, **kw)

    def solid(self, parts, light=(-0.4, 0.55, 0.75), ambient=0.45, parent=None, layer=0.0, x=0.0, y=0.0,
              outline=None):
        """A 3D object built from parts, each (vertices (x, y, z), faces, fill): fill is one
        colour or one per face. Faces may wind either way; each part should be roughly
        convex so its normals can be pointed outward. Turn it with rx, ry and rot. Put it
        in a Kit.plane so it stays clear of the flat layers behind it.
        outline=(width, fill) adds a rim of that colour around it (an OutlineNode child); a part
        given a fourth item, False, is left out of the rim (small details on a surface), and one
        given its own vertex positions there uses those, moved out by hand, for its rim."""
        verts, faces, fills, normals = [], [], [], []
        rim, rim_faces = [], []                           # outline vertices and the faces it keeps
        for part in parts:
            pv, pf, pfill = part[:3]
            rimmed = part[3] if len(part) > 3 else True
            own = None if isinstance(rimmed, bool) else np.asarray(rimmed, float)
            pv = np.asarray(pv, float)
            centre = pv.mean(axis=0)
            fl = pfill if isinstance(pfill, list) else [pfill] * len(pf)
            first = len(normals)
            for f, fill in zip(pf, fl):
                f = list(f)
                q = pv[f]
                n = np.zeros(3)
                for i in range(len(q)):                   # Newell's method
                    a, b = q[i], q[(i + 1) % len(q)]
                    n += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]),
                          (a[0] - b[0]) * (a[1] + b[1])]
                n /= max(np.linalg.norm(n), 1e-12)
                if np.dot(n, q.mean(axis=0) - centre) < 0:
                    f, n = f[::-1], -n
                faces.append([len(verts) + i for i in f])
                normals.append(n)
                fills.append(_rgba(fill))
            if outline is not None and own is not None:
                rim_faces.extend(range(first, len(faces)))
                rim.extend(own.tolist())
            elif outline is not None and rimmed:
                rim_faces.extend(range(first, len(faces)))
                # push each vertex out so every face around it moves out by at least the width
                vn = np.zeros_like(pv)
                touching = [[] for _ in pv]
                for k, f in enumerate(faces[first:]):
                    for i in f:
                        vn[i - len(verts)] += normals[first + k]
                        touching[i - len(verts)].append(normals[first + k])
                vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
                for i in range(len(pv)):
                    worst = min(np.dot(vn[i], fn) for fn in touching[i]) if touching[i] else 1.0
                    rim.append(pv[i] + vn[i] * outline[0] / max(worst, 0.35))
            elif outline is not None:
                rim.extend(pv.tolist())
            verts.extend(pv.tolist())
        node = SolidNode(self, *self._solid_mesh(verts, faces, fills), normals, parent, layer, x, y, light,
                         ambient)
        if outline is not None:
            of = [faces[k] for k in rim_faces]
            rim = np.asarray(rim)
            node.outline = OutlineNode(self, *self._solid_mesh(rim, of, [_rgba(outline[1])] * len(of)),
                                       [normals[k] for k in rim_faces], node, 0.0, 0.0, 0.0, light, ambient)
            node.outline.centres = np.array([rim[f].mean(axis=0) for f in of])
        return node

    def _solid_mesh(self, verts, faces, fills):
        """A mesh object with one material per face; returns (object, materials, fills)."""
        me = bpy.data.meshes.new(self._name("solid"))
        me.from_pydata([tuple(v) for v in verts], [], faces)
        mats = []
        for fill in fills:
            mat = self._material(fill)
            me.materials.append(mat)
            mats.append(mat)
        me.polygons.foreach_set("material_index", np.arange(len(faces), dtype=np.int32))
        me.update()
        return self._link(bpy.data.objects.new(me.name, me)), mats, fills

    def text(self, body, size, fill, font="bold", align="LEFT", tracking=0.0, leading=1.0, **kw):
        """Text whose first baseline sits at y. align: LEFT, CENTER or RIGHT."""
        cu = bpy.data.curves.new(self._name("text"), "FONT")
        cu.body = body
        cu.font = self.font(font)
        cu.size = size
        cu.align_x = align
        cu.align_y = "TOP_BASELINE"
        cu.space_character = 1.0 + tracking
        cu.space_line = leading
        cu.resolution_u = 5
        mat = self._material(fill)
        cu.materials.append(mat)
        obj = self._link(bpy.data.objects.new(cu.name, cu))
        parent, layer = kw.pop("parent", None), kw.pop("layer", 0.0)
        node = TextNode(self, obj, mat, parent, layer, kw.pop("x", 0.0), kw.pop("y", 0.0))
        return node

    def bounds(self, node):
        """(xmin, ymin, xmax, ymax) of a node's own geometry, unscaled, in its local space."""
        bpy.context.view_layer.update()
        ev = node.obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        bb = np.array([tuple(c) for c in ev.bound_box])
        return bb[:, 0].min(), bb[:, 1].min(), bb[:, 0].max(), bb[:, 1].max()

    def width(self, node):
        x0, _, x1, _ = self.bounds(node)
        return x1 - x0

    def fit(self, node, max_width):
        """Shrink a text node's size so it is at most max_width wide."""
        w = self.width(node)
        if w > max_width:
            node.obj.data.size *= max_width / w
        return node

    # --------------------------------------------------------------- render
    def prepare(self):
        bpy.context.view_layer.update()

    def apply(self):
        for n in self.nodes:
            if n.parent is None:
                n._apply()

    def render(self, out_dir, on_frame=None, frames=None, log=print):
        """Render frames (all by default) as PNGs into out_dir."""
        os.makedirs(out_dir, exist_ok=True)
        frames = list(frames or range(1, self.frame_count + 1))
        t0 = time.time()
        for k, f in enumerate(frames):
            self.scene.frame_set(f)
            if on_frame is not None:
                on_frame(self, f, (f - 1) / self.fps)
            self.apply()
            self.scene.render.filepath = os.path.join(out_dir, f"{f:04d}.png")
            with _quiet_stdout():
                bpy.ops.render.render(write_still=True)
            if k == 0 or (k + 1) % 60 == 0 or k + 1 == len(frames):
                el = time.time() - t0
                log(f"  frame {k + 1}/{len(frames)}  ({el:.0f}s elapsed, {el / (k + 1):.2f}s per frame)")
