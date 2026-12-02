"""Procedural low-poly modelling + isometric render helpers (Blender `bpy` module, Cycles CPU + OIDN).

Conventions (SPEC_ISO.md):
  * Blender XY = game grid (1 unit = 1 tile). A footprint N x N occupies [0,N]x[0,N], origin corner (0,0,0).
  * Camera: orthographic, 30 deg elevation, looking toward +X+Y, so grid +X goes screen right-up and +Y left-up
    (matches GridToWorld wx = x - y, wy = (x + y) / 2). Rotation = (60, 0, -45) deg in Blender Euler.
    (SPEC_ISO says Z = 45; with Blender's axes -45 is the one that maps +X to screen right-up as the game requires.)
  * 1 unit along X projects to 256/sqrt(2) = 181.02 px horizontally -> a tile is a 256x128 diamond.
  * The footprint origin corner (0,0,0) projects to the bottom-center pixel of the canvas (pivot (0.5, 0)).
"""
import math
import os
import random
import time

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix
from PIL import Image

PX_PER_UNIT = 256 / math.sqrt(2)  # horizontal px per Blender unit along a grid axis
SS = 2                            # render supersampling, downscaled with LANCZOS
SAMPLES = 48

CAM_ROT = Euler((math.radians(60), 0, math.radians(-45)), 'XYZ')
CAM_RIGHT = CAM_ROT.to_matrix() @ Vector((1, 0, 0))
CAM_UP = CAM_ROT.to_matrix() @ Vector((0, 1, 0))
CAM_DIR = CAM_ROT.to_matrix() @ Vector((0, 0, -1))


# ------------------------------------------------------------------ colours / materials
def srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(srgb_to_lin(int(h[i:i + 2], 16)) for i in (0, 2, 4))


_MATS = {}


def mat(hexcol, rough=0.85, name=None, emit=0.0, spec=0.25):
    key = (hexcol, rough, emit)
    if key in _MATS and _MATS[key].name in bpy.data.materials:
        return _MATS[key]
    m = bpy.data.materials.new(name or 'm_' + hexcol)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    col = hexrgb(hexcol) + (1.0,)
    bsdf.inputs['Base Color'].default_value = col
    bsdf.inputs['Roughness'].default_value = rough
    for nm in ('Specular IOR Level', 'Specular'):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = spec
            break
    if emit:
        bsdf.inputs['Emission Color'].default_value = col
        bsdf.inputs['Emission Strength'].default_value = emit
    _MATS[key] = m
    return m


def vcol_mat(rough=0.85):
    """Material reading the 'Col' face-corner colour attribute (per-face colour variation)."""
    key = ('__vcol__', rough, 0)
    if key in _MATS and _MATS[key].name in bpy.data.materials:
        return _MATS[key]
    m = bpy.data.materials.new('m_vcol')
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    attr = nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name = 'Col'
    nt.links.new(attr.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    for nm in ('Specular IOR Level', 'Specular'):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = 0.2
            break
    _MATS[key] = m
    return m


# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 1
    sc.cycles.transparent_max_bounces = 4
    sc.render.film_transparent = True
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    world = bpy.data.worlds.new('W')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = hexrgb('b8d8ff') + (1,)
    bg.inputs['Strength'].default_value = 0.85
    # sun: from screen-left (-X), a bit behind (+Y), 50 deg high -> lit left faces, shadows fall right/up-right
    sun_d = bpy.data.lights.new('Sun', 'SUN')
    sun_d.energy = 2.3
    sun_d.angle = math.radians(10)
    sun_d.color = (1.0, 0.94, 0.84)
    sun = bpy.data.objects.new('Sun', sun_d)
    sc.collection.objects.link(sun)
    to_light = Vector((-1.0, 0.35, 0.0)).normalized()
    elev = math.radians(53)
    v = Vector((to_light.x * math.cos(elev), to_light.y * math.cos(elev), math.sin(elev)))
    sun.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    return sc


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def mesh_obj(name, verts, faces, material=None, smooth=False, colors=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if len(faces) > 1:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob)
    if material is not None:
        me.materials.append(material)
    if colors is not None:  # per-face colours (sRGB hex or linear tuple)
        attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        for poly in me.polygons:
            c = colors[poly.index]
            if isinstance(c, str):
                c = hexrgb(c)
            for li in poly.loop_indices:
                attr.data[li].color = (c[0], c[1], c[2], 1.0)
    for p in me.polygons:
        p.use_smooth = smooth
    return ob


def bevel(ob, width=0.02, segments=1, limit_angle=None):
    m = ob.modifiers.new('bev', 'BEVEL')
    m.width = width
    m.segments = segments
    if limit_angle is not None:
        m.limit_method = 'ANGLE'
        m.angle_limit = math.radians(limit_angle)
    else:
        m.limit_method = 'NONE'
    m.harden_normals = False
    return ob


def box(x0, y0, z0, x1, y1, z1, material, bev=0.0, name='box', taper=0.0):
    """Axis-aligned box; taper shrinks the top face by that amount on each side."""
    t = taper
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0 + t, y0 + t, z1), (x1 - t, y0 + t, z1), (x1 - t, y1 - t, z1), (x0 + t, y1 - t, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, material)
    if bev:
        bevel(ob, bev, 1)
    return ob


