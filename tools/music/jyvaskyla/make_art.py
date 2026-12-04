#!/usr/bin/env python3
"""Generate the Jyväskylä theme SVG art into static/themes/jyvaskyla/.

Usage (from the repository root): python3 tools/music/jyvaskyla/make_art.py
Plain Python 3, no dependencies. Deterministic (fixed seeds). Writes standalone
SVGs: no scripts, fonts, rasters or external links, and no text.

(It lives next to the audio generator because tools/music/jyvaskyla/ is the
theme's tool folder.)
"""
import math
import pathlib
import random
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / "static" / "themes" / "jyvaskyla"

# palette
FOREST = "#2f5d3a"
BIRCH = "#f4f1e8"
LAKE = "#2b6e8c"
DEEP = "#17405a"
GRANITE = "#8a8d91"
LINGON = "#9c2b2b"
WOOD = "#c9955a"
SUN = "#f2c94c"
INK = "#1c2a24"
# derived
PINE_D = "#1f4229"
PINE_L = "#4c8256"
LEAF = "#7fae5a"
LEAF_L = "#a9cf7c"
SAND = "#e3d2a2"
RIPPLE = "#6fa9bf"
RIPPLE_L = "#a8d0dc"
GRAN_L = "#b9bcbf"
GRAN_D = "#5d6166"
WOOD_D = "#8a5c30"
WOOD_L = "#e2c08d"
GOLD_D = "#b8892a"
COPPER = "#c06a3a"
SKIN = "#f0c9a0"


def f(x):
    s = f"{x:.1f}"
    return s[:-2] if s.endswith(".0") else s


def svg(w, h, body, comment, defs="", vb=True):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            if vb else '<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">')
    d = f"\n  <defs>{defs}\n  </defs>" if defs else ""
    return f"{head}\n  <!-- {comment} -->{d}\n{body}\n</svg>\n"


def write(name, text):
    (OUT / name).write_text(text)


# ============================================================ shared shapes
def shadow(cx, cy, rx, ry, op=0.25):
    return f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(rx)}" ry="{f(ry)}" fill="{INK}" opacity="{op}"/>'


def pine(x, y, h, rng=None):
    """Spruce/pine icon standing at (x, y), height h."""
    w = h * 0.62
    o = [shadow(x + h * 0.12, y, w * 0.55, h * 0.1)]
    o.append(f'<rect x="{f(x - h * 0.05)}" y="{f(y - h * 0.18)}" width="{f(h * 0.1)}" height="{f(h * 0.2)}" fill="{WOOD_D}"/>')
    tiers = [(0.15, 1.0), (0.42, 0.78), (0.66, 0.55)]
    for base, sc in tiers:
        by = y - h * base
        ty = by - h * 0.5 * sc
        hw = w / 2 * sc
        o.append(f'<path d="M{f(x - hw)} {f(by)} L{f(x)} {f(ty)} L{f(x + hw)} {f(by)} Z" fill="{FOREST}" '
                 f'stroke="{INK}" stroke-width="{f(max(0.5, h * 0.035))}" stroke-linejoin="round"/>')
        o.append(f'<path d="M{f(x - hw * 0.85)} {f(by - 0.3)} L{f(x)} {f(ty + 1)} L{f(x - hw * 0.1)} {f(by - 0.3)} Z" fill="{PINE_L}" opacity="0.8"/>')
    return "".join(o)


def birch(x, y, h, rng):
    """Birch: white trunk with dark marks and a rounded light-green crown."""
    o = [shadow(x + h * 0.15, y, h * 0.32, h * 0.09)]
    tw = max(1.4, h * 0.09)
    o.append(f'<rect x="{f(x - tw / 2)}" y="{f(y - h * 0.62)}" width="{f(tw)}" height="{f(h * 0.62)}" rx="{f(tw / 3)}" '
             f'fill="{BIRCH}" stroke="{INK}" stroke-width="{f(max(0.4, h * 0.025))}"/>')
    for k in range(3):
        my = y - h * (0.12 + 0.15 * k)
        o.append(f'<path d="M{f(x - tw / 2)} {f(my)} h{f(tw * 0.6)}" stroke="{INK}" stroke-width="{f(max(0.5, h * 0.03))}"/>')
    cy = y - h * 0.72
    r = h * 0.3
    blobs = [(0, 0, 1.0), (-0.55, 0.25, 0.7), (0.55, 0.2, 0.72), (0.1, -0.45, 0.68)]
    path = "".join(f'<circle cx="{f(x + dx * r)}" cy="{f(cy + dy * r)}" r="{f(r * s)}"/>' for dx, dy, s in blobs)
    o.append(f'<g fill="{INK}" transform="translate({f(h * 0.03)} {f(h * 0.03)})">{path}</g>')
    o.append(f'<g fill="{LEAF}">{path}</g>')
    o.append(f'<circle cx="{f(x - r * 0.3)}" cy="{f(cy - r * 0.3)}" r="{f(r * 0.45)}" fill="{LEAF_L}" opacity="0.85"/>')
    return "".join(o)


def rock(x, y, s, rng):
    """Granite boulder centred on (x, y), size s."""
    pts = []
    n = 7
    for i in range(n):
        a = math.pi + i * math.pi / (n - 1)
        rr = s * rng.uniform(0.75, 1.0)
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr * 0.75))
    d = "M" + " L".join(f"{f(px)} {f(py)}" for px, py in pts) + " Z"
    o = [shadow(x + s * 0.2, y + 1, s * 1.05, s * 0.28, 0.3)]
    o.append(f'<path d="{d}" fill="{GRANITE}" stroke="{INK}" stroke-width="{f(max(0.5, s * 0.08))}" stroke-linejoin="round"/>')
    o.append(f'<path d="M{f(pts[1][0] + 1)} {f(pts[1][1] + 1)} L{f(pts[3][0])} {f(pts[3][1] + 1.5)} L{f(x)} {f(y - 0.5)} Z" fill="{GRAN_L}" opacity="0.9"/>')
    o.append(f'<path d="M{f(x + s * 0.1)} {f(y - s * 0.3)} l{f(s * 0.25)} {f(s * 0.15)}" stroke="{GRAN_D}" stroke-width="{f(s * 0.06)}" stroke-linecap="round"/>')
    return "".join(o)


def reeds(x, y, s):
    o = []
    for dx, h, a in ((-2, 1.0, -8), (0, 1.3, 0), (2, 0.9, 10), (3.5, 0.7, 18)):
        x2 = x + dx * s * 0.3 + math.sin(math.radians(a)) * 6 * s * h
        o.append(f'<path d="M{f(x + dx * s * 0.3)} {f(y)} Q{f(x + dx * s * 0.3)} {f(y - 4 * s * h)} {f(x2)} {f(y - 7 * s * h)}" '
                 f'fill="none" stroke="{PINE_D}" stroke-width="{f(0.7 * s)}" stroke-linecap="round"/>')
    o.append(f'<ellipse cx="{f(x)}" cy="{f(y - 7.5 * s)}" rx="{f(0.7 * s)}" ry="{f(1.8 * s)}" fill="{WOOD_D}"/>')
    return "".join(o)


def grass_tuft(x, y, s, col=PINE_D):
    return (f'<path d="M{f(x - 2 * s)} {f(y)} l{f(s)} {f(-3 * s)} M{f(x)} {f(y)} l0 {f(-3.6 * s)} M{f(x + 2 * s)} {f(y)} l{f(-s)} {f(-3 * s)}" '
            f'stroke="{col}" stroke-width="{f(0.6 * s)}" stroke-linecap="round" opacity="0.7"/>')


