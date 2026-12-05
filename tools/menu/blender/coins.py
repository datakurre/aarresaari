"""The three menu coin buttons (theme chooser), rendered with Blender Cycles.

    blender -b --factory-startup -P tools/menu/blender/coins.py -- \
        --out /tmp/menu --samples 96 --res 512 [--only pirate]

Writes <out>/coin-<name>.png (RGBA, transparent background) for
pirate (gold doubloon after static/coins/pirate-back.svg), moon (silver lunar
token after static/coins/moon-back.svg) and jyvaskyla (birch-and-pine token).
Top-down camera, coin radius 92% of half the frame, light from the upper left,
soft contact shadow toward the lower right. tools/menu/blender/build.sh turns
the PNGs into WebP.
"""

import argparse
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from coinkit import (  # noqa: E402
    GOLD, GOLD_BRIGHT, SILVER, TH, R, X, Y, Coin, blur, build_heightfield, camera, chisel, coin_body,
    coin_material, enamel, plateau, reset, setup_render, shadow_catcher, smin, soft, srgb,
    star_pts, sd_box, sd_capsule, sd_circle, sd_poly, value_noise, world_and_lights,
)

# --------------------------------------------------------------------------
# shapes in local (SVG-like) coordinates: an affine frame over the X, Y grid


def svg_frame(tx, ty, rot_deg, sx, sy):
    """Grid coords in the local frame of an SVG `translate rotate scale`
    (SVG units, y down, 400x400 viewBox, coin r = 184)."""
    gx = 200 + 184 * X - tx
    gy = 200 - 184 * Y - ty
    a = math.radians(rot_deg)
    lx = math.cos(a) * gx + math.sin(a) * gy
    ly = -math.sin(a) * gx + math.cos(a) * gy
    return lx / sx, ly / sy, 184 * min(abs(sx), abs(sy))   # last: local unit -> coin unit divisor


def lsd_poly(PX, PY, V):
    V = np.asarray(V, dtype=np.float32)
    d = (PX - V[0, 0]) ** 2 + (PY - V[0, 1]) ** 2
    s = np.ones_like(PX)
    for i in range(len(V)):
        a, b = V[i], V[i - 1]
        ex, ey = b[0] - a[0], b[1] - a[1]
        wx, wy = PX - a[0], PY - a[1]
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1 = PY >= a[1]
        c2 = PY < b[1]
        c3 = ex * wy > ey * wx
        s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return s * np.sqrt(d)


def lsd_box(PX, PY, x0, y0, x1, y1, rnd=0.0):
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    qx = np.abs(PX - cx) - hx + rnd
    qy = np.abs(PY - cy) - hy + rnd
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rnd


def bezier(p0, p1, p2, p3, n=16):
    out = []
    for i in range(n):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


BLADE = bezier((-7, 46), (-10, 0), (-11, -50), (6, -97)) + bezier((6, -97), (19, -62), (17, -18), (8, 46))


def cutlass(c, rot, mirror, h=0.05):
    """One cutlass of static/coins/pirate-back.svg, as relief."""
    PX, PY, k = svg_frame(200, 203, rot, -1.06 if mirror else 1.06, 1.06)
    blade = lsd_poly(PX, PY, BLADE) / k
    guard = lsd_box(PX, PY, -17, 45, 17, 52, 3.5) / k
    grip = lsd_box(PX, PY, -4.5, 51, 4.5, 71, 3) / k
    pommel = (np.hypot(PX, PY - 74) - 6) / k
    bow = (np.abs(np.hypot(PX - 3, PY - 61) - 15) - 2.6) / k
    bow = np.maximum(bow, -(PX - 3) / k)
    # blade: ridge along the spine (chisel) on a low plateau
    hb = plateau(blade, h * 0.55, 0.012) + chisel(blade, h * 0.35, 0.03)
    hilt = np.minimum.reduce([guard, grip, pommel, bow])
    hh = plateau(hilt, h * 1.1, 0.014)
    c.raise_(np.maximum(hb, hh))
    # fuller: a thin groove down the blade
    PXf, PYf = PX, PY
    fuller = (np.abs(PXf - (2 + 0.06 * PYf)) - 1.3) / k
    fuller = np.maximum(fuller, np.maximum((PYf - 38) / k, -(PYf + 70) / k))
    c.carve(np.maximum(fuller, blade + 0.004), 0.012, 0.004)
    return np.minimum(blade, hilt)


