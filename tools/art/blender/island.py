"""Pirate-theme palm island (pilot), after static/art/island-palm.svg.

    blender -b --factory-startup -P tools/art/blender/island.py -- --out /tmp/island.png

A numpy height field (irregular sandy rim, grassy interior, rocky hill) closed
at sea level by a shadow catcher, four palm trees, a few bushes and rocks.
High three-quarter orthographic view, light from the upper left, transparent
background, 512x400.
"""

import math
import os
import sys

import bmesh
import bpy
import mathutils
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

a = C.args()
C.reset()
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- terrain
NX, NY = 220, 170
XS = np.linspace(-6.2, 6.2, NX)
YS = np.linspace(-4.6, 4.6, NY)
X, Y = np.meshgrid(XS, YS)
TH = np.arctan2(Y, X)
# irregular coastline: radius in an ellipse, wobbled by a few harmonics
wob = 1 + 0.10 * np.sin(3 * TH + 0.7) + 0.06 * np.sin(5 * TH + 2.1) + 0.035 * np.sin(9 * TH + 0.3)
R = np.hypot(X / 5.0, Y / 3.4) / wob


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def bump(cx, cy, s, amp):
    return amp * np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (2 * s * s))


def peak(cx, cy, s, amp):
    d = np.hypot(X - cx, (Y - cy) * 1.2)
    return amp * np.exp(-(d / s) ** 1.3)


H = -0.35 + 0.55 * smooth(1.02, 0.86, R)            # beach rise from the sea
H += 0.22 * smooth(0.82, 0.45, R)                   # grassy interior
hill = peak(1.5, 0.8, 0.95, 1.9) + peak(2.7, 0.1, 0.6, 0.9) + bump(1.9, 0.5, 1.3, 0.25)
grain = (0.06 * np.sin(4.1 * X + 1.3 * Y) * np.sin(3.3 * Y - 0.8 * X)
         + 0.035 * np.sin(9.0 * X + 2.0) * np.cos(8.0 * Y))
H += hill * (1 + 0.6 * grain / 0.06 * 0.25) + grain * smooth(0.95, 0.6, R)

bm = bmesh.new()
verts = [[bm.verts.new((XS[i], YS[j], H[j, i])) for i in range(NX)] for j in range(NY)]
for j in range(NY - 1):
    for i in range(NX - 1):
        bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))


