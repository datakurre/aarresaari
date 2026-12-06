"""Physically based coin faces for Aarrekartta (Blender Cycles).

Each coin is a height field (computed here with numpy from signed distance
shapes) turned into a dense mesh, plus layer masks that pick the material
(base metal, a second metal, enamels, stone) and a fine "detail" bump map.
Gems are real faceted glass meshes sitting in a bezel cup.

Run (one coin, or all when --only is left out):

    blender -b --factory-startup -P tools/coins/render_faces.py -- \
        --out /tmp/coins --only pirate-topaz --samples 96 --res 800

tools/coins/build.sh renders every coin and converts the PNGs to WebP.
Camera looks straight down; the coin's radius is 92% of half the frame
(the same 184/200 framing as static/coins/*-back.svg). Light from the
upper left. Transparent background.
"""

import argparse
import math
import os
import sys

import bpy
import bmesh
import numpy as np

# --------------------------------------------------------------------------
# height-field toolkit (coin radius = 1, x right, y up)

M = 1536          # texture resolution of the height / mask maps
EXT = 1.02        # maps cover [-EXT, EXT]^2
GRID = 900        # mesh subdivisions of the height field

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
COPPER = dict(type="metal", color=(0.90, 0.52, 0.36), rough=0.30, tarnish=(0.20, 0.07, 0.04))
# Diving-helmet brass with a faint verdigris tarnish in the hollows.
BRASS = dict(type="metal", color=(0.86, 0.68, 0.36), rough=0.28, tarnish=(0.10, 0.15, 0.10))


def enamel(rgb, rough=0.2):
    return dict(type="enamel", color=rgb, rough=rough)


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def round_outline(r, n=16, sx=1.0, sy=1.0, rot=0.0):
    return [(sx * r * math.cos(rot + 2 * math.pi * i / n), sy * r * math.sin(rot + 2 * math.pi * i / n))
            for i in range(n)]


def octagon_outline(w, h, cut):
    return [(w, -h + cut), (w, h - cut), (w - cut, h), (-w + cut, h), (-w, h - cut), (-w, -h + cut),
            (-w + cut, -h), (w - cut, -h)]


def sunburst(c, r0, r1, n, h):
    """Raised alternating rays (a minted sunburst)."""
    a = (TH % (2 * math.pi / n)) / (2 * math.pi / n)
    tri = 1 - np.abs(a - 0.5) * 2          # 0 at ray edges, 1 at centre
    band = soft(np.maximum(r0 - R, R - r1), 0.01)
    c.add(h * np.clip(tri * 1.6 - 0.3, 0, 1) * band)


def lathe(c, r1, k=220, amp=0.35):
    c.detail += amp * (0.5 + 0.5 * np.sin(R * k * math.pi)) * (R < r1)


def sd_leaf(cx, cy, ang, half_len, half_w):
    """A pointed leaf (vesica) centred at (cx, cy), its long axis at angle ang."""
    rr = (half_len ** 2 + half_w ** 2) / (2 * half_w)
    nx, ny = -math.sin(ang), math.cos(ang)
    off = rr - half_w
    return np.maximum(sd_circle(cx + nx * off, cy + ny * off, rr), sd_circle(cx - nx * off, cy - ny * off, rr))


def leaf_relief(c, cx, cy, ang, half_len, half_w, h=0.06):
    """A raised leaf with a carved midrib and side veins; returns its distance field."""
    sd = sd_leaf(cx, cy, ang, half_len, half_w)
    c.raise_(plateau(sd, h * 0.6, 0.015) + plateau(sd, h * 0.4, half_w))
    ux, uy = math.cos(ang), math.sin(ang)
    nx, ny = -uy, ux
    c.carve(np.maximum(sd_capsule(cx - ux * half_len * 0.85, cy - uy * half_len * 0.85,
                                  cx + ux * half_len * 0.85, cy + uy * half_len * 0.85, 0.006), sd), 0.02, 0.006)
    for k in (-0.5, -0.15, 0.2, 0.55):
        bx, by = cx + ux * half_len * k, cy + uy * half_len * k
        for side in (-1, 1):
            ex = bx + ux * half_w * 0.6 + side * nx * half_w * 0.75
            ey = by + uy * half_w * 0.6 + side * ny * half_w * 0.75
            c.carve(np.maximum(sd_capsule(bx, by, ex, ey, 0.004), sd), 0.014, 0.004)
    return sd


