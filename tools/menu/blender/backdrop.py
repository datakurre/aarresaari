"""Menu backdrop: a dark, vignetted parchment-and-sea plate (no text).

    blender -b --factory-startup -P tools/menu/blender/backdrop.py -- \
        --out /tmp/menu/backdrop.png --samples 96 --res 720

An old portolan-style sea chart on crumpled parchment: a teal watercolour sea
in the middle (where the coin buttons sit), ragged coasts with ink outlines and
shore hatching toward the edges, rhumb lines from a central hub and a ring of
secondary hubs (sepia, faded red and faded green), a small compass rose on the
land at the lower right, and fold creases. The maps (colour, height,
roughness) are made with numpy and lit in Cycles by a low raking key from the
upper left and a dim overhead pool of light, so the paper relief reads and
the plate falls off into a dark vignette. Opaque, square.
"""

import argparse
import math
import os
import sys

import bpy
import numpy as np

N = 1440                       # texture size (2x a 720 px render)
ax = np.linspace(-1, 1, N, dtype=np.float32)
U, V = np.meshgrid(ax, ax)     # row 0 = bottom (v = -1), as Blender images
RR = np.hypot(U, V)
TH = np.arctan2(V, U)


def srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def value_noise(scale, seed):
    g = np.random.default_rng(seed).random((scale + 2, scale + 2)).astype(np.float32)
    fx = (U + 1) / 2 * scale
    fy = (V + 1) / 2 * scale
    ix, iy = fx.astype(int), fy.astype(int)
    tx, ty = fx - ix, fy - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = g[iy, ix] * (1 - tx) + g[iy, ix + 1] * tx
    b = g[iy + 1, ix] * (1 - tx) + g[iy + 1, ix + 1] * tx
    return a * (1 - ty) + b * ty


def fbm(base, octaves, seed, gain=0.5):
    out = np.zeros_like(U)
    amp, tot = 1.0, 0.0
    for i in range(octaves):
        out += amp * (value_noise(base * 2 ** i, seed + i) * 2 - 1)
        tot += amp
        amp *= gain
    return out / tot


def line_mask(field, level, width_px):
    """Anti-aliased iso-line of a scalar field, width in texels."""
    gy, gx = np.gradient(field)
    g = np.hypot(gx, gy) + 1e-6
    d = np.abs(field - level) / g
    return np.clip(1 - (d - width_px / 2), 0, 1)


def ray_lines(hx, hy, n, width_px, offset=0.0):
    """n straight lines through (hx, hy) at angles offset + k*pi/n."""
    px = 2.0 / N
    out = np.zeros_like(U)
    for k in range(n):
        a = offset + k * math.pi / n
        d = np.abs(-math.sin(a) * (U - hx) + math.cos(a) * (V - hy)) / px
        out = np.maximum(out, np.clip(1 - (d - width_px / 2), 0, 1))
    return out


def over(col, rgb, a):
    a = a[..., None]
    return col * (1 - a) + rgb * a