def terrain_material():
    m, nt, out = C._nodes("terrain")
    L = nt.links.new
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Specular IOR Level"].default_value = 0.15
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(geo.outputs["Position"], sep.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 4.0
    L(geo.outputs["Position"], nz.inputs["Vector"])
    # height with a ragged edge between bands
    wob_ = nt.nodes.new("ShaderNodeMath")
    wob_.operation = "MULTIPLY_ADD"
    L(nz.outputs["Fac"], wob_.inputs[0])
    wob_.inputs[1].default_value = 0.16
    L(sep.outputs["Z"], wob_.inputs[2])
    band = nt.nodes.new("ShaderNodeValToRGB")
    cr = band.color_ramp
    cr.interpolation = "CONSTANT"
    stops = [(0.0, "#3b2a1a"), (0.085, "#c9ad74"), (0.13, "#e2cb93"),
             (0.33, "#a8ac74"), (0.39, "#93a26a")]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], C.lin(stops[0][1])
    cr.elements[1].position, cr.elements[1].color = stops[1][0], C.lin(stops[1][1])
    for p, c in stops[2:]:
        e = cr.elements.new(p)
        e.color = C.lin(c)
    L(wob_.outputs[0], band.inputs["Fac"])
    # rock where steep and high
    nrm = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(geo.outputs["Normal"], nrm.inputs[0])
    steep = nt.nodes.new("ShaderNodeMapRange")
    steep.inputs["From Min"].default_value = 0.86
    steep.inputs["From Max"].default_value = 0.80
    L(nrm.outputs["Z"], steep.inputs["Value"])
    high = nt.nodes.new("ShaderNodeMapRange")
    high.inputs["From Min"].default_value = 0.42
    high.inputs["From Max"].default_value = 0.50
    L(wob_.outputs[0], high.inputs["Value"])
    rk = nt.nodes.new("ShaderNodeMath")
    rk.operation = "MULTIPLY"
    L(steep.outputs[0], rk.inputs[0])
    L(high.outputs[0], rk.inputs[1])
    top = nt.nodes.new("ShaderNodeMapRange")       # bare rocky summit
    top.inputs["From Min"].default_value = 1.05
    top.inputs["From Max"].default_value = 1.12
    L(wob_.outputs[0], top.inputs["Value"])
    rk2 = nt.nodes.new("ShaderNodeMath")
    rk2.operation = "MAXIMUM"
    L(rk.outputs[0], rk2.inputs[0])
    L(top.outputs[0], rk2.inputs[1])
    rock = nt.nodes.new("ShaderNodeValToRGB")
    rock.color_ramp.elements[0].color = C.lin("#9a8263")
    rock.color_ramp.elements[1].color = C.lin("#b09a76")
    rock.color_ramp.elements[0].position = 0.4
    rock.color_ramp.elements[1].position = 0.6
    nz2 = nt.nodes.new("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 2.5
    L(geo.outputs["Position"], nz2.inputs["Vector"])
    L(nz2.outputs["Fac"], rock.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L(rk2.outputs[0], mix.inputs["Factor"])
    L(band.outputs["Color"], mix.inputs["A"])
    L(rock.outputs["Color"], mix.inputs["B"])
    # pen hatching on slopes turned away from the sun (diagonal lines in x+y)
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = (-0.55, 0.45, 0.7)
    shade = nt.nodes.new("ShaderNodeMapRange")
    shade.inputs["From Min"].default_value = 0.6
    shade.inputs["From Max"].default_value = 0.35
    L(dot.outputs["Value"], shade.inputs["Value"])
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_profile = "SAW"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 2.2
    wave.inputs["Distortion"].default_value = 0.6
    wave.inputs["Detail"].default_value = 1.0
    L(geo.outputs["Position"], wave.inputs["Vector"])
    lines = nt.nodes.new("ShaderNodeMath")
    lines.operation = "GREATER_THAN"
    L(wave.outputs["Fac"], lines.inputs[0])
    lines.inputs[1].default_value = 0.72
    hm = nt.nodes.new("ShaderNodeMath")
    hm.operation = "MULTIPLY"
    L(lines.outputs[0], hm.inputs[0])
    L(shade.outputs[0], hm.inputs[1])
    hm2 = nt.nodes.new("ShaderNodeMath")
    hm2.operation = "MULTIPLY"
    L(hm.outputs[0], hm2.inputs[0])
    hm2.inputs[1].default_value = 0.55
    above = nt.nodes.new("ShaderNodeMath")       # not on the ink coast band
    above.operation = "GREATER_THAN"
    L(sep.outputs["Z"], above.inputs[0])
    above.inputs[1].default_value = 0.12
    hm3 = nt.nodes.new("ShaderNodeMath")
    hm3.operation = "MULTIPLY"
    L(hm2.outputs[0], hm3.inputs[0])
    L(above.outputs[0], hm3.inputs[1])
    hatch = nt.nodes.new("ShaderNodeMix")
    hatch.data_type = "RGBA"
    L(hm3.outputs[0], hatch.inputs["Factor"])
    L(mix.outputs["Result"], hatch.inputs["A"])
    hatch.inputs["B"].default_value = C.lin("#3b2a1a")
    L(hatch.outputs["Result"], b.inputs["Base Color"])
    L(b.outputs[0], out.inputs["Surface"])
    return m


terrain = C.obj_from_bm("terrain", bm, terrain_material(), smooth=True)
C.outline(terrain, 0.05)


def ground(x, y):
    i = int(round((x - XS[0]) / (XS[1] - XS[0])))
    j = int(round((y - YS[0]) / (YS[1] - YS[0])))
    return float(H[j, i])


# ---------------------------------------------------------------- tubes

def tube(name, pts, rx, ry, mat, seg=8, up=(0, 0, 1)):
    """Closed tube through pts with per-point elliptical radii (rx sideways, ry 'up')."""
    bm = bmesh.new()
    rings = []
    n = len(pts)
    up = mathutils.Vector(up)
    for k, p in enumerate(pts):
        p = mathutils.Vector(p)
        t = (mathutils.Vector(pts[min(k + 1, n - 1)]) - mathutils.Vector(pts[max(k - 1, 0)])).normalized()
        side = t.cross(up)
        if side.length < 1e-4:
            side = t.cross(mathutils.Vector((1, 0, 0)))
        side.normalize()
        nrm = side.cross(t).normalized()
        ring = []
        for s in range(seg):
            ang = 2 * math.pi * s / seg
            ring.append(bm.verts.new(p + side * rx[k] * math.cos(ang) + nrm * ry[k] * math.sin(ang)))
        rings.append(ring)
    for k in range(n - 1):
        for s in range(seg):
            bm.faces.new((rings[k][s], rings[k][(s + 1) % seg], rings[k + 1][(s + 1) % seg], rings[k + 1][s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return C.obj_from_bm(name, bm, mat, smooth=True)


trunk_m = C.paint("trunk", "#7a4a26", "#5e3a1e", noise_scale=14)
frond_m = C.paint("frond", "#5f7f3a", "#4c6b2e", noise_scale=5)
frond_m2 = C.paint("frond2", "#7a9448", "#5f7f3a", noise_scale=5)
nut_m = C.paint("nut", "#5a3a1e")
bush_m = C.paint("bush", "#6f8a45", "#58733a", noise_scale=4)
stone_m = C.paint("stone", "#a6916f", "#8a7458", noise_scale=5)

OUT = 0.04


def palm(x, y, height, lean, lean_dir, seed):
    r = np.random.default_rng(seed)
    z0 = ground(x, y) - 0.05
    ld = mathutils.Vector((math.cos(lean_dir), math.sin(lean_dir), 0))
    pts, rad = [], []
    N = 10
    for k in range(N + 1):
        t = k / N
        p = mathutils.Vector((x, y, z0 + height * t)) + ld * (lean * t ** 1.8)
        pts.append(p)
        rad.append(0.095 - 0.035 * t)
    tr = tube("trunk", pts, rad, rad, trunk_m, seg=8)
    C.outline(tr, OUT * 0.8)
    top = pts[-1]
    nf = 7
    for f in range(nf):
        ang = 2 * math.pi * f / nf + r.uniform(-0.25, 0.25) + seed
        d = mathutils.Vector((math.cos(ang), math.sin(ang), 0))
        Lf = r.uniform(0.85, 1.1)
        rise = r.uniform(0.35, 0.6)
        fp, wx, wy = [], [], []
        M = 9
        for k in range(M + 1):
            s = k / M
            fp.append(top + d * (Lf * s) + mathutils.Vector((0, 0, Lf * (rise * s - 1.05 * s * s))))
            w = 0.15 * math.sin(math.pi * min(0.98, s * 0.95 + 0.03)) ** 0.8 + 0.01
            wx.append(w)
            wy.append(0.025)
        fr = tube("frond", fp, wx, wy, frond_m if f % 2 else frond_m2, seg=6)
        C.outline(fr, OUT * 0.7)
    for k in range(3):
        ang = 2 * math.pi * k / 3 + seed
        C.sphere("nut", 0.065, nut_m, seg=10, rings=6,
                 loc=top + mathutils.Vector((0.08 * math.cos(ang), 0.08 * math.sin(ang), -0.07)))


# palms: a cluster on the left (as in the SVG) and one by the hill
palm(-3.0, 0.5, 1.9, 0.5, 2.6, 1)
palm(-2.2, 1.4, 2.3, 0.4, 1.2, 2)
palm(-1.7, -0.4, 1.7, 0.55, -0.6, 3)
palm(-0.3, -1.9, 1.6, 0.6, -1.2, 4)

for (x, y, s) in [(-0.6, 1.6, 0.28), (-0.35, 1.75, 0.22), (0.4, -0.9, 0.25), (-3.4, -0.9, 0.22),
                  (3.0, -1.3, 0.2), (-1.2, -1.6, 0.18)]:
    b = C.sphere("bush", s, bush_m, m=C.M(scale=(1, 1, 0.75)), seg=12, rings=8,
                 loc=(x, y, ground(x, y) + s * 0.35))
    C.outline(b, OUT * 0.8)

for (x, y, s) in [(3.6, 0.9, 0.22), (3.9, 0.4, 0.15), (2.2, -1.6, 0.17), (-4.1, 0.3, 0.14)]:
    st = C.sphere("rock", s, stone_m, m=C.M(rot=(20, 10, 30), scale=(1.2, 0.9, 0.7)), seg=7, rings=5,
                  loc=(x, y, ground(x, y) + s * 0.2))
    st.data.polygons.foreach_set("use_smooth", [False] * len(st.data.polygons))
    C.outline(st, OUT * 0.8)

# ---------------------------------------------------------------- scene
C.shadow_catcher(60, 0.0)
C.world(strength=0.6)
C.sun((-28, 0, 40), strength=3.4, angle_deg=20)
W, Hh = int(512 * a.scale), int(400 * a.scale)
C.setup_render(W, Hh, a.samples)
cam = C.ortho_camera((0.2, 0.0, 0.3), azimuth_deg=0, elevation_deg=52, ortho_scale=12.4)
C.anchor(cam, (0.2, -0.15, 0.0), 0.5, 0.47)
bpy.context.scene.render.filepath = a.out
bpy.ops.render.render(write_still=True)
print("WROTE", a.out)