def gem_coin(theme, cut, color, ior, deco, density=20.0):
    pirate = theme == "pirate"
    c = Coin()
    base = (COPPER if theme == "martian" else BRASS if theme == "subnautical"
            else GOLD if theme in ("pirate", "christmas", "jungle") else SILVER)
    c.beads(0.815, 60 if pirate else 72, 0.017, 0.03)
    if not pirate:
        c.star_ring(0.735, 16, 0.035, 0.03)
    # decoration around the bezel
    if deco == "rays":
        sunburst(c, 0.42, 0.76, 32, 0.022)
    elif deco == "steps":
        for rr in (0.50, 0.58, 0.66):
            c.raise_(plateau(np.abs(R - rr) - 0.012, 0.022, 0.012))
        for i in range(8):
            a = math.pi / 8 + i * math.pi / 4
            c.raise_(plateau(sd_circle(0.72 * math.cos(a), 0.72 * math.sin(a), 0.03), 0.03, 0.03))
    elif deco == "petals":
        for i in range(12):
            a = i * 2 * math.pi / 12
            px, py = 0.60 * math.cos(a), 0.60 * math.sin(a)
            nx, ny = -math.sin(a) * 0.13, math.cos(a) * 0.13
            sd = np.maximum(sd_circle(px + nx, py + ny, 0.19), sd_circle(px - nx, py - ny, 0.19))
            c.raise_(chisel(sd, 0.04, 0.06))
            c.carve(np.maximum(sd_capsule(px - 0.1 * math.cos(a), py - 0.1 * math.sin(a),
                                          px + 0.1 * math.cos(a), py + 0.1 * math.sin(a), 0.004), sd), 0.01, 0.004)
    elif deco == "aurora":
        wave = np.sin(TH * 9 + R * 30) * 0.5 + 0.5
        c.detail += 0.7 * ((np.abs(((R * 40 + wave * 2.5) % 2) - 1)) < 0.35) * ((R > 0.45) & (R < 0.70))
        c.star_ring(0.56, 8, 0.045, 0.035, points=4)
    elif deco == "leaves":
        for i in range(10):
            a = i * 2 * math.pi / 10 + math.pi / 10
            sd = sd_leaf(0.60 * math.cos(a), 0.60 * math.sin(a), a + math.pi / 2, 0.15, 0.055)
            c.raise_(chisel(sd, 0.04, 0.05))
            c.carve(np.maximum(sd_capsule(0.50 * math.cos(a), 0.50 * math.sin(a),
                                          0.70 * math.cos(a), 0.70 * math.sin(a), 0.004), sd), 0.01, 0.004)
    elif deco == "bubbles":
        # rising bubbles: raised domes of several sizes around the bezel
        for i in range(22):
            a = i * 2.39996
            rr = 0.46 + 0.26 * ((i * 0.618) % 1)
            size = 0.018 + 0.026 * ((i * 0.381) % 1)
            sd = sd_circle(rr * math.cos(a), rr * math.sin(a), size)
            c.raise_(plateau(sd, 0.03, size))
    elif deco == "stars":
        lathe(c, 0.70)
        for i, (px, py, s) in enumerate([(0.55, 0.30, 0.06), (-0.50, 0.40, 0.045), (-0.42, -0.52, 0.055),
                                          (0.40, -0.56, 0.04), (0.62, -0.12, 0.03), (-0.64, -0.05, 0.035),
                                          (0.05, 0.66, 0.035), (-0.08, -0.68, 0.03)]):
            c.raise_(chisel(sd_poly(star_pts(px, py, 4, s, s * 0.32)), 0.035, s * 0.32))
    if cut == "round":
        outline, kind = round_outline(0.34, 16), "brilliant"
    elif cut == "octagon":
        outline, kind = octagon_outline(0.30, 0.36, 0.10), "step"
    else:  # oval
        outline, kind = round_outline(0.30, 16, sx=0.95, sy=1.2), "brilliant"
    c.gem(outline, 0, 0, color, ior, kind, foil=0, density=density)
    # polished silver foil under the gem (as in old foiled settings) keeps it luminous
    mats = {"base": base, 0: dict(SILVER, rough=0.08)}
    return c, mats


def skull_bones(c, cy=0.02, h=0.05, s=1.0):
    bones = np.zeros_like(X)
    for sgn in (1, -1):
        ax_, ay, bx, by = -0.52 * s, -0.52 * s * sgn + cy, 0.52 * s, 0.52 * s * sgn + cy
        sd = sd_capsule(ax_, ay, bx, by, 0.055 * s)
        for ex, ey, dx, dy in ((ax_, ay, 1, sgn), (bx, by, -1, -sgn)):
            nx, ny = -dy / math.sqrt(2), dx / math.sqrt(2)
            for k in (1, -1):
                sd = smin(sd, sd_circle(ex + k * nx * 0.06 * s + dx * 0.02, ey + k * ny * 0.06 * s + dy * 0.02, 0.07 * s), 0.03)
        bones = np.maximum(bones, plateau(sd, h * 0.7, 0.03) + plateau(sd, h * 0.5, 0.09))
    c.raise_(bones)
    skull = smin(sd_circle(0, cy + 0.12 * s, 0.33 * s), sd_box(0, cy - 0.17 * s, 0.17 * s, 0.13 * s, 0.07 * s), 0.08)
    sk = plateau(skull, 0.06, 0.012) + plateau(skull, 0.075, 0.22)
    c.h = np.where(skull < 0.004, np.maximum(c.h, sk), c.h)
    for sx in (-1, 1):
        c.carve(sd_box(sx * 0.125 * s, cy + 0.06 * s, 0.085 * s, 0.07 * s, 0.06 * s), 0.09, 0.03)
    c.carve(sd_poly([(0, cy - 0.04 * s), (0.045 * s, cy - 0.11 * s), (-0.045 * s, cy - 0.11 * s)]), 0.06, 0.015)
    for tx in (-0.09, -0.03, 0.03, 0.09):
        c.carve(sd_capsule(tx * s, cy - 0.28 * s, tx * s, cy - 0.17 * s, 0.01 * s), 0.03, 0.01)
    c.carve(sd_capsule(-0.13 * s, cy - 0.2 * s, 0.13 * s, cy - 0.2 * s, 0.008 * s), 0.02, 0.008)
    return skull


