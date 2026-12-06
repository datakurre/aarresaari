"""The two menu coin buttons (theme chooser), rendered with Blender Cycles.

    blender -b --factory-startup -P tools/menu/blender/coins.py -- \
        --out /tmp/menu --samples 96 --res 512 [--only pirate|moon|christmas|jungle|martian|subnautical]

Writes <out>/coin-<name>.png (RGBA, transparent background) for pirate (gold
doubloon), moon (silver lunar token), christmas (frosted snowflake coin), jungle (bronze-gold
leaf coin), martian (rusty copper planet-and-moons coin), and subnautical (diving-brass
spiral-shell coin).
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


def christmas():
    """Frosted silver coin with a raised snowflake on spruce-green enamel."""
    c = Coin(rim_in=0.90, rim_h=0.06, notches=180)
    c.beads(0.855, 80, 0.014, 0.028)
    c.star_ring(0.77, 24, 0.032, 0.03)
    for rr in (0.70, 0.65):
        c.raise_(plateau(np.abs(R - rr) - 0.008, 0.022, 0.008))
    field = R < 0.63
    c.h = np.where(field, -0.014, c.h)

    flake = np.zeros_like(X)
    for i in range(6):
        a = i * math.pi / 3
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = -uy, ux
        arm = sd_capsule(0, 0, 0.50 * ux, 0.50 * uy, 0.035)
        flake = np.maximum(flake, chisel(arm, 0.085, 0.022))
        for rr in (0.26, 0.39):
            bx, by = rr * ux, rr * uy
            for side in (-1, 1):
                branch = sd_capsule(bx, by,
                                    bx - side * 0.10 * ux + 0.10 * nx,
                                    by - side * 0.10 * uy + 0.10 * ny, 0.018)
                flake = np.maximum(flake, chisel(branch, 0.055, 0.014))
    c.raise_(flake - 0.014)

    # Small cranberry enamel beads make the six points read at button size.
    berries = np.zeros_like(X)
    for i in range(6):
        a = math.pi / 6 + i * math.pi / 3
        px, py = 0.57 * math.cos(a), 0.57 * math.sin(a)
        berries = np.maximum(berries, plateau(sd_circle(px, py, 0.025), 0.025, 0.02))
    c.raise_(berries - 0.014)
    c.layer(0, blur((berries > 0.002).astype(np.float32), 1))
    c.layer(1, blur((field & (flake < 0.002) & (berries < 0.002)).astype(np.float32), 1))
    return c, {"base": dict(SILVER, rough=0.2),
               0: dict(GOLD_BRIGHT, color=srgb("#b63c50"), rough=0.2),
               1: enamel(srgb("#285b4c"), 0.16)}


def _leaf(cx, cy, ang, half_len, half_w):
    """A pointed leaf (vesica) distance field, long axis at angle ang."""
    rr = (half_len ** 2 + half_w ** 2) / (2 * half_w)
    nx, ny = -math.sin(ang), math.cos(ang)
    off = rr - half_w
    return np.maximum(sd_circle(cx + nx * off, cy + ny * off, rr), sd_circle(cx - nx * off, cy - ny * off, rr))


def jungle():
    """Bronze-gold coin with three raised gold leaves on canopy-green enamel."""
    c = Coin(rim_in=0.90, rim_h=0.06, notches=180)
    c.beads(0.855, 80, 0.014, 0.028)
    for rr in (0.75, 0.68):
        c.raise_(plateau(np.abs(R - rr) - 0.008, 0.022, 0.008))
    field = R < 0.66
    c.h = np.where(field, -0.014, c.h)
    leaves = np.full_like(X, 9.0)
    relief = np.zeros_like(X)
    for a in (math.radians(100), math.radians(220), math.radians(340)):
        cx, cy = 0.27 * math.cos(a), 0.27 * math.sin(a) - 0.03
        sd = _leaf(cx, cy, a, 0.29, 0.12)
        relief = np.maximum(relief, plateau(sd, 0.05, 0.015) + plateau(sd, 0.04, 0.12))
        ux, uy = math.cos(a), math.sin(a)
        c.carve(np.maximum(sd_capsule(cx - ux * 0.25, cy - uy * 0.25, cx + ux * 0.25, cy + uy * 0.25, 0.007), sd),
                0.02, 0.006)
        leaves = np.minimum(leaves, sd)
    c.raise_(relief - 0.014)
    # A small terracotta bead joins the three leaves.
    bead = plateau(sd_circle(0, -0.03, 0.06), 0.05, 0.04)
    c.raise_(bead - 0.014)
    c.layer(0, blur((sd_circle(0, -0.03, 0.06) < 0.002).astype(np.float32), 1))
    c.layer(1, blur((field & (leaves > 0.002) & (sd_circle(0, -0.03, 0.06) > 0.002)).astype(np.float32), 1))
    return c, {"base": dict(GOLD, rough=0.24),
               0: enamel(srgb("#bd694d"), 0.2),
               1: enamel(srgb("#285b42"), 0.16)}


COPPER = dict(GOLD, color=(0.90, 0.52, 0.36), rough=0.28, tarnish=(0.20, 0.07, 0.04))


def martian():
    """Rusty copper coin: a raised cratered planet on a tilted orbit with two
    small moons, on night-navy enamel with a rust enamel ring."""
    c = Coin(rim_in=0.90, rim_h=0.06, notches=180)
    c.beads(0.855, 80, 0.014, 0.028)
    c.star_ring(0.77, 20, 0.03, 0.03)
    ring = np.maximum(R - 0.715, 0.67 - R)
    c.carve(ring, 0.02, 0.006)
    field = R < 0.66
    c.h = np.where(field, -0.014, c.h)
    planet = sd_circle(-0.04, -0.02, 0.30)
    c.raise_(plateau(planet, 0.05, 0.02) + plateau(planet, 0.03, 0.28) - 0.014)
    for px, py, rr in ((-0.14, 0.08, 0.065), (0.08, -0.14, 0.05), (-0.18, -0.18, 0.035), (0.10, 0.12, 0.03)):
        c.carve(sd_circle(px, py, rr), 0.022, rr)
    orbit = np.abs(np.hypot(X + 0.04, (Y + 0.02) / 0.5) - 0.52) - 0.012
    orbit = np.maximum(orbit, -(planet + 0.01) * ((Y + 0.02) > 0))
    c.raise_(plateau(orbit, 0.022, 0.01) - 0.014)
    m1, m2 = sd_circle(0.44, 0.10, 0.06), sd_circle(-0.50, -0.20, 0.045)
    c.raise_(plateau(np.minimum(m1, m2), 0.06, 0.04) - 0.014)
    relief = (planet < 0.002) | (orbit < 0.002) | (m1 < 0.002) | (m2 < 0.002)
    c.layer(1, blur((field & ~relief).astype(np.float32), 1))
    c.layer(0, blur(soft(ring + 0.004) * (c.h < -0.012), 1))
    return c, {"base": COPPER,
               0: enamel(srgb("#a84f3b"), 0.2),
               1: enamel(srgb("#172534"), 0.16)}


BRASS = dict(GOLD, color=(0.86, 0.68, 0.36), rough=0.26, tarnish=(0.10, 0.15, 0.10))


def subnautical():
    """Diving-brass coin: a raised spiral seashell and rising bubbles on
    abyssal-navy enamel, inside a teal enamel ring (a porthole rim)."""
    c = Coin(rim_in=0.90, rim_h=0.06, notches=180)
    c.beads(0.855, 80, 0.014, 0.028)
    for i in range(12):
        a = i * 2 * math.pi / 12
        c.raise_(plateau(sd_circle(0.775 * math.cos(a), 0.775 * math.sin(a), 0.03), 0.04, 0.03))
    ring = np.maximum(R - 0.735, 0.68 - R)
    c.carve(ring, 0.02, 0.006)
    field = R < 0.67
    c.h = np.where(field, -0.014, c.h)
    # A logarithmic spiral shell: whorls of growing width along the spiral.
    cx, cy = -0.04, -0.02
    shell = np.full_like(X, 9.0)
    seams = np.full_like(X, 9.0)
    pts = []
    for i in range(90):
        u = i / 89
        a = 0.3 + u * 2.9 * math.pi
        rr = 0.03 * math.exp(0.3 * (a - 0.3))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a), 0.02 + 0.11 * u ** 1.4))
    for (ax_, ay, ra), (bx, by, rb) in zip(pts[:-1], pts[1:]):
        shell = np.minimum(shell, sd_capsule(ax_, ay, bx, by, (ra + rb) / 2))
        seams = np.minimum(seams, sd_capsule(ax_, ay, bx, by, 0.006))
    c.raise_(plateau(shell, 0.05, 0.015) + plateau(shell, 0.035, 0.18) - 0.014)
    for k in range(9):
        ax_, ay, ra = pts[20 + k * 8]
        a = math.atan2(ay - cy, ax_ - cx)
        c.carve(np.maximum(sd_capsule(ax_ - ra * math.cos(a), ay - ra * math.sin(a),
                                      ax_ + ra * math.cos(a), ay + ra * math.sin(a), 0.006), shell), 0.018, 0.006)
    bubbles = np.full_like(X, 9.0)
    for bx, by, rr in ((0.40, 0.30, 0.05), (0.48, 0.48, 0.035), (0.30, 0.52, 0.025), (0.52, 0.16, 0.02)):
        bubbles = np.minimum(bubbles, sd_circle(bx, by, rr))
    c.raise_(plateau(bubbles, 0.055, 0.04) - 0.014)
    relief = (shell < 0.002) | (bubbles < 0.002)
    c.layer(1, blur((field & ~relief).astype(np.float32), 1))
    c.layer(0, blur(soft(ring + 0.004) * (c.h < -0.012), 1))
    return c, {"base": BRASS,
               0: enamel(srgb("#2e7d80"), 0.2),
               1: enamel(srgb("#0f2a3a"), 0.16)}


DESIGNS = {"pirate": pirate, "moon": moon, "christmas": christmas, "jungle": jungle, "martian": martian,
           "subnautical": subnautical}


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