def skull(c, cy, s, h=0.08):
    sk_sd = smin(sd_circle(0, cy + 0.12 * s, 0.33 * s), sd_box(0, cy - 0.17 * s, 0.17 * s, 0.13 * s, 0.07 * s), 0.08 * s)
    sk = plateau(sk_sd, h * 0.75, 0.012) + plateau(sk_sd, h * 0.25 + 0.02, 0.22 * s)
    c.h = np.where(sk_sd < 0.004, np.maximum(c.h, sk), c.h)
    for sx in (-1, 1):
        c.carve(sd_box(sx * 0.125 * s, cy + 0.06 * s, 0.085 * s, 0.07 * s, 0.06 * s), h * 1.1, 0.02)
    c.carve(sd_poly([(0, cy - 0.04 * s), (0.045 * s, cy - 0.11 * s), (-0.045 * s, cy - 0.11 * s)]), h * 0.8, 0.01)
    for tx in (-0.09, -0.03, 0.03, 0.09):
        c.carve(sd_capsule(tx * s, cy - 0.28 * s, tx * s, cy - 0.17 * s, 0.012 * s), h * 0.4, 0.008)
    c.carve(sd_capsule(-0.13 * s, cy - 0.2 * s, 0.13 * s, cy - 0.2 * s, 0.01 * s), h * 0.3, 0.006)
    return sk_sd


# --------------------------------------------------------------------------
# designs


def pirate():
    """Worn gold doubloon: skull and crossed cutlasses in a rope ring,
    16-point compass star, wave guilloche, bead ring, milled rim."""
    c = Coin(rim_in=0.90, rim_h=0.06, notches=160)
    c.beads(0.855, 64, 0.016, 0.03)
    # wave guilloche between rope ring and beads (fine engraved lines)
    wv = np.sin(TH * 8 * 1.0 + np.sin(TH * 16) * 0.6)
    gl = 0.5 + 0.5 * np.cos((R - 0.05 * wv) * 260)
    c.detail += 0.45 * gl * ((R > 0.66) & (R < 0.83))
    # compass star: 4 long, 4 mid, 8 short points between the rope ring and beads
    star = np.zeros_like(X)
    for i in range(16):
        a = math.pi / 2 - i * math.pi / 8
        tip = 0.83 if i % 4 == 0 else (0.78 if i % 2 == 0 else 0.71)
        w = 0.075 if i % 4 == 0 else (0.06 if i % 2 == 0 else 0.04)
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = -uy, ux
        b0 = 0.62
        V = [(tip * ux, tip * uy), (b0 * ux + w * nx, b0 * uy + w * ny), (b0 * ux - w * nx, b0 * uy - w * ny)]
        sd = sd_poly(V)
        star = np.maximum(star, chisel(sd, 0.05 if i % 4 == 0 else 0.04, w * 0.6))
    c.raise_(star)
    # twisted rope ring between two thin rings
    for rr in (0.57, 0.65):
        c.raise_(plateau(np.abs(R - rr) - 0.008, 0.03, 0.008))
    rope = 0.5 + 0.5 * np.cos(TH * 44 + (R - 0.61) * 140)
    band = np.abs(R - 0.61) - 0.028
    c.raise_(plateau(band, 0.034, 0.024) * (0.55 + 0.45 * rope))
    # field: hammered, hatched, a little sunk
    field = R < 0.562
    c.h = np.where(field, c.h - 0.006, c.h)
    c.detail += 0.35 * (0.5 + 0.5 * np.sin(Y * 420)) * field
    c.detail += 0.5 * blur(np.random.default_rng(3).random(X.shape).astype(np.float32), 2) * field
    # cutlasses behind, skull in front
    sw = np.minimum(cutlass(c, -40, False), cutlass(c, 40, True))
    sk = skull(c, 0.04, 0.57)
    relief = soft(np.minimum(sw, sk) - 0.002)
    # antique gold field, bright relief
    c.layer(0, blur((field & (relief < 0.5)).astype(np.float32), 1))
    return c, {"base": dict(GOLD_BRIGHT, color=srgb("#f2c45a"), rough=0.22),
               0: dict(GOLD, color=srgb("#b0782a"), rough=0.45, tarnish=(0.12, 0.06, 0.015))}


