#!/usr/bin/env python3
"""Generate upgraded standalone SVG board graphics for all 6 Aarrekartta themes.

Every output is pure, self-contained SVG (no <filter>, <script>, <text>, or
external links/fonts), strictly under 30 KB, and preserves exact viewBoxes and
Moon theme aliases.
"""

from __future__ import annotations

import math
import os
import random
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def wrap_positions(x: float, y: float, margin: float = 28.0, size: float = 200.0):
    xs = [x]
    ys = [y]
    if x < margin:
        xs.append(x + size)
    elif x > size - margin:
        xs.append(x - size)
    if y < margin:
        ys.append(y + size)
    elif y > size - margin:
        ys.append(y - size)
    for xx in xs:
        for yy in ys:
            yield xx, yy


def svg_doc(vb: str, body: str, width: str | None = None, height: str | None = None) -> str:
    dims = ""
    if width and height:
        dims = f' width="{width}" height="{height}"'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"{dims}>\n{body}\n</svg>\n'


# ---------------------------------------------------------------------------
# 1. SEAMLESS SEA TILES (200x200, torus-wrapped, zero vertical gradient seam)
# ---------------------------------------------------------------------------


def sea_tile_pirate() -> str:
    rng = random.Random(101)
    parts = ['  <rect x="-2" y="-2" width="204" height="204" fill="#c3d0c4"/>']
    # Subtle chart parchment mottling wrapped on 200x200 torus
    for _ in range(10):
        cx, cy = rng.uniform(0, 200), rng.uniform(0, 200)
        rx, ry = rng.uniform(22, 42), rng.uniform(16, 30)
        col = rng.choice(["#b6c6ba", "#ced8cb"])
        for wx, wy in wrap_positions(cx, cy, 45):
            parts.append(
                f'  <ellipse cx="{fmt(wx)}" cy="{fmt(wy)}" rx="{fmt(rx)}" ry="{fmt(ry)}" fill="{col}" opacity=".38"/>'
            )
    # Delicate diagonal cartographic rhumb hairlines (periodic on 200x200)
    parts.append('  <g stroke="#2f6b6b" stroke-width=".6" opacity=".14">')
    for k in range(-200, 401, 100):
        parts.append(f'    <line x1="{k}" y1="0" x2="{k + 200}" y2="200"/>')
        parts.append(f'    <line x1="{k}" y1="200" x2="{k + 200}" y2="0"/>')
    parts.append("  </g>")
    # Hand-drawn triple-crest wave clusters (avoiding tile edge seams)
    wave_spots = [
        (32, 34), (118, 28), (174, 62), (74, 86),
        (146, 114), (28, 146), (104, 166), (178, 178),
    ]
    parts.append('  <g fill="none" stroke="#2f6b6b" stroke-linecap="round" opacity=".36">')
    for cx, cy in wave_spots:
        for wx, wy in wrap_positions(cx, cy, 24):
            parts.append(
                f'    <path d="M{fmt(wx - 12)} {fmt(wy)}q4-4 8 0t8 0t8 0" stroke-width="1.2"/>'
                f'<path d="M{fmt(wx - 8)} {fmt(wy + 4.5)}q4-3.2 8 0t8 0" stroke-width=".95" opacity=".75"/>'
            )
    parts.append("  </g>")
    # Fine antique chart stippling
    parts.append('  <g fill="#5a4530" opacity=".16">')
    for _ in range(36):
        x, y = rng.uniform(4, 196), rng.uniform(4, 196)
        r = rng.uniform(0.55, 1.05)
        parts.append(f'    <circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r)}"/>')
    parts.append("  </g>")
    return svg_doc("0 0 200 200", "\n".join(parts))


def sea_tile_moon() -> str:
    rng = random.Random(202)
    parts = ['  <rect x="-2" y="-2" width="204" height="204" fill="#142a4f"/>']
    # Soft lunar mare basins wrapped on torus
    for _ in range(11):
        cx, cy = rng.uniform(0, 200), rng.uniform(0, 200)
        rx, ry = rng.uniform(22, 46), rng.uniform(16, 36)
        col = rng.choice(["#0f2140", "#1a3561"])
        for wx, wy in wrap_positions(cx, cy, 48):
            parts.append(
                f'  <ellipse cx="{fmt(wx)}" cy="{fmt(wy)}" rx="{fmt(rx)}" ry="{fmt(ry)}" fill="{col}" opacity=".48"/>'
            )
    # Faint orbital navigation arcs
    parts.append('  <g fill="none" stroke="#5cc3df" stroke-width=".6" stroke-dasharray="3 5" opacity=".16">')
    for cx, cy, r in [(100, 100, 68), (0, 0, 52), (200, 0, 52), (0, 200, 52), (200, 200, 52)]:
        parts.append(f'    <circle cx="{cx}" cy="{cy}" r="{r}"/>')
    parts.append("  </g>")
    # Shadowed micro-craters
    craters = [(44, 52, 8), (154, 42, 6), (86, 148, 9), (166, 152, 7)]
    for cx, cy, r in craters:
        for wx, wy in wrap_positions(cx, cy, 14):
            parts.append(
                f'  <circle cx="{fmt(wx)}" cy="{fmt(wy)}" r="{r}" fill="#0c1b36" stroke="#365587" stroke-width=".9" opacity=".5"/>'
                f'<path d="M{fmt(wx - r * .65)} {fmt(wy + r * .35)}a{r} {r} 0 0 0 {fmt(r * 1.3)} 0" fill="none" stroke="#7ea2d4" stroke-width=".7" opacity=".35"/>'
            )
    # Crisp 3-tier starfield + 4-point sparkles
    for _ in range(42):
        x, y = rng.uniform(4, 196), rng.uniform(4, 196)
        r = rng.uniform(0.45, 1.15)
        col = rng.choice(["#eef3fb", "#eef3fb", "#7ef2c0", "#f5d76e"])
        op = rng.uniform(0.35, 0.85)
        parts.append(f'  <circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r)}" fill="{col}" opacity="{fmt(op)}"/>')
    for sx, sy, s, col in [(34, 114, 3.8, "#eef3fb"), (132, 82, 4.4, "#7ef2c0"), (174, 18, 3.2, "#f5d76e")]:
        parts.append(
            f'  <path d="M{sx} {fmt(sy - s)}L{fmt(sx + s * .25)} {fmt(sy - s * .25)}L{fmt(sx + s)} {sy}L{fmt(sx + s * .25)} {fmt(sy + s * .25)}L{sx} {fmt(sy + s)}L{fmt(sx - s * .25)} {fmt(sy + s * .25)}L{fmt(sx - s)} {sy}L{fmt(sx - s * .25)} {fmt(sy - s * .25)}Z" fill="{col}" opacity=".75"/>'
        )
    return svg_doc("0 0 200 200", "\n".join(parts))


def sea_tile_christmas() -> str:
    rng = random.Random(303)
    parts = ['  <rect x="-2" y="-2" width="204" height="204" fill="#10283b"/>']
    for _ in range(10):
        cx, cy = rng.uniform(0, 200), rng.uniform(0, 200)
        rx, ry = rng.uniform(24, 42), rng.uniform(14, 28)
        col = rng.choice(["#0c2030", "#16354c"])
        for wx, wy in wrap_positions(cx, cy, 44):
            parts.append(
                f'  <ellipse cx="{fmt(wx)}" cy="{fmt(wy)}" rx="{fmt(rx)}" ry="{fmt(ry)}" fill="{col}" opacity=".45"/>'
            )
    # Arctic ocean swells
    parts.append('  <g fill="none" stroke="#397b91" stroke-linecap="round" opacity=".35">')
    for cx, cy in [(46, 32), (144, 58), (82, 118), (168, 168), (28, 162)]:
        for wx, wy in wrap_positions(cx, cy, 24):
            parts.append(
                f'    <path d="M{fmt(wx - 16)} {fmt(wy)}q8-4.5 16 0t16 0" stroke-width="1.2"/>'
            )
    parts.append("  </g>")

    # Branched 6-point crystalline snowflakes
    def flake(cx: float, cy: float, r: float, op: float) -> str:
        segs = []
        for k in range(6):
            a = k * math.pi / 3
            x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
            segs.append(f"M{fmt(cx)} {fmt(cy)}L{fmt(x2)} {fmt(y2)}")
            if r >= 4.5:
                bx, by = cx + r * 0.58 * math.cos(a), cy + r * 0.58 * math.sin(a)
                for da in (-0.6, 0.6):
                    sx, sy = bx + r * 0.34 * math.cos(a + da), by + r * 0.34 * math.sin(a + da)
                    segs.append(f"M{fmt(bx)} {fmt(by)}L{fmt(sx)} {fmt(sy)}")
        return f'  <path d="{"".join(segs)}" fill="none" stroke="#d7e9e6" stroke-width=".9" stroke-linecap="round" opacity="{fmt(op)}"/>'

    for cx, cy, r, op in [(32, 68, 6.2, 0.48), (112, 34, 5.2, 0.42), (166, 108, 6.5, 0.5), (72, 168, 5.4, 0.45), (148, 146, 3.6, 0.36)]:
        for wx, wy in wrap_positions(cx, cy, 12):
            parts.append(flake(wx, wy, r, op))
    parts.append('  <g fill="#edf6f5" opacity=".32">')
    for _ in range(30):
        parts.append(f'    <circle cx="{fmt(rng.uniform(4, 196))}" cy="{fmt(rng.uniform(4, 196))}" r="{fmt(rng.uniform(.6, 1.3))}"/>')
    parts.append("  </g>")
    return svg_doc("0 0 200 200", "\n".join(parts))


def sea_tile_jungle() -> str:
    rng = random.Random(404)
    parts = ['  <rect x="-2" y="-2" width="204" height="204" fill="#215754"/>']
    for _ in range(10):
        cx, cy = rng.uniform(0, 200), rng.uniform(0, 200)
        rx, ry = rng.uniform(24, 42), rng.uniform(14, 24)
        col = rng.choice(["#1a4643", "#2b6e6a"])
        for wx, wy in wrap_positions(cx, cy, 44):
            parts.append(
                f'  <ellipse cx="{fmt(wx)}" cy="{fmt(wy)}" rx="{fmt(rx)}" ry="{fmt(ry)}" fill="{col}" opacity=".45"/>'
            )
    # Periodic flowing river currents across y=0..200 and x=0..200
    parts.append('  <g fill="none" stroke="#47a199" stroke-linecap="round" opacity=".30">')
    for cy, amp, w in [(26, 7, 1.3), (78, -6, 1.1), (132, 8, 1.4), (178, -5, 1.1)]:
        parts.append(
            f'    <path d="M0 {cy}C50 {cy + amp},150 {cy - amp},200 {cy}" stroke-width="{w}"/>'
        )
    parts.append("  </g>")
    # Miniature notched lily pads & swirl eddies
    pads = [(44, 50, 6.2, 25), (150, 42, 5.2, 130), (96, 108, 6.8, -40), (168, 154, 5.5, 80), (34, 158, 5.0, -110)]
    for cx, cy, r, deg in pads:
        for wx, wy in wrap_positions(cx, cy, 12):
            parts.append(
                f'  <g transform="translate({fmt(wx)} {fmt(wy)}) rotate({deg})">'
                f'<path d="M0 0L{fmt(r)} {fmt(-r * .32)}A{r} {r} 0 1 0 {fmt(r)} {fmt(r * .32)}Z" fill="#43866a" stroke="#1d4a46" stroke-width=".9" opacity=".65"/>'
                f'</g>'
            )
    # Tiny cream lotus blossom on two pads
    for cx, cy in [(96, 108), (44, 50)]:
        parts.append(
            f'  <circle cx="{cx}" cy="{cy}" r="2.2" fill="#eee0be" stroke="#bd694d" stroke-width=".7" opacity=".85"/>'
        )
    return svg_doc("0 0 200 200", "\n".join(parts))


def sea_tile_martian() -> str:
    rng = random.Random(505)
    parts = ['  <rect x="-2" y="-2" width="204" height="204" fill="#82392b"/>']
    for _ in range(10):
        cx, cy = rng.uniform(0, 200), rng.uniform(0, 200)
        rx, ry = rng.uniform(24, 44), rng.uniform(14, 24)
        col = rng.choice(["#6e2e22", "#964635"])
        for wx, wy in wrap_positions(cx, cy, 46):
            parts.append(
                f'  <ellipse cx="{fmt(wx)}" cy="{fmt(wy)}" rx="{fmt(rx)}" ry="{fmt(ry)}" fill="{col}" opacity=".42"/>'
            )
    # Periodic wind-carved sand dune crests
    parts.append('  <g fill="none" stroke-linecap="round">')
    for cy, amp, col, op in [(24, 6, "#c8a878", 0.22), (68, -5, "#5a2219", 0.35), (116, 7, "#c8a878", 0.20), (166, -6, "#5a2219", 0.35)]:
        parts.append(
            f'    <path d="M0 {cy}C50 {cy + amp},150 {cy - amp},200 {cy}" stroke="{col}" stroke-width="1.4" opacity="{op}"/>'
        )
    parts.append("  </g>")
    # Shadowed micro-craters
    for cx, cy, r in [(52, 46, 6.5), (146, 88, 8.0), (88, 146, 5.5), (170, 174, 7.0)]:
        for wx, wy in wrap_positions(cx, cy, 14):
            parts.append(
                f'  <ellipse cx="{fmt(wx)}" cy="{fmt(wy)}" rx="{r}" ry="{fmt(r * .74)}" fill="#5a2319" stroke="#b35e43" stroke-width=".9" opacity=".55"/>'
                f'<path d="M{fmt(wx - r * .6)} {fmt(wy - r * .2)}a{r} {fmt(r * .74)} 0 0 1 {fmt(r * 1.2)} 0" fill="none" stroke="#e6c58d" stroke-width=".7" opacity=".32"/>'
            )
    # Basalt pebbles
    parts.append('  <g fill="#3e1b14" opacity=".42">')
    for _ in range(28):
        parts.append(f'    <circle cx="{fmt(rng.uniform(4, 196))}" cy="{fmt(rng.uniform(4, 196))}" r="{fmt(rng.uniform(.7, 1.5))}"/>')
    parts.append("  </g>")
    return svg_doc("0 0 200 200", "\n".join(parts))


def sea_tile_subnautical() -> str:
    rng = random.Random(606)
    parts = ['  <rect x="-2" y="-2" width="204" height="204" fill="#133d4f"/>']
    for _ in range(10):
        cx, cy = rng.uniform(0, 200), rng.uniform(0, 200)
        rx, ry = rng.uniform(24, 42), rng.uniform(16, 28)
        col = rng.choice(["#0e2e3d", "#1a4f63"])
        for wx, wy in wrap_positions(cx, cy, 44):
            parts.append(
                f'  <ellipse cx="{fmt(wx)}" cy="{fmt(wy)}" rx="{fmt(rx)}" ry="{fmt(ry)}" fill="{col}" opacity=".45"/>'
            )
    # Sunlit caustic network ribbons (wrapped)
    parts.append('  <g fill="none" stroke="#8fc9b9" stroke-linecap="round" opacity=".18">')
    for cy, amp in [(34, 9), (98, -8), (156, 8)]:
        parts.append(f'    <path d="M0 {cy}C50 {cy + amp},150 {cy - amp},200 {cy}" stroke-width="1.3"/>')
    for cx, amp in [(48, 8), (138, -9)]:
        parts.append(f'    <path d="M{cx} 0C{cx + amp} 50,{cx - amp} 150,{cx} 200" stroke-width="1.0"/>')
    parts.append("  </g>")
    # Tiny rising bubble clusters
    parts.append('  <g fill="none" stroke="#8fc9b9" opacity=".38">')
    for cx, cy in [(38, 42), (144, 72), (82, 134), (168, 168)]:
        for wx, wy in wrap_positions(cx, cy, 14):
            parts.append(
                f'    <circle cx="{fmt(wx)}" cy="{fmt(wy)}" r="2.6" stroke-width=".9"/>'
                f'<circle cx="{fmt(wx + 4)}" cy="{fmt(wy - 6)}" r="1.5" stroke-width=".8"/>'
                f'<circle cx="{fmt(wx - 2)}" cy="{fmt(wy - 10)}" r="1.0" stroke-width=".7"/>'
            )
    parts.append("  </g>")
    # Marine snow specks
    parts.append('  <g fill="#f2ece0" opacity=".24">')
    for _ in range(24):
        parts.append(f'    <circle cx="{fmt(rng.uniform(4, 196))}" cy="{fmt(rng.uniform(4, 196))}" r="{fmt(rng.uniform(.5, 1.1))}"/>')
    parts.append("  </g>")
    return svg_doc("0 0 200 200", "\n".join(parts))