def scatter(rng, w, h, n, margin, avoid=(), min_d=10):
    """Points inside an inner ellipse of the box (the island mask is the hull)."""
    pts = []
    tries = 0
    while len(pts) < n and tries < n * 200:
        tries += 1
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        nx, ny = (x - w / 2) / (w / 2 - margin), (y - h / 2) / (h / 2 - margin)
        if nx * nx + ny * ny > 1:
            continue
        if any((x - px) ** 2 + (y - py) ** 2 < min_d ** 2 for px, py in pts + list(avoid)):
            continue
        pts.append((x, y))
    return pts


# ============================================================ sea tile
def board_sea():
    rng = random.Random(11)
    W = 200
    o = [f'<rect width="200" height="200" fill="{LAKE}"/>']
    # broad soft depth patches (each drawn with its wrapped copies)
    for _ in range(5):
        x, y, rx, ry = rng.uniform(0, W), rng.uniform(0, W), rng.uniform(30, 55), rng.uniform(18, 30)
        col = DEEP if rng.random() < 0.6 else RIPPLE
        op = 0.16 if col == DEEP else 0.12
        for dx in (-W, 0, W):
            for dy in (-W, 0, W):
                if -rx < x + dx < W + rx and -ry < y + dy < W + ry:
                    o.append(f'<ellipse cx="{f(x + dx)}" cy="{f(y + dy)}" rx="{f(rx)}" ry="{f(ry)}" fill="{col}" opacity="{op}"/>')
    # ripples: shallow double arcs
    pts = []
    while len(pts) < 22:
        x, y = rng.uniform(0, W), rng.uniform(0, W)
        ok = all(min(abs(x - px), W - abs(x - px)) ** 2 + min(abs(y - py), W - abs(y - py)) ** 2 > 26 ** 2 for px, py in pts)
        if ok:
            pts.append((x, y))
    for x, y in pts:
        L = rng.uniform(9, 16)
        op = rng.uniform(0.45, 0.8)
        for dx in (-W, 0, W):
            for dy in (-W, 0, W):
                X, Y = x + dx, y + dy
                if -20 < X < W + 20 and -10 < Y < W + 10:
                    o.append(f'<path d="M{f(X - L)} {f(Y)} q{f(L / 2)} {f(-3)} {f(L)} 0 t{f(L)} 0" fill="none" stroke="{RIPPLE_L}" '
                             f'stroke-width="1.6" stroke-linecap="round" opacity="{f(op)}"/>')
                    o.append(f'<path d="M{f(X - L * 0.4)} {f(Y + 4)} q{f(L * 0.35)} -2 {f(L * 0.7)} 0" fill="none" stroke="{RIPPLE}" '
                             f'stroke-width="1.2" stroke-linecap="round" opacity="{f(op * 0.8)}"/>')
    # sun glints
    for _ in range(10):
        x, y = rng.uniform(4, W - 4), rng.uniform(4, W - 4)
        o.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rng.uniform(0.6, 1.2))}" fill="{BIRCH}" opacity="0.6"/>')
    return svg(200, 200, "  " + "\n  ".join(o),
               "Jyväskylä lake water: seamless 200x200 tile. Depth patches and ripples that cross an edge repeat on the opposite edge.")


# ============================================================ islands
def island(w, h, seed, n_pine, n_birch, n_rock, n_reed, comment, clearing=None):
    rng = random.Random(seed)
    o = []
    # soft sunlit glades
    for _ in range(4):
        x, y = rng.uniform(w * 0.25, w * 0.75), rng.uniform(h * 0.3, h * 0.7)
        o.append(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(rng.uniform(w * 0.08, w * 0.16))}" ry="{f(rng.uniform(h * 0.06, h * 0.12))}" fill="{LEAF_L}" opacity="0.18"/>')
    if clearing:
        cx, cy, r = clearing
        o.append(f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(r)}" ry="{f(r * 0.6)}" fill="{SAND}" opacity="0.35"/>')
    margin = min(w, h) * 0.14
    avoid = [clearing[:2]] if clearing else []
    items = []
    rocks = scatter(rng, w, h, n_rock, margin, avoid, 16)
    for x, y in rocks:
        items.append((y, "rock", x))
    trees = scatter(rng, w, h, n_pine + n_birch, margin * 1.3, avoid + rocks, 13)
    rng.shuffle(trees)
    for i, (x, y) in enumerate(trees):
        items.append((y, "pine" if i < n_pine else "birch", x))
    for x, y in scatter(rng, w, h, n_reed, margin * 0.7, avoid + rocks + trees, 12):
        items.append((y, "reed", x))
    for x, y in scatter(rng, w, h, 10, margin, avoid + rocks + trees, 8):
        items.append((y - 50, "tuft", x))
    for y, kind, x in sorted(items):
        if kind == "rock":
            o.append(rock(x, y, rng.uniform(8, 14), rng))
        elif kind == "pine":
            o.append(pine(x, y + 6, rng.uniform(20, 28)))
        elif kind == "birch":
            o.append(birch(x, y + 6, rng.uniform(17, 23), rng))
        elif kind == "reed":
            o.append(reeds(x, y, 1.0))
        else:
            o.append(grass_tuft(x, y + 50, 1.0))
    return svg(w, h, "  " + "\n  ".join(o), comment)


# ============================================================ ports
def port_cottage():
    o = [shadow(72, 104, 50, 8, 0.28),
         # jetty
         f'<path d="M96 100 L132 100 L132 106 L96 106 Z" fill="{WOOD}" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>',
         f'<path d="M104 100 v6 M112 100 v6 M120 100 v6" stroke="{WOOD_D}" stroke-width="1.6"/>',
         f'<path d="M104 106 v7 M126 106 v7" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>',
         # cottage walls (punamulta red) and white corner boards
         f'<rect x="26" y="62" width="74" height="42" fill="{LINGON}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
         f'<path d="M30 70 H96 M30 78 H96 M30 86 H96 M30 94 H96" stroke="#7d2020" stroke-width="1.4"/>',
         f'<rect x="26" y="62" width="6" height="42" fill="{BIRCH}" stroke="{INK}" stroke-width="2"/>',
         f'<rect x="94" y="62" width="6" height="42" fill="{BIRCH}" stroke="{INK}" stroke-width="2"/>',
         # roof
         f'<path d="M18 64 L63 28 L108 64 Z" fill="{GRAN_D}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
         f'<path d="M26 58 L63 32 L74 40" fill="none" stroke="{GRAN_L}" stroke-width="2.2" stroke-linecap="round"/>',
         f'<path d="M18 64 L63 28 L108 64" fill="none" stroke="{BIRCH}" stroke-width="3" stroke-linejoin="round" transform="translate(0 2)" opacity="0.9"/>',
         # chimney + smoke
         f'<rect x="80" y="30" width="9" height="18" fill="{GRANITE}" stroke="{INK}" stroke-width="2.4"/>',
         f'<path d="M85 26 q-6 -6 0 -11 q6 -5 0 -11" fill="none" stroke="{BIRCH}" stroke-width="3" stroke-linecap="round" opacity="0.8"/>',
         # door + window
         f'<rect x="38" y="76" width="14" height="28" fill="{WOOD}" stroke="{INK}" stroke-width="2.4"/>',
         f'<circle cx="48" cy="91" r="1.4" fill="{INK}"/>',
         f'<rect x="62" y="72" width="22" height="18" fill="{SUN}" stroke="{BIRCH}" stroke-width="3"/>',
         f'<rect x="62" y="72" width="22" height="18" fill="none" stroke="{INK}" stroke-width="1.6" transform="translate(0 0)"/>',
         f'<path d="M73 72 V90 M62 81 H84" stroke="{BIRCH}" stroke-width="2.4"/>',
         # birch beside it
         birch(14, 104, 30, random.Random(3)),
         ]
    return svg(140, 120, "  " + "\n  ".join(o),
               "Port: red lakeside cottage (punamulta walls, white corners) with a jetty. Ground point (70,104).")