def moon():
    """Silver lunar token: crescent and five-star cluster on a midnight
    enamel field, ring of 24 stars, concentric rings, bead ring, milled rim."""
    c = Coin(rim_in=0.90, rim_h=0.06, notches=180)
    c.beads(0.855, 80, 0.013, 0.026)
    c.star_ring(0.77, 24, 0.034, 0.032)
    for rr in (0.69, 0.655):
        c.raise_(plateau(np.abs(R - rr) - 0.007, 0.026, 0.007))
    # rosette guilloche between the rings and the star ring
    ros = 0.5 + 0.5 * np.cos(R * 300 + 2.2 * np.sin(TH * 24))
    c.detail += 0.5 * ros * ((R > 0.70) & (R < 0.84))
    field = R < 0.64
    c.h = np.where(field, -0.014, c.h)
    # crescent (opening to the upper right), with craters
    d1 = sd_circle(-0.06, -0.02, 0.47)
    d2 = sd_circle(0.15, 0.10, 0.41)
    cres = np.maximum(d1, -d2)
    c.raise_(plateau(cres, 0.04, 0.012) + plateau(cres, 0.05, 0.2) - 0.014)
    for px, py, rr in ((-0.36, -0.16, 0.055), (-0.20, -0.38, 0.04), (-0.42, 0.14, 0.035), (-0.05, -0.44, 0.025)):
        cr = sd_circle(px, py, rr)
        c.carve(cr, 0.02, rr)
        c.raise_(np.where(np.abs(cr) < 0.008, c.h + 0.006, 0) * (cres < 0))
    # five-star cluster in the crescent's arms
    stars = [(0.30, 0.30, 0.12), (0.43, -0.10, 0.075), (0.14, -0.22, 0.06), (0.05, 0.50, 0.055), (0.48, 0.15, 0.04)]
    st = np.zeros_like(X)
    for px, py, s in stars:
        st = np.maximum(st, chisel(sd_poly(star_pts(px, py, 5, s, s * 0.42)), 0.07, s * 0.4))
    c.raise_(st - 0.014)
    # tiny flecks
    fl = np.zeros_like(X)
    g = np.random.default_rng(11)
    for _ in range(22):
        a, rr = g.random() * 2 * math.pi, 0.2 + 0.4 * math.sqrt(g.random())
        fx, fy = rr * math.cos(a), rr * math.sin(a)
        if fx < 0.15 and abs(math.hypot(fx + 0.06, fy + 0.02) - 0.44) < 0.1:
            continue
        s = 0.007 + 0.008 * g.random()
        fl = np.maximum(fl, plateau(sd_circle(fx, fy, s), 0.02, s))
    c.raise_((fl - 0.014) * field)
    relief = (cres < 0.004) | (st > 0.001) | (fl > 0.001)
    c.layer(1, blur((field & ~relief).astype(np.float32), 1))
    c.layer(0, blur((st > 0.001).astype(np.float32), 1))
    return c, {"base": dict(SILVER, rough=0.2), 0: dict(SILVER, color=(0.97, 0.97, 0.99), rough=0.1),
               1: enamel(srgb("#18204a"), 0.18)}