# ---------------------------------------------------------------------------
# 2. ORNATE 16-POINT FACETED COMPASS ROSES (160x160)
# ---------------------------------------------------------------------------


def compass_rose(theme: str) -> str:
    cx, cy = 80.0, 80.0
    if theme == "pirate":
        # Keep the Opus-approved antique 16-point parchment compass rose
        ink, light, dark, ring_bg, north, accent = "#3b2a1a", "#f3d98a", "#8f6a24", "#f1e3c0", "#9c3b2b", "#c9a14a"
        parts = [
            f'  <circle cx="80" cy="80" r="70" fill="{ring_bg}" opacity=".94"/>',
            f'  <circle cx="80" cy="80" r="70" fill="none" stroke="{ink}" stroke-width="2.2"/>',
            f'  <circle cx="80" cy="80" r="64" fill="none" stroke="{ink}" stroke-width="1.1"/>',
            f'  <circle cx="80" cy="80" r="56" fill="none" stroke="{accent}" stroke-width="1" opacity=".55"/>',
        ]
    else:
        styles = {
            "moon": {"ink": "#101320", "light": "#eef3fb", "dark": "#556888", "ring_bg": "#1a335e", "bezel": "#c9d1dc", "north": "#7ef2c0", "accent": "#f5d76e"},
            "christmas": {"ink": "#17252c", "light": "#dcecf0", "dark": "#3b697c", "ring_bg": "#132e44", "bezel": "#8cb4be", "north": "#b63c50", "accent": "#f2c86e"},
            "jungle": {"ink": "#26372d", "light": "#eee0be", "dark": "#527d62", "ring_bg": "#f0e3c2", "bezel": "#43866a", "north": "#bd694d", "accent": "#d7ad69"},
            "martian": {"ink": "#292724", "light": "#f1e6d2", "dark": "#8e3e2d", "ring_bg": "#f1e6d2", "bezel": "#c0703f", "north": "#d77b4c", "accent": "#5a9da0"},
            "subnautical": {"ink": "#14222b", "light": "#f2ece0", "dark": "#2e7d80", "ring_bg": "#e4efe9", "bezel": "#c9a24a", "north": "#d9644a", "accent": "#8fc9b9"},
        }[theme]
        ink = styles["ink"]
        light = styles["light"]
        dark = styles["dark"]
        ring_bg = styles["ring_bg"]
        bezel = styles["bezel"]
        north = styles["north"]
        accent = styles["accent"]
        parts = [
            f'  <circle cx="80" cy="80" r="71" fill="{bezel}" stroke="{ink}" stroke-width="2.4"/>',
            f'  <circle cx="80" cy="80" r="61" fill="{ring_bg}" stroke="{ink}" stroke-width="1.8"/>',
        ]
        # Theme dial motif under the rose
        if theme == "moon":
            for sx, sy, sr in [(36, 48, 1.4), (124, 48, 1.4), (36, 112, 1.4), (124, 112, 1.4)]:
                parts.append(f'  <circle cx="{sx}" cy="{sy}" r="{sr}" fill="{accent}"/>')
            parts.append(f'  <circle cx="80" cy="80" r="53" fill="none" stroke="{north}" stroke-width=".9" stroke-dasharray="2 4" opacity=".6"/>')
        elif theme == "christmas":
            parts.append(f'  <circle cx="80" cy="80" r="52" fill="none" stroke="#dcecf0" stroke-width=".9" stroke-dasharray="2 5" opacity=".45"/>')
            parts.append('  <g stroke="#8cb4be" stroke-width="1.1" opacity=".32">')
            for k in range(6):
                a = k * math.pi / 3
                parts.append(f'    <line x1="80" y1="80" x2="{fmt(80 + 50 * math.cos(a))}" y2="{fmt(80 + 50 * math.sin(a))}"/>')
            parts.append("  </g>")
        elif theme == "jungle":
            parts.append('  <g fill="#43866a" stroke="#26372d" stroke-width="1">')
            for k in range(8):
                a = math.radians(k * 45 + 22.5)
                lx, ly = 80 + 66 * math.cos(a), 80 + 66 * math.sin(a)
                parts.append(f'    <circle cx="{fmt(lx)}" cy="{fmt(ly)}" r="2.8" fill="{accent}"/>')
            parts.append("  </g>")
        elif theme == "martian":
            parts.append(f'  <ellipse cx="80" cy="80" rx="54" ry="22" transform="rotate(-24 80 80)" fill="none" stroke="{accent}" stroke-width="1.5" opacity=".7"/>')
            parts.append(f'  <circle cx="122" cy="59" r="3.4" fill="{north}" stroke="{ink}" stroke-width="1"/>')
        elif theme == "subnautical":
            for k in range(8):
                a = math.radians(k * 45)
                rx, ry = 80 + 66 * math.cos(a), 80 + 66 * math.sin(a)
                parts.append(f'  <circle cx="{fmt(rx)}" cy="{fmt(ry)}" r="2.6" fill="#f2ece0" stroke="{ink}" stroke-width="1"/>')

    # Degree ticks
    ticks = []
    tick_r0 = 64.0 if theme == "pirate" else 56.0
    tick_r1 = 70.0 if theme == "pirate" else 61.0
    tick_col = "#eef3fb" if theme == "moon" else ("#dcecf0" if theme == "christmas" else ink)
    for i in range(72):
        a = math.radians(i * 5 - 90)
        r0 = tick_r0
        r1 = tick_r1 if i % 6 == 0 else (tick_r0 + (tick_r1 - tick_r0) * 0.6)
        ticks.append(f"M{fmt(cx + r0 * math.cos(a))} {fmt(cy + r0 * math.sin(a))}L{fmt(cx + r1 * math.cos(a))} {fmt(cy + r1 * math.sin(a))}")
    parts.append(f'  <path d="{"".join(ticks)}" stroke="{tick_col}" stroke-width=".9" opacity=".68"/>')

    def star_point(angle_deg: float, outer_r: float, inner_r: float, half_w_deg: float, l_col: str, d_col: str):
        a0 = math.radians(angle_deg - 90)
        al = math.radians(angle_deg - 90 - half_w_deg)
        ar = math.radians(angle_deg - 90 + half_w_deg)
        tx, ty = cx + outer_r * math.cos(a0), cy + outer_r * math.sin(a0)
        lx, ly = cx + inner_r * math.cos(al), cy + inner_r * math.sin(al)
        rx, ry = cx + inner_r * math.cos(ar), cy + inner_r * math.sin(ar)
        parts.append(
            f'  <polygon points="{fmt(cx)},{fmt(cy)} {fmt(lx)},{fmt(ly)} {fmt(tx)},{fmt(ty)}" fill="{l_col}" stroke="{ink}" stroke-width="1.2" stroke-linejoin="round"/>'
        )
        parts.append(
            f'  <polygon points="{fmt(cx)},{fmt(cy)} {fmt(tx)},{fmt(ty)} {fmt(rx)},{fmt(ry)}" fill="{d_col}" stroke="{ink}" stroke-width="1.2" stroke-linejoin="round"/>'
        )

    outer_c = 65.0 if theme == "pirate" else 58.0
    outer_ic = 50.0 if theme == "pirate" else 44.0
    for k in range(8):
        star_point(22.5 + k * 45.0, 36.0, 11.0, 11.0, accent, dark)
    for k in range(4):
        star_point(45.0 + k * 90.0, outer_ic, 14.0, 16.0, light, dark)
    for k, deg in enumerate((0.0, 90.0, 180.0, 270.0)):
        l_col = north if k == 0 else light
        star_point(deg, outer_c, 16.0, 19.0, l_col, dark)

    parts.append(f'  <circle cx="80" cy="{fmt(80 - outer_c - 3)}" r="3.4" fill="{north}" stroke="{ink}" stroke-width="1.2"/>')
    parts.append(f'  <circle cx="80" cy="80" r="10.5" fill="{ring_bg}" stroke="{ink}" stroke-width="1.6"/>')
    parts.append(f'  <circle cx="80" cy="80" r="6.5" fill="{north}" stroke="{ink}" stroke-width="1.3"/>')
    parts.append('  <circle cx="78.2" cy="78.2" r="1.8" fill="#ffffff" opacity=".65"/>')
    return svg_doc("0 0 160 160", "\n".join(parts))


# ---------------------------------------------------------------------------
# 3. TRUE-SCALE CARTOGRAPHIC ISLAND TERRAIN VIGNETTES
#    (vector-effect="non-scaling-stroke" keeps lines hairline crisp when zoomed)
# ---------------------------------------------------------------------------


def draw_palm(cx: float, cy: float, h: float, lean: float, trunk_col: str, frond_col: str, frond_hi: str, ink: str) -> str:
    tx = cx + lean
    ty = cy - h
    qx = cx + lean * 0.35
    qy = cy - h * 0.55
    s = h / 28.0
    fronds = [
        (-15 * s, -3 * s, -9 * s, -8 * s),
        (-13 * s, 5 * s, -8 * s, 0),
        (15 * s, -3 * s, 9 * s, -8 * s),
        (13 * s, 5 * s, 8 * s, 0),
        (2 * s, -12 * s, 4 * s, -8 * s),
    ]
    out = [
        f'<ellipse cx="{fmt(cx + 1)}" cy="{fmt(cy + 1)}" rx="{fmt(5 * s)}" ry="{fmt(1.8 * s)}" fill="{ink}" opacity=".16"/>',
        f'<path d="M{fmt(cx - 1.3 * s)} {fmt(cy)}Q{fmt(qx)} {fmt(qy)} {fmt(tx)} {fmt(ty)}L{fmt(tx + 1.1 * s)} {fmt(ty)}Q{fmt(qx + 1.8 * s)} {fmt(qy)} {fmt(cx + 1.3 * s)} {fmt(cy)}Z" fill="{trunk_col}" stroke="{ink}" stroke-width=".9" vector-effect="non-scaling-stroke"/>',
    ]
    for dx, dy, cxo, cyo in fronds:
        out.append(
            f'<path d="M{fmt(tx)} {fmt(ty)}Q{fmt(tx + cxo)} {fmt(ty + cyo)} {fmt(tx + dx)} {fmt(ty + dy)}Q{fmt(tx + cxo * .65)} {fmt(ty + cyo * .35)} {fmt(tx)} {fmt(ty)}Z" fill="{frond_col}" stroke="{ink}" stroke-width=".85" vector-effect="non-scaling-stroke"/>'
        )
    out.append(f'<circle cx="{fmt(tx)}" cy="{fmt(ty + .6)}" r="{fmt(1.7 * s)}" fill="{frond_hi}" stroke="{ink}" stroke-width=".8" vector-effect="non-scaling-stroke"/>')
    return "".join(out)


def draw_spruce(cx: float, cy: float, h: float, tree_col: str, snow_col: str, ink: str) -> str:
    w = h * 0.42
    t1 = f"M{fmt(cx)} {fmt(cy - h)}L{fmt(cx - w * .55)} {fmt(cy - h * .55)}L{fmt(cx + w * .55)} {fmt(cy - h * .55)}Z"
    t2 = f"M{fmt(cx)} {fmt(cy - h * .72)}L{fmt(cx - w * .8)} {fmt(cy - h * .28)}L{fmt(cx + w * .8)} {fmt(cy - h * .28)}Z"
    t3 = f"M{fmt(cx)} {fmt(cy - h * .45)}L{fmt(cx - w)} {fmt(cy)}L{fmt(cx + w)} {fmt(cy)}Z"
    sn1 = f"M{fmt(cx)} {fmt(cy - h)}L{fmt(cx - w * .38)} {fmt(cy - h * .68)}Q{fmt(cx)} {fmt(cy - h * .62)} {fmt(cx + w * .38)} {fmt(cy - h * .68)}Z"
    return (
        f'<ellipse cx="{fmt(cx + 2)}" cy="{fmt(cy + 1)}" rx="{fmt(w * .9)}" ry="{fmt(h * .12)}" fill="{ink}" opacity=".18"/>'
        f'<rect x="{fmt(cx - w * .15)}" y="{fmt(cy - h * .1)}" width="{fmt(w * .3)}" height="{fmt(h * .18)}" fill="#5a3b28"/>'
        f'<path d="{t3}" fill="{tree_col}" stroke="{ink}" stroke-width=".9" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        f'<path d="{t2}" fill="{tree_col}" stroke="{ink}" stroke-width=".9" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        f'<path d="{t1}" fill="{tree_col}" stroke="{ink}" stroke-width=".9" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        f'<path d="{sn1}" fill="{snow_col}" opacity=".9"/>'
    )


def draw_peak(cx: float, cy: float, w: float, h: float, lit: str, shade: str, ink: str, hachures: bool = True) -> str:
    lx, rx, tx, ty = cx - w / 2, cx + w / 2, cx - w * 0.05, cy - h
    rx_mid = cx + w * 0.06
    out = [
        f'<polygon points="{fmt(lx)},{fmt(cy)} {fmt(tx)},{fmt(ty)} {fmt(rx_mid)},{fmt(cy)}" fill="{lit}" stroke="{ink}" stroke-width="1" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>',
        f'<polygon points="{fmt(tx)},{fmt(ty)} {fmt(rx)},{fmt(cy)} {fmt(rx_mid)},{fmt(cy)}" fill="{shade}" stroke="{ink}" stroke-width="1" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>',
    ]
    if hachures:
        for t in (0.28, 0.48, 0.68):
            hx = tx + (rx - tx) * t
            hy = ty + (cy - ty) * t
            out.append(
                f'<line x1="{fmt(hx - w * .04)}" y1="{fmt(hy)}" x2="{fmt(hx - w * .12)}" y2="{fmt(hy + h * .1)}" stroke="{ink}" stroke-width=".8" opacity=".45" vector-effect="non-scaling-stroke"/>'
            )
    return "".join(out)


def draw_crag(d_lit: str, d_shade: str, lit: str, shade: str, ink: str) -> str:
    return (
        f'<path d="{d_lit}" fill="{lit}" stroke="{ink}" stroke-width="1" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        f'<path d="{d_shade}" fill="{shade}" stroke="{ink}" stroke-width="1" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
    )