def port_tower():
    o = [shadow(70, 104, 46, 8, 0.28),
         # hill (Harju ridge)
         f'<path d="M22 106 Q40 84 70 82 Q100 84 118 106 Z" fill="{FOREST}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
         f'<path d="M34 96 Q46 88 62 86" fill="none" stroke="{LEAF}" stroke-width="3" stroke-linecap="round"/>',
         pine(30, 104, 22), pine(112, 104, 20),
         # tower shaft (stone water-tower style)
         f'<path d="M56 88 L59 34 H81 L84 88 Z" fill="{BIRCH}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
         f'<path d="M75 34 L78 88 H84 L81 34 Z" fill="{GRAN_L}" opacity="0.8"/>',
         f'<path d="M58 52 H82 M57.5 70 H83" stroke="{GRANITE}" stroke-width="1.6"/>',
         f'<rect x="66" y="58" width="8" height="10" rx="4" fill="{DEEP}" stroke="{INK}" stroke-width="1.6"/>',
         f'<rect x="65" y="76" width="10" height="12" rx="2" fill="{WOOD}" stroke="{INK}" stroke-width="2"/>',
         # observation deck
         f'<rect x="50" y="26" width="40" height="10" rx="2" fill="{GRANITE}" stroke="{INK}" stroke-width="3"/>',
         f'<path d="M54 26 V36 M60 26 V36 M66 26 V36 M72 26 V36 M78 26 V36 M84 26 V36" stroke="{INK}" stroke-width="1.4"/>',
         f'<rect x="55" y="16" width="30" height="10" fill="{SUN}" stroke="{INK}" stroke-width="2.4"/>',
         f'<path d="M63 16 V26 M70 16 V26 M77 16 V26" stroke="{INK}" stroke-width="1.6"/>',
         # roof + flag
         f'<path d="M51 17 L70 3 L89 17 Z" fill="{FOREST}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
         f'<path d="M70 3 L70 0" stroke="{INK}" stroke-width="1.8"/>',
         ]
    return svg(140, 120, "  " + "\n  ".join(o),
               "Port: stylised Harju lookout tower (stone shaft, glazed deck, green cap) on a pine ridge. Ground point (70,104).")


def port_church():
    o = [shadow(70, 104, 46, 8, 0.28),
         f'<rect x="36" y="64" width="68" height="40" fill="{WOOD_L}" stroke="{INK}" stroke-width="3"/>',
         f'<path d="M40 72 H100 M40 80 H100 M40 88 H100 M40 96 H100" stroke="{WOOD}" stroke-width="1.4"/>',
         f'<path d="M30 66 L70 44 L110 66 Z" fill="{LINGON}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
         f'<rect x="60" y="30" width="20" height="36" fill="{BIRCH}" stroke="{INK}" stroke-width="3"/>',
         f'<path d="M58 32 L70 2 L82 32 Z" fill="{GRAN_D}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
         f'<path d="M70 2 V-2" stroke="{INK}" stroke-width="2"/>',
         f'<rect x="65" y="38" width="10" height="12" rx="5" fill="{DEEP}" stroke="{INK}" stroke-width="1.6"/>',
         f'<rect x="64" y="84" width="12" height="20" rx="6" fill="{WOOD_D}" stroke="{INK}" stroke-width="2"/>',
         f'<rect x="44" y="76" width="9" height="12" rx="4.5" fill="{SUN}" stroke="{INK}" stroke-width="1.6"/>',
         f'<rect x="87" y="76" width="9" height="12" rx="4.5" fill="{SUN}" stroke="{INK}" stroke-width="1.6"/>',
         ]
    return svg(140, 120, "  " + "\n  ".join(o), "Spare port: small wooden church with a spire. Ground point (70,104).")


# ============================================================ hiker
def hiker_parts():
    """defs shared by the still and walking hiker (frame 120x120, ground (60,100), facing right)."""
    return (f'\n    <g id="pack"><rect x="34" y="44" width="20" height="28" rx="6" fill="{LINGON}" stroke="{INK}" stroke-width="2.6"/>'
            f'<rect x="36" y="58" width="14" height="10" rx="3" fill="#7d2020" stroke="{INK}" stroke-width="1.6"/>'
            f'<rect x="32" y="38" width="22" height="8" rx="4" fill="{GRAN_L}" stroke="{INK}" stroke-width="2.2"/>'
            f'<path d="M37 39 v6 M49 39 v6" stroke="{GRAN_D}" stroke-width="1.4"/></g>'
            f'\n    <g id="torso"><path d="M52 47 Q60 42 68 47 L67 72 H53 Z" fill="{FOREST}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>'
            f'<path d="M56 48 L56 70" stroke="{WOOD}" stroke-width="2.4"/>'
            f'<path d="M63 50 L66 68" stroke="{PINE_L}" stroke-width="2" opacity="0.8"/></g>'
            f'\n    <g id="head"><circle cx="63" cy="37" r="8" fill="{SKIN}" stroke="{INK}" stroke-width="2.4"/>'
            f'<path d="M55 35 Q55 26 63 26 Q71 26 71.5 34 Z" fill="{SUN}" stroke="{INK}" stroke-width="2.2" stroke-linejoin="round"/>'
            f'<circle cx="63" cy="24.5" r="2.6" fill="{BIRCH}" stroke="{INK}" stroke-width="1.4"/>'
            f'<circle cx="67.5" cy="37.5" r="1.3" fill="{INK}"/>'
            f'<path d="M66 41.5 q2 1 3.6 -0.4" fill="none" stroke="{INK}" stroke-width="1.2" stroke-linecap="round"/></g>')


def limb(x0, y0, a1, a2, l1, l2):
    """Two-segment limb from (x0,y0): angles in degrees from straight down (positive = forward/right)."""
    x1 = x0 + l1 * math.sin(math.radians(a1))
    y1 = y0 + l1 * math.cos(math.radians(a1))
    x2 = x1 + l2 * math.sin(math.radians(a2))
    y2 = y1 + l2 * math.cos(math.radians(a2))
    return (x1, y1), (x2, y2)