def jyvaskyla():
    """Birch-and-pine token: a gold pine on forest-green enamel, two silver
    birch leaves, a birch-bark band (white enamel with dark lenticels)."""
    c = Coin(rim_in=0.90, rim_h=0.06, notches=150)
    # birch-bark band: a sunk channel filled with white enamel
    chan = np.maximum(R - 0.86, 0.72 - R)
    c.carve(chan, 0.03, 0.006)
    inband = soft(chan + 0.004)
    # lenticels: short tangential dashes, dark enamel
    g = np.random.default_rng(5)
    dash = np.full_like(X, 9.0)
    for _ in range(70):
        a = g.random() * 2 * math.pi
        rr = 0.735 + 0.11 * g.random()
        ln = 0.02 + 0.06 * g.random() ** 2
        da = ln / rr
        pts = [(rr * math.cos(a + t * da), rr * math.sin(a + t * da)) for t in (-0.5, 0.5)]
        th = 0.004 + 0.006 * g.random()
        dash = np.minimum(dash, sd_capsule(pts[0][0], pts[0][1], pts[1][0], pts[1][1], th))
    bark = soft(dash, 0.003) * inband
    c.add(0.004 * bark)
    c.detail += 0.4 * value_noise(140, 9) * inband
    # thin silver ring inside the band, then the field
    c.raise_(plateau(np.abs(R - 0.695) - 0.009, 0.03, 0.009))
    field = R < 0.68
    c.h = np.where(field, -0.012, c.h)
    # pine: trunk + four stacked tiers with drooping tips
    tiers = []
    for i, (yb, w, ht) in enumerate(((-0.30, 0.36, 0.26), (-0.12, 0.29, 0.24), (0.06, 0.22, 0.22), (0.23, 0.14, 0.24))):
        V = [(0, yb + ht), (w * 0.55, yb + ht * 0.35), (w, yb - 0.02), (w * 0.55, yb + 0.03), (0, yb + 0.01),
             (-w * 0.55, yb + 0.03), (-w, yb - 0.02), (-w * 0.55, yb + ht * 0.35)]
        tiers.append(sd_poly(V))
    trunk = sd_box(0, -0.40, 0.05, 0.12, 0.01)
    pine_sd = np.minimum(np.minimum.reduce(tiers), trunk)
    hp = np.zeros_like(X)
    for i, t in enumerate(tiers):
        hp = np.maximum(hp, chisel(t, 0.06 + 0.01 * i, 0.12))
    hp = np.maximum(hp, plateau(trunk, 0.05, 0.02))
    c.raise_(hp)
    # needle texture on the tiers
    c.detail += 0.5 * (0.5 + 0.5 * np.sin((np.abs(X) * 3 - Y * 2) * 90)) * (pine_sd < 0)
    # two birch leaves either side (ovate, serrated, with veins)
    leaf_sd = np.full_like(X, 9.0)
    for sgn in (-1, 1):
        cx, cy = sgn * 0.42, -0.14
        a = math.radians(90 - sgn * 35)
        ca, sa = math.cos(a), math.sin(a)
        lx = (X - cx) * ca + (Y - cy) * sa        # along the leaf (tip at +)
        ly = -(X - cx) * sa + (Y - cy) * ca
        t = np.clip((lx + 0.17) / 0.34, 0, 1)
        half = 0.105 * np.sin(np.pi * t ** 0.8) * (1 + 0.06 * np.sin(t * 60))
        sd = np.maximum(np.abs(ly) - half, np.maximum(-(lx + 0.17), lx - 0.17)) * 0.8
        leaf = plateau(sd, 0.035, 0.012) + chisel(sd, 0.02, 0.05)
        vein = np.abs(ly) - 0.006
        c.raise_(leaf)
        c.carve(np.maximum(vein, sd + 0.01), 0.012, 0.005)
        veins = np.abs(np.sin((lx - np.abs(ly) * 1.2) * 50)) - 0.12
        c.carve(np.maximum(veins / 50, sd + 0.02), 0.008, 0.004)
        # stalk
        sx0, sy0 = cx - 0.17 * ca, cy - 0.17 * sa
        st = sd_capsule(sx0, sy0, sx0 - 0.07 * ca, sy0 - 0.07 * sa, 0.009)
        c.raise_(plateau(st, 0.03, 0.009))
        leaf_sd = np.minimum(leaf_sd, np.minimum(sd, st))
    # small lake ripples under the pine
    rip = np.zeros_like(X)
    for yy, w in ((-0.56, 0.22), (-0.62, 0.14)):
        sd = np.maximum(np.abs(Y - yy - 0.012 * np.sin(X * 40)) - 0.008, np.abs(X) - w)
        rip = np.maximum(rip, plateau(sd, 0.025, 0.008))
    c.raise_(rip)
    rel = (pine_sd < 0.003) | (leaf_sd < 0.003) | (rip > 0.001)
    c.layer(1, blur((field & ~rel).astype(np.float32), 1))
    c.layer(0, soft(pine_sd - 0.002))
    c.layer(2, inband * (1 - bark))
    c.layer(3, bark)
    return c, {"base": dict(SILVER, rough=0.24),
               0: dict(GOLD_BRIGHT, color=srgb("#f0c869"), rough=0.22),
               1: enamel(srgb("#1f4a33"), 0.2),
               2: enamel(srgb("#f1ede2"), 0.3),
               3: enamel(srgb("#1c2420"), 0.4)}


DESIGNS = {"pirate": pirate, "moon": moon, "jyvaskyla": jyvaskyla}


def render(name, out, res, samples):
    reset()
    c, mats = DESIGNS[name]()
    ob = build_heightfield(c)
    ob.data.materials.append(coin_material(c, mats))
    coin_body(mats["base"])
    shadow_catcher()
    world_and_lights()
    camera(res)
    setup_render(res, samples)
    path = os.path.join(out, "coin-" + name + ".png")
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("WROTE", path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", action="append")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--res", type=int, default=512)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    for name in a.only or list(DESIGNS):
        render(name, a.out, a.res, a.samples)


main()