def island_pirate(kind: str) -> str:
    ink, lit, shade, palm_f, palm_hi, trunk = "#4b3621", "#d9c291", "#b09664", "#557d46", "#8ca667", "#6f4f2f"
    if kind == "palm":
        parts = [
            f'  <ellipse cx="120" cy="92" rx="70" ry="34" fill="#c7b77f" opacity=".28"/>',
            f'  <path d="M58 98q32-12 62-4t60 6" fill="none" stroke="{ink}" stroke-width=".9" stroke-dasharray="2 3" opacity=".30" vector-effect="non-scaling-stroke"/>',
            f'  <ellipse cx="144" cy="94" rx="11" ry="5" fill="#5e9995" stroke="{ink}" stroke-width=".9" opacity=".72" vector-effect="non-scaling-stroke"/>',
        ]
        for cx, cy, h, lean in [(82, 80, 24, -4), (98, 92, 20, 3), (76, 108, 18, -3), (128, 72, 22, 4), (156, 88, 25, 5), (164, 106, 18, -3), (120, 118, 20, 2)]:
            parts.append("  " + draw_palm(cx, cy, h, lean, trunk, palm_f, palm_hi, ink))
        return svg_doc("0 0 240 170", "\n".join(parts))
    if kind == "rocky":
        # Compact antique cartographic pen-and-ink jagged mountain range + faceted hachures + cave + palms
        parts = [
            f'  <ellipse cx="130" cy="112" rx="64" ry="15" fill="#b8a172" opacity=".24"/>',
            # Soft translucent mineral wash & shaded right slopes
            '  <polygon points="78,112 94,88 105,97 124,75 142,98 156,84 176,112" fill="#c7b285" opacity=".42"/>',
            '  <polygon points="94,88 105,97 101,112 97,98" fill="#9a7e4f" opacity=".42"/>',
            '  <polygon points="124,75 142,98 139,112 130,104 124,96 128,88" fill="#9a7e4f" opacity=".42"/>',
            '  <polygon points="156,84 176,112 162,112 159,96" fill="#9a7e4f" opacity=".42"/>',
            # Crisp open-base jagged crest & internal ridge spines
            f'  <path d="M78 112L94 88L105 97L124 75L142 98L156 84L176 112" fill="none" stroke="{ink}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>',
            f'  <path d="M124 75L128 88L124 96L130 104M94 88L97 98M156 84L159 96" fill="none" stroke="{ink}" stroke-width="1.05" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>',
            # Fine cartographic diagonal hachures on shaded right slopes
            f'  <path d="M128 82l5 5M131 88l6 6M134 94l6 6M97 93l4 4M99 98l4 4M159 90l5 5M162 96l5 5M165 102l5 5" fill="none" stroke="{ink}" stroke-width=".85" opacity=".55" stroke-linecap="round" vector-effect="non-scaling-stroke"/>',
            # Compact smugglers' cave & coastal boulders
            f'  <path d="M118 112v-8a6 6 0 0 1 12 0v8Z" fill="#3b2a1a" opacity=".82" stroke="{ink}" stroke-width=".9" vector-effect="non-scaling-stroke"/>',
            f'  <ellipse cx="82" cy="118" rx="5" ry="3" fill="{shade}" stroke="{ink}" stroke-width=".85" vector-effect="non-scaling-stroke"/>',
            f'  <ellipse cx="172" cy="118" rx="5" ry="3" fill="{shade}" stroke="{ink}" stroke-width=".85" vector-effect="non-scaling-stroke"/>',
            "  " + draw_palm(68, 118, 19, -4, trunk, palm_f, palm_hi, ink),
            "  " + draw_palm(186, 117, 18, 4, trunk, palm_f, palm_hi, ink),
        ]
        return svg_doc("0 0 260 180", "\n".join(parts))
    parts = [
        f'  <ellipse cx="86" cy="80" rx="46" ry="20" fill="#c7b77f" opacity=".32"/>',
        '  <polygon points="72,82 86,64 96,72 106,60 118,82" fill="#c7b285" opacity=".42"/>',
        '  <polygon points="86,64 96,72 92,82 88,73" fill="#9a7e4f" opacity=".42"/>',
        '  <polygon points="106,60 118,82 109,82 108,71" fill="#9a7e4f" opacity=".42"/>',
        f'  <path d="M72 82L86 64L96 72L106 60L118 82" fill="none" stroke="{ink}" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>',
        f'  <path d="M86 64L88 73M106 60L108 71M88 68l4 4M108 66l4 4M110 72l4 4" fill="none" stroke="{ink}" stroke-width=".85" opacity=".55" stroke-linecap="round" vector-effect="non-scaling-stroke"/>',
        f'  <ellipse cx="102" cy="85" rx="5" ry="3" fill="{shade}" stroke="{ink}" stroke-width=".85" vector-effect="non-scaling-stroke"/>',
        "  " + draw_palm(60, 84, 21, -4, trunk, palm_f, palm_hi, ink),
        "  " + draw_palm(72, 88, 17, 3, trunk, palm_f, palm_hi, ink),
    ]
    return svg_doc("0 0 160 120", "\n".join(parts))


def crater_svg(cx: float, cy: float, rx: float, ry: float, rim: str, floor: str, shadow: str, ink: str, peak: bool = False) -> str:
    out = [
        f'<ellipse cx="{fmt(cx)}" cy="{fmt(cy)}" rx="{fmt(rx)}" ry="{fmt(ry)}" fill="{floor}" stroke="{ink}" stroke-width="1" vector-effect="non-scaling-stroke"/>',
        f'<path d="M{fmt(cx - rx * .84)} {fmt(cy + ry * .15)}a{fmt(rx * .84)} {fmt(ry * .84)} 0 0 1 {fmt(rx * 1.68)} 0a{fmt(rx * .84)} {fmt(ry * .58)} 0 0 0 {fmt(-rx * 1.68)} 0Z" fill="{shadow}" opacity=".68"/>',
        f'<path d="M{fmt(cx - rx * .76)} {fmt(cy + ry * .56)}a{fmt(rx * .86)} {fmt(ry * .86)} 0 0 0 {fmt(rx * 1.52)} 0" fill="none" stroke="{rim}" stroke-width="1.2" opacity=".75" vector-effect="non-scaling-stroke"/>',
    ]
    if peak:
        out.append(f'<path d="M{fmt(cx - rx * .18)} {fmt(cy + ry * .12)}Q{fmt(cx)} {fmt(cy - ry * .26)} {fmt(cx + rx * .18)} {fmt(cy + ry * .12)}Z" fill="{rim}" stroke="{ink}" stroke-width=".8" vector-effect="non-scaling-stroke"/>')
    return "".join(out)


def island_moon(kind: str) -> str:
    ink, rim, floor, shadow = "#182133", "#eef3fb", "#7c869b", "#3e485c"
    if kind == "palm":
        # Tycho-style luminous radial ejecta ray crater
        rays = []
        for deg in (12, 42, 76, 112, 148, 186, 224, 262, 304, 338):
            a = math.radians(deg)
            r1, r2 = 24.0, (78.0 if deg % 2 == 0 else 58.0)
            x1, y1 = 120 + r1 * math.cos(a), 84 + r1 * 0.72 * math.sin(a)
            x2, y2 = 120 + r2 * math.cos(a), 84 + r2 * 0.72 * math.sin(a)
            rays.append(f'<line x1="{fmt(x1)}" y1="{fmt(y1)}" x2="{fmt(x2)}" y2="{fmt(y2)}"/>')
        parts = [
            f'  <g stroke="{rim}" stroke-width="2.2" stroke-linecap="round" opacity=".32" vector-effect="non-scaling-stroke">{"".join(rays)}</g>',
            "  " + crater_svg(120, 84, 34, 24, rim, floor, shadow, ink, peak=True),
            "  " + crater_svg(68, 60, 15, 11, rim, floor, shadow, ink),
            "  " + crater_svg(176, 112, 17, 12, rim, floor, shadow, ink),
            "  " + crater_svg(74, 118, 11, 8, rim, floor, shadow, ink),
        ]
        return svg_doc("0 0 240 170", "\n".join(parts))
    if kind == "rocky":
        # Layered sinuous lunar mare escarpment ridges + crater rims (zero pyramids)
        parts = [
            f'  <path d="M44 126Q86 84 134 96T218 118" fill="none" stroke="{shadow}" stroke-width="6" stroke-linecap="round" opacity=".55" vector-effect="non-scaling-stroke"/>',
            f'  <path d="M44 123Q86 81 134 93T218 115" fill="none" stroke="{rim}" stroke-width="2" stroke-linecap="round" opacity=".8" vector-effect="non-scaling-stroke"/>',
            f'  <path d="M62 96Q108 62 152 72T204 88" fill="none" stroke="{shadow}" stroke-width="5" stroke-linecap="round" opacity=".5" vector-effect="non-scaling-stroke"/>',
            f'  <path d="M62 93Q108 59 152 69T204 85" fill="none" stroke="{rim}" stroke-width="1.8" stroke-linecap="round" opacity=".78" vector-effect="non-scaling-stroke"/>',
            "  " + crater_svg(92, 118, 22, 15, rim, floor, shadow, ink, peak=True),
            "  " + crater_svg(172, 108, 18, 12, rim, floor, shadow, ink),
            "  " + crater_svg(136, 70, 13, 9, rim, floor, shadow, ink),
        ]
        return svg_doc("0 0 260 180", "\n".join(parts))
    parts = [
        "  " + crater_svg(76, 60, 24, 17, rim, floor, shadow, ink, peak=True),
        "  " + crater_svg(112, 78, 12, 9, rim, floor, shadow, ink),
        "  " + crater_svg(48, 76, 10, 7, rim, floor, shadow, ink),
    ]
    return svg_doc("0 0 160 120", "\n".join(parts))


def island_christmas(kind: str) -> str:
    ink, tree, snow, rock_lit, rock_shade = "#17252c", "#2d5649", "#edf6f5", "#4c7282", "#26404d"
    if kind == "palm":
        parts = [
            f'  <ellipse cx="120" cy="96" rx="86" ry="42" fill="#cde1e2" opacity=".35"/>',
        ]
        for cx, cy, h in [(64, 72, 26), (88, 64, 30), (112, 74, 24), (146, 62, 28), (172, 74, 25),
                          (58, 104, 24), (86, 112, 30), (124, 106, 26), (158, 112, 28), (184, 100, 22),
                          (102, 132, 22), (142, 132, 24)]:
            parts.append("  " + draw_spruce(cx, cy, h, tree, snow, ink))
        return svg_doc("0 0 240 170", "\n".join(parts))
    if kind == "rocky":
        # High-contrast dark slate crags topped with crisp snow caps + dark foothill pines
        def snow_crag(cx: float, cy: float, w: float, h: float) -> str:
            lx, rx, tx, ty = cx - w / 2, cx + w / 2, cx, cy - h
            cap_y = cy - h * 0.56
            return (
                draw_peak(cx, cy, w, h, rock_lit, rock_shade, ink, hachures=False)
                + f'<polygon points="{fmt(tx - w * .22)},{fmt(cap_y)} {fmt(tx)},{fmt(ty)} {fmt(tx + w * .22)},{fmt(cap_y)} {fmt(tx + w * .08)},{fmt(cap_y + h * .09)} {fmt(tx - w * .07)},{fmt(cap_y + h * .07)}" fill="{snow}" stroke="{ink}" stroke-width=".9" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
            )

        parts = [
            "  " + snow_crag(96, 118, 64, 48),
            "  " + snow_crag(168, 120, 58, 42),
            "  " + snow_crag(132, 124, 72, 58),
        ]
        for cx, cy, h in [(64, 132, 24), (84, 136, 20), (180, 136, 24), (198, 130, 20), (112, 136, 18), (152, 136, 18)]:
            parts.append("  " + draw_spruce(cx, cy, h, tree, snow, ink))
        return svg_doc("0 0 260 180", "\n".join(parts))
    parts = [
        f'  <ellipse cx="80" cy="74" rx="50" ry="22" fill="#cde1e2" opacity=".38"/>',
    ]
    for cx, cy, h in [(62, 68, 22), (82, 62, 26), (100, 70, 20), (74, 84, 19)]:
        parts.append("  " + draw_spruce(cx, cy, h, tree, snow, ink))
    return svg_doc("0 0 160 120", "\n".join(parts))