def hiker_frame(phase, dust=True):
    """One frame of the walk at phase (radians). Returns svg elements."""
    s = math.sin(phase)
    bob = -2.2 * (1 - abs(s))
    hip = (60, 72 + bob)
    o = []
    # shadow
    o.append(shadow(60, 100, 20, 3.5, 0.28))
    legs = []
    for side, ph in (("back", phase + math.pi), ("front", phase)):
        th = 32 * math.sin(ph)
        swing = math.cos(ph) > 0  # moving forward
        flex = 34 * max(0.0, math.sin(ph + math.pi / 2)) if swing else 4
        knee, ankle = limb(hip[0], hip[1], th, th - flex, 14, 14)
        legs.append((side, knee, ankle))
    for side, knee, ankle in legs:
        col = GRAN_D if side == "back" else "#4b5157"
        o.append(f'<path d="M{f(hip[0])} {f(hip[1])} L{f(knee[0])} {f(knee[1])} L{f(ankle[0])} {f(ankle[1])}" fill="none" stroke="{INK}" '
                 f'stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>')
        o.append(f'<path d="M{f(hip[0])} {f(hip[1])} L{f(knee[0])} {f(knee[1])} L{f(ankle[0])} {f(ankle[1])}" fill="none" stroke="{col}" '
                 f'stroke-width="5.4" stroke-linecap="round" stroke-linejoin="round"/>')
        o.append(f'<path d="M{f(ankle[0] - 3)} {f(ankle[1] - 2.5)} h8 q3 0 3 3 v1.5 h-11 Z" fill="{WOOD_D}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>')
        if side == "back":
            # back arm behind the body
            sh = (59, 51 + bob)
            el, ha = limb(sh[0], sh[1], 30 * math.sin(phase), 30 * math.sin(phase) + 18, 10, 10)
            o.append(f'<path d="M{f(sh[0])} {f(sh[1])} L{f(el[0])} {f(el[1])} L{f(ha[0])} {f(ha[1])}" fill="none" stroke="{INK}" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>')
            o.append(f'<path d="M{f(sh[0])} {f(sh[1])} L{f(el[0])} {f(el[1])} L{f(ha[0])} {f(ha[1])}" fill="none" stroke="{PINE_D}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
    o.append(f'<g transform="translate(0 {f(bob)})"><use href="#pack"/><use href="#torso"/><use href="#head"/></g>')
    # front arm with walking stick (swings opposite the front leg)
    sh = (61, 51 + bob)
    a = -30 * math.sin(phase)
    el, ha = limb(sh[0], sh[1], a, a + 40, 10, 10)
    tip = (ha[0] + 6 + 4 * math.sin(phase + 0.6), 101)
    top = (ha[0] - (tip[0] - ha[0]) * 0.25, ha[1] - (tip[1] - ha[1]) * 0.25)
    o.append(f'<path d="M{f(top[0])} {f(top[1])} L{f(tip[0])} {f(tip[1])}" stroke="{INK}" stroke-width="4.4" stroke-linecap="round"/>')
    o.append(f'<path d="M{f(top[0])} {f(top[1])} L{f(tip[0])} {f(tip[1])}" stroke="{WOOD}" stroke-width="2.2" stroke-linecap="round"/>')
    o.append(f'<path d="M{f(sh[0])} {f(sh[1])} L{f(el[0])} {f(el[1])} L{f(ha[0])} {f(ha[1])}" fill="none" stroke="{INK}" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>')
    o.append(f'<path d="M{f(sh[0])} {f(sh[1])} L{f(el[0])} {f(el[1])} L{f(ha[0])} {f(ha[1])}" fill="none" stroke="{FOREST}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
    o.append(f'<circle cx="{f(ha[0])}" cy="{f(ha[1])}" r="3" fill="{SKIN}" stroke="{INK}" stroke-width="1.6"/>')
    if dust:
        k = (phase / (2 * math.pi)) % 1
        for j in range(2):
            kk = (k + j * 0.5) % 1
            o.append(f'<circle cx="{f(42 - 14 * kk)}" cy="{f(98 - 3 * kk)}" r="{f(1.5 + 2.5 * kk)}" fill="{WOOD_L}" opacity="{f(0.6 * (1 - kk))}"/>')
    return o


def piece_hiker():
    body = "  " + "\n  ".join(hiker_frame(math.pi * 0.5, dust=False))
    return svg(120, 120, body, "Land piece: hiker with backpack and walking stick, still frame. Ground point (60,100). Faces right; mirror to go left.",
               hiker_parts())


def piece_hiker_walk():
    frames = []
    for i in range(6):
        ph = 2 * math.pi * i / 6
        frames.append(f'  <g transform="translate({120 * i} 0)">' + "".join(hiker_frame(ph)) + "</g>")
    return svg(720, 120, "\n".join(frames),
               "Hiker walk cycle: sprite sheet of 6 frames of 120x120 side by side (ground point (60,100) in each). Legs, arms and stick swing over one full stride, so frame 6 leads back to frame 1. Animate with steps(6) and translateX(-720px).",
               hiker_parts())


# ============================================================ boat
def piece_boat():
    o = [
        # wake ripples
        f'<path d="M6 94 q8 -4 16 0 M2 102 q10 -4 20 0 M100 97 q8 -4 16 0" fill="none" stroke="{RIPPLE_L}" stroke-width="2.4" stroke-linecap="round"/>',
        shadow(60, 95, 46, 5, 0.3),
        # oars (back)
        f'<path d="M48 66 L20 98" stroke="{INK}" stroke-width="4.6" stroke-linecap="round"/>',
        f'<path d="M48 66 L20 98" stroke="{WOOD}" stroke-width="2.4" stroke-linecap="round"/>',
        f'<ellipse cx="18" cy="100" rx="7" ry="3" fill="{WOOD}" stroke="{INK}" stroke-width="2" transform="rotate(-48 18 100)"/>',
        # rower
        f'<path d="M44 74 Q46 54 54 52 Q62 54 62 74 Z" fill="{FOREST}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>',
        f'<circle cx="54" cy="44" r="7.5" fill="{SKIN}" stroke="{INK}" stroke-width="2.4"/>',
        f'<path d="M46.5 42 Q47 33 54 33 Q61 33 61.5 41 Z" fill="{SUN}" stroke="{INK}" stroke-width="2.2" stroke-linejoin="round"/>',
        f'<circle cx="58.5" cy="44.5" r="1.2" fill="{INK}"/>',
        # hull
        f'<path d="M12 72 H108 Q104 82 94 92 H28 Q16 84 12 72 Z" fill="{WOOD}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
        f'<path d="M15 79 H105 M20 86 H100" stroke="{WOOD_D}" stroke-width="1.6"/>',
        f'<path d="M10 71 H110" stroke="{WOOD_D}" stroke-width="4.4" stroke-linecap="round"/>',
        f'<path d="M10 71 H110" stroke="{INK}" stroke-width="1.2" stroke-linecap="round" transform="translate(0 -2.2)"/>',
        f'<path d="M30 74 q30 6 60 0" fill="none" stroke="{WOOD_L}" stroke-width="2" opacity="0.8"/>',
        # front oar
        f'<path d="M58 64 L96 100" stroke="{INK}" stroke-width="4.6" stroke-linecap="round"/>',
        f'<path d="M58 64 L96 100" stroke="{WOOD}" stroke-width="2.4" stroke-linecap="round"/>',
        f'<ellipse cx="98" cy="101" rx="7" ry="3" fill="{WOOD}" stroke="{INK}" stroke-width="2" transform="rotate(43 98 101)"/>',
        f'<circle cx="58" cy="64" r="3" fill="{SKIN}" stroke="{INK}" stroke-width="1.6"/>',
        # bow flag (Finnish blue-white)
        f'<path d="M104 72 V52" stroke="{INK}" stroke-width="2"/>',
        f'<rect x="104" y="52" width="12" height="8" fill="{BIRCH}" stroke="{INK}" stroke-width="1.4"/>',
        f'<path d="M104 56 H116 M108 52 V60" stroke="{LAKE}" stroke-width="2.2"/>',
        # waterline
        f'<path d="M24 92 q6 3 12 0 t12 0 t12 0 t12 0 t12 0 t12 0" fill="none" stroke="{RIPPLE_L}" stroke-width="2.4" stroke-linecap="round"/>',
    ]
    return svg(120, 120, "  " + "\n  ".join(o),
               "Sea piece: wooden rowboat with a rower and a small blue-white pennant. Waterline centre (60,92). Bow right; mirror to go left.")


# ============================================================ balloon
def balloon():
    defs = (f'\n    <clipPath id="env"><path d="M50 6 C78 6 94 26 92 48 C90 70 66 82 60 96 H40 C34 82 10 70 8 48 C6 26 22 6 50 6 Z"/></clipPath>'
            f'\n    <linearGradient id="shade" x1="0" x2="1"><stop offset="0" stop-color="{BIRCH}" stop-opacity="0.25"/>'
            f'<stop offset="0.6" stop-color="{INK}" stop-opacity="0"/><stop offset="1" stop-color="{INK}" stop-opacity="0.25"/></linearGradient>')
    env = "M50 6 C78 6 94 26 92 48 C90 70 66 82 60 96 H40 C34 82 10 70 8 48 C6 26 22 6 50 6 Z"
    gores = []
    xs = [0, 16, 30, 42, 50, 58, 70, 84, 100]
    for i in range(len(xs) - 1):
        col = LAKE if i % 2 == 0 else BIRCH
        x0, x1 = xs[i], xs[i + 1]
        gores.append(f'<path d="M{f(50 + (x0 - 50) * 0.1)} 4 Q{f(x0 - (50 - x0) * 0.25)} 50 {f(50 + (x0 - 50) * 0.22)} 98 '
                     f'L{f(50 + (x1 - 50) * 0.22)} 98 Q{f(x1 - (50 - x1) * 0.25)} 50 {f(50 + (x1 - 50) * 0.1)} 4 Z" fill="{col}"/>')
    o = [
        f'<g clip-path="url(#env)"><rect width="100" height="100" fill="{BIRCH}"/>{"".join(gores)}'
        f'<rect x="0" y="40" width="100" height="9" fill="{DEEP}"/><rect x="0" y="40" width="100" height="2" fill="{BIRCH}" opacity="0.5"/>'
        f'<rect width="100" height="100" fill="url(#shade)"/></g>',
        f'<path d="{env}" fill="none" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
        f'<path d="M24 22 Q30 12 42 10" fill="none" stroke="{BIRCH}" stroke-width="3" stroke-linecap="round" opacity="0.8"/>',
        f'<rect x="38" y="94" width="24" height="6" rx="2" fill="{GRAN_D}" stroke="{INK}" stroke-width="2"/>',
        # ropes
        f'<path d="M40 99 L40 114 M60 99 L60 114 M46 99 L45 114 M54 99 L55 114" stroke="{INK}" stroke-width="1.4"/>',
        # burner flame
        f'<path d="M50 112 q-4 -6 0 -12 q4 6 0 12 Z" fill="{SUN}" stroke="{COPPER}" stroke-width="1"/>',
        # basket
        shadow(50, 134, 16, 3, 0.25),
        f'<path d="M36 114 H64 L61 132 H39 Z" fill="{WOOD}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>',
        f'<path d="M37 120 H63 M38 126 H62" stroke="{WOOD_D}" stroke-width="1.4"/>',
        f'<path d="M44 114 L43.5 132 M50 114 V132 M56 114 L56.5 132" stroke="{WOOD_D}" stroke-width="1.2"/>',
        f'<rect x="34" y="112" width="32" height="4" rx="2" fill="{WOOD_D}" stroke="{INK}" stroke-width="2"/>',
    ]
    return svg(100, 140, "  " + "\n  ".join(o),
               "Flight craft: hot-air balloon with blue and white (Finnish) gores and a deep-blue band, wicker basket. Basket centre (50,124).",
               defs)


# ============================================================ coins
def coin_base(fill, rim, inner=None, extra_defs=""):
    """Disc at (48,48) r44 with an ink drop shadow (same for all coins)."""
    o = [f'<circle cx="51" cy="52" r="44" fill="{INK}" opacity="0.35"/>',
         f'<circle cx="48" cy="48" r="44" fill="{rim}" stroke="{INK}" stroke-width="3"/>',
         f'<circle cx="48" cy="48" r="36" fill="{fill}" stroke="{INK}" stroke-width="2"/>']
    if inner:
        o.append(f'<circle cx="48" cy="48" r="32" fill="none" stroke="{inner}" stroke-width="1.4" stroke-dasharray="3 3"/>')
    return o


def gloss():
    return f'<path d="M20 34 A30 30 0 0 1 44 15" fill="none" stroke="#ffffff" stroke-width="3.4" stroke-linecap="round" opacity="0.55"/>'


def leaf_path(cx, cy, s, rot):
    """Birch leaf (pointed oval, toothed edge suggested by small notches)."""
    return (f'<g transform="translate({f(cx)} {f(cy)}) rotate({rot}) scale({f(s)})">'
            f'<path d="M0 -18 C10 -12 13 2 0 16 C-13 2 -10 -12 0 -18 Z" stroke="{INK}" stroke-width="{f(2.2 / s)}" stroke-linejoin="round"/>'
            f'<path d="M0 -14 V20 M0 -6 L6 -10 M0 0 L7 -4 M0 6 L6 2 M0 -6 L-6 -10 M0 0 L-7 -4 M0 6 L-6 2" fill="none" stroke="{INK}" stroke-width="{f(1.2 / s)}" stroke-linecap="round" opacity="0.6"/>'
            f'</g>')


def coins():
    out = {}
    # face down: forest-green disc with a white Nordic rosette
    o = coin_base(FOREST, BIRCH, inner=LEAF)
    for k in range(8):
        a = k * 45
        o.append(f'<path d="M48 48 L44 30 Q48 22 52 30 Z" fill="{BIRCH}" stroke="{INK}" stroke-width="1.2" transform="rotate({a} 48 48)" opacity="{0.95 if k % 2 == 0 else 0.6}"/>')
    o.append(f'<circle cx="48" cy="48" r="6" fill="{SUN}" stroke="{INK}" stroke-width="1.6"/>')
    o.append(gloss())
    out["coin-face-down.svg"] = ("Hidden coin: forest-green token with a white eight-petal Nordic rosette. Centre (48,48), r 44, ink drop shadow (same for all coins).", o)

    # birch-leaf token (topaz role)
    o = coin_base("#e9e4d6", GRAN_L, inner=GRANITE)
    o.append(f'<g fill="{SUN}">{leaf_path(48, 46, 1.35, 20)}</g>')
    o.append(f'<path d="M58 70 q-6 2 -10 -6" fill="none" stroke="{WOOD_D}" stroke-width="2.4" stroke-linecap="round"/>')
    o.append(gloss())
    out["coin-birch.svg"] = ("Birch-leaf token: silver disc with a gold birch leaf (topaz role, 300 €).", o)

    # pine-cone token (emerald role)
    o = coin_base(LEAF, FOREST, inner=PINE_D)
    scales = []
    for row in range(6):
        y = 28 + row * 7
        wd = [8, 12, 14, 14, 12, 8][row]
        for j in range(-1, 2) if wd > 9 else range(0, 1):
            x = 48 + j * wd * 0.6 + (2 if row % 2 else 0) * (1 if j else 0)
            scales.append(f'<path d="M{f(x - 5)} {f(y)} Q{f(x)} {f(y + 9)} {f(x + 5)} {f(y)} Q{f(x)} {f(y + 3)} {f(x - 5)} {f(y)} Z" fill="{WOOD}" stroke="{INK}" stroke-width="1.4" stroke-linejoin="round"/>')
    o.append(f'<ellipse cx="48" cy="50" rx="15" ry="24" fill="{WOOD_D}" stroke="{INK}" stroke-width="2.2"/>')
    o.extend(scales)
    o.append(f'<path d="M48 26 V18 M48 20 l6 -4" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>')
    o.append(gloss())
    out["coin-pine.svg"] = ("Pine-cone token: green disc with a wooden pine cone (emerald role, 500 €).", o)

    # lake-stone token (spare)
    o = coin_base(LAKE, GRAN_L, inner=RIPPLE_L)
    o.append(f'<path d="M24 60 q6 -3 12 0 t12 0 t12 0 t12 0" fill="none" stroke="{RIPPLE_L}" stroke-width="2.2" stroke-linecap="round"/>')
    o.append(f'<path d="M28 68 q5 -3 10 0 t10 0 t10 0 t10 0" fill="none" stroke="{RIPPLE_L}" stroke-width="1.8" stroke-linecap="round" opacity="0.7"/>')
    o.append(f'<path d="M30 54 Q32 34 48 32 Q66 32 66 54 Q50 60 30 54 Z" fill="{GRANITE}" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>')
    o.append(f'<path d="M36 46 Q40 38 50 37" fill="none" stroke="{GRAN_L}" stroke-width="3" stroke-linecap="round"/>')
    o.append(f'<circle cx="56" cy="46" r="2" fill="{GRAN_D}"/><circle cx="44" cy="50" r="1.4" fill="{GRAN_D}"/>')
    o.append(gloss())
    out["coin-lake.svg"] = ("Lake-stone (kivi) token: a granite stone in lake water. Spare token (e.g. a money icon in the UI).", o)

    # copper lantern token (ruby role)
    o = coin_base(DEEP, COPPER, inner=SUN)
    o.append(f'<circle cx="48" cy="52" r="20" fill="{SUN}" opacity="0.25"/>')
    o.append(f'<path d="M40 26 Q48 18 56 26" fill="none" stroke="{INK}" stroke-width="2.4"/>')
    o.append(f'<path d="M38 30 H58 L54 36 H42 Z" fill="{COPPER}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>')
    o.append(f'<rect x="40" y="36" width="16" height="26" rx="2" fill="{SUN}" stroke="{INK}" stroke-width="2.2"/>')
    o.append(f'<path d="M48 56 q-4 -5 0 -12 q4 7 0 12 Z" fill="{COPPER}"/>')
    o.append(f'<path d="M40 36 V62 M56 36 V62" stroke="{COPPER}" stroke-width="2.6"/>')
    o.append(f'<path d="M37 62 H59 L57 68 H39 Z" fill="{COPPER}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>')
    o.append(gloss())
    out["coin-lantern.svg"] = ("Copper lantern token: lit lantern on deep lake blue, copper rim (ruby role, 1000 €).", o)

    # wind gust (pirates role: takes all money)
    o = coin_base(GRAN_D, LINGON)
    o.append(f'<path d="M20 40 H56 Q66 40 66 32 Q66 24 58 24 Q52 24 52 30" fill="none" stroke="{BIRCH}" stroke-width="4.4" stroke-linecap="round"/>')
    o.append(f'<path d="M18 52 H66 Q76 52 76 60 Q76 68 68 68 Q62 68 62 62" fill="none" stroke="{BIRCH}" stroke-width="4.4" stroke-linecap="round"/>')
    o.append(f'<path d="M26 64 H48" fill="none" stroke="{BIRCH}" stroke-width="3.4" stroke-linecap="round" opacity="0.8"/>')
    o.append(f'<g fill="{SUN}">{leaf_path(30, 28, 0.5, -60)}</g>')
    o.append(f'<g fill="{LINGON}">{leaf_path(58, 76, 0.42, 70)}</g>')
    o.append(gloss())
    out["coin-pirates.svg"] = ("Wind-gust token (pirates role: takes all money): swirling gust lines and blown leaves on granite, lingonberry rim. Also the 'lost' end-screen image.", o)

    # lucky clover (horseshoe role)
    o = coin_base(LAKE, SUN, inner=BIRCH)
    for a in (0, 90, 180, 270):
        o.append(f'<g transform="rotate({a + 45} 48 46)"><path d="M48 46 C40 38 38 26 46 25 Q48 25 48 28 Q48 25 50 25 C58 26 56 38 48 46 Z" fill="{LEAF}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/></g>')
    o.append(f'<path d="M48 46 Q52 60 60 68" fill="none" stroke="{INK}" stroke-width="4.4" stroke-linecap="round"/>')
    o.append(f'<path d="M48 46 Q52 60 60 68" fill="none" stroke="{FOREST}" stroke-width="2.4" stroke-linecap="round"/>')
    o.append(f'<circle cx="48" cy="46" r="3" fill="{SUN}" stroke="{INK}" stroke-width="1.4"/>')
    o.append(gloss())
    out["coin-horseshoe.svg"] = ("Lucky four-leaf clover (horseshoe role: reveals one hidden coin) on lake blue, gold rim.", o)

    # blank: birch-wood slice
    o = coin_base(WOOD_L, "#d8c7a4")
    o[1] = f'<circle cx="48" cy="48" r="44" fill="{BIRCH}" stroke="{INK}" stroke-width="3"/>'
    for k, (dx, dy) in enumerate(((-30, -6), (22, 18), (8, -30), (-12, 28))):
        o.append(f'<path d="M{f(48 + dx)} {f(48 + dy)} h6" stroke="{INK}" stroke-width="2" stroke-linecap="round" transform="rotate({f(math.degrees(math.atan2(dy, dx)) + 90)} {f(48 + dx)} {f(48 + dy)})"/>')
    for r in (30, 23, 16, 9):
        o.append(f'<circle cx="49" cy="47" r="{r}" fill="none" stroke="{WOOD}" stroke-width="1.6"/>')
    o.append(f'<circle cx="49" cy="47" r="3" fill="{WOOD_D}"/>')
    o.append(f'<path d="M49 47 L76 40" stroke="{WOOD_D}" stroke-width="1.2" opacity="0.6"/>')
    out["coin-blank.svg"] = ("Blank coin: a plain birch-log slice (bark rim, tree rings).", o)

    for name, (comment, o) in out.items():
        write(name, svg(100, 100, "  " + "\n  ".join(o), comment))


def coin_treasure():
    o = [shadow(62, 96, 40, 6, 0.3),
         # open lid (back)
         f'<path d="M28 58 L34 30 H90 L96 58 Z" fill="{WOOD_D}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
         f'<path d="M34 44 H90" stroke="{WOOD}" stroke-width="2"/>',
         f'<path d="M30 58 L35 34 H89 L94 58" fill="none" stroke="{SUN}" stroke-width="1.6" opacity="0.6"/>',
         # inside (lingonberry velvet)
         f'<path d="M28 58 H96 L92 66 H32 Z" fill="{LINGON}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>',
         # glow
         f'<circle cx="62" cy="52" r="26" fill="{SUN}" opacity="0.25"/>',
         # brooch (gold ring with spiral knots) and pearl
         f'<circle cx="62" cy="52" r="16" fill="{SUN}" stroke="{INK}" stroke-width="2.6"/>',
         f'<circle cx="62" cy="52" r="11" fill="none" stroke="{GOLD_D}" stroke-width="2.4"/>',
         ]
    for a in range(0, 360, 60):
        x = 62 + 13.5 * math.cos(math.radians(a))
        y = 52 + 13.5 * math.sin(math.radians(a))
        o.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="2" fill="{GOLD_D}"/>')
    o += [f'<circle cx="62" cy="52" r="8" fill="{BIRCH}" stroke="{INK}" stroke-width="2"/>',
          f'<circle cx="59.5" cy="49.5" r="2.6" fill="#ffffff"/>',
          f'<path d="M50 42 A16 16 0 0 1 60 36.4" fill="none" stroke="#fff6cf" stroke-width="2" stroke-linecap="round"/>',
          # box front
          f'<path d="M26 66 H98 L94 94 H30 Z" fill="{WOOD}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
          f'<path d="M28 74 H96 M29 82 H95 M30 89 H94" stroke="{WOOD_D}" stroke-width="1.4"/>',
          f'<rect x="56" y="72" width="12" height="12" rx="2" fill="{SUN}" stroke="{INK}" stroke-width="2"/>',
          f'<circle cx="62" cy="77" r="1.6" fill="{INK}"/>',
          f'<path d="M31 70 L33 92 M93 70 L91 92" stroke="{GOLD_D}" stroke-width="3" stroke-linecap="round"/>',
          ]
    for x, y, r in ((30, 26, 2), (98, 34, 2.6), (20, 50, 1.6), (104, 54, 1.8)):
        o.append(f'<path d="M{x} {f(y - 2 * r)} L{f(x + r * 0.5)} {f(y - r * 0.5)} L{f(x + 2 * r)} {y} L{f(x + r * 0.5)} {f(y + r * 0.5)} L{x} {f(y + 2 * r)} '
                 f'L{f(x - r * 0.5)} {f(y + r * 0.5)} L{f(x - 2 * r)} {y} L{f(x - r * 0.5)} {f(y - r * 0.5)} Z" fill="{SUN}"/>')
    write("coin-treasure.svg", svg(120, 110, "  " + "\n  ".join(o),
                                   "Goal (Aarressaaren aarre): a pearl (helmi) set in a golden Finnish-design brooch inside an open wooden box. Brooch and pearl centre (62,52); the game anchor (62,80) is on the box front."))


def coin_back():
    """Close-up coin back, 400x400, centre (200,200), r 184 (like static/coins/)."""
    o = [f'<circle cx="206" cy="208" r="184" fill="{INK}" opacity="0.3"/>',
         f'<circle cx="200" cy="200" r="184" fill="{BIRCH}" stroke="{INK}" stroke-width="8"/>',
         f'<circle cx="200" cy="200" r="168" fill="none" stroke="{WOOD}" stroke-width="10"/>']
    for k in range(48):  # milled rim
        o.append(f'<path d="M200 20 V30" stroke="{GRANITE}" stroke-width="4" transform="rotate({k * 7.5} 200 200)"/>')
    o.append(f'<circle cx="200" cy="200" r="150" fill="{FOREST}" stroke="{INK}" stroke-width="5"/>')
    o.append(f'<circle cx="200" cy="200" r="136" fill="none" stroke="{LEAF}" stroke-width="3" stroke-dasharray="10 8"/>')
    for k in range(8):
        o.append(f'<path d="M200 200 L184 118 Q200 84 216 118 Z" fill="{BIRCH}" stroke="{INK}" stroke-width="4" '
                 f'transform="rotate({k * 45} 200 200)" opacity="{1 if k % 2 == 0 else 0.6}"/>')
    o.append(f'<circle cx="200" cy="200" r="26" fill="{SUN}" stroke="{INK}" stroke-width="5"/>')
    o.append(f'<circle cx="200" cy="200" r="12" fill="{LINGON}" stroke="{INK}" stroke-width="3"/>')
    o.append(f'<path d="M70 150 A140 140 0 0 1 170 60" fill="none" stroke="#ffffff" stroke-width="10" stroke-linecap="round" opacity="0.45"/>')
    write("coin-back.svg", svg(400, 400, "  " + "\n  ".join(o),
                               "Close-up coin back for the flip show: forest-green token with a white Nordic rosette, birch-white rim. viewBox 0 0 400 400, centre (200,200), r 184."))


# ============================================================ compass
def compass():
    o = [f'<circle cx="82" cy="83" r="62" fill="{INK}" opacity="0.25"/>',
         f'<circle cx="80" cy="80" r="62" fill="{BIRCH}" stroke="{INK}" stroke-width="3"/>',
         f'<circle cx="80" cy="80" r="54" fill="none" stroke="{LAKE}" stroke-width="2"/>']
    for k in range(36):
        L = 7 if k % 9 == 0 else 3.5
        o.append(f'<path d="M80 {f(18)} v{f(L)}" stroke="{INK}" stroke-width="{2 if k % 9 == 0 else 1}" transform="rotate({k * 10} 80 80)"/>')
    # diagonal small points
    for a in (45, 135, 225, 315):
        o.append(f'<path d="M80 80 L74 74 L80 44 L86 74 Z" fill="{LEAF}" stroke="{INK}" stroke-width="1.6" stroke-linejoin="round" transform="rotate({a} 80 80)"/>')
    for a, col, dark in ((0, LINGON, "#6e1d1d"), (90, FOREST, PINE_D), (180, FOREST, PINE_D), (270, FOREST, PINE_D)):
        o.append(f'<g transform="rotate({a} 80 80)"><path d="M80 80 L70 70 L80 22 Z" fill="{col}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
                 f'<path d="M80 80 L90 70 L80 22 Z" fill="{dark}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/></g>')
    o.append(f'<circle cx="80" cy="80" r="8" fill="{WOOD}" stroke="{INK}" stroke-width="2.4"/>')
    o.append(f'<circle cx="80" cy="80" r="3" fill="{SUN}"/>')
    # small north birch leaf crown
    o.append(f'<g fill="{SUN}">{leaf_path(80, 9, 0.38, 0)}</g>')
    return svg(160, 160, "  " + "\n  ".join(o), "Nordic compass: four-point star (north in lingonberry red, others forest green) on a birch-white dial with degree ticks. North up.")


# ============================================================ frame
def frame():
    rng = random.Random(5)
    marks = []
    for _ in range(26):
        x, y = rng.uniform(0, 80), rng.uniform(0, 80)
        L = rng.uniform(4, 13)
        h = rng.uniform(1.0, 2.4)
        marks.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(L)}" height="{f(h)}" rx="{f(h / 2)}" fill="{INK}" opacity="{f(rng.uniform(0.5, 0.85))}"/>')
    for _ in range(5):
        x, y = rng.uniform(0, 80), rng.uniform(0, 80)
        marks.append(f'<path d="M{f(x)} {f(y)} q4 -3 8 0 q-4 6 -8 0 Z" fill="{INK}" opacity="0.75"/>')
    for _ in range(14):
        x, y = rng.uniform(0, 80), rng.uniform(0, 80)
        marks.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(rng.uniform(6, 16))}" height="0.8" fill="{GRANITE}" opacity="0.5"/>')
    defs = (f'\n    <pattern id="bark" width="80" height="80" patternUnits="userSpaceOnUse">{"".join(marks)}</pattern>'
            f'\n    <pattern id="grain" width="40" height="40" patternUnits="userSpaceOnUse">'
            f'<path d="M0 10 q10 -2 20 0 t20 0 M0 24 q10 2 20 0 t20 0 M0 34 q10 -1.5 20 0 t20 0" fill="none" stroke="{WOOD_D}" stroke-width="1" opacity="0.7"/>'
            f'<path d="M10 0 q-2 10 0 20 t0 20 M30 0 q2 10 0 20 t0 20" fill="none" stroke="{WOOD_D}" stroke-width="0.8" opacity="0.5"/></pattern>'
            f'\n    <g id="corner">'
            f'<path d="M3 3 H58 Q48 14 44 30 Q30 30 30 44 Q14 48 3 58 Z" fill="{WOOD}" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>'
            f'<path d="M8 8 H48 M8 8 V48" stroke="{WOOD_L}" stroke-width="2" stroke-linecap="round"/>'
            f'<g fill="{LEAF}">{leaf_path(34, 16, 0.75, 70)}{leaf_path(16, 34, 0.75, 20)}</g>'
            f'<g fill="{SUN}">{leaf_path(24, 24, 0.85, 45)}</g>'
            f'<path d="M12 12 L22 22" stroke="{WOOD_D}" stroke-width="2.4" stroke-linecap="round"/>'
            f'<circle cx="12" cy="12" r="4" fill="{LINGON}" stroke="{INK}" stroke-width="1.6"/>'
            f'<circle cx="17" cy="9" r="2.6" fill="{LINGON}" stroke="{INK}" stroke-width="1.2"/>'
            f'</g>')
    o = [
        # bands: fat strokes centred on the edge (outer half off-canvas)
        f'<rect width="100%" height="100%" fill="none" stroke="{INK}" stroke-width="79"/>',
        f'<rect width="100%" height="100%" fill="none" stroke="{WOOD_D}" stroke-width="77"/>',
        f'<rect width="100%" height="100%" fill="none" stroke="{WOOD}" stroke-width="74"/>',
        f'<rect width="100%" height="100%" fill="none" stroke="url(#grain)" stroke-width="74"/>',
        f'<rect width="100%" height="100%" fill="none" stroke="{INK}" stroke-width="67"/>',
        f'<rect width="100%" height="100%" fill="none" stroke="{BIRCH}" stroke-width="65"/>',
        f'<rect width="100%" height="100%" fill="none" stroke="url(#bark)" stroke-width="60"/>',
        f'<rect width="100%" height="100%" fill="none" stroke="{BIRCH}" stroke-width="44" opacity="0.55"/>',
        f'<rect width="100%" height="100%" fill="none" stroke="{GRANITE}" stroke-width="4" opacity="0.7"/>',
        '<use href="#corner"/>',
        '<svg x="100%" overflow="visible"><use href="#corner" transform="scale(-1 1)"/></svg>',
        '<svg y="100%" overflow="visible"><use href="#corner" transform="scale(1 -1)"/></svg>',
        '<svg x="100%" y="100%" overflow="visible"><use href="#corner" transform="scale(-1 -1)"/></svg>',
    ]
    comment = ("Jyväskylä board frame, drawn over the whole map <image> (pointer-events none).\n"
               "       Like the pirate and moon frames it has NO viewBox: one user unit = one map drawing unit,\n"
               "       edges placed in percentages / nested <svg x=\"100%\">, so it fits any aspect ratio\n"
               "       (works with preserveAspectRatio=\"none\"). Bands from the outer edge inwards:\n"
               "         0-33    birch-bark coin band (white bark, dark lenticels; slot centres at 19)\n"
               "         33-33.5 ink line, 33.5-37 sauna-wood rule with grain, 37-38.5 dark wood, 38.5-39.5 ink\n"
               "       Corners: a wooden bracket with two green and one golden birch leaf and lingonberries, ~58x58.")
    return svg(0, 0, "  " + "\n  ".join(o), comment, defs, vb=False)


