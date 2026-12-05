"""Height-field coin toolkit for the Aarrekartta menu coins (Blender Cycles).

A trimmed copy of the toolkit in tools/coins/render_faces.py (that script runs
its own main() on import, so it is copied here rather than imported): signed
distance shapes rasterised with numpy into a height map + material masks, a
dense displaced grid mesh, a layered metal / enamel material, a studio world
with a soft key from the upper left, and a top-down 85 mm camera that frames
the coin at 92% of half the image.

Additions for the menu: a solid coin body under the relief (so the coin has a
real edge and thickness) and a shadow catcher, so each button carries its own
soft contact shadow toward the lower right inside the transparent margin.
"""

import math

import bpy
import bmesh
import mathutils
import numpy as np

# --------------------------------------------------------------------------
# height-field toolkit (coin radius = 1, x right, y up)

M = 1024          # texture resolution of the height / mask maps (512 px output)
EXT = 1.02        # maps cover [-EXT, EXT]^2
GRID = 640        # mesh subdivisions of the height field

ax = np.linspace(-EXT, EXT, M, dtype=np.float32)
X, Y = np.meshgrid(ax, ax)        # row 0 = bottom (y = -EXT), as Blender images
R = np.hypot(X, Y)
TH = np.arctan2(Y, X)


def sd_circle(cx, cy, r):
    return np.hypot(X - cx, Y - cy) - r


def sd_box(cx, cy, hx, hy, rnd=0.0, ang=0.0):
    px, py = X - cx, Y - cy
    if ang:
        c, s = math.cos(ang), math.sin(ang)
        px, py = c * px + s * py, -s * px + c * py
    qx = np.abs(px) - hx + rnd
    qy = np.abs(py) - hy + rnd
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rnd


def sd_capsule(ax_, ay, bx, by, r):
    pax, pay = X - ax_, Y - ay
    bax, bay = bx - ax_, by - ay
    h = np.clip((pax * bax + pay * bay) / (bax * bax + bay * bay), 0, 1)
    return np.hypot(pax - bax * h, pay - bay * h) - r


def sd_poly(V):
    V = np.asarray(V, dtype=np.float32)
    d = (X - V[0, 0]) ** 2 + (Y - V[0, 1]) ** 2
    s = np.ones_like(X)
    n = len(V)
    for i in range(n):
        a, b = V[i], V[i - 1]
        ex, ey = b[0] - a[0], b[1] - a[1]
        wx, wy = X - a[0], Y - a[1]
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1 = Y >= a[1]
        c2 = Y < b[1]
        c3 = ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
    return s * np.sqrt(d)


def star_pts(cx, cy, n, ro, ri, rot=math.pi / 2):
    pts = []
    for i in range(2 * n):
        a = rot + i * math.pi / n
        r = ro if i % 2 == 0 else ri
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def plateau(sd, h, bev):
    """Raised flat top with a rounded (quarter-circle) edge."""
    t = np.clip(-sd / bev, 0, 1)
    return h * np.sqrt(1 - (1 - t) ** 2)


def chisel(sd, h, depth):
    """Linear ramp: a faceted (chiselled) shape with ridges along its arms."""
    return h * np.clip(-sd / depth, 0, 1)


def soft(sd, w=0.004):
    """Anti-aliased inside mask."""
    return np.clip(0.5 - sd / (2 * w), 0, 1)


def blur(a, rad):
    """Three box blurs (close to a gaussian) with a radius in texels."""
    out = a
    for _ in range(3):
        for axis in (0, 1):
            pad = [(rad + 1, rad), (0, 0)] if axis == 0 else [(0, 0), (rad + 1, rad)]
            c = np.cumsum(np.pad(out, pad, mode="edge"), axis=axis)
            if axis == 0:
                out = (c[2 * rad + 1:] - c[:-2 * rad - 1]) / (2 * rad + 1)
            else:
                out = (c[:, 2 * rad + 1:] - c[:, :-2 * rad - 1]) / (2 * rad + 1)
    return out


