"""Pirate-theme land party walk cycle (pilot), after static/art/party-walk.svg.

    blender -b --factory-startup -P tools/art/blender/party_walk.py -- --out /tmp/party
    magick /tmp/party-f[1-6].png +append sheet.png      # build.sh does this

Three pirates walking right (+X), seen from the front-right three-quarter:
the blue flag bearer with the black skull flag, the red one carrying a gold
coin in front, the green one. Legs and arms swing with keyframes, the bodies
bob twice per cycle; the three are out of phase. Frames 1-6 of one cycle are
rendered as 160x160 PNGs <out>-f1.png ... <out>-f6.png (orthographic, same
camera), ground point of the group at (80, 133.3) = the SVG's (60, 100) in
its 120x120 frames.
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
OUT = 0.045
NFRAMES = 6

skin = C.paint("skin", "#f2b48a", rough=0.6)
trousers = C.paint("trousers", "#3b2a3f")
boots = C.paint("boots", "#1a1423", rough=0.5)
bandana = C.paint("bandana", "#c8323a")
belt_m = C.paint("belt", "#4a2e18")
gold = C.paint("gold", "#e0b44a", rough=0.35, spec=0.6)
dark = C.paint("eye", "#1a1423")
flag_m = C.paint("flag", "#1a1423", "#2a2233", noise_scale=4)
white = C.paint("white", "#fff4d6")
wood = C.paint("pole", "#9b5a2a")


def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    return e


def part(ob, parent, ink=OUT):
    ob.parent = parent
    if ink:
        C.outline(ob, ink)
    return ob


def pirate(name, x, y, shirt_hex, arm_pose=None):
    shirt = C.paint(name + "-shirt", shirt_hex)
    root = empty(name, loc=(x, y, 0))
    body = empty(name + "-body", root)
    rig = {"root": root, "body": body}
    # legs: pivot at the hip, leg down, boot pointing forward (+X)
    for side, sy in (("L", 0.09), ("R", -0.09)):
        hip = empty(f"{name}-hip{side}", body, (0, sy, 0.72))
        part(C.cyl("leg", 0.075, 0.088, 0.64, trousers, m=C.M((0, 0, -0.64)), seg=10), hip)
        part(C.sphere("boot", 1.0, boots, m=C.M((0.05, 0, -0.64), scale=(0.13, 0.085, 0.07)), seg=12, rings=8), hip)
        rig["hip" + side] = hip
    part(C.cyl("torso", 0.2, 0.165, 0.5, shirt, m=C.M((0, 0, 0.68)), seg=14), body)
    part(C.cyl("belt", 0.207, 0.2, 0.08, belt_m, m=C.M((0, 0, 0.7)), seg=14), body, ink=0)
    C.box("buckle", 0.03, 0.07, 0.06, gold, loc=(0.2, 0, 0.71)).parent = body
    part(C.sphere("neck", 0.07, skin, m=C.M((0, 0, 1.2)), seg=10, rings=6), body, ink=0)
    head = empty(name + "-head", body, (0, 0, 1.4))
    part(C.sphere("head", 0.195, skin, seg=18, rings=12), head)
    # bandana: upper cap of a slightly larger sphere, plus the knot tails at the back
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=0.208,
                              matrix=C.M(rot=(0, -12, 0)))
    cut = [v for v in bm.verts if (C.M(rot=(0, 12, 0)) @ v.co).z < 0.03]
    bmesh.ops.delete(bm, geom=cut, context="VERTS")
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.02)
    part(C.obj_from_bm("bandana", bm, bandana, smooth=True), head)
    part(C.cyl("knot", 0.035, 0.012, 0.16, bandana, m=C.M((-0.185, 0.02, 0.07), rot=(0, -120, 15)), seg=6), head, ink=OUT * 0.6)
    part(C.cyl("knot", 0.035, 0.012, 0.13, bandana, m=C.M((-0.185, -0.02, 0.06), rot=(0, -140, -15)), seg=6), head, ink=OUT * 0.6)
    for sy in (0.07, -0.07):
        part(C.sphere("eye", 0.026, dark, m=C.M((0.178, sy, 0.02)), seg=8, rings=6), head, ink=0)
    part(C.sphere("nose", 0.04, skin, m=C.M((0.2, 0, -0.035)), seg=8, rings=6), head, ink=0)
    for side, sy in (("L", 0.215), ("R", -0.215)):
        sh = empty(f"{name}-sh{side}", body, (0, sy, 1.12))
        part(C.cyl("arm", 0.06, 0.068, 0.42, shirt, m=C.M((0, 0, -0.42)), seg=10), sh)
        part(C.sphere("hand", 0.062, skin, m=C.M((0, 0, -0.46)), seg=10, rings=6), sh)
        rig["sh" + side] = sh
    rig["fixed"] = arm_pose or {}
    return rig


# group: walking right, centred on the origin (the anchor point)
blue = pirate("blue", -0.55, -0.35, "#2a6fb0", arm_pose={"shR": -62})
red = pirate("red", 0.26, -0.15, "#d7263d", arm_pose={"shR": -55, "shL": -55})
green = pirate("green", 0.32, 0.54, "#2fb35a")

# blue carries the black skull flag on a pole, held out in front
pole_root = empty("pole", blue["body"], (0.36, -0.28, 0.0))
part(C.cyl("pole", 0.025, 0.022, 2.05, wood, m=C.M((0, 0, 0.45)), seg=8), pole_root, ink=OUT * 0.7)
bm = bmesh.new()
nu, nv = 8, 5
fw, fh = 0.62, 0.4
vs = []
for j in range(nv + 1):
    row = []
    for i in range(nu + 1):
        u, v = i / nu, j / nv
        row.append(bm.verts.new((-u * fw, 0.06 * u * math.sin(u * 6.0), 2.48 - v * fh - 0.06 * u)))
    vs.append(row)
for j in range(nv):
    for i in range(nu):
        bm.faces.new((vs[j][i], vs[j + 1][i], vs[j + 1][i + 1], vs[j][i + 1]))
bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.02)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
part(C.obj_from_bm("flag", bm, flag_m, smooth=True), pole_root, ink=OUT * 0.8)
# skull: a little white disc with eye dots, facing the camera side of the flag
part(C.sphere("skull", 1.0, white, m=C.M((-0.3, -0.045, 2.3), scale=(0.075, 0.02, 0.08)), seg=12, rings=8), pole_root, ink=0)
for dx in (-0.33, -0.27):
    C.sphere("socket", 0.015, dark, seg=6, rings=4, loc=(dx, -0.065, 2.31)).parent = pole_root
for ang in (35, -35):
    C.box("bone", 0.2, 0.02, 0.03, white, m=C.M((-0.3, -0.045, 2.2), rot=(0, ang, 0))).parent = pole_root

# red carries a big gold coin in front of the chest, face towards the camera
coin_root = empty("coin", red["body"], (0.33, -0.02, 0.92))
coin = C.cyl("coin", 0.15, 0.15, 0.04, gold, m=C.M((0, 0, -0.02), rot=(90, 0, 50)), seg=24)
part(coin, coin_root)

# ---------------------------------------------------------------- animation
PHASE = {"blue": 0.0, "red": math.pi, "green": math.pi / 2}
SWING_LEG = 30.0
SWING_ARM = 26.0
sc = bpy.context.scene
for rig in (blue, red, green):
    off = PHASE[rig["root"].name]
    for f in range(1, NFRAMES + 1):
        ph = 2 * math.pi * (f - 1) / NFRAMES + off
        s = math.sin(ph)
        rig["body"].location = (0, 0, 0.035 * math.cos(2 * ph) + 0.01)
        rig["body"].rotation_euler = (math.radians(2.5 * s), math.radians(4.0), 0)  # sway, lean forward
        rig["body"].keyframe_insert("location", frame=f)
        rig["body"].keyframe_insert("rotation_euler", frame=f)
        rig["hipL"].rotation_euler = (0, math.radians(SWING_LEG * s), 0)
        rig["hipR"].rotation_euler = (0, math.radians(-SWING_LEG * s), 0)
        for k in ("hipL", "hipR"):
            rig[k].keyframe_insert("rotation_euler", frame=f)
        for k, sgn in (("shL", -1), ("shR", 1)):
            if k in rig["fixed"]:
                ang = rig["fixed"][k] + 4 * s
            else:
                ang = sgn * SWING_ARM * s
            rig[k].rotation_euler = (math.radians(10 if k == "shL" else -10) * 0.5, math.radians(ang), 0)
            rig[k].keyframe_insert("rotation_euler", frame=f)

# ---------------------------------------------------------------- scene
C.shadow_catcher(30, 0.0)
C.world(strength=0.5)
C.sun((-18, 0, 73), strength=3.4, angle_deg=28)
R = int(160 * a.scale)
C.setup_render(R, R, a.samples)
cam = C.ortho_camera((0, 0, 0.9), azimuth_deg=50, elevation_deg=18, ortho_scale=3.35)
C.anchor(cam, (0.0, 0.0, 0.0), 0.5, 1 - 100 / 120)
for f in range(1, NFRAMES + 1):
    sc.frame_set(f)
    sc.render.filepath = f"{a.out}-f{f}.png"
    bpy.ops.render.render(write_still=True)
    print("WROTE", sc.render.filepath)