# ============================================================ decorations
def loon():
    """Black-throated loon (kuikka) swimming: sea decoration, 160x90, waterline y 70."""
    o = [f'<path d="M20 72 q10 -4 20 0 t20 0 M110 74 q10 -4 20 0 t20 0" fill="none" stroke="{RIPPLE_L}" stroke-width="2.2" stroke-linecap="round" opacity="0.8"/>',
         f'<ellipse cx="78" cy="72" rx="48" ry="5" fill="{DEEP}" opacity="0.35"/>',
         f'<path d="M36 70 Q40 50 70 48 Q96 46 112 54 L118 70 Z" fill="{INK}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>',
         f'<path d="M44 62 H100 M48 56 H96" stroke="{BIRCH}" stroke-width="2" stroke-dasharray="2 4" stroke-linecap="round"/>',
         f'<path d="M104 56 Q106 34 116 26 Q126 22 130 28 L146 32 L130 34 Q120 36 118 56 Z" fill="{GRAN_D}" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>',
         f'<path d="M110 46 L118 42 M110 50 L118 46" stroke="{BIRCH}" stroke-width="1.6"/>',
         f'<circle cx="124" cy="28" r="1.8" fill="{LINGON}"/>',
         f'<path d="M30 70 Q78 76 124 70" fill="none" stroke="{RIPPLE_L}" stroke-width="2.4" stroke-linecap="round"/>']
    return svg(160, 90, "  " + "\n  ".join(o), "Sea decoration (sea-monster role): a swimming black-throated loon (kuikka). Waterline y 70.")