def maps():
    # ------------------------------------------------ land / sea
    n = fbm(3, 6, 1, 0.55)
    # domain-warped edge distance: ragged bays and headlands, not a blob
    wu = U + 0.22 * fbm(2, 4, 101)
    wv = V + 0.22 * fbm(2, 4, 102)
    edge = 0.55 * np.maximum(np.abs(wu), np.abs(wv)) + 0.45 * np.hypot(wu, wv)
    L = 0.6 * n + 1.5 * (edge - 0.76)
    # two islands in the outer sea, away from the coin row
    for cx, cy, r in ((-0.52, 0.46, 0.15), (0.56, -0.26, 0.11), (0.44, 0.58, 0.09), (-0.58, -0.40, 0.09),
                      (-0.10, -0.66, 0.07), (0.62, 0.16, 0.06)):
        L = np.maximum(L, 0.35 * n + 1.4 * (r - np.hypot(U - cx, V - cy)))
    # keep the rose corner on land
    L = np.maximum(L, 0.9 * (0.30 - np.hypot(U - 0.70, V + 0.70)))
    land = smooth(-0.004, 0.004, L)
    sea = 1 - land

    # ------------------------------------------------ parchment
    stain = fbm(4, 5, 20)
    fib = fbm(40, 3, 30)
    col = np.empty((N, N, 3), np.float32)
    base = srgb("#e8d3a2")
    dark = srgb("#c9a96a")
    t = smooth(-0.3, 0.6, stain)[..., None]
    col[:] = base * (1 - t) + dark * t
    col *= (1 + 0.05 * fib)[..., None]
    # foxing spots
    fox = smooth(0.55, 0.75, fbm(12, 3, 40))
    col = over(col, srgb("#a7773e"), 0.35 * fox)
    # land washes: sand at the coast, faded green inland
    col = over(col, srgb("#e2cb93"), 0.55 * land * (1 - smooth(0.0, 0.12, L)))
    green = smooth(0.0, 0.4, fbm(5, 4, 50)) * smooth(0.10, 0.25, L)
    col = over(col, srgb("#8f9e66"), 0.45 * green)

    # ------------------------------------------------ sea wash (watercolour)
    depth = smooth(0.0, 0.45, -L)
    wash_n = fbm(6, 5, 60)
    sea_col = srgb("#5b9a92") * (1 - depth[..., None]) + srgb("#163a42") * depth[..., None]
    wash = sea * (0.82 + 0.15 * wash_n)
    # pigment pooling at the wash edge
    pool = sea * np.exp(-((-L) / 0.03) ** 2)
    col = over(col, sea_col, np.clip(wash, 0, 1))
    col = over(col, srgb("#1d4a4f"), 0.45 * pool)

    # ------------------------------------------------ ink
    sepia = srgb("#3b2a1a")
    red = srgb("#9c3b2b")
    grn = srgb("#3f6a3a")
    # rhumb lines: central hub and 16 hubs on a ring
    hubs = [(0.0, 0.0)] + [(0.78 * math.cos(k * math.pi / 8), 0.78 * math.sin(k * math.pi / 8)) for k in range(16)]
    rh_s = np.zeros_like(U)
    rh_r = np.zeros_like(U)
    rh_g = np.zeros_like(U)
    for i, (hx, hy) in enumerate(hubs):
        w = 1.6 if i == 0 else 1.1
        rh_s = np.maximum(rh_s, ray_lines(hx, hy, 4, w))
        rh_r = np.maximum(rh_r, ray_lines(hx, hy, 4, w * 0.9, math.pi / 8))
        if i == 0:
            rh_g = np.maximum(rh_g, ray_lines(hx, hy, 8, w * 0.8, math.pi / 16))
    fade = 0.25 + 0.75 * smooth(0.05, 0.9, RR)        # faint under the coins
    col = over(col, grn, 0.45 * rh_g * fade)
    col = over(col, red, 0.60 * rh_r * fade)
    col = over(col, sepia, 0.65 * rh_s * fade)
    # hub ring
    col = over(col, sepia, 0.5 * line_mask(RR, 0.78, 1.4))
    # coast: shore hatching in the sea, then the ink outline
    for lv, a in ((-0.03, 0.55), (-0.065, 0.38), (-0.11, 0.22), (-0.17, 0.12)):
        col = over(col, srgb("#e6efe0"), a * line_mask(L, lv, 1.3))
    col = over(col, sepia, 1.0 * line_mask(L, 0.0, 3.4))
    # tiny ink hachures inland (hills)
    hills = smooth(0.25, 0.35, L) * (0.5 + 0.5 * np.sin(U * 260 + 4 * n)) * smooth(0.2, 0.5, fbm(8, 3, 70))
    col = over(col, sepia, 0.25 * hills)

    # ------------------------------------------------ compass rose (lower right, on land)
    hx, hy, ro = 0.70, -0.70, 0.17
    pr = np.hypot(U - hx, V - hy)
    pth = np.arctan2(V - hy, U - hx)
    for pts, rout, rin, rot in ((8, ro * 0.7, ro * 0.18, math.pi / 8), (4, ro, ro * 0.2, 0.0)):
        seg = 2 * math.pi / pts
        phi = ((pth - rot + seg / 2) % seg) - seg / 2
        prof = rout + (rin - rout) * np.abs(phi) / (seg / 2)
        inside = smooth(1.0, -1.0, (pr - prof) / (2.0 / N))
        col = over(col, srgb("#f3e6c4"), inside * (phi < 0))
        col = over(col, red if pts == 4 else sepia, 0.85 * inside * (phi >= 0))
        col = over(col, sepia, 0.8 * inside * np.clip(1 - np.abs(phi) / (2.0 / N / np.maximum(pr, 1e-3)), 0, 1))
    col = over(col, sepia, 0.8 * line_mask(pr, ro * 1.08, 1.6))
    col = over(col, sepia, 0.6 * line_mask(pr, ro * 1.16, 1.0))
    col = over(col, srgb("#c9a14a"), smooth(1, -1, (pr - ro * 0.05) / (2.0 / N)))

    # ------------------------------------------------ age: burnt rim + darkening
    burn = smooth(0.70, 1.02, np.maximum(np.abs(U), np.abs(V)) + 0.06 * fbm(10, 4, 80))
    col = over(col, srgb("#3a2414"), 0.85 * burn)
    col *= (0.62 * (0.30 + 0.70 * (1 - smooth(0.25, 1.30, RR))))[..., None]

    # ------------------------------------------------ height + roughness
    crumple = 1 - np.abs(fbm(2, 5, 90, 0.5))            # ridged noise: creases
    folds = np.zeros_like(U)
    for fx in (-1 / 3, 1 / 3):
        folds -= np.exp(-((U - fx) / 0.012) ** 2)
    folds -= np.exp(-((V - 0.0) / 0.012) ** 2)
    height = 0.6 * crumple + 0.08 * fib + 0.18 * folds - 0.05 * sea * wash_n
    rough = 0.85 - 0.12 * sea
    col = np.clip(col, 0, 1)
    return to_lin(col), height, rough