def cyl(cx, cy, z0, r, h, material, verts=8, r_top=None, name='cyl', bev=0.0, rot=0.0, axis='Z'):
    r_top = r if r_top is None else r_top
    vs, fs = [], []
    for i in range(verts):
        a = rot + i * math.tau / verts
        vs.append((math.cos(a) * r, math.sin(a) * r, 0))
    for i in range(verts):
        a = rot + i * math.tau / verts
        vs.append((math.cos(a) * r_top, math.sin(a) * r_top, h))
    fs.append(tuple(range(verts - 1, -1, -1)))
    if r_top > 1e-6:
        fs.append(tuple(range(verts, 2 * verts)))
        for i in range(verts):
            j = (i + 1) % verts
            fs.append((i, j, verts + j, verts + i))
        ob = mesh_obj(name, vs, fs, material)
    else:
        vs = vs[:verts] + [(0, 0, h)]
        for i in range(verts):
            j = (i + 1) % verts
            fs.append((i, j, verts))
        ob = mesh_obj(name, vs, fs, material)
    if axis == 'X':
        ob.rotation_euler = (0, math.radians(90), 0)
    elif axis == 'Y':
        ob.rotation_euler = (math.radians(-90), 0, 0)
    ob.location = (cx, cy, z0)
    if bev:
        bevel(ob, bev, 1)
    return ob