def steamer():
    """Small lake steamer, sea decoration (ship-sketch role), 120x110, waterline y 92."""
    o = [f'<ellipse cx="60" cy="93" rx="46" ry="4" fill="{DEEP}" opacity="0.35"/>',
         f'<path d="M14 76 H108 L98 92 H22 Z" fill="{BIRCH}" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>',
         f'<path d="M16 82 H104" stroke="{LINGON}" stroke-width="3"/>',
         f'<rect x="32" y="60" width="52" height="16" fill="{BIRCH}" stroke="{INK}" stroke-width="2.4"/>',
         f'<path d="M38 64 h6 v6 h-6 Z M50 64 h6 v6 h-6 Z M62 64 h6 v6 h-6 Z M74 64 h6 v6 h-6 Z" fill="{DEEP}"/>',
         f'<rect x="28" y="56" width="60" height="4" fill="{WOOD}" stroke="{INK}" stroke-width="1.8"/>',
         f'<rect x="54" y="30" width="10" height="26" fill="{INK}"/>',
         f'<rect x="54" y="34" width="10" height="5" fill="{SUN}"/>',
         f'<path d="M59 26 q-8 -6 -2 -12 q8 -6 0 -12" fill="none" stroke="{GRAN_L}" stroke-width="4" stroke-linecap="round" opacity="0.8"/>',
         f'<path d="M100 76 V50 L110 54 L100 58" fill="{LAKE}" stroke="{INK}" stroke-width="1.8" stroke-linejoin="round"/>',
         f'<path d="M24 92 q6 3 12 0 t12 0 t12 0 t12 0 t12 0 t12 0" fill="none" stroke="{RIPPLE_L}" stroke-width="2" stroke-linecap="round"/>']
    return svg(120, 110, "  " + "\n  ".join(o), "Sea decoration (ship-sketch role): a small white lake steamer with a yellow-banded funnel. Waterline y 92.")