rng = np.random.default_rng(7)


def value_noise(scale, seed=0):
    g = np.random.default_rng(seed).random((scale + 2, scale + 2)).astype(np.float32)
    fx = (X + EXT) / (2 * EXT) * scale
    fy = (Y + EXT) / (2 * EXT) * scale
    ix, iy = fx.astype(int), fy.astype(int)
    tx, ty = fx - ix, fy - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = g[iy, ix] * (1 - tx) + g[iy, ix + 1] * tx
    b = g[iy + 1, ix] * (1 - tx) + g[iy + 1, ix + 1] * tx
    return a * (1 - ty) + b * ty


class Coin:
    """Height field + masks for one coin face."""

    def __init__(self, rim_in=0.86, rim_h=0.055, field=0.0, notches=150):
        # outline with a milled (reeded) edge
        edge = 1.0 - 0.0045 * (0.5 + 0.5 * np.cos(TH * notches))
        sd_out = R - edge
        self.alpha = soft(sd_out, 0.003)
        rim_band = np.maximum(sd_out, rim_in - R)
        self.h = np.full_like(X, field)
        # rim: flat-topped ring with a rounded outer shoulder and inner wall
        rim = plateau(np.maximum(rim_band, -1), rim_h, 0.035)
        self.h = np.maximum(self.h, rim)
        # outer shoulder rolls down to the edge
        self.h = np.where(sd_out > -0.03, np.minimum(self.h, rim_h * np.sqrt(np.clip(-sd_out / 0.03, 0, 1))), self.h)
        self.detail = np.zeros_like(X)
        self.layers = [np.zeros_like(X) for _ in range(4)]   # R G B A masks
        self.rim_in = rim_in
        self.rim_h = rim_h
        self.gems = []

    # relief helpers
    def raise_(self, hmap):
        """Raise relief; zero (or less) means no relief, so grooves stay."""
        self.h = np.where(hmap > 1e-6, np.maximum(self.h, hmap), self.h)

    def add(self, hmap):
        self.h = self.h + hmap

    def carve(self, sd, depth, bev=0.01):
        self.h = self.h - plateau(sd, depth, bev)

    def layer(self, i, mask):
        self.layers[i] = np.maximum(self.layers[i], mask)

    def beads(self, r, n, size, h, base=0.0):
        a = (TH % (2 * math.pi / n)) - math.pi / n
        px = R * np.cos(a) - r
        py = R * np.sin(a)
        d = np.hypot(px, py) - size
        self.raise_(base + plateau(d, h, size))

    def star_ring(self, r, n, size, h, points=5, base=0.0):
        hh = np.zeros_like(X)
        for i in range(n):
            a = 2 * math.pi * i / n
            cx, cy = r * math.cos(a), r * math.sin(a)
            sd = sd_poly(star_pts(cx, cy, points, size, size * 0.45, rot=a))
            hh = np.maximum(hh, chisel(sd, h, size * 0.45))
        self.raise_(base + hh)

    def gem(self, outline, cx, cy, color, ior=1.62, kind="brilliant", seat=0.06, lip=0.05, z=0.035,
            crown=0.06, pav=0.075, bezel_w=0.035, foil=None, base=0.0, setting=True, density=20.0):
        """Bezel cup in the height field + a glass gem mesh to place later."""
        self.gems.append(dict(outline=outline, cx=cx, cy=cy, color=color, ior=ior, kind=kind,
                              z=z, crown=crown, pav=pav, density=density))
        if not setting:
            return
        V = [(cx + x, cy + y) for x, y in outline]
        sd = sd_poly(V)
        # bezel lip overlapping the girdle a little
        ring = np.maximum(sd - bezel_w, -sd - 0.012)
        lipmap = base + plateau(ring, lip, bezel_w * 0.5)
        self.h = np.where(sd < -0.012, -seat + 0.0, np.maximum(self.h, lipmap))
        if foil is not None:
            self.layer(foil, soft(sd + 0.012))