def image(name, rgb, colorspace="Non-Color"):
    img = bpy.data.images.new(name, N, N, alpha=True, float_buffer=True)
    img.colorspace_settings.name = colorspace
    px = np.ones((N, N, 4), np.float32)
    if rgb.ndim == 2:
        px[..., 0] = px[..., 1] = px[..., 2] = rgb
    else:
        px[..., :3] = rgb
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def build(res, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col, height, rough = maps()
    # colour is stored linear in a float image
    i_c = image("col", col, "Linear Rec.709")
    h = (height - height.min()) / (height.max() - height.min())
    i_h = image("hgt", h)
    i_r = image("rgh", rough)

    bpy.ops.mesh.primitive_plane_add(size=2)
    plane = bpy.context.active_object
    mat = bpy.data.materials.new("chart")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    L = nt.links
    tc = node(nt, "ShaderNodeTexCoord")

    def tex(img):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        t.extension = "EXTEND"
        L.new(tc.outputs["UV"], t.inputs["Vector"])
        return t

    tcol, thgt, trgh = tex(i_c), tex(i_h), tex(i_r)
    b = node(nt, "ShaderNodeBsdfPrincipled")
    b.inputs["Specular IOR Level"].default_value = 0.35
    L.new(tcol.outputs["Color"], b.inputs["Base Color"])
    L.new(trgh.outputs["Color"], b.inputs["Roughness"])
    bump = node(nt, "ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.008
    L.new(thgt.outputs["Color"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    L.new(b.outputs[0], o.inputs["Surface"])
    plane.data.materials.append(mat)

    # lights: raking warm key from the upper left, dim overhead pool, almost no world
    w = bpy.data.worlds.new("dark")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.04, 0.03, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    bpy.context.scene.world = w

    import mathutils
    ld = bpy.data.lights.new("key", "SUN")
    ld.energy = 2.2
    ld.angle = math.radians(4)
    ld.color = (1.0, 0.86, 0.66)
    k = bpy.data.objects.new("key", ld)
    bpy.context.collection.objects.link(k)
    d = mathutils.Vector((0.75, -0.75, -0.42)).normalized()     # from upper left, low
    k.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    ld2 = bpy.data.lights.new("pool", "SPOT")
    ld2.energy = 260
    ld2.spot_size = math.radians(85)
    ld2.spot_blend = 1.0
    ld2.shadow_soft_size = 0.4
    ld2.color = (1.0, 0.93, 0.80)
    p = bpy.data.objects.new("pool", ld2)
    bpy.context.collection.objects.link(p)
    p.location = (0, 0.05, 1.6)

    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = 2.0
    cam = bpy.data.objects.new("cam", cd)
    bpy.context.collection.objects.link(cam)
    cam.location = (0, 0, 3)
    bpy.context.scene.camera = cam

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.render.film_transparent = False
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "Standard"   # palette hex values come out as written
    sc.view_settings.look = "None"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--res", type=int, default=720)
    a = ap.parse_args(argv)
    build(a.res, a.samples)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    bpy.context.scene.render.filepath = a.out
    bpy.ops.render.render(write_still=True)
    print("WROTE", a.out)


main()