def blob(cx, cy, cz, rx, ry, rz, material, subdiv=1, jitter=0.12, seed=0, name='blob', flat_bottom=None):
    """Low-poly lumpy ellipsoid (icosphere with vertex jitter), flat shaded."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        k = 1 + rng.uniform(-jitter, jitter)
        v.co.x *= rx * k
        v.co.y *= ry * k
        v.co.z *= rz * k
        if flat_bottom is not None and v.co.z < -flat_bottom * rz:
            v.co.z = -flat_bottom * rz
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob)
    me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = False
    ob.location = (cx, cy, cz)
    return ob


def prism_roof(x0, x1, y0, y1, z_eave, z_ridge, material, overhang=0.1, thick=0.08, name='roof', ridge_axis='X'):
    """Gable roof with thickness. ridge_axis 'X' = ridge runs along X (gables face -X / +X)."""
    if ridge_axis == 'X':
        xa, xb = x0 - overhang, x1 + overhang
        ya, yb = y0 - overhang, y1 + overhang
        ym = (y0 + y1) / 2
        # outer surface points (eave low), inner (thickness below)
        dz = (z_ridge - z_eave) / ((y1 - y0) / 2) * overhang
        ze = z_eave - dz
        v = [(xa, ya, ze), (xa, ym, z_ridge), (xa, yb, ze), (xb, ya, ze), (xb, ym, z_ridge), (xb, yb, ze),
             (xa, ya, ze - thick), (xa, ym, z_ridge - thick), (xa, yb, ze - thick),
             (xb, ya, ze - thick), (xb, ym, z_ridge - thick), (xb, yb, ze - thick)]
        f = [(0, 3, 4, 1), (1, 4, 5, 2),             # top slopes
             (6, 7, 10, 9), (7, 8, 11, 10),          # underside
             (0, 1, 7, 6), (1, 2, 8, 7),             # gable end -X (thickness strip only)
             (3, 9, 10, 4), (4, 10, 11, 5),
             (0, 6, 9, 3), (2, 5, 11, 8)]
    else:
        xa, xb = x0 - overhang, x1 + overhang
        ya, yb = y0 - overhang, y1 + overhang
        xm = (x0 + x1) / 2
        dz = (z_ridge - z_eave) / ((x1 - x0) / 2) * overhang
        ze = z_eave - dz
        v = [(xa, ya, ze), (xm, ya, z_ridge), (xb, ya, ze), (xa, yb, ze), (xm, yb, z_ridge), (xb, yb, ze),
             (xa, ya, ze - thick), (xm, ya, z_ridge - thick), (xb, ya, ze - thick),
             (xa, yb, ze - thick), (xm, yb, z_ridge - thick), (xb, yb, ze - thick)]
        f = [(0, 1, 4, 3), (1, 2, 5, 4), (6, 9, 10, 7), (7, 10, 11, 8),
             (0, 6, 7, 1), (1, 7, 8, 2), (3, 4, 10, 9), (4, 5, 11, 10), (0, 3, 9, 6), (2, 8, 11, 5)]
    return mesh_obj(name, v, f, material)


def gable_wall(x0, x1, y0, y1, z_base, z_eave, z_ridge, material, ridge_axis='X', name='walls'):
    """Closed house body with gable ends (pentagon prism)."""
    if ridge_axis == 'X':
        ym = (y0 + y1) / 2
        prof = [(y0, z_base), (y1, z_base), (y1, z_eave), (ym, z_ridge), (y0, z_eave)]
        v = [(x0, p[0], p[1]) for p in prof] + [(x1, p[0], p[1]) for p in prof]
    else:
        xm = (x0 + x1) / 2
        prof = [(x0, z_base), (x1, z_base), (x1, z_eave), (xm, z_ridge), (x0, z_eave)]
        v = [(p[0], y0, p[1]) for p in prof] + [(p[0], y1, p[1]) for p in prof]
    n = 5
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, n + j, n + i))
    return mesh_obj(name, v, f, material)


def lumpy(ob, amount=0.02, seed=0, cuts=2):
    """Subdivide (simple) + random vertex jitter -> organic low-poly (thatch, rocks)."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    rng = random.Random(seed)
    cache = {}
    for v in bm.verts:
        key = (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
        if key not in cache:
            cache[key] = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * amount
        v.co += cache[key]
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    return ob


def shadow_catcher(size=12, cx=0, cy=0):
    me = bpy.data.meshes.new('catcher')
    s = size
    me.from_pydata([(cx - s, cy - s, 0), (cx + s, cy - s, 0), (cx + s, cy + s, 0), (cx - s, cy + s, 0)], [],
                   [(0, 1, 2, 3)])
    ob = bpy.data.objects.new('catcher', me)
    link(ob)
    ob.is_shadow_catcher = True
    return ob


# ------------------------------------------------------------------ camera / render
def setup_camera(w_px, h_px, origin=(0.0, 0.0, 0.0), bottom_px=0.0):
    """Ortho camera so that `origin` projects to (w/2, bottom_px) from the bottom-left of a w x h canvas."""
    sc = bpy.context.scene
    sc.render.resolution_x = int(w_px * SS)
    sc.render.resolution_y = int(h_px * SS)
    sc.render.resolution_percentage = 100
    cam_d = bpy.data.cameras.new('Cam')
    cam_d.type = 'ORTHO'
    cam_d.sensor_fit = 'HORIZONTAL'
    cam_d.ortho_scale = w_px / PX_PER_UNIT
    cam_d.clip_start = 0.1
    cam_d.clip_end = 200
    cam = bpy.data.objects.new('Cam', cam_d)
    link(cam)
    cam.rotation_euler = CAM_ROT
    up_units = (h_px / 2.0 - bottom_px) / PX_PER_UNIT
    target = Vector(origin) + CAM_UP * up_units
    cam.location = target - CAM_DIR * 60
    sc.camera = cam
    return cam


def render(out_path, w_px, h_px, samples=None):
    sc = bpy.context.scene
    if samples:
        sc.cycles.samples = samples
    tmp = out_path + '.tmp.png'
    sc.render.filepath = tmp
    t = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t
    im = Image.open(tmp).convert('RGBA')
    if SS != 1:
        im = im.resize((w_px, h_px), Image.LANCZOS)
    os.remove(tmp)
    return im, dt


def project(p, w_px, h_px, origin=(0, 0, 0), bottom_px=0.0):
    """World point -> canvas pixel (x from left, y from bottom) for a camera made by setup_camera."""
    d = Vector(p) - Vector(origin)
    x = w_px / 2 + d.dot(CAM_RIGHT) * PX_PER_UNIT
    y = bottom_px + d.dot(CAM_UP) * PX_PER_UNIT
    return x, y


# ================================================================== v2 (stylized) helpers
def mat_grad(dark, light, rough=0.8, lo=0.0, hi=1.0, by='Z', name=None, spec=0.2, light_top=None):
    """Colour gradient along object-space generated Z (bottom dark -> top light). Gives the stylized
    'lit top / dark underside' look independent of the light. by='N' uses world normal Z instead."""
    key = ('grad', dark, light, rough, lo, hi, by)
    if key in _MATS and _MATS[key].name in bpy.data.materials:
        return _MATS[key]
    m = bpy.data.materials.new(name or 'g_%s_%s' % (dark, light))
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = rough
    for nm in ('Specular IOR Level', 'Specular'):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = spec
            break
    if by == 'N':
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    else:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = lo
    mr.inputs['From Max'].default_value = hi
    mr.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs[6].default_value = hexrgb(dark) + (1,)
    mix.inputs[7].default_value = hexrgb(light) + (1,)
    nt.links.new(mr.outputs['Result'], mix.inputs['Factor'])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    _MATS[key] = m
    return m


def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def rbevel(ob, width=0.03, segments=3):
    """Rounded toy-like bevel: smooth-shaded, normals hardened so flat faces stay flat."""
    m = ob.modifiers.new('rbev', 'BEVEL')
    m.width = width
    m.segments = segments
    m.limit_method = 'ANGLE'
    m.angle_limit = math.radians(30)
    m.harden_normals = True
    m.profile = 0.6
    smooth(ob)
    return ob


def lathe(profile, material, verts=12, cx=0.0, cy=0.0, name='lathe', rot=0.0, mats=None):
    """Surface of revolution. profile = [(r, z), ...] bottom->top. mats: optional per-band material index list."""
    vs, fs = [], []
    n = len(profile)
    for i in range(verts):
        a = rot + i * math.tau / verts
        for (r, z) in profile:
            vs.append((cx + math.cos(a) * r, cy + math.sin(a) * r, z))
    for i in range(verts):
        j = (i + 1) % verts
        for k in range(n - 1):
            fs.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    # caps
    if profile[0][0] > 1e-6:
        fs.append(tuple(i * n for i in range(verts - 1, -1, -1)))
    if profile[-1][0] > 1e-6:
        fs.append(tuple(i * n + n - 1 for i in range(verts)))
    ob = mesh_obj(name, vs, fs, material)
    smooth(ob)
    return ob


def render_split(out_path, w_px, h_px, samples=None, shadow_rgb=(28, 66, 74), shadow_max=0.42, shadow_gain=0.75):
    """Objects pass (no catcher) + shadow-only pass (objects invisible to camera, catcher on), composited
    with a tinted, capped shadow -> soft bluish-green shadows at ~35-45 % opacity."""
    sc = bpy.context.scene
    catchers = [o for o in sc.objects if o.type == 'MESH' and o.is_shadow_catcher]
    meshes = [o for o in sc.objects if o.type == 'MESH' and not o.is_shadow_catcher]
    for c in catchers:
        c.hide_render = True
    obj_img, dt1 = render(out_path, w_px, h_px, samples)
    if not catchers:
        return obj_img, dt1
    for c in catchers:
        c.hide_render = False
    for o in meshes:
        o.visible_camera = False
    sh_img, dt2 = render(out_path, w_px, h_px, max(16, (samples or SAMPLES) // 3))
    for o in meshes:
        o.visible_camera = True
    a = np.asarray(sh_img.getchannel('A'), np.float32) / 255.0
    a = np.clip((a - 0.06) / 0.94, 0, 1)          # drop the faint sky-occlusion haze (no rectangle edges)
    a = np.clip(a * shadow_gain, 0, shadow_max)
    hh, ww = a.shape
    fx = np.clip(np.minimum(np.arange(ww), ww - 1 - np.arange(ww)) / 24.0, 0, 1)
    fy = np.clip(np.minimum(np.arange(hh), hh - 1 - np.arange(hh)) / 24.0, 0, 1)
    a = a * np.minimum(fx[None, :], fy[:, None])  # soft fade at canvas borders
    base = Image.new('RGBA', (w_px, h_px), shadow_rgb + (0,))
    base.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    base.alpha_composite(obj_img)
    return base, dt1 + dt2


def setup_world_v2():
    """Sunny-afternoon light: warm sun from screen-left, strong sky fill (soft bluish shadows)."""
    sc = bpy.context.scene
    bg = sc.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = hexrgb('cfe8ff') + (1,)
    bg.inputs['Strength'].default_value = 1.15
    sun = bpy.data.objects['Sun']
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.9, 0.74)
    sun.data.angle = math.radians(14)
    sc.view_settings.exposure = 0.05