# --------------------------------------------------------------------------
# coin designs.  Layer slots: 0 = second metal, 1 = enamel A, 2 = enamel B,
# 3 = enamel C / stone.  Materials per slot are in the design's "mats".

GOLD = dict(type="metal", color=(0.93, 0.66, 0.30), rough=0.28, tarnish=(0.22, 0.12, 0.04))
GOLD_BRIGHT = dict(type="metal", color=(1.0, 0.76, 0.36), rough=0.18, tarnish=(0.30, 0.18, 0.06))
SILVER = dict(type="metal", color=(0.90, 0.91, 0.93), rough=0.26, tarnish=(0.10, 0.11, 0.14))
STEEL = dict(type="metal", color=(0.70, 0.72, 0.75), rough=0.30, tarnish=(0.12, 0.12, 0.13))
DARK = dict(type="metal", color=(0.20, 0.19, 0.18), rough=0.42, tarnish=(0.03, 0.03, 0.03),
            rub=(0.62, 0.60, 0.56))
DARK_SILVER = dict(type="metal", color=(0.30, 0.32, 0.36), rough=0.36, tarnish=(0.04, 0.045, 0.06),
                   rub=(0.78, 0.80, 0.84))
PEWTER = dict(type="metal", color=(0.80, 0.69, 0.50), rough=0.34, tarnish=(0.20, 0.17, 0.12))


def enamel(rgb, rough=0.2):
    return dict(type="enamel", color=rgb, rough=rough)


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)



# --------------------------------------------------------------------------
# Blender scene

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def np_image(name, rgba):
    img = bpy.data.images.new(name, M, M, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.pack()
    return img


def build_heightfield(c):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=GRID, y_subdivisions=GRID, size=2 * EXT)
    ob = bpy.context.active_object
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    fx = (co[:, 0] + EXT) / (2 * EXT) * (M - 1)
    fy = (co[:, 1] + EXT) / (2 * EXT) * (M - 1)
    ix = np.clip(fx.astype(int), 0, M - 2)
    iy = np.clip(fy.astype(int), 0, M - 2)
    tx, ty = fx - ix, fy - iy
    h = c.h
    z = (h[iy, ix] * (1 - tx) * (1 - ty) + h[iy, ix + 1] * tx * (1 - ty)
         + h[iy + 1, ix] * (1 - tx) * ty + h[iy + 1, ix + 1] * tx * ty)
    a = c.alpha[iy, ix]
    z = np.where(a > 0.001, z, -0.05)
    co[:, 2] = z
    me.vertices.foreach_set("co", co.ravel())
    # drop faces far outside the disc
    bm = bmesh.new()
    bm.from_mesh(me)
    kill = [f for f in bm.faces if f.calc_center_median().xy.length > 1.012]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    return ob


def node(nt, kind, loc=(0, 0), **inputs):
    n = nt.nodes.new(kind)
    n.location = loc
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def metal_bsdf(nt, spec, cav, high, wear, normal, x):
    L = nt.links
    b = node(nt, "ShaderNodeBsdfPrincipled", (x, 0))
    b.inputs["Metallic"].default_value = 1.0
    # colour: tarnish in the recesses, rubbed bright on the high points
    col = node(nt, "ShaderNodeMix", (x - 300, 200))
    col.data_type = "RGBA"
    col.blend_type = "MIX"
    col.inputs[6].default_value = (*spec["color"], 1)
    col.inputs[7].default_value = (*spec["tarnish"], 1)
    L.new(cav.outputs[0], col.inputs[0])
    out = col.outputs[2]
    if "rub" in spec:
        rub = node(nt, "ShaderNodeMix", (x - 150, 200))
        rub.data_type = "RGBA"
        L.new(high.outputs[0], rub.inputs[0])
        L.new(out, rub.inputs[6])
        rub.inputs[7].default_value = (*spec["rub"], 1)
        out = rub.outputs[2]
    L.new(out, b.inputs["Base Color"])
    rough = node(nt, "ShaderNodeMapRange", (x - 300, -150))
    L.new(wear.outputs[0], rough.inputs[0])
    rough.inputs[3].default_value = spec["rough"] * 0.75
    rough.inputs[4].default_value = spec["rough"] * 1.35
    rsum = node(nt, "ShaderNodeMath", (x - 150, -150))
    rsum.operation = "MULTIPLY_ADD"
    L.new(cav.outputs[0], rsum.inputs[0])
    rsum.inputs[1].default_value = 0.25
    L.new(rough.outputs[0], rsum.inputs[2])
    L.new(rsum.outputs[0], b.inputs["Roughness"])
    L.new(normal, b.inputs["Normal"])
    return b.outputs[0]