def design(name):
    th, kind = name.split("-", 1)
    pirate = th == "pirate"
    christmas = th == "christmas"
    jungle = th == "jungle"

    if jungle:
        return jungle_design(kind)
    if th == "martian":
        return martian_design(kind)
    if th == "subnautical":
        return subnautical_design(kind)

    if kind in ("topaz", "emerald", "ruby") and christmas:
        cut, col, ior, deco = {
            "topaz": ("round", srgb("#f2c86e"), 1.62, "rays"),
            "emerald": ("octagon", srgb("#4a9a70"), 1.58, "stars"),
            "ruby": ("oval", srgb("#b63c50"), 1.77, "petals"),
        }[kind]
        return gem_coin(th, cut, col, ior, deco, 8.0 if kind == "emerald" else 14.0)

    if kind in ("topaz", "emerald", "ruby") and pirate:
        cut, col, ior, deco = {
            "topaz": ("round", (1.0, 0.72, 0.04), 1.62, "rays"),
            "emerald": ("octagon", (0.12, 0.80, 0.35), 1.58, "steps"),
            "ruby": ("oval", (0.80, 0.02, 0.06), 1.77, "petals"),
        }[kind]
        return gem_coin(th, cut, col, ior, deco, {"topaz": 5.0, "emerald": 7.0, "ruby": 20.0}[kind])

    if kind in ("ruby", "emerald") and not pirate:
        cut, col, ior, deco = {
            "ruby": ("round", srgb("#e2546f"), 1.77, "stars"),
            "emerald": ("octagon", srgb("#8ef5c8"), 1.58, "aurora"),
        }[kind]
        return gem_coin(th, cut, col, ior, deco, 14.0 if kind == "ruby" else 5.0)

    if kind == "pirates" and pirate:
        c = Coin(rim_h=0.05)
        c.beads(0.83, 56, 0.016, 0.028)
        # red enamel channel
        ch = np.maximum(R - 0.79, 0.72 - R)
        c.carve(ch, 0.03, 0.006)
        # hammered field
        c.detail += 0.6 * blur(rng.random(X.shape).astype(np.float32), 3) * (R < 0.72)
        skull_bones(c, cy=0.0, s=1.08)
        c.layer(1, soft(ch + 0.004) * (c.h < -0.02))
        return c, {"base": DARK, 1: enamel(srgb("#c21d34"), 0.25)}

    if kind == "pirates" and christmas:
        c = Coin(rim_h=0.05)
        c.star_ring(0.82, 24, 0.025, 0.025)
        field = R < 0.75
        c.h = np.where(field, -0.012, c.h)
        flake = np.zeros_like(X)
        for i in range(6):
            a = i * math.pi / 3
            ux, uy = math.cos(a), math.sin(a)
            nx, ny = -uy, ux
            arm = sd_capsule(0, 0, 0.52 * ux, 0.52 * uy, 0.027)
            flake = np.maximum(flake, plateau(arm, 0.052, 0.018))
            for rr in (0.27, 0.40):
                bx, by = rr * ux, rr * uy
                for side in (-1, 1):
                    branch = sd_capsule(bx, by, bx - side * 0.105 * ux + 0.105 * nx,
                                        by - side * 0.105 * uy + 0.105 * ny, 0.016)
                    flake = np.maximum(flake, plateau(branch, 0.04, 0.012))
        c.raise_(flake - 0.012)
        # A low cranberry ring and navy enamel field surround the raised flake.
        ring = np.maximum(R - 0.76, 0.70 - R)
        c.carve(ring, 0.024, 0.006)
        c.layer(0, blur((flake > 0.002).astype(np.float32), 1))
        c.layer(1, blur((field & (flake < 0.002)).astype(np.float32), 1))
        c.layer(2, soft(ring + 0.004) * (c.h < -0.015))
        return c, {"base": DARK_SILVER, 0: dict(SILVER, rough=0.2),
                   1: enamel(srgb("#17384c"), 0.16), 2: enamel(srgb("#b63c50"), 0.2)}

    if kind == "pirates":  # moon comet
        c = Coin(rim_h=0.05)
        c.star_ring(0.815, 20, 0.03, 0.028)
        ch = np.maximum(R - 0.76, 0.71 - R)
        c.carve(ch, 0.03, 0.006)
        field = R < 0.71
        hx, hy = 0.18, -0.20
        # tail: three tapering streaks to the upper left
        tail = np.zeros_like(X)
        for off, w, ln in ((0.0, 0.11, 0.78), (0.11, 0.05, 0.6), (-0.11, 0.05, 0.62)):
            ang = math.radians(135)
            ux, uy = math.cos(ang), math.sin(ang)
            nx, ny = -uy, ux
            px, py = X - hx - nx * off, Y - hy - ny * off
            t = px * ux + py * uy
            q = px * nx + py * ny
            width = w * np.clip(1 - t / ln, 0, 1)
            sd = np.maximum(np.abs(q) - width, np.maximum(-t, t - ln))
            tail = np.maximum(tail, plateau(sd, 0.035, 0.03))
        c.raise_(tail)
        head = sd_circle(hx, hy, 0.17)
        c.raise_(plateau(head, 0.04, 0.01) + plateau(head, 0.05, 0.17))
        # grumpy face
        for sx in (-1, 1):
            c.carve(sd_capsule(hx + sx * 0.10, hy + 0.07, hx + sx * 0.03, hy + 0.04, 0.012), 0.03, 0.01)
            c.carve(sd_circle(hx + sx * 0.055, hy + 0.0, 0.02), 0.03, 0.012)
        mth = np.abs(np.hypot(X - hx, Y - hy + 0.16) - 0.11) - 0.011
        mth = np.maximum(mth, -(Y - (hy - 0.07)))
        mth = np.maximum(mth, np.abs(X - hx) - 0.06)
        c.carve(mth, 0.025, 0.01)
        relief = (tail > 0.002) | (head < 0.005)
        # tiny star flecks in the field
        fl = np.zeros_like(X)
        for _ in range(26):
            a, rr = rng.random() * 2 * math.pi, 0.15 + 0.52 * math.sqrt(rng.random())
            fx, fy = rr * math.cos(a), rr * math.sin(a)
            s = 0.008 + 0.01 * rng.random()
            fl = np.maximum(fl, plateau(sd_circle(fx, fy, s), 0.012, s))
        c.raise_(fl * field)
        enam = field & ~relief & (fl < 0.001)
        c.layer(1, blur(enam.astype(np.float32), 1))
        c.layer(0, blur(relief.astype(np.float32), 1))
        c.layer(2, soft(ch + 0.004) * (c.h < -0.02))
        return c, {"base": DARK_SILVER, 0: dict(SILVER, rough=0.22),
                   1: enamel(srgb("#121a3f"), 0.15), 2: enamel(srgb("#e2546f"), 0.2)}

    if kind == "horseshoe":
        c = Coin()
        if christmas:
            c.star_ring(0.815, 20, 0.03, 0.03)
            field = R < 0.77
            c.h = np.where(field, -0.012, c.h)
            snowflake = np.zeros_like(X)
            for i in range(6):
                a = i * math.pi / 3
                ux, uy = math.cos(a), math.sin(a)
                nx, ny = -uy, ux
                snowflake = np.maximum(
                    snowflake,
                    plateau(sd_capsule(0, 0, 0.52 * ux, 0.52 * uy, 0.032), 0.07, 0.022),
                )
                for side in (-1, 1):
                    snowflake = np.maximum(
                        snowflake,
                        plateau(sd_capsule(0.29 * ux, 0.29 * uy,
                                           0.18 * ux + side * 0.11 * nx,
                                           0.18 * uy + side * 0.11 * ny, 0.018), 0.045, 0.014),
                    )
            c.raise_(snowflake - 0.012)
            c.layer(0, blur((snowflake > 0.002).astype(np.float32), 1))
            c.layer(1, blur((field & (snowflake < 0.002)).astype(np.float32), 1))
            return c, {"base": GOLD_BRIGHT, 0: dict(SILVER, rough=0.16),
                       1: enamel(srgb("#285b70"), 0.16)}
        if pirate:
            c.beads(0.815, 60, 0.017, 0.03)
        else:
            c.star_ring(0.815, 20, 0.03, 0.03)
        field = R < 0.775
        c.h = np.where(field, -0.012, c.h)
        relief = np.zeros_like(X)
        if pirate:
            cx, cy, rm, w = 0.0, 0.10, 0.36, 0.095
            dl = np.hypot(X - cx, Y - cy)
            arc = np.abs(dl - rm) - w
            legs = np.maximum(np.abs(np.abs(X - cx) - rm) - w * (1 + 0.15 * np.clip((cy - Y) / 0.5, 0, 1)),
                              -(Y - (cy - 0.48)))
            sd = np.where(Y > cy, arc, legs)
            relief = plateau(sd, 0.05, 0.02) + plateau(sd, 0.02, 0.09)
            groove = np.where(Y > cy, np.abs(dl - rm), np.abs(np.abs(X - cx) - rm)) - 0.012
            groove = np.maximum(groove, -(Y - (cy - 0.44)))
            c.raise_(relief - 0.012)
            c.carve(groove, 0.018, 0.01)
            holes = []
            for a in (25, 60, 120, 155):
                holes.append((cx + rm * math.cos(math.radians(a)), cy + rm * math.sin(math.radians(a))))
            for yy in (cy - 0.15, cy - 0.32):
                holes += [(cx - rm, yy), (cx + rm, yy)]
            for hx_, hy_ in holes:
                c.carve(sd_box(hx_, hy_, 0.018, 0.024, 0.006), 0.035, 0.008)
            shoe = soft(sd)
            stars = [(0.48, 0.50, 0.11), (-0.54, -0.34, 0.08), (0.58, -0.30, 0.05), (-0.50, 0.42, 0.05)]
        else:
            # crescent moon
            d1 = sd_circle(-0.04, 0.0, 0.50)
            d2 = sd_circle(0.18, 0.12, 0.44)
            sd = np.maximum(d1, -d2)
            relief = plateau(sd, 0.035, 0.015) + plateau(sd, 0.04, 0.18)
            c.raise_(relief - 0.012)
            # craters on the crescent
            for px, py, rr in ((-0.36, -0.12, 0.05), (-0.22, -0.36, 0.035), (-0.40, 0.18, 0.03)):
                c.carve(sd_circle(px, py, rr), 0.018, rr)
            shoe = soft(sd)
            stars = [(0.38, 0.42, 0.10), (0.50, -0.20, 0.07), (0.22, -0.52, 0.05), (0.56, 0.12, 0.04),
                     (-0.10, 0.60, 0.04)]
        st = np.zeros_like(X)
        for px, py, s in stars:
            sd_s = sd_poly(star_pts(px, py, 4, s, s * 0.3))
            st = np.maximum(st, chisel(sd_s, 0.05, s * 0.3))
        c.raise_(st - 0.012)
        en = field & (shoe < 0.5) & (st < 0.002)
        c.layer(1, blur(en.astype(np.float32), 1))
        c.layer(0, shoe)
        if pirate:
            return c, {"base": GOLD, 0: STEEL, 1: enamel(srgb("#1fa3c7"), 0.15)}
        return c, {"base": SILVER, 0: GOLD_BRIGHT, 1: enamel(srgb("#2f7f9b"), 0.15)}

    if kind == "blank":
        if pirate:
            c = Coin(rim_h=0.045)
            lathe(c, 0.86, k=300, amp=0.15)
            c.detail += 0.5 * value_noise(60, 3)
            return c, {"base": PEWTER}
        if christmas:
            c = Coin(rim_h=0.05)
            c.star_ring(0.815, 24, 0.025, 0.025)
            field = R < 0.77
            c.h = np.where(field, -0.008 + 0.012 * value_noise(34, 24), c.h)
            c.detail += 0.45 * value_noise(110, 25) * field
            c.layer(1, blur(field.astype(np.float32), 1))
            return c, {"base": SILVER, 1: enamel(srgb("#dceceb"), 0.28)}
        c = Coin(rim_h=0.05)
        c.star_ring(0.815, 24, 0.025, 0.025)
        field = R < 0.775
        rock = 0.02 * value_noise(18, 1) + 0.008 * value_noise(70, 2)
        hh = np.where(field, rock - 0.01, c.h)
        for _ in range(18):
            a, rr = rng.random() * 2 * math.pi, 0.62 * math.sqrt(rng.random())
            cx, cy = rr * math.cos(a), rr * math.sin(a)
            s = 0.03 + 0.1 * rng.random() ** 2
            d = np.hypot(X - cx, Y - cy) / s
            bowl = -0.5 * s * np.clip(1 - d * d, 0, 1) + 0.18 * s * np.exp(-((d - 1.05) / 0.18) ** 2)
            hh = hh + np.where(field, bowl, 0)
        c.h = hh
        c.detail += 0.6 * value_noise(200, 4) * field
        c.layer(3, blur(field.astype(np.float32), 1))
        return c, {"base": SILVER, 3: dict(type="stone", color=(0.33, 0.33, 0.34), rough=0.85)}

    if kind == "silver" or kind == "gold":
        c = Coin()
        c.star_ring(0.815, 24, 0.028, 0.03)
        lathe(c, 0.78, k=260, amp=0.25)
        if kind == "silver":
            sd = sd_poly(star_pts(0, 0.01, 5, 0.56, 0.23))
            c.raise_(chisel(sd, 0.11, 0.23))
            for px, py, s in ((0.52, 0.48, 0.06), (-0.55, 0.45, 0.05), (0.0, -0.66, 0.05), (-0.6, -0.3, 0.04), (0.6, -0.3, 0.04)):
                c.raise_(chisel(sd_poly(star_pts(px, py, 4, s, s * 0.3)), 0.04, s * 0.3))
            return c, {"base": SILVER}
        sunburst(c, 0.64, 0.76, 48, 0.018)
        sd = sd_poly(star_pts(0, 0, 8, 0.60, 0.26, rot=math.pi / 2))
        c.raise_(chisel(sd, 0.10, 0.24))
        c.raise_(plateau(sd_circle(0, 0, 0.07), 0.12, 0.07))
        return c, {"base": dict(GOLD_BRIGHT, color=srgb("#f2cf6a"), rough=0.24)}

    if kind == "treasure" and christmas:
        c = Coin(rim_in=0.88, rim_h=0.06)
        c.beads(0.84, 72, 0.015, 0.028)
        c.star_ring(0.76, 16, 0.028, 0.032)
        sunburst(c, 0.45, 0.70, 28, 0.018)
        star = star_pts(0, 0.02, 5, 0.48, 0.23, rot=math.pi / 2)
        c.gem(star, 0, 0.02, srgb("#4a9a70"), 1.58, kind="star", foil=0,
              density=8.0, z=0.04, crown=0.07, pav=0.07, seat=0.06, lip=0.06, bezel_w=0.04)
        # A small candle-gold cabochon marks the heart of the winter star.
        c.gem(round_outline(0.10, 12), 0, 0.02, srgb("#f2c86e"), 1.62,
              kind="cabochon", setting=False, density=4.0, z=0.125, crown=0.04, pav=0.01)
        return c, {"base": dict(GOLD_BRIGHT, color=srgb("#f2c86e"), rough=0.22), 0: SILVER}

    if kind == "treasure" and pirate:
        c = Coin(rim_in=0.88, rim_h=0.06)
        c.beads(0.84, 64, 0.016, 0.03)
        # rope ring
        rope = 0.5 + 0.5 * np.cos(TH * 48 + (R - 0.78) * 120)
        band = np.abs(R - 0.78) - 0.025
        c.raise_(plateau(band, 0.025, 0.02) * (0.6 + 0.4 * rope))
        # rays behind the chest
        for i in range(9):
            a = math.radians(20 + i * 17.5)
            sd = sd_capsule(0.30 * math.cos(a), 0.05 + 0.30 * math.sin(a),
                            0.70 * math.cos(a), 0.05 + 0.70 * math.sin(a), 0.022)
            c.raise_(chisel(sd, 0.025, 0.022))
        lid = np.maximum(sd_circle(0, -0.02, 0.46), np.maximum(-(Y - 0.0), np.abs(X) - 0.44))
        lid = np.maximum(sd_box(0, 0.12, 0.44, 0.2, 0.02), np.hypot(X / 1.0, (Y + 0.06) / 0.9) - 0.48)
        c.raise_(plateau(lid, 0.04, 0.015))
        c.carve(np.maximum(lid + 0.05, -(Y - 0.05)), 0.012, 0.01)
        heap = np.maximum(np.hypot(X / 0.42, (Y + 0.02) / 0.24) - 1, -(Y + 0.02)) * 0.3
        c.raise_(plateau(heap, 0.06, 0.02))
        coins = np.zeros_like(X)
        for px, py in ((-0.26, 0.02), (-0.13, 0.08), (0.0, 0.12), (0.13, 0.08), (0.26, 0.02), (-0.06, 0.02),
                       (0.07, 0.02), (-0.19, 0.0), (0.19, 0.0)):
            sd = np.hypot((X - px) / 1.0, (Y - py) / 0.45) - 0.065
            coins = np.maximum(coins, 0.06 + plateau(sd, 0.03, 0.02))
        c.raise_(coins * (heap < 0.02))
        body = sd_box(0, -0.25, 0.44, 0.22, 0.02)
        c.raise_(plateau(body, 0.075, 0.015))
        panels = []
        for x0, x1 in ((-0.42, -0.31), (-0.21, 0.21), (0.31, 0.42)):
            for y0, y1 in ((-0.45, -0.26), (-0.24, -0.05)):
                panels.append(sd_box((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, 0.01))
        pan = np.minimum.reduce(panels)
        c.carve(pan, 0.02, 0.006)
        c.detail += 0.6 * (0.5 + 0.5 * np.sin(Y * 260 + 3 * value_noise(12, 5))) * (pan < 0)
        lock = sd_box(0, -0.2, 0.075, 0.09, 0.02)
        c.raise_(plateau(lock, 0.095, 0.012))
        c.carve(smin(sd_circle(0, -0.18, 0.022), sd_box(0, -0.23, 0.01, 0.04), 0.01), 0.04, 0.008)
        wood = soft(pan + 0.003)
        lidpan = np.maximum(lid + 0.05, -(Y - 0.05))
        c.layer(1, np.maximum(wood, soft(lidpan + 0.003)))
        c.gem(round_outline(0.065, 12, rot=0.13), 0.0, 0.22, (0.75, 0.02, 0.05), 1.77, z=0.12, crown=0.04, pav=0.04,
              seat=-0.05, lip=0.11, bezel_w=0.02)
        return c, {"base": dict(GOLD_BRIGHT, rough=0.24), 1: enamel(srgb("#6e3d1c"), 0.3)}

    if kind == "treasure":
        c = Coin(rim_in=0.88, rim_h=0.06)
        c.star_ring(0.835, 28, 0.026, 0.03)
        for i in range(24):
            a = math.pi / 2 + i * math.pi / 12
            l = 0.76 if i % 2 == 0 else 0.62
            sd = sd_capsule(0.42 * math.cos(a), 0.42 * math.sin(a), l * math.cos(a), l * math.sin(a), 0.025 if i % 2 == 0 else 0.016)
            c.raise_(chisel(sd, 0.03, 0.025))
        ring = np.abs(R - 0.79) - 0.012
        c.raise_(plateau(ring, 0.02, 0.012))
        c.layer(0, soft(np.maximum(R - 0.81, 0.77 - R)))
        star = star_pts(0, 0, 5, 0.40, 0.18)
        c.gem(star, 0, 0, (1.0, 0.78, 0.18), 1.6, kind="star", foil=0, density=5.0, z=0.035, crown=0.07, pav=0.07, seat=0.06,
              lip=0.06, bezel_w=0.04)
        c.gem(round_outline(0.09, 12), 0, 0, srgb("#7ef2c0"), 1.55, density=4.0, kind="cabochon", z=0.105, crown=0.05, pav=0.01,
              setting=False)
        return c, {"base": dict(GOLD_BRIGHT, color=srgb("#f2cf6a"), rough=0.22), 0: SILVER}

    raise SystemExit("unknown coin " + name)


def jungle_design(kind):
    """Viidakkosaari: warm bronze-gold coins with leaf reliefs and canopy enamels."""
    if kind in ("topaz", "emerald", "ruby"):
        cut, col, ior, deco = {
            "topaz": ("round", srgb("#e0a43a"), 1.62, "rays"),
            "emerald": ("octagon", srgb("#43866a"), 1.58, "leaves"),
            "ruby": ("oval", srgb("#c2413a"), 1.77, "petals"),
        }[kind]
        return gem_coin("jungle", cut, col, ior, deco, {"topaz": 6.0, "emerald": 8.0, "ruby": 14.0}[kind])
    if kind == "pirates":
        # Monkeys snatch the purse: one big raised leaf on canopy-green enamel,
        # ringed in terracotta.
        c = Coin(rim_h=0.05)
        c.beads(0.82, 56, 0.016, 0.028)
        field = R < 0.74
        c.h = np.where(field, -0.012, c.h)
        leaf = leaf_relief(c, 0.0, 0.0, math.radians(60), 0.56, 0.24, h=0.07)
        stem = sd_capsule(-0.28, -0.48, -0.33, -0.62, 0.018)
        c.raise_(plateau(stem, 0.04, 0.012))
        ring = np.maximum(R - 0.79, 0.745 - R)
        c.carve(ring, 0.024, 0.006)
        relief = (leaf < 0.004) | (stem < 0.004)
        c.layer(0, blur(relief.astype(np.float32), 1))
        c.layer(1, blur((field & ~relief).astype(np.float32), 1))
        c.layer(2, soft(ring + 0.004) * (c.h < -0.015))
        return c, {"base": DARK, 0: dict(GOLD, rough=0.24),
                   1: enamel(srgb("#285b42"), 0.18), 2: enamel(srgb("#bd694d"), 0.2)}
    if kind == "horseshoe":
        # A three-leaf sprig in gold on river-teal enamel.
        c = Coin()
        c.star_ring(0.815, 20, 0.03, 0.03)
        field = R < 0.77
        c.h = np.where(field, -0.012, c.h)
        sds = [leaf_relief(c, 0.30 * math.cos(a), 0.30 * math.sin(a) - 0.05, a, 0.30, 0.12, h=0.06)
               for a in (math.radians(90), math.radians(210), math.radians(330))]
        relief = np.minimum.reduce(sds) < 0.004
        c.layer(0, blur(relief.astype(np.float32), 1))
        c.layer(1, blur((field & ~relief).astype(np.float32), 1))
        return c, {"base": GOLD, 0: GOLD_BRIGHT, 1: enamel(srgb("#398b87"), 0.16)}
    if kind == "blank":
        c = Coin(rim_h=0.05)
        c.beads(0.82, 60, 0.015, 0.026)
        field = R < 0.77
        c.h = np.where(field, -0.008 + 0.012 * value_noise(30, 31), c.h)
        c.detail += 0.45 * value_noise(120, 32) * field
        c.layer(1, blur(field.astype(np.float32), 1))
        return c, {"base": GOLD, 1: enamel(srgb("#eee0be"), 0.3)}
    if kind == "treasure":
        c = Coin(rim_in=0.88, rim_h=0.06)
        c.beads(0.84, 72, 0.015, 0.028)
        for i in range(12):
            a = i * 2 * math.pi / 12
            sd = sd_leaf(0.64 * math.cos(a), 0.64 * math.sin(a), a + math.pi / 2, 0.13, 0.05)
            c.raise_(chisel(sd, 0.04, 0.05))
        star = star_pts(0, 0.0, 5, 0.46, 0.22, rot=math.pi / 2)
        c.gem(star, 0, 0.0, srgb("#43866a"), 1.58, kind="star", foil=0,
              density=8.0, z=0.04, crown=0.07, pav=0.07, seat=0.06, lip=0.06, bezel_w=0.04)
        c.gem(round_outline(0.10, 12), 0, 0.0, srgb("#e0a43a"), 1.62,
              kind="cabochon", setting=False, density=4.0, z=0.125, crown=0.04, pav=0.01)
        return c, {"base": dict(GOLD_BRIGHT, color=srgb("#e6b862"), rough=0.22), 0: SILVER}
    raise SystemExit("unknown jungle coin " + kind)


def martian_design(kind):
    """Marsin kartta: rusty copper coins with orbit rings, craters and dust
    swirls on night-navy, rust and blue-green enamels."""
    if kind in ("topaz", "emerald", "ruby"):
        cut, col, ior, deco = {
            "topaz": ("round", srgb("#e6a84a"), 1.62, "rays"),
            "emerald": ("octagon", srgb("#3f8f86"), 1.58, "steps"),
            "ruby": ("oval", srgb("#b8402e"), 1.77, "stars"),
        }[kind]
        return gem_coin("martian", cut, col, ior, deco, {"topaz": 6.0, "emerald": 8.0, "ruby": 14.0}[kind])
    if kind == "pirates":
        # A dust devil takes the purse: a raised three-arm swirl on night-navy
        # enamel, ringed in rust.
        c = Coin(rim_h=0.05)
        c.beads(0.82, 56, 0.016, 0.028)
        field = R < 0.74
        c.h = np.where(field, -0.012, c.h)
        sw = np.full_like(X, 9.0)
        for k in range(3):
            pts = []
            for i in range(32):
                u = i / 31
                a = k * 2 * math.pi / 3 + u * 2.6
                pts.append(((0.06 + 0.56 * u) * math.cos(a), (0.06 + 0.56 * u) * math.sin(a)))
            for i, ((ax_, ay), (bx, by)) in enumerate(zip(pts[:-1], pts[1:])):
                sw = np.minimum(sw, sd_capsule(ax_, ay, bx, by, 0.075 - 0.05 * i / 30))
        for i in range(14):
            a = i * 2.4
            rr = 0.25 + 0.4 * ((i * 0.618) % 1)
            sw = np.minimum(sw, sd_circle(rr * math.cos(a), rr * math.sin(a), 0.018))
        c.raise_(plateau(sw, 0.06, 0.03) - 0.012)
        hub = sd_circle(0, 0, 0.1)
        c.raise_(plateau(hub, 0.07, 0.05) - 0.012)
        ring = np.maximum(R - 0.79, 0.745 - R)
        c.carve(ring, 0.024, 0.006)
        relief = (sw < 0.004) | (hub < 0.004)
        c.layer(0, blur(relief.astype(np.float32), 1))
        c.layer(1, blur((field & ~relief).astype(np.float32), 1))
        c.layer(2, soft(ring + 0.004) * (c.h < -0.015))
        return c, {"base": DARK, 0: dict(COPPER, rough=0.24),
                   1: enamel(srgb("#172534"), 0.18), 2: enamel(srgb("#a84f3b"), 0.2)}
    if kind == "horseshoe":
        # The lucky coin: a cratered planet and two small moons on an orbit,
        # in copper on blue-green enamel.
        c = Coin()
        c.star_ring(0.815, 20, 0.03, 0.03)
        field = R < 0.77
        c.h = np.where(field, -0.012, c.h)
        planet = sd_circle(-0.08, -0.06, 0.34)
        c.raise_(plateau(planet, 0.05, 0.02) + plateau(planet, 0.03, 0.3) - 0.012)
        for px, py, rr in ((-0.18, 0.04, 0.07), (0.04, -0.18, 0.05), (-0.22, -0.22, 0.04), (0.08, 0.10, 0.035)):
            c.carve(sd_circle(px, py, rr), 0.025, rr)
        orbit = np.abs(np.hypot((X + 0.08) / 1.0, (Y + 0.06) / 0.55) - 0.6) - 0.01
        orbit = np.maximum(orbit, -planet)
        c.raise_(plateau(orbit, 0.02, 0.01) - 0.012)
        m1, m2 = sd_circle(0.50, 0.12, 0.07), sd_circle(-0.55, -0.30, 0.05)
        c.raise_(plateau(np.minimum(m1, m2), 0.06, 0.04) - 0.012)
        relief = (planet < 0.004) | (orbit < 0.004) | (m1 < 0.004) | (m2 < 0.004)
        c.layer(0, blur(relief.astype(np.float32), 1))
        c.layer(1, blur((field & ~relief).astype(np.float32), 1))
        return c, {"base": COPPER, 0: dict(COPPER, color=(0.98, 0.62, 0.42), rough=0.18),
                   1: enamel(srgb("#5a9da0"), 0.16)}
    if kind == "blank":
        c = Coin(rim_h=0.05)
        c.beads(0.82, 60, 0.015, 0.026)
        field = R < 0.77
        c.h = np.where(field, -0.008 + 0.012 * value_noise(30, 41), c.h)
        c.detail += 0.45 * value_noise(120, 42) * field
        c.layer(1, blur(field.astype(np.float32), 1))
        return c, {"base": COPPER, 1: enamel(srgb("#c8a878"), 0.32)}
    if kind == "treasure":
        c = Coin(rim_in=0.88, rim_h=0.06)
        c.beads(0.84, 72, 0.015, 0.028)
        c.star_ring(0.72, 12, 0.05, 0.035)
        sunburst(c, 0.40, 0.62, 24, 0.02)
        c.gem(round_outline(0.30, 16), 0, 0.0, srgb("#c4553a"), 1.62, kind="cabochon", foil=0,
              density=6.0, z=0.05, crown=0.10, pav=0.04)
        return c, {"base": dict(GOLD_BRIGHT, color=srgb("#e9b07a"), rough=0.22), 0: SILVER}
    raise SystemExit("unknown martian coin " + kind)


def subnautical_design(kind):
    """Vedenalainen kartta: diving-brass coins with bubbles, a whirlpool and a
    scallop shell on abyssal-navy, teal and sea-glass enamels."""
    if kind in ("topaz", "emerald", "ruby"):
        cut, col, ior, deco = {
            "topaz": ("round", srgb("#e0a83c"), 1.62, "rays"),
            "emerald": ("octagon", srgb("#3f9a7f"), 1.58, "steps"),
            "ruby": ("oval", srgb("#c8463a"), 1.77, "bubbles"),
        }[kind]
        return gem_coin("subnautical", cut, col, ior, deco, {"topaz": 6.0, "emerald": 8.0, "ruby": 14.0}[kind])
    if kind == "pirates":
        # An undertow takes the purse: a raised five-arm whirlpool on
        # abyssal-navy enamel, ringed in teal.
        c = Coin(rim_h=0.05)
        c.beads(0.82, 56, 0.016, 0.028)
        field = R < 0.74
        c.h = np.where(field, -0.012, c.h)
        sw = np.full_like(X, 9.0)
        for k in range(5):
            pts = []
            for i in range(32):
                u = i / 31
                a = k * 2 * math.pi / 5 - u * 3.4
                pts.append(((0.08 + 0.58 * u) * math.cos(a), (0.08 + 0.58 * u) * math.sin(a)))
            for i, ((ax_, ay), (bx, by)) in enumerate(zip(pts[:-1], pts[1:])):
                sw = np.minimum(sw, sd_capsule(ax_, ay, bx, by, 0.05 - 0.034 * i / 30))
        c.raise_(plateau(sw, 0.055, 0.03) - 0.012)
        eye = sd_circle(0, 0, 0.09)
        c.carve(eye, 0.03, 0.05)
        bubbles = np.full_like(X, 9.0)
        for i in range(9):
            a = 0.6 + i * 0.7
            rr = 0.30 + 0.36 * ((i * 0.618) % 1)
            bubbles = np.minimum(bubbles, sd_circle(rr * math.cos(a), rr * math.sin(a), 0.014 + 0.012 * (i % 3)))
        bubbles = np.maximum(bubbles, -sw)
        c.raise_(plateau(bubbles, 0.045, 0.03) - 0.012)
        ring = np.maximum(R - 0.79, 0.745 - R)
        c.carve(ring, 0.024, 0.006)
        relief = (sw < 0.004) | (bubbles < 0.004)
        c.layer(0, blur(relief.astype(np.float32), 1))
        c.layer(1, blur((field & ~relief).astype(np.float32), 1))
        c.layer(2, soft(ring + 0.004) * (c.h < -0.015))
        return c, {"base": DARK, 0: dict(BRASS, rough=0.22),
                   1: enamel(srgb("#0f2a3a"), 0.18), 2: enamel(srgb("#2e7d80"), 0.2)}
    if kind == "horseshoe":
        # The lucky coin: a raised brass scallop shell on teal enamel.
        c = Coin()
        c.star_ring(0.815, 20, 0.03, 0.03)
        field = R < 0.77
        c.h = np.where(field, -0.012, c.h)
        hx, hy = 0.0, -0.36
        ang = np.arctan2(X - hx, Y - hy)
        edge = 0.74 + 0.035 * np.abs(np.cos(ang * 9 / 0.85 * math.pi / 2))
        fan = np.maximum(np.hypot(X - hx, Y - hy) - edge, (np.abs(ang) - 0.85) * 0.5)
        shell = np.maximum(fan, -sd_circle(hx, hy, 0.10))
        hinge = sd_box(hx, hy + 0.02, 0.2, 0.09, 0.03)
        body = np.minimum(shell, hinge)
        c.raise_(plateau(body, 0.04, 0.02) + plateau(body, 0.035, 0.3) - 0.012)
        for i in range(-4, 5):
            a = i * 0.19
            ex, ey = hx + 0.74 * math.sin(a), hy + 0.74 * math.cos(a)
            c.carve(np.maximum(sd_capsule(hx + 0.14 * math.sin(a), hy + 0.14 * math.cos(a), ex, ey, 0.012), body),
                    0.022, 0.012)
        relief = body < 0.004
        c.layer(0, blur(relief.astype(np.float32), 1))
        c.layer(1, blur((field & ~relief).astype(np.float32), 1))
        return c, {"base": BRASS, 0: dict(BRASS, color=(0.95, 0.78, 0.44), rough=0.18),
                   1: enamel(srgb("#2e7d80"), 0.16)}
    if kind == "blank":
        c = Coin(rim_h=0.05)
        c.beads(0.82, 60, 0.015, 0.026)
        field = R < 0.77
        c.h = np.where(field, -0.008 + 0.012 * value_noise(30, 51), c.h)
        c.detail += 0.45 * value_noise(120, 52) * field
        c.layer(1, blur(field.astype(np.float32), 1))
        return c, {"base": BRASS, 1: enamel(srgb("#8fc9b9"), 0.32)}
    if kind == "treasure":
        c = Coin(rim_in=0.88, rim_h=0.06)
        c.beads(0.84, 72, 0.015, 0.028)
        c.beads(0.72, 36, 0.022, 0.032)
        sunburst(c, 0.40, 0.64, 24, 0.02)
        c.gem(round_outline(0.30, 16), 0, 0.0, srgb("#efe6d6"), 1.53, kind="cabochon", foil=0,
              density=4.0, z=0.05, crown=0.12, pav=0.04)
        return c, {"base": dict(GOLD_BRIGHT, color=srgb("#e2c070"), rough=0.22), 0: SILVER}
    raise SystemExit("unknown subnautical coin " + kind)


ALL = ["pirate-topaz", "pirate-emerald", "pirate-ruby", "pirate-pirates", "pirate-horseshoe", "pirate-blank",
       "pirate-treasure", "moon-silver", "moon-gold", "moon-ruby", "moon-emerald", "moon-pirates", "moon-horseshoe",
       "moon-blank", "moon-treasure", "christmas-topaz", "christmas-emerald", "christmas-ruby",
       "christmas-pirates", "christmas-horseshoe", "christmas-blank", "christmas-treasure",
       "jungle-topaz", "jungle-emerald", "jungle-ruby", "jungle-pirates", "jungle-horseshoe",
       "jungle-blank", "jungle-treasure", "martian-topaz", "martian-emerald", "martian-ruby",
       "martian-pirates", "martian-horseshoe", "martian-blank", "martian-treasure",
       "subnautical-topaz", "subnautical-emerald", "subnautical-ruby", "subnautical-pirates",
       "subnautical-horseshoe", "subnautical-blank", "subnautical-treasure"]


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
    msk = np.stack([c.layers[0], c.layers[1], c.layers[2], c.layers[3]], -1)
    # coverage goes in its own image so the masks keep their full range
    alp = np.zeros((M, M, 4), np.float32)
    alp[..., 0] = c.alpha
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
            L.new(sm.outputs[slot] if slot < 3 else tm.outputs["Alpha"], mx.inputs[0])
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


def render(name, out, res, samples):
    reset()
    c, mats = design(name)
    ob = build_heightfield(c)
    ob.data.materials.append(coin_material(c, mats))
    for g in c.gems:
        gem_mesh(g)
    world_and_lights()
    camera(res)
    setup_render(res, samples)
    path = os.path.join(out, name + ".png")
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("WROTE", path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", action="append")
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--res", type=int, default=800)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    for name in a.only or ALL:
        render(name, a.out, a.res, a.samples)


main()
