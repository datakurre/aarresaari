"""Pirate-theme port (pilot): a small stone fort with red flags, after static/art/port-fort.svg.

    blender -b --factory-startup -P tools/art/blender/port.py -- --out /tmp/port.png

Two crenellated towers, a curtain wall with an arched gate, a taller keep
behind it with the big flag and pennants on the towers. Stone is a brick
texture (two sandstone tones, sepia mortar). Three-quarter orthographic view,
transparent background with a contact shadow, 256x256; the ground point under
the gate sits at (50%, 85%) of the frame like the SVG's (70,104) in 140x120.
"""

import math
import os
import sys

import bmesh
import bpy
import mathutils

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

a = C.args()
C.reset()
OUT = 0.035


def stone_material(name, c1, c2):
    m, nt, out = C._nodes(name)
    L = nt.links.new
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Specular IOR Level"].default_value = 0.15
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs[0])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    L(sep.outputs["X"], add.inputs[0])
    L(sep.outputs["Y"], add.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    L(add.outputs[0], comb.inputs["X"])
    L(sep.outputs["Z"], comb.inputs["Y"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = C.lin(c1)
    br.inputs["Color2"].default_value = C.lin(c2)
    br.inputs["Mortar"].default_value = C.lin("#6b4a2b")
    br.inputs["Scale"].default_value = 2.0
    br.inputs["Mortar Size"].default_value = 0.03
    br.inputs["Brick Width"].default_value = 0.6
    br.inputs["Row Height"].default_value = 0.3
    br.offset = 0.5
    L(comb.outputs[0], br.inputs["Vector"])
    L(br.outputs["Color"], b.inputs["Base Color"])
    L(b.outputs[0], out.inputs["Surface"])
    return m


stone = stone_material("stone", "#e0cda0", "#cdb688")
stone_dark = stone_material("stone-dark", "#d2bd8f", "#bfa67a")
hole = C.paint("hole", "#2e2016", rough=1.0, spec=0.0)
wood = C.paint("wood", "#6b4424")
flag_m = C.paint("flag", "#b0402e", "#9c3b2b", noise_scale=3, rough=0.8)
roof_m = C.paint("roof", "#9c3b2b", "#86321f", noise_scale=4)


def crenel_ring(cx, cy, z, w, d, n_w, n_d, size, mat):
    """Merlons around the top rim of a w x d block centred at (cx, cy)."""
    pts = set()
    for i in range(n_w):
        x = -w / 2 + size / 2 + i * (w - size) / (n_w - 1)
        pts.add((round(x, 4), round(-d / 2 + size / 2, 4)))
        pts.add((round(x, 4), round(d / 2 - size / 2, 4)))
    for j in range(n_d):
        y = -d / 2 + size / 2 + j * (d - size) / (n_d - 1)
        pts.add((round(-w / 2 + size / 2, 4), round(y, 4)))
        pts.add((round(w / 2 - size / 2, 4), round(y, 4)))
    bm = bmesh.new()
    for (x, y) in pts:
        bmesh.ops.create_cube(bm, size=1.0, matrix=C.M((cx + x, cy + y, z + size * 0.55), scale=(size, size, size * 1.1)))
    ob = C.obj_from_bm("merlons", bm, mat)
    C.outline(ob, OUT)
    return ob


def block(name, cx, cy, w, d, h, mat):
    ob = C.box(name, w, d, h, mat, loc=(cx, cy, 0))
    C.outline(ob, OUT)
    return ob


def slit(cx, cy_front, z, w=0.08, h=0.32):
    ob = C.box("slit", w, 0.04, h, hole, loc=(cx, cy_front - 0.01, z))
    return ob


def flag(name, x, y, z_top, pole_h, fw, fh, big=True):
    pole = C.cyl("pole", 0.03, 0.025, pole_h, wood, seg=8, loc=(x, y, z_top))
    C.outline(pole, OUT * 0.7)
    C.sphere("knob", 0.05, C.paint("gold", "#c9a14a"), seg=8, rings=6, loc=(x, y, z_top + pole_h + 0.03))
    bm = bmesh.new()
    nu, nv = 10, 5
    vs = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            px = u * fw
            pz = -v * fh
            # swallow-tail notch at the fly end for the big flag
            if big and i == nu:
                px -= fw * 0.22 * (1 - abs(2 * v - 1))
            wave = 0.09 * u * math.sin(u * 5.5 + 0.6) + 0.03 * u * math.sin(v * 3)
            row.append(bm.verts.new((x + 0.03 + px, y + wave, z_top + pole_h - 0.04 + pz - 0.12 * u * u)))
        vs.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((vs[j][i], vs[j + 1][i], vs[j + 1][i + 1], vs[j][i + 1]))
    r = bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.025)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    f = C.obj_from_bm(name, bm, flag_m, smooth=True)
    C.outline(f, OUT * 0.8)


# towers
TW, TH = 1.0, 2.2
for sx in (-1.3, 1.3):
    block("tower", sx, 0.0, TW, TW, TH, stone)
    crenel_ring(sx, 0.0, TH, TW + 0.06, TW + 0.06, 3, 3, 0.24, stone)
    slit(sx, -TW / 2, 1.35)
    slit(sx, -TW / 2, 0.55)
    flag("pennant", sx, 0.0, TH + 0.25, 0.75, 0.42, 0.24, big=False)

# keep behind the wall
block("keep", 0.0, 0.55, 1.15, 1.0, 2.75, stone_dark)
crenel_ring(0.0, 0.55, 2.75, 1.21, 1.06, 3, 3, 0.24, stone_dark)
C.box("window", 0.16, 0.04, 0.3, hole, loc=(0.0, 0.04, 2.0))
flag("flag", 0.0, 0.55, 2.95, 1.15, 0.85, 0.5)

# curtain wall with an arched gate
WW, WH = 1.6, 1.5
block("wall", 0.0, -0.1, WW, 0.7, WH, stone)
crenel_ring(0.0, -0.1, WH, WW + 0.06, 0.76, 4, 2, 0.22, stone)
gy = -0.1 - 0.35 - 0.015
C.box("gate", 0.5, 0.04, 0.55, hole, loc=(0, gy, 0))
C.cyl("arch", 0.25, 0.25, 0.04, hole, m=C.M(rot=(90, 0, 0)), seg=20, loc=(0, gy + 0.02, 0.55))
# wooden door planks in the gate, slightly open feel: just a dark wood inset
C.box("door", 0.42, 0.02, 0.5, C.paint("door", "#5a3418"), loc=(0, gy + 0.03, 0))

# a low sandy mound the fort stands on
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=12, radius=1.0,
                          matrix=C.M((0, 0.1, -0.08), scale=(2.3, 1.4, 0.16)))
mound = C.obj_from_bm("mound", bm, C.paint("sand", "#e2cb93", "#d6bb80", noise_scale=3), smooth=True)
C.outline(mound, OUT)

C.shadow_catcher(40, 0.0)
C.world(strength=0.45)
C.sun((-24, 0, 73), strength=3.4, angle_deg=14)
R = int(256 * a.scale)
C.setup_render(R, R, a.samples)
cam = C.ortho_camera((0, 0, 1.3), azimuth_deg=28, elevation_deg=24, ortho_scale=5.7)
C.anchor(cam, (0, -0.5, 0), 0.47, 0.18)
bpy.context.scene.render.filepath = a.out
bpy.ops.render.render(write_still=True)
print("WROTE", a.out)