def enamel_bsdf(nt, spec, wear, normal, x):
    b = node(nt, "ShaderNodeBsdfPrincipled", (x, 0))
    b.inputs["Base Color"].default_value = (*spec["color"], 1)
    b.inputs["Roughness"].default_value = spec["rough"]
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.06
    b.inputs["Specular IOR Level"].default_value = 0.5
    nt.links.new(normal, b.inputs["Coat Normal"])
    return b.outputs[0]


def stone_bsdf(nt, spec, wear, normal, x):
    L = nt.links
    b = node(nt, "ShaderNodeBsdfPrincipled", (x, 0))
    ramp = node(nt, "ShaderNodeValToRGB", (x - 300, 0))
    ramp.color_ramp.elements[0].color = (*[v * 0.55 for v in spec["color"]], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, v * 1.5) for v in spec["color"]], 1)
    L.new(wear.outputs[0], ramp.inputs[0])
    L.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = spec["rough"]
    L.new(normal, b.inputs["Normal"])
    return b.outputs[0]


def coin_material(c, mats):
    hgt = np.zeros((M, M, 4), np.float32)
    hb = blur(c.h, 10)
    cav = np.clip((hb - c.h) / 0.02, 0, 1)
    hig = np.clip((c.h - hb) / 0.02, 0, 1)
    hgt[..., 0] = c.detail
    hgt[..., 1] = cav
    hgt[..., 2] = hig
    hgt[..., 3] = 1
    # layer 3 rides in the coverage image's green channel (not in this image's
    # alpha), so every mask image is fully opaque and its channels stay independent
    msk = np.stack([c.layers[0], c.layers[1], c.layers[2], np.ones_like(X)], -1)
    # coverage goes in its own image so the masks keep their full range
    alp = np.zeros((M, M, 4), np.float32)
    alp[..., 0] = c.alpha
    alp[..., 1] = c.layers[3]
    alp[..., 3] = 1
    i_h = np_image("hgt", hgt)
    i_m = np_image("msk", msk)
    i_a = np_image("alp", alp)

    mat = bpy.data.materials.new("coin")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    L = nt.links
    tc = node(nt, "ShaderNodeTexCoord", (-1800, 0))
    mp = node(nt, "ShaderNodeMapping", (-1600, 0))
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    mp.inputs["Scale"].default_value = (1 / (2 * EXT), 1 / (2 * EXT), 1)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])

    def tex(img, y):
        t = node(nt, "ShaderNodeTexImage", (-1400, y))
        t.image = img
        t.extension = "EXTEND"
        L.new(mp.outputs[0], t.inputs["Vector"])
        sep = node(nt, "ShaderNodeSeparateColor", (-1150, y))
        L.new(t.outputs["Color"], sep.inputs[0])
        return t, sep

    th, sh = tex(i_h, 300)
    tm, sm = tex(i_m, -100)
    ta, sa = tex(i_a, -500)
    # wear: fine noise
    nz = node(nt, "ShaderNodeTexNoise", (-1400, 700))
    nz.inputs["Scale"].default_value = 60.0
    nz.inputs["Detail"].default_value = 10.0
    nz.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    # scratches: a stretched noise
    sc_map = node(nt, "ShaderNodeMapping", (-1600, 1000))
    sc_map.inputs["Rotation"].default_value = (0, 0, 0.6)
    sc_map.inputs["Scale"].default_value = (2, 90, 1)
    L.new(tc.outputs["Object"], sc_map.inputs["Vector"])
    sc = node(nt, "ShaderNodeTexNoise", (-1400, 1000))
    sc.inputs["Scale"].default_value = 3.0
    sc.inputs["Detail"].default_value = 2.0
    L.new(sc_map.outputs[0], sc.inputs["Vector"])
    scr = node(nt, "ShaderNodeMapRange", (-1150, 1000))
    scr.inputs[1].default_value = 0.71
    scr.inputs[2].default_value = 0.74
    L.new(sc.outputs[0], scr.inputs[0])

    # bump height = detail + wear + scratches
    hsum = node(nt, "ShaderNodeMath", (-900, 500))
    hsum.operation = "MULTIPLY_ADD"
    L.new(nz.outputs[0], hsum.inputs[0])
    hsum.inputs[1].default_value = 0.25
    L.new(sh.outputs[0], hsum.inputs[2])
    hsum2 = node(nt, "ShaderNodeMath", (-750, 500))
    hsum2.operation = "MULTIPLY_ADD"
    L.new(scr.outputs[0], hsum2.inputs[0])
    hsum2.inputs[1].default_value = -0.2
    L.new(hsum.outputs[0], hsum2.inputs[2])
    bump = node(nt, "ShaderNodeBump", (-550, 500))
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.0025
    L.new(hsum2.outputs[0], bump.inputs["Height"])
    normal = bump.outputs[0]

    def mk(spec, x):
        if spec["type"] == "metal":
            return metal_bsdf(nt, spec, _Wrap(sh, 1), _Wrap(sh, 2), nz, normal, x)
        if spec["type"] == "enamel":
            return enamel_bsdf(nt, spec, nz, normal, x)
        return stone_bsdf(nt, spec, nz, normal, x)

    out = mk(mats["base"], 0)
    y = 0
    for slot in (0, 1, 2, 3):
        if slot in mats:
            s = mk(mats[slot], 300 + 300 * slot)
            mx = node(nt, "ShaderNodeMixShader", (600 + 300 * slot, 0))
            L.new(sm.outputs[slot] if slot < 3 else sa.outputs[1], mx.inputs[0])
            L.new(out, mx.inputs[1])
            L.new(s, mx.inputs[2])
            out = mx.outputs[0]
    tr = node(nt, "ShaderNodeBsdfTransparent", (1600, 200))
    fin = node(nt, "ShaderNodeMixShader", (1800, 0))
    L.new(sa.outputs[0], fin.inputs[0])
    L.new(tr.outputs[0], fin.inputs[1])
    L.new(out, fin.inputs[2])
    o = node(nt, "ShaderNodeOutputMaterial", (2000, 0))
    L.new(fin.outputs[0], o.inputs["Surface"])
    return mat


