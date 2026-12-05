"""Shared helpers for the Aarrekartta Blender art pilot (island, port, party walk).

Look: warm, hand-painted "comic 3D" close to the parchment map palette.
Flat-ish Principled BSDF colours with a little painterly noise, a sepia ink
outline (inverted hull: a slightly inflated copy whose back faces are ink and
front faces transparent), a sun key light from the upper left and a warm
parchment-coloured world as soft fill. Cycles + OpenImageDenoise, Standard
view transform (so the palette hex values come out as written), transparent
film and a shadow catcher plane for the contact shadow.
"""

import math
import sys

import bpy
import bmesh
import mathutils
from bpy_extras.object_utils import world_to_camera_view

# Palette (src/theme.css and the SVG art)
SEPIA = "#3b2a1a"
PARCHMENT = "#f1e3c0"


def args():
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="output PNG path")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--scale", type=float, default=1.0, help="resolution multiplier")
    return ap.parse_args(argv)


def lin(hexstr, a=1.0):
    """sRGB hex -> linear RGBA tuple."""
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, a)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(w, h, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 24
    sc.cycles.caustics_refractive = False
    sc.cycles.caustics_reflective = False
    sc.render.film_transparent = True
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0


def world(color=PARCHMENT, strength=0.55):
    w = bpy.data.worlds.new("parchment-sky")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = lin(color)
    bg.inputs["Strength"].default_value = strength
    bpy.context.scene.world = w


def sun(rot_deg=(40, 0, -35), strength=3.2, angle_deg=12, color="#fff1d6"):
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy = strength
    ld.angle = math.radians(angle_deg)
    ld.color = lin(color)[:3]
    ob = bpy.data.objects.new("sun", ld)
    ob.rotation_euler = [math.radians(a) for a in rot_deg]
    bpy.context.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- materials

def _nodes(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


def paint(name, color, color2=None, rough=0.75, noise_scale=6.0, spec=0.25):
    """Flat painted colour; with color2, a soft painterly blotch between the two."""
    m, nt, out = _nodes(name)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    if color2 is None:
        b.inputs["Base Color"].default_value = lin(color)
    else:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = noise_scale
        nz.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = lin(color)
        ramp.color_ramp.elements[1].position = 0.65
        ramp.color_ramp.elements[1].color = lin(color2)
        nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def emission(name, color, strength=1.0):
    m, nt, out = _nodes(name)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = lin(color)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], out.inputs["Surface"])
    return m


_INK = None


def ink_material():
    """Inverted-hull outline: back faces flat sepia ink, front faces transparent."""
    global _INK
    if _INK is not None:
        return _INK
    m, nt, out = _nodes("ink")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(SEPIA)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    _INK = m
    return m


# ---------------------------------------------------------------- objects

def obj_from_bm(name, bm, mat=None, smooth=False, parent=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    ob.location = loc
    if parent is not None:
        ob.parent = parent
    return ob


def M(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """Matrix from location, Euler rotation (degrees) and scale."""
    return (mathutils.Matrix.Translation(loc)
            @ mathutils.Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
            @ mathutils.Matrix.Diagonal((*scale, 1)))


def sphere(name, r, mat, m=None, seg=20, rings=12, **kw):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r,
                              matrix=m or mathutils.Matrix())
    return obj_from_bm(name, bm, mat, smooth=True, **kw)


def cyl(name, r1, r2, depth, mat, m=None, seg=16, smooth=True, **kw):
    """Cylinder / cone along local Z, base at z=0 (top at z=depth)."""
    bm = bmesh.new()
    mm = (m or mathutils.Matrix()) @ mathutils.Matrix.Translation((0, 0, depth / 2))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2,
                          depth=depth, matrix=mm)
    return obj_from_bm(name, bm, mat, smooth=smooth, **kw)


def box(name, sx, sy, sz, mat, m=None, **kw):
    """Box with its base centred at the origin."""
    bm = bmesh.new()
    mm = (m or mathutils.Matrix()) @ mathutils.Matrix.Translation((0, 0, sz / 2)) \
        @ mathutils.Matrix.Diagonal((sx, sy, sz, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mm)
    return obj_from_bm(name, bm, mat, **kw)


def outline(ob, t):
    """Inverted-hull ink outline of thickness t (world units), parented to ob."""
    sh = bpy.data.objects.new(ob.name + ".ink", ob.data)
    bpy.context.collection.objects.link(sh)
    sh.parent = ob
    sh.matrix_parent_inverse = mathutils.Matrix()
    sol = sh.modifiers.new("inflate", "DISPLACE")
    sol.strength = t
    sol.mid_level = 0.0
    # one ink material for every slot of the shared mesh, via object-linked slots
    for i in range(len(sh.material_slots)):
        sh.material_slots[i].link = "OBJECT"
        sh.material_slots[i].material = ink_material()
    sh.visible_shadow = False
    sh.visible_diffuse = False
    sh.visible_glossy = False
    return sh


def shadow_catcher(size=40, z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
    ob = obj_from_bm("shadow-catcher", bm, paint("catcher", PARCHMENT), loc=(0, 0, z))
    ob.is_shadow_catcher = True
    return ob


def ortho_camera(target, azimuth_deg, elevation_deg, ortho_scale, dist=30.0):
    """Orthographic camera looking at target from azimuth (0 = from -Y, + = from +X side)."""
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    d = mathutils.Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = ortho_scale
    cd.clip_end = 200
    ob = bpy.data.objects.new("cam", cd)
    bpy.context.collection.objects.link(ob)
    ob.location = mathutils.Vector(target) + d * dist
    ob.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = ob
    return ob


def anchor(cam, world_pt, u, v):
    """Shift the camera so world_pt lands at image fraction (u, v); v from the bottom."""
    sc = bpy.context.scene
    cd = cam.data
    cd.shift_x = cd.shift_y = 0.0
    bpy.context.view_layer.update()
    p = world_to_camera_view(sc, cam, mathutils.Vector(world_pt))
    w, h = sc.render.resolution_x, sc.render.resolution_y
    big = max(w, h)
    cd.shift_x = (p.x - u) * w / big
    cd.shift_y = (p.y - v) * h / big
    bpy.context.view_layer.update()