def xmark():
    o = [f'<circle cx="40" cy="40" r="26" fill="{SUN}" opacity="0.25"/>',
         f'<path d="M20 20 L60 60 M60 20 L20 60" stroke="{INK}" stroke-width="13" stroke-linecap="round"/>',
         f'<path d="M20 20 L60 60 M60 20 L20 60" stroke="{LINGON}" stroke-width="8" stroke-linecap="round"/>',
         f'<path d="M24 22 L36 34 M56 22 L50 28" stroke="#d26a5a" stroke-width="2.4" stroke-linecap="round"/>']
    return svg(80, 80, "  " + "\n  ".join(o), "'X marks the spot': lingonberry-red cross with an ink outline. Centre (40,40); drawn about 50x50.")


# ============================================================ main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    write("board-sea.svg", board_sea())
    write("island-forest.svg", island(240, 170, 21, 16, 9, 3, 3,
                                      "Large forested island, 240x170 map units (role of island-palm): pines and birches, a sunny clearing, a few granite boulders and reeds. Transparent; the game stretches and masks it to the landmass.",
                                      clearing=(118, 92, 20)))
    write("island-rock.svg", island(260, 180, 33, 8, 3, 11, 2,
                                    "Rocky island, 260x180 map units (role of island-rocky): granite outcrops (kalliot) with scattered pines and birches. Transparent; stretched and masked to the landmass."))
    write("island-shore.svg", island(160, 120, 45, 3, 4, 2, 4,
                                     "Small shore island, 160x120 map units (role of island-small; also the 80x60 detail): birches, a pine or two, reeds and a sandy beach. Transparent; stretched and masked.",
                                     clearing=(84, 64, 16)))
    write("port-cottage.svg", port_cottage())
    write("port-tower.svg", port_tower())
    write("port-church.svg", port_church())
    write("piece-hiker.svg", piece_hiker())
    write("piece-hiker-walk.svg", piece_hiker_walk())
    write("piece-boat.svg", piece_boat())
    write("balloon.svg", balloon())
    coins()
    coin_treasure()
    coin_back()
    write("compass-rose.svg", compass())
    write("frame.svg", frame())
    write("loon.svg", loon())
    write("steamer.svg", steamer())
    write("x-mark.svg", xmark())
    aliases = {
        "sea-tile.svg": "board-sea.svg",
        "island-palm.svg": "island-forest.svg",
        "island-rocky.svg": "island-rock.svg",
        "island-small.svg": "island-shore.svg",
        "port-fort.svg": "port-tower.svg",
        "port-town.svg": "port-cottage.svg",
        "ship.svg": "piece-boat.svg",
        "party-walk.svg": "piece-hiker-walk.svg",
        "coin-topaz.svg": "coin-birch.svg",
        "coin-emerald.svg": "coin-pine.svg",
        "coin-ruby.svg": "coin-lantern.svg",
        "sea-monster.svg": "loon.svg",
        "ship-sketch.svg": "steamer.svg",
    }
    for alias, src in aliases.items():
        shutil.copyfile(OUT / src, OUT / alias)


if __name__ == "__main__":
    main()