class _Wrap:
    """Make a Separate Color channel look like a node with one output."""

    def __init__(self, n, i):
        self.outputs = [n.outputs[i]]


def gem_mesh(g, scale_z=1.0):
    outline = g["outline"]
    n = len(outline)
    zg = g["z"]
    bm = bmesh.new()

    def ring(s, z, rot_half=False):
        vs = []
        for i in range(n):
            if rot_half:
                a = outline[i]
                b = outline[(i + 1) % n]
                x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            else:
                x, y = outline[i]
            vs.append(bm.verts.new((g["cx"] + s * x, g["cy"] + s * y, z)))
        return vs

    def band(a, b, zig):
        for i in range(n):
            j = (i + 1) % n
            if zig:
                bm.faces.new((a[i], a[j], b[i]))
                bm.faces.new((b[i], a[j], b[j]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))

    kind = g["kind"]
    cr, pv = g["crown"], g["pav"]
    gir_top = ring(1.0, zg + 0.004)
    gir_bot = ring(1.0, zg - 0.004)
    band(gir_bot, gir_top, False)
    if kind == "step":
        r1 = ring(0.86, zg + cr * 0.55)
        tb = ring(0.70, zg + cr)
        band(gir_top, r1, False)
        band(r1, tb, False)
        bm.faces.new(tb)
        p1 = ring(0.7, zg - pv * 0.5)
        p2 = ring(0.35, zg - pv * 0.85)
        band(p1, gir_bot, False)
        band(p2, p1, False)
        bm.faces.new(list(reversed(p2)))
    elif kind == "cabochon":
        prev = gir_top
        steps = 7
        for k in range(1, steps):
            t = k / steps
            s = math.cos(t * math.pi / 2)
            r = ring(s, zg + cr * math.sin(t * math.pi / 2))
            band(prev, r, False)
            prev = r
        bm.faces.new(prev)
        bm.faces.new(list(reversed(gir_bot)))
    else:  # brilliant / star
        tb = ring(0.58 if kind == "brilliant" else 0.42, zg + cr, rot_half=False)
        mid = ring(0.86 if kind == "brilliant" else 0.80, zg + cr * 0.45, rot_half=True)
        band(gir_top, mid, True)
        band(mid, tb, True)
        bm.faces.new(tb)
        pm = ring(0.55, zg - pv * 0.55, rot_half=True)
        band(pm, gir_bot, True)
        cul = bm.verts.new((g["cx"], g["cy"], zg - pv))
        for i in range(n):
            bm.faces.new((pm[(i + 1) % n], pm[i], cul))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("gem")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("gem", me)
    bpy.context.collection.objects.link(ob)
    if kind == "cabochon":
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob.visible_shadow = False

    mat = bpy.data.materials.new("glass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = node(nt, "ShaderNodeBsdfPrincipled", (0, 0))
    b.inputs["Base Color"].default_value = (*g["color"], 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.0 if kind != "cabochon" else 0.05
    b.inputs["IOR"].default_value = g["ior"]
    vol = node(nt, "ShaderNodeVolumeAbsorption", (0, -300))
    vol.inputs["Color"].default_value = (*g["color"], 1)
    vol.inputs["Density"].default_value = g["density"]
    o = node(nt, "ShaderNodeOutputMaterial", (300, 0))
    nt.links.new(b.outputs[0], o.inputs["Surface"])
    nt.links.new(vol.outputs[0], o.inputs["Volume"])
    me.materials.append(mat)
    return ob


def world_and_lights():
    w = bpy.data.worlds.new("studio")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    L = nt.links
    tc = node(nt, "ShaderNodeTexCoord", (-900, 0))
    # softbox: bright blob above and to the upper left, plus a dim horizon band
    dot = node(nt, "ShaderNodeVectorMath", (-700, 100))
    dot.operation = "DOT_PRODUCT"
    v = np.array([-0.45, 0.45, 0.77])
    v = v / np.linalg.norm(v)
    dot.inputs[1].default_value = tuple(v)
    L.new(tc.outputs["Generated"], dot.inputs[0])
    soft_ = node(nt, "ShaderNodeMapRange", (-500, 100))
    soft_.inputs[1].default_value = 0.80
    soft_.inputs[2].default_value = 0.98
    soft_.inputs[3].default_value = 0.0
    soft_.inputs[4].default_value = 2.5
    L.new(dot.outputs["Value"], soft_.inputs[0])
    sep = node(nt, "ShaderNodeSeparateXYZ", (-700, -200))
    L.new(tc.outputs["Generated"], sep.inputs[0])
    sky = node(nt, "ShaderNodeMapRange", (-500, -200))
    sky.inputs[1].default_value = -0.2
    sky.inputs[2].default_value = 1.0
    sky.inputs[3].default_value = 0.01
    sky.inputs[4].default_value = 0.22
    L.new(sep.outputs["Z"], sky.inputs[0])
    # a second, warmer strip light on the right for rim glints
    dot2 = node(nt, "ShaderNodeVectorMath", (-700, 400))
    dot2.operation = "DOT_PRODUCT"
    v2 = np.array([0.8, -0.2, 0.55])
    dot2.inputs[1].default_value = tuple(v2 / np.linalg.norm(v2))
    L.new(tc.outputs["Generated"], dot2.inputs[0])
    strip = node(nt, "ShaderNodeMapRange", (-500, 400))
    strip.inputs[1].default_value = 0.85
    strip.inputs[2].default_value = 0.97
    strip.inputs[3].default_value = 0.0
    strip.inputs[4].default_value = 1.6
    L.new(dot2.outputs["Value"], strip.inputs[0])
    add = node(nt, "ShaderNodeMath", (-300, 0))
    add.operation = "ADD"
    L.new(soft_.outputs[0], add.inputs[0])
    L.new(sky.outputs[0], add.inputs[1])
    add2 = node(nt, "ShaderNodeMath", (-150, 0))
    add2.operation = "ADD"
    L.new(add.outputs[0], add2.inputs[0])
    L.new(strip.outputs[0], add2.inputs[1])
    bg = node(nt, "ShaderNodeBackground", (100, 0))
    bg.inputs["Color"].default_value = (1.0, 0.98, 0.95, 1)
    L.new(add2.outputs[0], bg.inputs["Strength"])
    o = node(nt, "ShaderNodeOutputWorld", (300, 0))
    L.new(bg.outputs[0], o.inputs["Surface"])

    def area(name, loc, size, energy, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.size = size
        ld.energy = energy
        ld.color = color
        ob = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(ob)
        ob.location = loc
        d = -np.array(loc, dtype=float)
        d /= np.linalg.norm(d)
        # aim -Z at the origin
        import mathutils
        ob.rotation_euler = mathutils.Vector(d).to_track_quat("-Z", "Y").to_euler()
        return ob

    area("key", (-3.2, 3.2, 3.6), 2.5, 500, (1.0, 0.97, 0.92))
    area("fill", (3.0, -2.0, 4.0), 3.0, 90, (0.92, 0.96, 1.0))


def camera(res):
    import mathutils
    cd = bpy.data.cameras.new("cam")
    cd.lens = 85
    cd.sensor_width = 36
    ob = bpy.data.objects.new("cam", cd)
    bpy.context.collection.objects.link(ob)
    half = 1.0 / 0.92
    dist = half / math.tan(math.atan(18 / 85))
    ob.location = (0, 0, dist)
    ob.rotation_euler = (0, 0, 0)
    bpy.context.scene.camera = ob
    cd.clip_end = 100


def setup_render(res, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 16
    sc.cycles.transmission_bounces = 14
    sc.cycles.glossy_bounces = 8
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.caustics_refractive = False
    sc.render.film_transparent = True
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "AgX"
    for look in ("AgX - Punchy", "Punchy"):
        try:
            sc.view_settings.look = look
            break
        except Exception:
            pass
    sc.view_settings.exposure = 0.0



def coin_body(spec, top=-0.055, bottom=-0.12, r=0.992):
    """Solid metal disc under the relief: the coin's edge and thickness."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=192, radius1=r, radius2=r,
                          depth=top - bottom, matrix=mathutils.Matrix.Translation((0, 0, (top + bottom) / 2)))
    me = bpy.data.meshes.new("body")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("body", me)
    bpy.context.collection.objects.link(ob)
    mat = bpy.data.materials.new("body")
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[v * 0.8 for v in spec["color"]], 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = spec["rough"] * 1.3
    me.materials.append(mat)
    return ob


def shadow_catcher(z=-0.12):
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, z))
    ob = bpy.context.active_object
    ob.is_shadow_catcher = True
    return ob