def draw_fern_fan(cx: float, cy: float, s: float, frond_col: str, hi_col: str, ink: str) -> str:
    leaves = [
        (-13 * s, -4 * s, -8 * s, -7 * s, frond_col),
        (-9 * s, -11 * s, -6 * s, -9 * s, hi_col),
        (0, -14 * s, 1.5 * s, -9 * s, frond_col),
        (9 * s, -11 * s, 6 * s, -9 * s, hi_col),
        (13 * s, -4 * s, 8 * s, -7 * s, frond_col),
    ]
    out = [
        f'<ellipse cx="{fmt(cx)}" cy="{fmt(cy + 1)}" rx="{fmt(6 * s)}" ry="{fmt(2 * s)}" fill="{ink}" opacity=".14"/>',
    ]
    for dx, dy, cxo, cyo, col in leaves:
        out.append(
            f'<path d="M{fmt(cx)} {fmt(cy)}Q{fmt(cx + cxo)} {fmt(cy + cyo)} {fmt(cx + dx)} {fmt(cy + dy)}Q{fmt(cx + cxo * .4)} {fmt(cy + cyo * .25)} {fmt(cx)} {fmt(cy)}Z" fill="{col}" stroke="{ink}" stroke-width=".85" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        )
    return "".join(out)


def island_jungle(kind: str) -> str:
    ink, frond, hi, trunk = "#26372d", "#4e9268", "#7eb36f", "#7a5a3a"
    if kind == "palm":
        parts = [
            '  <path d="M58 104Q96 86 126 94T184 84" fill="none" stroke="#398b87" stroke-width="3.6" stroke-linecap="round" opacity=".55" vector-effect="non-scaling-stroke"/>',
            # Mossy stepped stone ruin + hanging vine
            f'  <rect x="112" y="74" width="24" height="7" fill="#a89872" stroke="{ink}" stroke-width=".9" vector-effect="non-scaling-stroke"/>',
            f'  <rect x="116" y="67" width="16" height="7" fill="#bfb088" stroke="{ink}" stroke-width=".9" vector-effect="non-scaling-stroke"/>',
            f'  <rect x="120" y="61" width="8" height="6" fill="#d3c49a" stroke="{ink}" stroke-width=".9" vector-effect="non-scaling-stroke"/>',
            f'  <path d="M117 69q8 5 15 3M114 77q9 3 18 1" fill="none" stroke="{frond}" stroke-width="1.2" stroke-linecap="round" vector-effect="non-scaling-stroke"/>',
            # Feathery fern clusters along stream banks & ruin base (zero circular blobs)
            "  " + draw_fern_fan(88, 86, 0.95, frond, hi, ink),
            "  " + draw_fern_fan(156, 112, 1.0, frond, hi, ink),
            "  " + draw_fern_fan(110, 96, 0.85, frond, hi, ink),
        ]
        for cx, cy, h, lean in [(74, 86, 22, -4), (94, 112, 24, 3), (150, 80, 22, 4), (168, 92, 19, 5), (144, 118, 20, -3), (72, 116, 18, -4)]:
            parts.append("  " + draw_palm(cx, cy, h, lean, trunk, frond, hi, ink))
        parts.append('  <g fill="#bd694d"><circle cx="84" cy="81" r="1.8"/><circle cx="159" cy="106" r="1.8"/><circle cx="113" cy="91" r="1.8" fill="#d7ad69"/></g>')
        return svg_doc("0 0 240 170", "\n".join(parts))
    if kind == "rocky":
        parts = [
            "  " + draw_peak(92, 114, 74, 50, "#6f8a62", "#355a44", ink),
            "  " + draw_peak(172, 116, 70, 46, "#6f8a62", "#355a44", ink),
            "  " + draw_peak(132, 122, 86, 64, "#85a16e", "#2d543e", ink),
            # Twin cascading jungle waterfalls
            '  <path d="M126 74q-3 18 0 48M133 78q2 18 0 44" fill="none" stroke="#e4f2ea" stroke-width="2.2" stroke-linecap="round" opacity=".82" vector-effect="non-scaling-stroke"/>',
            '  <ellipse cx="129" cy="124" rx="16" ry="5" fill="#398b87" opacity=".75"/>',
            "  " + draw_palm(64, 130, 24, -4, trunk, "#3c7c57", "#749e66", ink),
            "  " + draw_palm(194, 130, 22, 4, trunk, "#3c7c57", "#749e66", ink),
        ]
        return svg_doc("0 0 260 180", "\n".join(parts))
    parts = [
        '  <path d="M44 74q26-10 48-4t30 4" fill="none" stroke="#398b87" stroke-width="2.8" stroke-linecap="round" opacity=".52" vector-effect="non-scaling-stroke"/>',
        "  " + draw_fern_fan(68, 86, 0.9, frond, hi, ink),
        "  " + draw_fern_fan(92, 66, 0.8, frond, hi, ink),
        "  " + draw_palm(56, 82, 20, -4, trunk, frond, hi, ink),
        "  " + draw_palm(78, 72, 23, 3, trunk, frond, hi, ink),
        "  " + draw_palm(100, 80, 19, 4, trunk, frond, hi, ink),
    ]
    return svg_doc("0 0 160 120", "\n".join(parts))


def draw_mesa(cx: float, cy: float, w: float, h: float, top_c: str, face_c: str, band_c: str, shade_c: str, ink: str) -> str:
    tw = w * 0.56
    return (
        f'<polygon points="{fmt(cx - w / 2)},{fmt(cy)} {fmt(cx - tw / 2)},{fmt(cy - h)} {fmt(cx + tw / 2)},{fmt(cy - h)} {fmt(cx + w / 2)},{fmt(cy)}" fill="{face_c}" stroke="{ink}" stroke-width=".95" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        f'<polygon points="{fmt(cx + tw * .1)},{fmt(cy - h)} {fmt(cx + tw / 2)},{fmt(cy - h)} {fmt(cx + w / 2)},{fmt(cy)} {fmt(cx + w * .18)},{fmt(cy)}" fill="{shade_c}" opacity=".7"/>'
        f'<line x1="{fmt(cx - w * .38)}" y1="{fmt(cy - h * .45)}" x2="{fmt(cx + w * .38)}" y2="{fmt(cy - h * .45)}" stroke="{band_c}" stroke-width="2" opacity=".75" vector-effect="non-scaling-stroke"/>'
        f'<ellipse cx="{fmt(cx)}" cy="{fmt(cy - h)}" rx="{fmt(tw / 2)}" ry="{fmt(h * .16)}" fill="{top_c}" stroke="{ink}" stroke-width=".9" vector-effect="non-scaling-stroke"/>'
    )


def island_martian(kind: str) -> str:
    ink, top_c, face_c, band_c, shade_c = "#292724", "#e6c58d", "#c77447", "#8e3a28", "#762f21"
    if kind == "palm":
        parts = [
            "  " + draw_mesa(86, 88, 48, 24, top_c, face_c, band_c, shade_c, ink),
            "  " + draw_mesa(154, 92, 44, 21, top_c, face_c, band_c, shade_c, ink),
            "  " + draw_mesa(120, 116, 54, 26, top_c, face_c, band_c, shade_c, ink),
            "  " + crater_svg(72, 116, 12, 8, "#e6c58d", "#934332", "#5e251b", ink),
            "  " + crater_svg(168, 118, 11, 7, "#e6c58d", "#934332", "#5e251b", ink),
        ]
        return svg_doc("0 0 240 170", "\n".join(parts))
    if kind == "rocky":
        # Iconic ringed Martian impact caldera with concentric rims (zero pyramids)
        parts = [
            f'  <ellipse cx="130" cy="96" rx="74" ry="44" fill="#b45d3c" opacity=".28"/>',
            "  " + crater_svg(130, 96, 54, 34, "#f1e6d2", "#a84f3b", "#4e1e15", ink, peak=True),
            f'  <ellipse cx="130" cy="96" rx="60" ry="38" fill="none" stroke="#e6c58d" stroke-width="1.3" stroke-dasharray="6 4" opacity=".6" vector-effect="non-scaling-stroke"/>',
            "  " + crater_svg(72, 118, 15, 10, "#e6c58d", "#934332", "#4e1e15", ink),
            "  " + crater_svg(190, 76, 13, 9, "#e6c58d", "#934332", "#4e1e15", ink),
        ]
        return svg_doc("0 0 260 180", "\n".join(parts))
    parts = [
        "  " + draw_mesa(72, 78, 50, 26, top_c, face_c, band_c, shade_c, ink),
        "  " + crater_svg(108, 82, 14, 9, "#e6c58d", "#934332", "#5e251b", ink),
    ]
    return svg_doc("0 0 160 120", "\n".join(parts))


def draw_coral_fan(cx: float, cy: float, h: float, col: str, ink: str) -> str:
    s = h / 24.0
    branches = (
        f"M{fmt(cx)} {fmt(cy)}L{fmt(cx)} {fmt(cy - 18 * s)}"
        f"M{fmt(cx)} {fmt(cy - 6 * s)}Q{fmt(cx - 8 * s)} {fmt(cy - 10 * s)} {fmt(cx - 11 * s)} {fmt(cy - 17 * s)}"
        f"M{fmt(cx)} {fmt(cy - 8 * s)}Q{fmt(cx + 8 * s)} {fmt(cy - 12 * s)} {fmt(cx + 11 * s)} {fmt(cy - 18 * s)}"
        f"M{fmt(cx - 5 * s)} {fmt(cy - 11 * s)}L{fmt(cx - 4 * s)} {fmt(cy - 20 * s)}"
        f"M{fmt(cx + 5 * s)} {fmt(cy - 13 * s)}L{fmt(cx + 4 * s)} {fmt(cy - 21 * s)}"
    )
    return (
        f'<path d="{branches}" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linecap="round" vector-effect="non-scaling-stroke"/>'
        f'<path d="{branches}" fill="none" stroke="{col}" stroke-width="1.4" stroke-linecap="round" vector-effect="non-scaling-stroke"/>'
    )


def draw_kelp(cx: float, cy: float, h: float, col: str, ink: str) -> str:
    return (
        f'<path d="M{fmt(cx)} {fmt(cy)}Q{fmt(cx - 5)} {fmt(cy - h * .35)} {fmt(cx)} {fmt(cy - h * .65)}T{fmt(cx - 2)} {fmt(cy - h)}" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linecap="round" vector-effect="non-scaling-stroke"/>'
        f'<path d="M{fmt(cx)} {fmt(cy)}Q{fmt(cx - 5)} {fmt(cy - h * .35)} {fmt(cx)} {fmt(cy - h * .65)}T{fmt(cx - 2)} {fmt(cy - h)}" fill="none" stroke="{col}" stroke-width="1.4" stroke-linecap="round" vector-effect="non-scaling-stroke"/>'
    )


def island_subnautical(kind: str) -> str:
    ink, coral, brass, kelp, seaglass = "#14222b", "#d9644a", "#c9a24a", "#6f8f3e", "#8fc9b9"
    if kind == "palm":
        # Vivid coral reef garden with branching fans, brain corals, clam with pearl & kelp
        parts = [
            f'  <ellipse cx="120" cy="100" rx="76" ry="32" fill="#8fc9b9" opacity=".28"/>',
            "  " + draw_kelp(58, 112, 30, kelp, ink),
            "  " + draw_kelp(65, 114, 24, "#85a84c", ink),
            "  " + draw_coral_fan(82, 98, 28, coral, ink),
            "  " + draw_coral_fan(164, 96, 26, "#ea8b66", ink),
            "  " + draw_kelp(182, 110, 28, kelp, ink),
            # Ridged brass brain coral
            f'  <path d="M102 98a18 14 0 0 1 36 0Z" fill="{brass}" stroke="{ink}" stroke-width="1" vector-effect="non-scaling-stroke"/>',
            f'  <path d="M108 90q6-3 12 0m-6 4q8-3 16 0" fill="none" stroke="{ink}" stroke-width=".85" vector-effect="non-scaling-stroke"/>',
            # Giant clam with glowing pearl
            f'  <path d="M138 112q10-10 22 0q-11 6-22 0Z" fill="#d8c8a0" stroke="{ink}" stroke-width=".95" vector-effect="non-scaling-stroke"/>',
            f'  <circle cx="149" cy="108" r="3" fill="#f2ece0" stroke="{ink}" stroke-width=".8" vector-effect="non-scaling-stroke"/>',
            # Coral sea star
            f'  <circle cx="94" cy="112" r="4" fill="#d9644a" stroke="{ink}" stroke-width=".8" vector-effect="non-scaling-stroke"/>',
            f'  <g fill="none" stroke="{seaglass}" stroke-width="1" opacity=".85" vector-effect="non-scaling-stroke"><circle cx="116" cy="64" r="2.5"/><circle cx="124" cy="54" r="1.7"/></g>',
        ]
        return svg_doc("0 0 240 170", "\n".join(parts))
    if kind == "rocky":
        # Sculpted underwater natural basalt arch + coral fans + kelp (zero pyramids)
        parts = [
            f'  <ellipse cx="130" cy="122" rx="76" ry="20" fill="#284550" opacity=".28"/>',
            f'  <path d="M68 122Q72 64 130 62Q188 64 192 122H164Q160 88 130 88Q100 88 96 122Z" fill="#4f7b85" stroke="{ink}" stroke-width="1.1" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>',
            f'  <path d="M130 62Q188 64 192 122H164Q160 88 130 88Z" fill="#2e505c" opacity=".65"/>',
            "  " + draw_coral_fan(78, 122, 24, coral, ink),
            "  " + draw_coral_fan(180, 122, 22, "#ea8b66", ink),
            "  " + draw_kelp(104, 122, 26, kelp, ink),
            "  " + draw_kelp(156, 122, 24, kelp, ink),
            f'  <circle cx="130" cy="52" r="2.5" fill="none" stroke="{seaglass}" stroke-width="1" vector-effect="non-scaling-stroke"/>',
        ]
        return svg_doc("0 0 260 180", "\n".join(parts))
    parts = [
        "  " + draw_coral_fan(62, 78, 22, coral, ink),
        f'  <path d="M78 82a13 10 0 0 1 26 0Z" fill="{brass}" stroke="{ink}" stroke-width=".9" vector-effect="non-scaling-stroke"/>',
        "  " + draw_kelp(108, 84, 24, kelp, ink),
    ]
    return svg_doc("0 0 160 120", "\n".join(parts))


# ---------------------------------------------------------------------------
# 4. DETAILED 2.5D MINIATURE PORTS (140x120)
# ---------------------------------------------------------------------------


def ports_pirate(kind: str) -> str:
    ink, stone, stone_d, roof, gold = "#3b2a1a", "#e8d6b3", "#c3aa7f", "#9c3b2b", "#f3d98a"
    if kind == "fort":
        # Imposing crenellated Caribbean masonry fortress with twin bastion towers & bold crimson pennant
        body = f"""  <ellipse cx="70" cy="104" rx="48" ry="8" fill="{ink}" opacity=".25"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <rect x="20" y="38" width="24" height="62" fill="{stone}"/>
    <rect x="96" y="38" width="24" height="62" fill="{stone_d}"/>
    <rect x="42" y="50" width="56" height="50" fill="{stone}"/>
    <path d="M18 38h6v-6h6v6h6v-6h6v6h2v6H18ZM94 38h6v-6h6v6h6v-6h6v6h4v6H94ZM42 50h8v-6h9v6h11v-6h9v6h11v-6h8v6h0v6H42Z" fill="{stone}"/>
    <path d="M44 66h52M44 80h12M84 80h12" stroke-width="1.1" opacity=".5"/>
    <path d="M56 100V74a14 14 0 0 1 28 0v26Z" fill="#6b4423"/>
    <path d="M70 60v40M58 80h24" stroke-width="1.3"/>
    <rect x="28" y="54" width="8" height="13" rx="3" fill="#2c1d11"/>
    <rect x="104" y="54" width="8" height="13" rx="3" fill="#2c1d11"/>
    <line x1="31" y1="32" x2="31" y2="8" stroke-width="2.2"/>
    <polygon points="31,9 60,15 31,22" fill="{roof}"/>
  </g>"""
    else:
        body = f"""  <ellipse cx="70" cy="102" rx="42" ry="7.5" fill="{ink}" opacity=".22"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <rect x="24" y="64" width="44" height="36" fill="{stone}"/>
    <polygon points="20,64 46,44 72,64" fill="{roof}"/>
    <rect x="64" y="56" width="50" height="44" fill="{stone_d}"/>
    <polygon points="60,56 89,34 118,56" fill="{roof}"/>
    <rect x="96" y="32" width="8" height="14" fill="{stone_d}"/>
    <rect x="82" y="74" width="14" height="26" fill="#6b4423"/>
    <rect x="34" y="72" width="11" height="11" fill="{gold}"/>
    <rect x="100" y="70" width="9" height="10" fill="{gold}"/>
    <line x1="89" y1="34" x2="89" y2="16" stroke-width="1.8"/>
    <polygon points="89,17 106,21 89,25" fill="{roof}"/>
  </g>"""
    return svg_doc("0 0 140 120", body)


def ports_moon(kind: str) -> str:
    ink, base, glass, glow, gold = "#101320", "#8f99ab", "#2f7f9b", "#7ef2c0", "#f5d76e"
    if kind == "fort":
        body = f"""  <ellipse cx="70" cy="103" rx="48" ry="8" fill="{ink}" opacity=".35"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <rect x="16" y="72" width="18" height="10" fill="#2f7f9b"/><rect x="106" y="72" width="18" height="10" fill="#2f7f9b"/>
    <path d="M32 94a38 38 0 0 1 76 0Z" fill="{glass}"/>
    <path d="M40 94a30 30 0 0 1 60 0Z" fill="{glow}" opacity=".28" stroke="none"/>
    <path d="M52 94a18 38 0 0 1 36 0M36 78h68M44 64h52" fill="none" stroke="#c9d1dc" stroke-width="1.3"/>
    <rect x="28" y="92" width="84" height="10" rx="3" fill="{base}"/>
    <rect x="61" y="80" width="18" height="22" rx="2" fill="#c9d1dc"/>
    <line x1="70" y1="56" x2="70" y2="28" stroke="#c9d1dc" stroke-width="2"/>
    <circle cx="70" cy="25" r="4" fill="{gold}"/>
  </g>"""
    else:
        body = f"""  <ellipse cx="70" cy="103" rx="42" ry="7.5" fill="{ink}" opacity=".35"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <path d="M36 94a34 32 0 0 1 68 0Z" fill="{glass}"/>
    <path d="M46 94a24 22 0 0 1 48 0Z" fill="{glow}" opacity=".25" stroke="none"/>
    <path d="M56 94a14 32 0 0 1 28 0M41 80h58" fill="none" stroke="#c9d1dc" stroke-width="1.3"/>
    <rect x="32" y="92" width="76" height="10" rx="3" fill="{base}"/>
    <rect x="63" y="82" width="14" height="20" rx="2" fill="#c9d1dc"/>
    <line x1="94" y1="70" x2="94" y2="44" stroke="#c9d1dc" stroke-width="1.8"/>
    <circle cx="94" cy="42" r="3.5" fill="{glow}"/>
  </g>"""
    return svg_doc("0 0 140 120", body)


def ports_christmas(kind: str) -> str:
    ink, wood, snow, glow, berry = "#17252c", "#7a4a2b", "#edf6f5", "#f2c86e", "#b63c50"
    if kind == "fort":
        body = f"""  <ellipse cx="70" cy="103" rx="46" ry="8" fill="#0b1b28" opacity=".32"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <rect x="26" y="56" width="88" height="44" fill="{wood}"/>
    <rect x="90" y="34" width="12" height="26" fill="#5e6b73"/>
    <polygon points="18,60 70,26 122,60 114,66 70,36 26,66" fill="{snow}"/>
    <rect x="62" y="72" width="16" height="28" fill="#492a18"/>
    <circle cx="70" cy="82" r="4.5" fill="#31594d" stroke-width="1.3"/>
    <rect x="35" y="70" width="16" height="16" fill="{glow}"/>
    <rect x="89" y="70" width="16" height="16" fill="{glow}"/>
    <path d="M43 70v16M35 78h16M97 70v16M89 78h16" stroke-width="1.2"/>
    <line x1="70" y1="26" x2="70" y2="10" stroke-width="1.8"/>
    <polygon points="70,11 88,15 70,19" fill="{berry}"/>
  </g>"""
    else:
        body = f"""  <ellipse cx="70" cy="103" rx="38" ry="7" fill="#0b1b28" opacity=".30"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <rect x="36" y="62" width="68" height="38" fill="{wood}"/>
    <rect x="82" y="38" width="10" height="20" fill="#5e6b73"/>
    <polygon points="28,65 70,34 112,65 104,70 70,43 36,70" fill="{snow}"/>
    <rect x="62" y="76" width="15" height="24" fill="#492a18"/>
    <rect x="43" y="74" width="12" height="12" fill="{glow}"/>
    <rect x="85" y="74" width="12" height="12" fill="{glow}"/>
  </g>"""
    return svg_doc("0 0 140 120", body)


def ports_jungle(kind: str) -> str:
    ink, stone, moss, thatch, terra = "#26372d", "#c6b793", "#43866a", "#d7ad69", "#bd694d"
    if kind == "fort":
        # Crenellated stone jungle temple fortress with masonry courses, vines & torches
        body = f"""  <ellipse cx="70" cy="104" rx="48" ry="8" fill="{ink}" opacity=".28"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <rect x="22" y="50" width="96" height="50" fill="{stone}"/>
    <path d="M20 50h9v-7h9v7h11v-7h9v7h11v-7h9v7h11v-7h9v7h12v6H20Z" fill="#d5c6a3"/>
    <rect x="44" y="30" width="52" height="20" fill="#d5c6a3"/>
    <path d="M42 30h8v-5h8v5h8v-5h8v5h8v-5h8v5h8v5H42Z" fill="#e2d5b5"/>
    <path d="M24 68h92M24 84h26M90 84h26" stroke-width="1.1" opacity=".45"/>
    <path d="M56 100V72a14 14 0 0 1 28 0v28Z" fill="#2c3e33"/>
    <circle cx="42" cy="70" r="4" fill="#d7ad69"/><circle cx="98" cy="70" r="4" fill="#d7ad69"/>
    <path d="M28 52q10 14 6 28M104 52q-10 14-6 26M52 34q8 8 6 16" fill="none" stroke="{moss}" stroke-width="3.2"/>
    <line x1="70" y1="25" x2="70" y2="8" stroke-width="2"/>
    <polygon points="70,9 94,14 70,20" fill="{terra}"/>
  </g>"""
    else:
        # Characterful bamboo stilt hut with shuttered windows, ladder & leaning mini palm
        body = f"""  <ellipse cx="70" cy="104" rx="44" ry="7.5" fill="{ink}" opacity=".25"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <path d="M36 82v20M52 82v20M78 82v20M94 82v20" stroke="#7a5a3a" stroke-width="3.2"/>
    <path d="M58 84l-6 18M68 84l-6 18M55 90h10M53 96h10" stroke="#7a5a3a" stroke-width="1.8"/>
    <rect x="30" y="58" width="68" height="26" fill="#eee0be"/>
    <polygon points="22,60 64,28 106,60" fill="{thatch}"/>
    <rect x="37" y="66" width="12" height="11" fill="#7a5a3a"/>
    <rect x="78" y="66" width="12" height="11" fill="#d7ad69"/>
    <rect x="58" y="68" width="12" height="16" fill="#4f3923"/>
    <path d="M108 102q6-24 2-46" fill="none" stroke="#7a5a3a" stroke-width="3.2"/>
    <path d="M110 56q-14-4-18 6q10-2 18-6ZM110 56q14-4 18 6q-10-2-18-6ZM110 56q4-14 14-12q-6 8-14 12Z" fill="{moss}" stroke-width="1.5"/>
    <line x1="64" y1="28" x2="64" y2="12" stroke-width="1.8"/>
    <polygon points="64,13 82,17 64,21" fill="{terra}"/>
  </g>"""
    return svg_doc("0 0 140 120", body)


def ports_martian(kind: str) -> str:
    ink, copper, glass, burnt, frost, ochre = "#292724", "#c0703f", "#5a9da0", "#d77b4c", "#f1e6d2", "#e6c58d"
    if kind == "fort":
        # Bold tall pressurized geodesic glass dome with glowing interior, ribs & copper base
        body = f"""  <ellipse cx="70" cy="104" rx="48" ry="8" fill="#3a1711" opacity=".35"/>
  <g stroke="{ink}" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
    <path d="M26 94a44 46 0 0 1 88 0Z" fill="{glass}"/>
    <path d="M38 94a32 34 0 0 1 64 0Z" fill="#8fd4d6" opacity=".38" stroke="none"/>
    <path d="M48 94a22 46 0 0 1 44 0M30 76h80M42 60h56" fill="none" stroke="{frost}" stroke-width="1.6"/>
    <rect x="22" y="91" width="96" height="12" rx="4" fill="{copper}"/>
    <rect x="58" y="78" width="24" height="25" rx="3" fill="{frost}"/>
    <rect x="64" y="83" width="12" height="12" rx="2" fill="{ochre}"/>
    <rect x="14" y="82" width="14" height="18" rx="3" fill="{ochre}"/>
    <line x1="70" y1="48" x2="70" y2="16" stroke="{frost}" stroke-width="2.2"/>
    <polygon points="70,17 94,23 70,29" fill="{burnt}"/>
  </g>"""
    else:
        # Distinct twin pressurized domes linked by corridor tunnel + parabolic dish antenna
        body = f"""  <ellipse cx="70" cy="104" rx="46" ry="7.5" fill="#3a1711" opacity=".32"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <rect x="54" y="84" width="30" height="12" fill="{frost}"/>
    <path d="M22 94a22 22 0 0 1 44 0Z" fill="{glass}"/>
    <path d="M74 94a22 22 0 0 1 44 0Z" fill="{copper}"/>
    <path d="M34 94a10 22 0 0 1 20 0M26 82h36" fill="none" stroke="{frost}" stroke-width="1.3"/>
    <rect x="18" y="92" width="52" height="10" rx="3" fill="{ochre}"/>
    <rect x="70" y="92" width="52" height="10" rx="3" fill="{ochre}"/>
    <circle cx="96" cy="83" r="6" fill="{ochre}"/>
    <line x1="96" y1="72" x2="96" y2="50" stroke="{frost}" stroke-width="1.8"/>
    <path d="M88 46q8 9 16 0" fill="none" stroke="{frost}" stroke-width="2.4"/>
    <line x1="44" y1="72" x2="44" y2="48" stroke="{frost}" stroke-width="1.8"/>
    <polygon points="44,49 62,53 44,58" fill="{burnt}"/>
  </g>"""
    return svg_doc("0 0 140 120", body)


def ports_subnautical(kind: str) -> str:
    ink, brass, glass, coral, glow, kelp = "#14222b", "#c9a24a", "#2e7d80", "#d9644a", "#f2c86e", "#6f8f3e"
    if kind == "fort":
        # Bold riveted brass habitat dome with glowing amber portholes, bolted hatch & marker buoy
        body = f"""  <defs><radialGradient id="sbDome" cx=".38" cy=".3" r=".75"><stop offset="0" stop-color="#f2d68a"/><stop offset=".6" stop-color="{brass}"/><stop offset="1" stop-color="#7c5e24"/></radialGradient></defs>
  <ellipse cx="70" cy="104" rx="48" ry="8" fill="#091a24" opacity=".4"/>
  <g stroke="{ink}" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
    <path d="M24 98q-5-14 0-26M116 98q5-14 0-24" fill="none" stroke="{kelp}" stroke-width="3.2"/>
    <rect x="18" y="82" width="16" height="18" rx="4" fill="#8b6e2f"/>
    <rect x="106" y="82" width="16" height="18" rx="4" fill="#8b6e2f"/>
    <path d="M28 94a42 44 0 0 1 84 0Z" fill="url(#sbDome)"/>
    <circle cx="48" cy="76" r="7.5" fill="{glow}"/><circle cx="70" cy="68" r="8.5" fill="{glow}"/><circle cx="92" cy="76" r="7.5" fill="{glow}"/>
    <rect x="61" y="82" width="18" height="20" rx="4" fill="#8b6e2f"/>
    <rect x="26" y="92" width="88" height="10" rx="3" fill="#7c5e24"/>
    <line x1="70" y1="50" x2="70" y2="20" stroke-width="2.2"/>
    <circle cx="70" cy="18" r="6" fill="{coral}"/>
  </g>"""
    else:
        # Twin sunken stone/brass bunkers with glowing portholes, kelp & coral fans
        body = f"""  <ellipse cx="70" cy="104" rx="44" ry="7.5" fill="#091a24" opacity=".38"/>
  <g stroke="{ink}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <path d="M24 100q-4-16 1-28M116 100q4-16-1-28" fill="none" stroke="{kelp}" stroke-width="3"/>
    <rect x="26" y="64" width="38" height="36" rx="4" fill="#789296"/>
    <rect x="64" y="54" width="50" height="46" rx="5" fill="#8fa8ab"/>
    <path d="M24 64h42l-4-10H28Z" fill="#b4c4c4"/>
    <path d="M62 54h54l-5-11H67Z" fill="#b4c4c4"/>
    <circle cx="45" cy="80" r="8" fill="{brass}"/><circle cx="45" cy="80" r="5" fill="{glow}"/>
    <circle cx="89" cy="72" r="9" fill="{brass}"/><circle cx="89" cy="72" r="5.8" fill="{glow}"/>
    <path d="M81 100V85a8 8 0 0 1 16 0v15Z" fill="#2c4a5a"/>
    <path d="M36 98l-6-10M36 98l6-10" stroke="{coral}" stroke-width="2.6"/>
    <line x1="89" y1="43" x2="89" y2="20" stroke-width="1.8"/>
    <polygon points="89,21 108,26 89,31" fill="{coral}"/>
  </g>"""
    return svg_doc("0 0 140 120", body)


# ---------------------------------------------------------------------------
# 5. VEHICLES, BALLOONS & PIRATE SEA DECORATIONS
# ---------------------------------------------------------------------------


def ship_svg(theme: str) -> str:
    if theme == "pirate":
        # Bold token-scale pirate sloop: heavy oak hull, full billowed parchment sails & crimson pennant
        body = """  <ellipse cx="60" cy="96" rx="44" ry="6" fill="#2f6b6b" opacity=".32"/>
  <path d="M8 96q16-6 32 0t32 0t36 0" fill="none" stroke="#2f6b6b" stroke-width="2.6" stroke-linecap="round" opacity=".78"/>
  <g stroke="#2c1d11" stroke-linejoin="round" stroke-linecap="round">
    <path d="M98 70L112 60" stroke-width="2.8"/>
    <path d="M53 74V14" stroke-width="3.8"/>
    <path d="M56 18C78 24 88 44 84 66H56Z" fill="#f4e6c6" stroke-width="3.2"/>
    <path d="M50 23C30 30 22 47 25 66H50Z" fill="#e6d2a8" stroke-width="3.2"/>
    <path d="M62 34q8 10 6 20M44 36q-7 10-5 18" fill="none" stroke-width="1.5" opacity=".45"/>
    <path d="M54 10L80 15L74 20L80 25L54 24Z" fill="#9c3b2b" stroke-width="2.4"/>
    <path d="M12 72H104L112 64L105 84L92 96H28L16 86Z" fill="#8a5a2b" stroke-width="3.4"/>
    <path d="M22 83H98L92 93H29Z" fill="#5e381c" stroke-width="2"/>
    <path d="M20 75H98" fill="none" stroke="#c9a14a" stroke-width="2.4"/>
    <circle cx="40" cy="79" r="3" fill="#2c1d11" stroke="#c9a14a" stroke-width="1.4"/>
    <circle cx="58" cy="79" r="3" fill="#2c1d11" stroke="#c9a14a" stroke-width="1.4"/>
    <circle cx="76" cy="79" r="3" fill="#2c1d11" stroke="#c9a14a" stroke-width="1.4"/>
  </g>"""
        return svg_doc("0 0 120 120", body)

    if theme == "moon":
        # Gold-foil lunar lander with glowing aurora thruster flame, struts & dish
        body = """  <defs><radialGradient id="mlFlame" cx=".5" cy=".2" r=".7"><stop offset="0" stop-color="#fff"/><stop offset=".5" stop-color="#7ef2c0"/><stop offset="1" stop-color="#7ef2c0" stop-opacity="0"/></radialGradient></defs>
  <ellipse cx="60" cy="99" rx="34" ry="6" fill="#0b1026" opacity=".45"/>
  <polygon points="50,82 60,103 70,82" fill="url(#mlFlame)"/>
  <g stroke="#101320" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
    <path d="M38 78 22 96M82 78 98 96M60 80v16" stroke="#c9d1dc" stroke-width="3.2"/>
    <path d="M18 96h10M92 96h10M55 96h10" stroke="#f5d76e" stroke-width="3.2"/>
    <polygon points="34,64 42,78 78,78 86,64" fill="#f5d76e"/>
    <path d="M40 64 47 35h26l7 29Z" fill="#eef3fb"/>
    <rect x="49" y="42" width="22" height="12" rx="3" fill="#2f7f9b"/>
    <path d="M53 46h6" stroke="#7ef2c0" stroke-width="2"/>
    <line x1="76" y1="35" x2="82" y2="20" stroke="#c9d1dc"/>
    <path d="M76 17q6 7 12 0" fill="none" stroke="#f5d76e" stroke-width="2.4"/>
  </g>"""
        return svg_doc("0 0 120 120", body)

    if theme == "christmas":
        # Stout winter cutter with bold festive red-and-white split candy-cane sails & glowing bow lantern
        body = """  <defs>
    <clipPath id="cLeftSail"><path d="M54 24C32 34 22 50 24 68H54Z"/></clipPath>
    <clipPath id="cRightSail"><path d="M62 24C84 34 94 50 92 68H62Z"/></clipPath>
  </defs>
  <ellipse cx="60" cy="96" rx="42" ry="6" fill="#091926" opacity=".36"/>
  <path d="M12 97q16-5 32 0t32 0t32 0" fill="none" stroke="#e7f5f2" stroke-width="2.4" stroke-linecap="round" opacity=".82"/>
  <circle cx="99" cy="70" r="8.5" fill="#f2c86e" opacity=".32"/>
  <g stroke="#17252c" stroke-linejoin="round" stroke-linecap="round">
    <path d="M58 74V14" stroke="#17252c" stroke-width="4.2"/>
    <path d="M58 74V16" stroke="#edf6f5" stroke-width="1.8"/>
    <path d="M54 24C32 34 22 50 24 68H54Z" fill="#edf6f5" stroke-width="2.6"/>
    <path d="M20 42l38 14v10l-38-14Z" fill="#b63c50" clip-path="url(#cLeftSail)" stroke="none"/>
    <path d="M54 24C32 34 22 50 24 68H54Z" fill="none" stroke-width="2.6"/>
    <path d="M62 24C84 34 94 50 92 68H62Z" fill="#b63c50" stroke-width="2.6"/>
    <path d="M58 40l38 14v10l-38-14Z" fill="#edf6f5" clip-path="url(#cRightSail)" stroke="none"/>
    <path d="M62 24C84 34 94 50 92 68H62Z" fill="none" stroke-width="2.6"/>
    <path d="M24 69H92" stroke="#f2c86e" stroke-width="3.2"/>
    <polygon points="58,14 80,19 58,24" fill="#b63c50" stroke-width="2.2"/>
    <path d="M16 74H104L92 92Q60 102 28 92Z" fill="#8b593f" stroke-width="3.0"/>
    <path d="M23 84H97L90 92Q60 100 30 92Z" fill="#5e3824" stroke-width="1.6"/>
    <path d="M17 74H103L100 79H20Z" fill="#edf6f5" stroke-width="1.8"/>
    <path d="M24 81H96" stroke="#f2c86e" stroke-width="2.2"/>
    <circle cx="99" cy="70" r="4.5" fill="#f2c86e" stroke-width="2"/>
  </g>"""
        return svg_doc("0 0 120 120", body)

    if theme == "jungle":
        # Carved outrigger dugout canoe with lashed bamboo float, leaf-green sail & paddles
        body = """  <path d="M14 96q16-5 32 0t32 0t28 0" fill="none" stroke="#62b3a0" stroke-width="2.4" stroke-linecap="round" opacity=".75"/>
  <g stroke="#26372d" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <line x1="60" y1="76" x2="60" y2="18" stroke="#7a5a3a" stroke-width="2.6"/>
    <path d="M60 22q26 12 20 44H60Z" fill="#43866a"/>
    <path d="M62 38l14-4M62 50l16-3" stroke="#8ca878" stroke-width="1.5"/>
    <polygon points="60,18 76,22 60,26" fill="#bd694d"/>
    <path d="M16 74q44 8 88 0l-14 14H30Z" fill="#7a5a3a"/>
    <path d="M36 86l-6 12M78 86l-6 12" stroke="#d7ad69" stroke-width="2.6"/>
    <rect x="28" y="92" width="60" height="6" rx="3" fill="#d7ad69"/>
  </g>"""
        return svg_doc("0 0 120 120", body)

    if theme == "martian":
        # Martian desert sand-skiff with copper runners, ochre cockpit & swept teal sail
        body = """  <path d="M14 98q16-4 32 0t28 0" fill="none" stroke="#e6c58d" stroke-width="2.2" stroke-linecap="round" opacity=".6"/>
  <g stroke="#292724" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
    <path d="M22 94h76q8 0 12-6" fill="none" stroke="#c0703f" stroke-width="3.2"/>
    <line x1="42" y1="82" x2="36" y2="94" stroke-width="2.4"/><line x1="78" y1="82" x2="84" y2="94" stroke-width="2.4"/>
    <line x1="56" y1="70" x2="56" y2="18" stroke="#f1e6d2" stroke-width="2.6"/>
    <path d="M56 22q28 10 22 44H56Z" fill="#5a9da0"/>
    <polygon points="56,18 74,22 56,26" fill="#d77b4c"/>
    <path d="M24 70h70l-10 14H34Z" fill="#e6c58d"/>
    <circle cx="52" cy="70" r="6" fill="#f1e6d2"/>
  </g>"""
        return svg_doc("0 0 120 120", body)

    # subnautical: glossy radial-gradient brass Nautilus submersible with bubbles & keel
    body = """  <defs><radialGradient id="subHull" cx=".38" cy=".3" r=".75"><stop offset="0" stop-color="#f4dc9a"/><stop offset=".6" stop-color="#c9a24a"/><stop offset="1" stop-color="#7a5a22"/></radialGradient></defs>
  <ellipse cx="60" cy="95" rx="38" ry="6" fill="#091a24" opacity=".45"/>
  <g stroke="#14222b" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
    <polygon points="20,68 9,56 9,80" fill="#d9644a"/>
    <rect x="46" y="42" width="22" height="14" rx="4" fill="#c9a24a"/>
    <path d="M62 42v-9h9" fill="none" stroke="#c9a24a" stroke-width="3"/>
    <ellipse cx="60" cy="68" rx="38" ry="18" fill="url(#subHull)"/>
    <path d="M32 82l12 7h32l8-7" fill="#7a5a22"/>
    <circle cx="44" cy="66" r="6" fill="#f2c86e"/><circle cx="62" cy="66" r="6" fill="#f2c86e"/><circle cx="84" cy="66" r="7.5" fill="#8fc9b9"/>
  </g>
  <g fill="none" stroke="#8fc9b9" stroke-width="1.4"><circle cx="14" cy="48" r="2.8"/><circle cx="19" cy="38" r="1.8"/></g>"""
    return svg_doc("0 0 120 120", body)


def balloon_svg(theme: str) -> str:
    if theme == "pirate":
        # Keep the Opus-approved parchment-striped pirate balloon
        body = """  <g stroke="#3b2a1a" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
    <path d="M50 14c-24 0-36 18-36 38 0 22 18 34 22 44h28c4-10 22-22 22-44 0-20-12-38-36-38Z" fill="#9c3b2b"/>
    <path d="M50 14c-12 0-18 18-18 38 0 22 8 34 10 44h16c2-10 10-22 10-44 0-20-6-38-18-38Z" fill="#f3d98a"/>
    <path d="M50 14c-5 0-8 18-8 38 0 22 3 34 4 44h8c1-10 4-22 4-44 0-20-3-38-8-38Z" fill="#dcc28e"/>
    <line x1="38" y1="96" x2="42" y2="112" stroke-width="1.5"/>
    <line x1="62" y1="96" x2="58" y2="112" stroke-width="1.5"/>
    <rect x="39" y="112" width="22" height="15" rx="3" fill="#6b4423"/>
    <line x1="39" y1="117" x2="61" y2="117" stroke-width="1.3"/>
  </g>"""
        return svg_doc("0 0 100 140", body)

    if theme == "moon":
        # Luminous golden 5-point star hot-air balloon carrying a silver-and-mint lunar pod
        body = """  <defs>
    <radialGradient id="mStarEnv" cx=".38" cy=".32" r=".8"><stop offset="0" stop-color="#fffbe8"/><stop offset=".38" stop-color="#f5d76e"/><stop offset="1" stop-color="#b8962f"/></radialGradient>
    <radialGradient id="mStarHalo" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#f5d76e" stop-opacity=".45"/><stop offset="1" stop-color="#f5d76e" stop-opacity="0"/></radialGradient>
    <linearGradient id="mPod" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eef3fb"/><stop offset="1" stop-color="#8f99ab"/></linearGradient>
  </defs>
  <circle cx="50" cy="52" r="46" fill="url(#mStarHalo)"/>
  <g stroke="#101320" stroke-linejoin="round" stroke-linecap="round">
    <path d="M29 81L41 112M71 81L59 112M50 78V112" fill="none" stroke="#c9d1dc" stroke-width="2.1"/>
    <path d="M29 81L41 112M71 81L59 112M50 78V112" fill="none" stroke="#101320" stroke-width="1"/>
    <path d="M50 8Q64 28 90 36Q73 57 74 84Q50 75 26 84Q27 57 10 36Q36 28 50 8Z" fill="url(#mStarEnv)" stroke-width="2.8"/>
    <path d="M50 26Q58 40 70 44Q61 55 62 69Q50 63 38 69Q39 55 30 44Q42 40 50 26Z" fill="none" stroke="#b8962f" stroke-width="1.5" opacity=".75"/>
    <path d="M38 30Q44 22 50 20" fill="none" stroke="#fffbe8" stroke-width="2.6" opacity=".9"/>
    <rect x="42" y="79" width="16" height="5" rx="2" fill="#2f7f9b" stroke-width="1.6"/>
    <path d="M37 112H63L60 127Q50 131 40 127Z" fill="url(#mPod)" stroke-width="2.4"/>
    <path d="M43 116H57" fill="none" stroke="#2f7f9b" stroke-width="2.6"/>
    <circle cx="50" cy="122" r="2" fill="#7ef2c0" stroke="none"/>
    <path d="M40 126Q50 129 60 126" fill="none" stroke="#f5d76e" stroke-width="1.4"/>
  </g>
  <path d="M86 12Q87 15.8 90.8 16.8Q87 17.8 86 21.6Q85 17.8 81.2 16.8Q85 15.8 86 12Z" fill="#eef3fb" opacity=".9"/>
  <path d="M13 24Q13.8 26.8 16.6 27.6Q13.8 28.4 13 31.2Q12.2 28.4 9.4 27.6Q12.2 26.8 13 24Z" fill="#7ef2c0" opacity=".85"/>
  <path d="M88 92Q88.7 94.3 91 95Q88.7 95.7 88 98Q87.3 95.7 85 95Q87.3 94.3 88 92Z" fill="#eef3fb" opacity=".78"/>"""
        return svg_doc("0 0 100 140", body)

    if theme == "christmas":
        # Festive cranberry ornament-bauble balloon with golden star band & brass crown
        body = """  <g stroke="#17252c" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
    <rect x="40" y="10" width="16" height="9" rx="2" fill="#f2c86e"/>
    <circle cx="48" cy="54" r="34" fill="#b63c50"/>
    <path d="M15 48h66v12H15Z" fill="#31594d"/>
    <polygon points="48,38 51,48 61,48 53,54 56,64 48,58 40,64 43,54 35,48 45,48" fill="#f2c86e"/>
    <path d="M28 36q6-10 14-12" fill="none" stroke="#edf6f5" stroke-width="2.5" opacity=".7"/>
    <line x1="36" y1="86" x2="40" y2="106" stroke-width="1.5"/><line x1="60" y1="86" x2="56" y2="106" stroke-width="1.5"/>
    <rect x="37" y="106" width="22" height="15" rx="3" fill="#7a4a2b"/>
  </g>"""
        return svg_doc("0 0 96 134", body)

    if theme == "jungle":
        # Gourd/leaf-shaped rainforest balloon with botanical leaf veins & bamboo basket
        body = """  <g stroke="#26372d" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
    <path d="M48 12c-20 4-32 22-30 40 2 18 16 28 20 40h20c4-12 18-22 20-40 2-18-10-36-30-40Z" fill="#43866a"/>
    <path d="M48 14v76M48 34l-18-8M48 50l-22-8M48 34l18-8M48 50l22-8" fill="none" stroke="#d7ad69" stroke-width="1.8"/>
    <path d="M36 92h24v6H36Z" fill="#bd694d"/>
    <line x1="38" y1="98" x2="41" y2="110" stroke-width="1.5"/><line x1="58" y1="98" x2="55" y2="110" stroke-width="1.5"/>
    <rect x="37" y="110" width="22" height="14" rx="3" fill="#7a5a3a"/>
  </g>"""
        return svg_doc("0 0 96 134", body)

    if theme == "martian":
        # Martian balloon with ringed planet emblem on a teal equatorial band
        body = """  <g stroke="#292724" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
    <path d="M48 14c-22 0-34 17-34 37 0 21 17 32 21 42h26c4-10 21-21 21-42 0-20-12-37-34-37Z" fill="#d77b4c"/>
    <path d="M16 44h64v14H16Z" fill="#5a9da0"/>
    <circle cx="48" cy="51" r="9" fill="#e6c58d"/>
    <ellipse cx="48" cy="51" rx="18" ry="5" transform="rotate(-18 48 51)" fill="none" stroke="#f1e6d2" stroke-width="2"/>
    <line x1="37" y1="93" x2="41" y2="110" stroke-width="1.5"/><line x1="59" y1="93" x2="55" y2="110" stroke-width="1.5"/>
    <rect x="37" y="110" width="22" height="14" rx="3" fill="#c0703f"/>
  </g>"""
        return svg_doc("0 0 96 134", body)

    # subnautical: translucent sea-glass bathysphere bubble craft with brass meridian rings
    body = """  <defs><radialGradient id="sbGlass" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#f2ece0" stop-opacity=".9"/><stop offset=".5" stop-color="#8fc9b9" stop-opacity=".75"/><stop offset="1" stop-color="#2e7d80" stop-opacity=".9"/></radialGradient></defs>
  <g stroke="#14222b" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
    <circle cx="48" cy="52" r="33" fill="url(#sbGlass)"/>
    <ellipse cx="48" cy="52" rx="14" ry="33" fill="none" stroke="#c9a24a" stroke-width="2.2"/>
    <line x1="15" y1="52" x2="81" y2="52" stroke="#c9a24a" stroke-width="2.4"/>
    <path d="M30 34q6-9 14-11" fill="none" stroke="#ffffff" stroke-width="2.4" opacity=".75"/>
    <line x1="38" y1="84" x2="41" y2="106" stroke="#c9a24a" stroke-width="1.8"/><line x1="58" y1="84" x2="55" y2="106" stroke="#c9a24a" stroke-width="1.8"/>
    <rect x="36" y="106" width="24" height="16" rx="4" fill="#c9a24a"/>
    <circle cx="48" cy="114" r="3.5" fill="#f2c86e"/>
  </g>"""
    return svg_doc("0 0 96 134", body)


def pirate_decos():
    monster = """  <g fill="none" stroke="#2f6b6b" stroke-linecap="round" stroke-linejoin="round">
    <path d="M18 62q14-18 28-4t28-6t28-4t28 8" stroke-width="4.2" opacity=".82"/>
    <path d="M36 56l4-10 6 9M68 48l4-11 6 9M102 46l4-10 6 9" fill="#2f6b6b" stroke-width="1.4"/>
    <path d="M126 52q12-12 18-4l-4 10Z" fill="#2f6b6b" stroke-width="1.6"/>
    <path d="M10 68q16-6 32 0t32 0t32 0t32 0" stroke-width="1.4" opacity=".65"/>
  </g>"""
    sketch = """  <g fill="none" stroke="#4b3621" stroke-linecap="round" stroke-linejoin="round">
    <path d="M24 80h72l-10 16H34Z" fill="#c3aa7f" stroke-width="1.8"/>
    <line x1="46" y1="80" x2="46" y2="28" stroke-width="2"/>
    <line x1="72" y1="80" x2="72" y2="22" stroke-width="2"/>
    <path d="M46 34q20 12 16 36H46ZM72 28q24 14 18 42H72Z" fill="#f1e3c0" stroke-width="1.5"/>
    <polygon points="72,22 86,25 72,29" fill="#9c3b2b" stroke-width="1.2"/>
    <path d="M14 98q16-4 32 0t32 0t32 0" stroke="#2f6b6b" stroke-width="1.4" opacity=".7"/>
  </g>"""
    return (
        svg_doc("0 0 160 90", monster),
        svg_doc("0 0 120 110", sketch),
    )


def _pirate_party_walk() -> str:
    ink = "#3b2a1a"
    defs = f"""  <defs>
    <linearGradient id="pCoat" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b54330"/><stop offset="1" stop-color="#7c281b"/></linearGradient>
    <linearGradient id="pVest" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3c7d7c"/><stop offset="1" stop-color="#224f4f"/></linearGradient>
    <radialGradient id="pLantern" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#f8e39a" stop-opacity=".95"/><stop offset=".5" stop-color="#f3d98a" stop-opacity=".45"/><stop offset="1" stop-color="#f3d98a" stop-opacity="0"/></radialGradient>
    <g id="pirateCrewBody" stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">
      <!-- Rear sailor (x~34) -->
      <rect x="25" y="54" width="16" height="26" rx="4" fill="#e8d6b3" stroke-width="2"/>
      <path d="M26 61h14M26 67h14M26 73h14" stroke="#2f6b6b" stroke-width="2"/>
      <circle cx="33" cy="43" r="10.5" fill="#e5be96" stroke-width="2"/>
      <path d="M23 41q10-12 20 0Z" fill="#2f6b6b" stroke-width="1.8"/>
      <circle cx="36" cy="43" r="1.2" fill="{ink}" stroke="none"/>
      <!-- Middle navigator (x~54) -->
      <rect x="44" y="50" width="18" height="30" rx="4" fill="url(#pVest)" stroke-width="2.1"/>
      <rect x="46" y="64" width="14" height="4" fill="#6b4423" stroke-width="1.4"/>
      <circle cx="53" cy="39" r="11.5" fill="#edc9a3" stroke-width="2"/>
      <path d="M41 36q12-12 24 0l4 5-6 1-2-4Z" fill="#9c3b2b" stroke-width="1.8"/>
      <circle cx="56" cy="39" r="1.3" fill="{ink}" stroke="none"/>
      <rect x="58" y="57" width="11" height="6" rx="2" fill="#f1e3c0" stroke-width="1.5"/>
      <!-- Lead captain (x~76) -->
      <path d="M64 48h20l3 33q-13 5-26 0Z" fill="url(#pCoat)" stroke-width="2.2"/>
      <path d="M66 64h17" stroke="#c9a14a" stroke-width="2.6"/>
      <circle cx="74" cy="36" r="12.5" fill="#f0cfa9" stroke-width="2.1"/>
      <path d="M58 31q16-14 32 0l-5 5H63Z" fill="#3b2a1a" stroke-width="2"/>
      <path d="M62 32h24" stroke="#c9a14a" stroke-width="2"/>
      <circle cx="78" cy="36" r="1.4" fill="{ink}" stroke="none"/>
      <path d="M80 54l13-6" stroke="#c9a14a" stroke-width="4"/>
      <path d="M80 54l13-6" stroke="{ink}" stroke-width="1.6"/>
    </g>
  </defs>"""
    strides = [(-5, 5, -1.0, 0), (-2, 2, -0.3, 1.5), (4, -4, 0.0, 2.5), (5, -5, -1.0, 1.0), (2, -2, -0.3, -1.5), (-4, 4, 0.0, -2.5)]
    frames = []
    for i, (ldx, rdx, bob, wave) in enumerate(strides):
        tx = i * 120
        frames.append(
            f'  <svg x="{tx}" y="0" width="120" height="120" viewBox="0 0 120 120" overflow="hidden">'
            f'<ellipse cx="56" cy="102" rx="34" ry="5" fill="{ink}" opacity=".26"/>'
            f'<g stroke="{ink}" stroke-width="5.2" stroke-linecap="round">'
            f'<path d="M30 80L{fmt(30 + ldx)} 98M37 80L{fmt(37 + rdx)} 98"/>'
            f'<path d="M49 80L{fmt(49 - rdx)} 98M57 80L{fmt(57 - ldx)} 98"/>'
            f'<path d="M70 81L{fmt(70 + ldx)} 99M79 81L{fmt(79 + rdx)} 99"/>'
            f'</g>'
            f'<g transform="translate(0 {fmt(bob)})">'
            f'<circle cx="17" cy="{fmt(78 + wave * .5)}" r="8" fill="url(#pLantern)"/>'
            f'<rect x="14" y="{fmt(74 + wave * .5)}" width="6" height="8" rx="1.5" fill="#f3d98a" stroke="{ink}" stroke-width="1.4"/>'
            f'<line x1="44" y1="54" x2="44" y2="14" stroke="{ink}" stroke-width="2"/>'
            f'<path d="M44 15q12 {fmt(-2 + wave)} 22 3q-10 5-22 3Z" fill="#9c3b2b" stroke="{ink}" stroke-width="1.5"/>'
            f'<use href="#pirateCrewBody"/>'
            f'</g></svg>'
        )
    return svg_doc("0 0 720 120", defs + "\n" + "\n".join(frames), width="720", height="120")


def _moon_rover_frame(idx: int, single: bool = False) -> str:
    wheel_angles = [0, 22.5, 45, 67.5, 90, 112.5]
    bobs = [-0.6, -0.2, 0.2, -0.6, -0.2, 0.2]
    ant_tilts = [-3, -1, 2, 3, 1, -2]
    ang = wheel_angles[idx % 6]
    bob = bobs[idx % 6]
    ant = ant_tilts[idx % 6]

    def wheel(cx: float) -> str:
        spokes = []
        for k in range(4):
            a = math.radians(ang + k * 45)
            x1, y1 = cx + 6.5 * math.cos(a), 90 + 6.5 * math.sin(a)
            x2, y2 = cx - 6.5 * math.cos(a), 90 - 6.5 * math.sin(a)
            spokes.append(f'<line x1="{fmt(x1)}" y1="{fmt(y1)}" x2="{fmt(x2)}" y2="{fmt(y2)}" stroke="#eef3fb" stroke-width="1.5"/>')
        return (
            f'<circle cx="{fmt(cx)}" cy="90" r="8.8" fill="#2c3547" stroke="#101320" stroke-width="2.2"/>'
            f'{"".join(spokes)}'
            f'<circle cx="{fmt(cx)}" cy="90" r="3" fill="#f5d76e" stroke="#101320" stroke-width="1.2"/>'
        )

    dust = "" if single else (
        f'<circle cx="{fmt(18 - idx * 1.4)}" cy="95" r="2.1" fill="#c9d1dc" opacity=".52"/>'
        f'<circle cx="{fmt(10 - idx * 1.2)}" cy="91" r="2.7" fill="#c9d1dc" opacity=".32"/>'
    )
    tx = 0 if single else idx * 120
    return (
        f'  <svg x="{tx}" y="0" width="120" height="120" viewBox="0 0 120 120" overflow="hidden">'
        f'<ellipse cx="60" cy="100" rx="38" ry="4.5" fill="#101320" opacity=".42"/>'
        f'{dust}'
        f'<g transform="translate(0 {fmt(bob)})" stroke-linejoin="round" stroke-linecap="round">'
        f'<path d="M92 65l24-7v22Z" fill="url(#mBeam)"/>'
        # Angled teal solar wing array with cell grid
        f'<polygon points="22,52 46,44 50,56 26,64" fill="#2f7f9b" stroke="#101320" stroke-width="1.8"/>'
        f'<path d="M30 49l4 12M38 47l4 11M24 58l24-8" stroke="#7ef2c0" stroke-width="1"/>'
        f'<path d="M32 90L45 75L60 90M45 75L76 73L88 90" fill="none" stroke="#101320" stroke-width="4.2"/>'
        f'<path d="M32 90L45 75L60 90M45 75L76 73L88 90" fill="none" stroke="#8f99ab" stroke-width="2.2"/>'
        f'<rect x="26" y="61" width="66" height="16" rx="5" fill="url(#mMetal)" stroke="#101320" stroke-width="2.2"/>'
        f'<rect x="30" y="65" width="28" height="8" rx="2" fill="#f5d76e" stroke="#101320" stroke-width="1.4"/>'
        f'<path d="M62 61q4-18 18-18h6q8 0 8 18Z" fill="url(#mGlass)" stroke="#101320" stroke-width="2"/>'
        f'<circle cx="76" cy="52" r="5" fill="#eef3fb" opacity=".7"/>'
        # Swaying parabolic dish antenna
        f'<path d="M52 61L{fmt(48 + ant)} 35" stroke="#c9d1dc" stroke-width="2.4"/>'
        f'<path d="M{fmt(40 + ant)} 31q8 9 16 0" fill="none" stroke="#f5d76e" stroke-width="2.8"/>'
        f'<circle cx="{fmt(48 + ant)}" cy="28" r="4" fill="url(#mBeacon)"/>'
        f'<circle cx="92" cy="68" r="5.5" fill="url(#mLamp)"/>'
        f'</g>'
        f'{wheel(32)}{wheel(60)}{wheel(88)}'
        f'</svg>'
    )


def _moon_party_walk(single: bool = False) -> str:
    defs = """  <defs>
    <linearGradient id="mMetal" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eef3fb"/><stop offset=".6" stop-color="#c9d1dc"/><stop offset="1" stop-color="#8f99ab"/></linearGradient>
    <linearGradient id="mGlass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7ef2c0"/><stop offset="1" stop-color="#2f7f9b"/></linearGradient>
    <linearGradient id="mBeam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7ef2c0" stop-opacity=".55"/><stop offset="1" stop-color="#7ef2c0" stop-opacity="0"/></linearGradient>
    <radialGradient id="mLamp" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".45" stop-color="#7ef2c0" stop-opacity=".7"/><stop offset="1" stop-color="#7ef2c0" stop-opacity="0"/></radialGradient>
    <radialGradient id="mBeacon" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#f5d76e" stop-opacity=".95"/><stop offset="1" stop-color="#f5d76e" stop-opacity="0"/></radialGradient>
  </defs>"""
    if single:
        return svg_doc("0 0 120 120", defs + "\n" + _moon_rover_frame(0, single=True), width="120", height="120")
    frames = [_moon_rover_frame(i, single=False) for i in range(6)]
    return svg_doc("0 0 720 120", defs + "\n" + "\n".join(frames), width="720", height="120")


def party_walk_svg(theme: str) -> str:
    if theme == "pirate":
        return _pirate_party_walk()
    if theme == "moon":
        return _moon_party_walk(single=False)

    ink_map = {
        "christmas": "#17252c",
        "jungle": "#26372d",
        "martian": "#292724",
        "subnautical": "#14222b",
    }
    ink = ink_map[theme]

    if theme == "christmas":
        defs = f"""  <defs>
    <linearGradient id="cCoat" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9485c"/><stop offset="1" stop-color="#8c2638"/></linearGradient>
    <radialGradient id="cGlow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#f2c86e" stop-opacity=".95"/><stop offset=".5" stop-color="#f2c86e" stop-opacity=".4"/><stop offset="1" stop-color="#f2c86e" stop-opacity="0"/></radialGradient>
    <g id="actor" stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">
      <rect x="38" y="54" width="12" height="24" rx="4" fill="#6a4228" stroke-width="2"/>
      <rect x="39" y="51" width="10" height="6" rx="3" fill="#31594d" stroke-width="1.6"/>
      <path d="M46 56h28l6 28q-20 8-40 0Z" fill="url(#cCoat)" stroke-width="2.3"/>
      <path d="M41 81q19 6 38 0v5q-19 6-38 0Z" fill="#edf6f5" stroke-width="1.8"/>
      <path d="M47 56q13 8 26 0l2 6q-15 8-30 0Z" fill="#31594d" stroke-width="1.8"/>
      <circle cx="60" cy="41" r="15" fill="#edf6f5" stroke-width="2.2"/>
      <path d="M44 38q16-20 32 0Z" fill="url(#cCoat)" stroke-width="2.2"/>
      <rect x="43" y="36" width="34" height="6" rx="3" fill="#edf6f5" stroke-width="1.8"/>
      <circle cx="60" cy="21" r="4.5" fill="#edf6f5" stroke-width="1.8"/>
      <circle cx="55" cy="43" r="1.7" fill="{ink}" stroke="none"/><circle cx="66" cy="43" r="1.7" fill="{ink}" stroke="none"/>
      <path d="M56 50q4 3 8 0" fill="none" stroke="#b63c50" stroke-width="1.8"/>
    </g>
  </defs>"""
        arm_dx = [10, 6, -4, -9, -5, 5]
        extra = lambda i, bob: (
            f'<path d="M48 {fmt(58 + bob)}q{fmt(-12 - i % 3 * 2)} 6 {fmt(-14 - i % 2 * 3)} 14" fill="none" stroke="{ink}" stroke-width="6.5" stroke-linecap="round"/>'
            f'<path d="M48 {fmt(58 + bob)}q{fmt(-12 - i % 3 * 2)} 6 {fmt(-14 - i % 2 * 3)} 14" fill="none" stroke="#31594d" stroke-width="3.5" stroke-linecap="round"/>'
            f'<path d="M68 {fmt(62 + bob)}L{fmt(74 + arm_dx[i] * .6)} {fmt(74 + bob)}" stroke="#b63c50" stroke-width="5.5" stroke-linecap="round"/>'
            f'<circle cx="{fmt(76 + arm_dx[i] * .6)}" cy="{fmt(81 + bob)}" r="9" fill="url(#cGlow)"/>'
            f'<rect x="{fmt(73 + arm_dx[i] * .6)}" y="{fmt(76 + bob)}" width="6" height="8" rx="1.5" fill="#f2c86e" stroke="{ink}" stroke-width="1.5"/>'
        )
        boot_col = "#49372f"
    elif theme == "jungle":
        defs = f"""  <defs>
    <linearGradient id="jShirt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#356585"/><stop offset="1" stop-color="#204157"/></linearGradient>
    <g id="actor" stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">
      <rect x="39" y="54" width="12" height="23" rx="3" fill="#7a5a3a" stroke-width="2"/>
      <rect x="41" y="50" width="8" height="6" rx="2" fill="#eee0be" stroke-width="1.5"/>
      <path d="M47 55h26l4 28q-17 6-34 0Z" fill="url(#jShirt)" stroke-width="2.3"/>
      <path d="M49 56l20 26M45 74h30" stroke="#7a5a3a" stroke-width="3"/>
      <circle cx="48" cy="75" r="4" fill="#d7ad69" stroke-width="1.6"/>
      <path d="M48 55q12 8 24 0l2 6q-14 7-28 0Z" fill="#bd694d" stroke-width="1.8"/>
      <circle cx="60" cy="41" r="14" fill="#f0d1ab" stroke-width="2.2"/>
      <path d="M45 36q15-16 30 0Z" fill="#d7ad69" stroke-width="2.1"/>
      <ellipse cx="60" cy="37" rx="22" ry="4.5" fill="#d7ad69" stroke-width="2"/>
      <path d="M45 35h30" stroke="#bd694d" stroke-width="2.6"/>
      <circle cx="56" cy="43" r="1.6" fill="{ink}" stroke="none"/><circle cx="66" cy="43" r="1.6" fill="{ink}" stroke="none"/>
    </g>
  </defs>"""
        arm_dx = [8, 4, -4, -8, -4, 4]
        extra = lambda i, bob: (
            f'<path d="M48 {fmt(58 + bob)}q{fmt(-11 - i % 3 * 2)} 5 {fmt(-14 - i % 2 * 3)} 12" fill="none" stroke="{ink}" stroke-width="6" stroke-linecap="round"/>'
            f'<path d="M48 {fmt(58 + bob)}q{fmt(-11 - i % 3 * 2)} 5 {fmt(-14 - i % 2 * 3)} 12" fill="none" stroke="#bd694d" stroke-width="3.2" stroke-linecap="round"/>'
            f'<line x1="{fmt(77 + arm_dx[i] * .4)}" y1="{fmt(46 + bob)}" x2="{fmt(81 + arm_dx[i] * .7)}" y2="100" stroke="{ink}" stroke-width="3.2" stroke-linecap="round"/>'
            f'<line x1="{fmt(77 + arm_dx[i] * .4)}" y1="{fmt(46 + bob)}" x2="{fmt(81 + arm_dx[i] * .7)}" y2="100" stroke="#7a5a3a" stroke-width="1.6" stroke-linecap="round"/>'
        )
        boot_col = "#523a22"
    elif theme == "martian":
        # Hero-sized Martian astronaut on an expedition rover with unmistakably spinning 3-spoke wheels
        defs = """  <defs>
    <linearGradient id="mrDeck" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6c58d"/><stop offset="1" stop-color="#c0703f"/></linearGradient>
    <radialGradient id="mrVisor" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#8fd4d6"/><stop offset=".6" stop-color="#4e8f93"/><stop offset="1" stop-color="#224348"/></radialGradient>
  </defs>"""
        frames = []
        for idx in range(6):
            tx = idx * 120
            ang = idx * 20.0
            bob = [-0.6, -0.2, 0.3, -0.6, -0.2, 0.3][idx]
            wave = [0.0, 1.8, 3.0, 1.2, -1.8, -2.8][idx]

            def mwheel(cx: float) -> str:
                sp = []
                for k in range(3):
                    a = math.radians(ang + k * 120.0)
                    sx, sy = cx + 8.6 * math.cos(a), 91.0 + 8.6 * math.sin(a)
                    sp.append(f'<line x1="{fmt(cx)}" y1="91" x2="{fmt(sx)}" y2="{fmt(sy)}" stroke="#e6c58d" stroke-width="2.2"/>')
                la = math.radians(ang)
                lx, ly = cx + 6.2 * math.cos(la), 91.0 + 6.2 * math.sin(la)
                return (
                    f'<circle cx="{fmt(cx)}" cy="91" r="10.2" fill="#4e261d" stroke="#292724" stroke-width="2.3"/>'
                    f'{"".join(sp)}'
                    f'<circle cx="{fmt(lx)}" cy="{fmt(ly)}" r="1.9" fill="#d77b4c" stroke="#292724" stroke-width=".9"/>'
                    f'<circle cx="{fmt(cx)}" cy="91" r="3.2" fill="#c0703f" stroke="#292724" stroke-width="1.3"/>'
                )

            frames.append(
                f'  <svg x="{tx}" y="0" width="120" height="120" viewBox="0 0 120 120" overflow="hidden">'
                f'<ellipse cx="60" cy="103" rx="40" ry="4.5" fill="#292724" opacity=".32"/>'
                # Animated red dust puffs behind the rear wheel
                f'<circle cx="{fmt(14 - idx * 1.4)}" cy="97" r="2.5" fill="#d77b4c" opacity=".62"/>'
                f'<circle cx="{fmt(7 - idx * 1.1)}" cy="93" r="3.1" fill="#e6c58d" opacity=".42"/>'
                f'<g transform="translate(0 {fmt(bob)})" stroke="#292724" stroke-linejoin="round" stroke-linecap="round">'
                # Rear whipping expedition pennant & comms dish
                f'<line x1="20" y1="65" x2="18" y2="27" stroke-width="2.1"/>'
                f'<path d="M18 28q11 {fmt(-2 + wave)} 19 3q-9 4-19 3Z" fill="#d77b4c" stroke-width="1.5"/>'
                f'<path d="M26 65V48q0-4 4-4h5" fill="none" stroke-width="2"/>'
                f'<path d="M24 44q6-7 13-1l-6 5Z" fill="#f1e6d2" stroke-width="1.7"/>'
                # Hero-sized astronaut in suit & large domed visor helmet
                f'<rect x="38" y="47" width="8" height="18" rx="3" fill="#c0703f" stroke-width="1.8"/>'
                f'<path d="M45 65q0-15 15-17h6q11 2 11 17Z" fill="#a84f3b" stroke-width="2.4"/>'
                f'<path d="M51 50q9 5 18 0" fill="none" stroke="#5a9da0" stroke-width="3.8"/>'
                f'<path d="M69 57q8 0 12 7" fill="none" stroke="#a84f3b" stroke-width="4.8"/>'
                f'<circle cx="81" cy="64" r="3.2" fill="#e6c58d" stroke-width="1.6"/>'
                f'<circle cx="62" cy="36" r="14.5" fill="#f1e6d2" stroke-width="2.4"/>'
                f'<path d="M56 30q7-4 17 0q4 4 2 10q-9 4-19 0q-3-5 0-10Z" fill="url(#mrVisor)" stroke-width="2"/>'
                f'<path d="M60 32q4-2 9 0" fill="none" stroke="#e6f7f5" stroke-width="2"/>'
                # Front camera mast
                f'<line x1="92" y1="65" x2="92" y2="41" stroke-width="2.3"/>'
                f'<rect x="86" y="34" width="12" height="8" rx="2" fill="#e6c58d" stroke-width="1.8"/>'
                f'<circle cx="96" cy="38" r="2.1" fill="#5a9da0" stroke="none"/>'
                # Rocker-bogie suspension struts + ochre-copper deck
                f'<path d="M28 91L45 77L60 91M45 77L77 76L92 91" fill="none" stroke="#6b5a4e" stroke-width="3.2"/>'
                f'<path d="M18 65h82l5 8v9H16v-11Z" fill="url(#mrDeck)" stroke-width="2.4"/>'
                f'<path d="M20 75h83" stroke="#a84f3b" stroke-width="3"/>'
                f'<rect x="28" y="68" width="22" height="6" rx="2" fill="#5a9da0" stroke-width="1.4"/>'
                f'</g>'
                f'{mwheel(28)}{mwheel(60)}{mwheel(92)}'
                f'</svg>'
            )
        return svg_doc("0 0 720 120", defs + "\n" + "\n".join(frames), width="720", height="120")

    else:  # subnautical: shaded diver with glowing brass lantern, riveted corselet, fluttering scarf, brass-toed boots & bubbles
        defs = f"""  <defs>
    <radialGradient id="sHelm" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#f6e09e"/><stop offset=".55" stop-color="#c9a24a"/><stop offset="1" stop-color="#7a5a22"/></radialGradient>
    <linearGradient id="sSuit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b6578"/><stop offset="1" stop-color="#1e3847"/></linearGradient>
    <radialGradient id="sLamp" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff8d8" stop-opacity=".95"/><stop offset=".45" stop-color="#f2c86e" stop-opacity=".62"/><stop offset="1" stop-color="#f2c86e" stop-opacity="0"/></radialGradient>
    <g id="actor" stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">
      <rect x="34" y="46" width="12" height="29" rx="4" fill="#8fa5a6" stroke-width="2.2"/>
      <path d="M35 53h10M35 67h10" stroke="#c9a24a" stroke-width="2.2"/>
      <path d="M46 78q-2-24 6-30h18q8 6 6 30Z" fill="url(#sSuit)" stroke-width="2.4"/>
      <path d="M51 64h23" stroke="#c9a24a" stroke-width="3.2"/>
      <rect x="59" y="61.5" width="7" height="5" rx="1" fill="#f2c86e" stroke-width="1.2"/>
      <path d="M47 44h30v7H47Z" fill="#c9a24a" stroke-width="2"/>
      <circle cx="53" cy="47.5" r="1.1" fill="#f6e09e" stroke="none"/><circle cx="62" cy="47.5" r="1.1" fill="#f6e09e" stroke="none"/><circle cx="71" cy="47.5" r="1.1" fill="#f6e09e" stroke="none"/>
      <circle cx="62" cy="30" r="16" fill="url(#sHelm)" stroke-width="2.4"/>
      <circle cx="69" cy="30" r="8.2" fill="#184d59" stroke-width="2.2"/>
      <circle cx="69" cy="30" r="9.8" fill="none" stroke="#8a6a2a" stroke-width="1.6"/>
      <path d="M64 30h10M69 25v10" stroke="#8a6a2a" stroke-width="1" opacity=".45"/>
      <path d="M64 26.5q3-3 6-2" fill="none" stroke="#c4e6dc" stroke-width="1.9"/>
      <circle cx="50" cy="26" r="3" fill="#c9a24a" stroke-width="1.4"/>
      <path d="M51 17q6-3 14-1" fill="none" stroke="#fff6d6" stroke-width="2" opacity=".68"/>
      <path d="M42 44q-6-6-4-15" fill="none" stroke="#5d6f74" stroke-width="2.8"/>
    </g>
  </defs>"""
        # 2-segment bent-knee gait + swinging hand-lantern + fluttering scarf + rising bubbles
        leg_poses = [
            ((58, 86, 58, 96), (64, 86, 63, 96), -1.0, (14, 9), 0.0),
            ((63, 86, 67, 96), (59, 86, 54, 93), -0.3, (15, 13), 2.5),
            ((65, 86, 69, 96), (57, 86, 51, 93), -0.2, (12, 14), 4.0),
            ((58, 86, 58, 96), (64, 86, 63, 96), -1.0, (14, 9), 1.5),
            ((53, 86, 49, 93), (69, 86, 72, 96), -0.3, (15, 6), -2.5),
            ((51, 86, 47, 93), (71, 86, 74, 96), -0.2, (12, 5), -3.5),
        ]
        frames = []
        for idx, ((lkx, lky, lfx, lfy), (rkx, rky, rfx, rfy), bob, (adx, ady), wave) in enumerate(leg_poses):
            tx = idx * 120
            hx, hy = 70 + adx, 57 + ady
            b1y, b2y, b3y = 32 - idx * 3, 22 - idx * 3, 14 - idx * 1.5
            frames.append(
                f'  <svg x="{tx}" y="0" width="120" height="120" viewBox="0 0 120 120" overflow="hidden">'
                f'<ellipse cx="62" cy="105" rx="26" ry="4" fill="#0a1c28" opacity=".36"/>'
                f'<g stroke-linecap="round" stroke-linejoin="round">'
                f'<path d="M60 76L{lkx} {lky}L{lfx} {lfy}" fill="none" stroke="{ink}" stroke-width="9.5"/>'
                f'<path d="M60 76L{lkx} {lky}L{lfx} {lfy}" fill="none" stroke="#244252" stroke-width="6"/>'
                f'<path d="M64 76L{rkx} {rky}L{rfx} {rfy}" fill="none" stroke="{ink}" stroke-width="9.5"/>'
                f'<path d="M64 76L{rkx} {rky}L{rfx} {rfy}" fill="none" stroke="#375f73" stroke-width="6"/>'
                f'<g stroke="{ink}" stroke-width="1.9">'
                f'<path d="M{lfx - 5} {lfy + 5}h14v-5h-12Z" fill="#5d6f74"/><rect x="{lfx + 5}" y="{lfy + 1}" width="4" height="4" fill="#c9a24a"/>'
                f'<path d="M{rfx - 5} {rfy + 5}h14v-5h-12Z" fill="#5d6f74"/><rect x="{rfx + 5}" y="{rfy + 1}" width="4" height="4" fill="#c9a24a"/>'
                f'</g></g>'
                f'<g transform="translate(0 {fmt(bob)})">'
                # Fluttering red diving scarf tail behind neck
                f'<path d="M51 50q-10 {fmt(3 + wave)} -14 11" fill="none" stroke="{ink}" stroke-width="5.8" stroke-linecap="round"/>'
                f'<path d="M51 50q-10 {fmt(3 + wave)} -14 11" fill="none" stroke="#c24230" stroke-width="3.2" stroke-linecap="round"/>'
                f'<use href="#actor"/>'
                f'<path d="M51 49q11 7 22 0l-2 5q-9 5-18 0Z" fill="#c24230" stroke="{ink}" stroke-width="1.5"/>'
                # Swinging arm holding glowing brass diver's lantern
                f'<circle cx="{hx + 1}" cy="{hy + 10}" r="11" fill="url(#sLamp)"/>'
                f'<path d="M70 57q{adx * .55} {ady * .6} {adx} {ady}" fill="none" stroke="{ink}" stroke-width="8.5" stroke-linecap="round"/>'
                f'<path d="M70 57q{adx * .55} {ady * .6} {adx} {ady}" fill="none" stroke="#375f73" stroke-width="5" stroke-linecap="round"/>'
                f'<circle cx="{hx}" cy="{hy}" r="3.4" fill="#c9a24a" stroke="{ink}" stroke-width="1.6"/>'
                f'<path d="M{hx - 3} {hy + 3}h6v8h-6Z" fill="#f2c86e" stroke="{ink}" stroke-width="1.5"/>'
                f'<path d="M{hx - 4} {hy + 3}h8M{hx - 4} {hy + 11}h8" stroke="#c9a24a" stroke-width="2" stroke-linecap="round"/>'
                f'<circle cx="{hx}" cy="{hy + 7}" r="1.8" fill="#fff8d8"/>'
                # Continuously rising exhaust bubbles
                f'<g fill="none" stroke="#c4e6dc" stroke-width="1.3"><circle cx="{fmt(85 + idx % 2 * 2)}" cy="{fmt(b1y)}" r="2.7"/><circle cx="{fmt(90 - idx % 2)}" cy="{fmt(b2y)}" r="2.0"/><circle cx="87" cy="{fmt(b3y)}" r="1.4"/></g>'
                f'</g></svg>'
            )
        return svg_doc("0 0 720 120", defs + "\n" + "\n".join(frames), width="720", height="120")

    strides = [(-6, 6, -1.0), (-2, 2, -0.3), (5, -5, -0.1), (7, -7, -1.0), (2, -2, -0.3), (-5, 5, -0.1)]
    frames = []
    for idx, (l_dx, r_dx, bob) in enumerate(strides):
        tx = idx * 120
        frames.append(
            f'  <svg x="{tx}" y="0" width="120" height="120" viewBox="0 0 120 120" overflow="hidden">'
            f'<ellipse cx="60" cy="103" rx="22" ry="4.5" fill="{ink}" opacity=".26"/>'
            f'<path d="M53 82L{fmt(53 + l_dx)} 98M67 82L{fmt(67 + r_dx)} 98" fill="none" stroke="{ink}" stroke-width="8.5" stroke-linecap="round"/>'
            f'<path d="M53 82L{fmt(53 + l_dx)} 98M67 82L{fmt(67 + r_dx)} 98" fill="none" stroke="{boot_col}" stroke-width="5" stroke-linecap="round"/>'
            f'<g transform="translate(0 {fmt(bob)})"><use href="#actor"/></g>'
            f'{extra(idx, bob)}'
            f'</svg>'
        )
    return svg_doc("0 0 720 120", defs + "\n" + "\n".join(frames), width="720", height="120")


# ---------------------------------------------------------------------------
# DRIVER
# ---------------------------------------------------------------------------


COMPASS_STYLES = {
    "pirate": {"ink": "#3b2a1a", "light": "#f3d98a", "dark": "#8f6a24", "ring_bg": "#f1e3c0", "north": "#9c3b2b", "accent": "#c9a14a"},
    "moon": {"ink": "#101320", "light": "#eef3fb", "dark": "#6b7487", "ring_bg": "#142a4f", "north": "#7ef2c0", "accent": "#f5d76e"},
    "christmas": {"ink": "#17252c", "light": "#edf6f5", "dark": "#567d89", "ring_bg": "#16354c", "north": "#b63c50", "accent": "#f2c86e"},
    "jungle": {"ink": "#26372d", "light": "#eee0be", "dark": "#7a5a3a", "ring_bg": "#24543d", "north": "#bd694d", "accent": "#d7ad69"},
    "martian": {"ink": "#292724", "light": "#f1e6d2", "dark": "#a84f3b", "ring_bg": "#5e2a20", "north": "#d77b4c", "accent": "#5a9da0"},
    "subnautical": {"ink": "#14222b", "light": "#e8c878", "dark": "#7c5e24", "ring_bg": "#143747", "north": "#d9644a", "accent": "#8fc9b9"},
}


def write_svg(path: Path, content: str) -> None:
    # Validate XML and rules
    root = ET.fromstring(content)
    raw = content.encode("utf-8")
    assert len(raw) < 30_000, f"{path} exceeds 30 KB ({len(raw)} B)"
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        assert tag not in ("filter", "script", "text"), f"{path} has forbidden tag <{tag}>"
    cleaned = content.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in cleaned and "https://" not in cleaned, f"{path} has external URL"
    path.write_text(content, encoding="utf-8")


def main() -> None:
    theme_dirs = {
        "pirate": ROOT / "static/art",
        "moon": ROOT / "static/themes/moon",
        "christmas": ROOT / "static/themes/christmas",
        "jungle": ROOT / "static/themes/jungle",
        "martian": ROOT / "static/themes/martian",
        "subnautical": ROOT / "static/themes/subnautical",
    }

    sea_fns = {
        "pirate": sea_tile_pirate,
        "moon": sea_tile_moon,
        "christmas": sea_tile_christmas,
        "jungle": sea_tile_jungle,
        "martian": sea_tile_martian,
        "subnautical": sea_tile_subnautical,
    }

    island_fns = {
        "pirate": island_pirate,
        "moon": island_moon,
        "christmas": island_christmas,
        "jungle": island_jungle,
        "martian": island_martian,
        "subnautical": island_subnautical,
    }

    port_fns = {
        "pirate": ports_pirate,
        "moon": ports_moon,
        "christmas": ports_christmas,
        "jungle": ports_jungle,
        "martian": ports_martian,
        "subnautical": ports_subnautical,
    }

    written = []
    for theme, d in theme_dirs.items():
        write_svg(d / "sea-tile.svg", sea_fns[theme]())
        write_svg(d / "compass-rose.svg", compass_rose(theme))
        write_svg(d / "island-palm.svg", island_fns[theme]("palm"))
        write_svg(d / "island-rocky.svg", island_fns[theme]("rocky"))
        write_svg(d / "island-small.svg", island_fns[theme]("small"))
        write_svg(d / "port-fort.svg", port_fns[theme]("fort"))
        write_svg(d / "port-town.svg", port_fns[theme]("town"))
        write_svg(d / "ship.svg", ship_svg(theme))
        write_svg(d / "balloon.svg", balloon_svg(theme))
        write_svg(d / "party-walk.svg", party_walk_svg(theme))
        written.extend([
            d / "sea-tile.svg", d / "compass-rose.svg",
            d / "island-palm.svg", d / "island-rocky.svg", d / "island-small.svg",
            d / "port-fort.svg", d / "port-town.svg", d / "ship.svg", d / "balloon.svg",
            d / "party-walk.svg",
        ])

    monster, sketch = pirate_decos()
    write_svg(theme_dirs["pirate"] / "sea-monster.svg", monster)
    write_svg(theme_dirs["pirate"] / "ship-sketch.svg", sketch)
    written.extend([theme_dirs["pirate"] / "sea-monster.svg", theme_dirs["pirate"] / "ship-sketch.svg"])

    # Sync Moon aliases (see static/themes/moon/README.md)
    moon_dir = theme_dirs["moon"]
    write_svg(moon_dir / "piece-rover.svg", _moon_party_walk(single=True))
    written.append(moon_dir / "piece-rover.svg")
    aliases = [
        ("sea-tile.svg", "board-sea.svg"),
        ("island-palm.svg", "island-crater.svg"),
        ("island-rocky.svg", "island-ridge.svg"),
        ("island-small.svg", "island-dome.svg"),
        ("port-fort.svg", "port-dome.svg"),
        ("ship.svg", "piece-lander.svg"),
        ("balloon.svg", "balloon-star.svg"),
        ("party-walk.svg", "piece-rover-walk.svg"),
    ]
    for src_name, dst_name in aliases:
        shutil.copyfile(moon_dir / src_name, moon_dir / dst_name)
        written.append(moon_dir / dst_name)

    max_bytes = max(p.stat().st_size for p in written)
    print(f"Generated {len(written)} SVGs (largest: {max_bytes} bytes)")


if __name__ == "__main__":
    main()
