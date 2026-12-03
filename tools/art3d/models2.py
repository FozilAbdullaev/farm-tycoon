"""Phase 1b: stylized, toy-like low-poly models (chunky bevels, smooth organics, gradient foliage, cozy props).
Same projection / canvas sizes / pivots as models.py (SPEC_ISO)."""
import math
import random

import bpy
import bmesh
import mathutils
from mathutils import Vector

from lib3d import (mat, hexrgb, mesh_obj, box, cyl, blob, gable_wall, lumpy, shadow_catcher,
                   mat_grad, smooth, rbevel, lathe)

WOOD, WOOD_D, WOOD_L = 'b0743a', '7e4e26', 'd09a5a'
STONE = 'c9c1b3'
PLASTER = 'fbefd6'
THATCH, THATCH_D = 'f4b833', 'c98a1e'
SOIL, SOIL_L = '4e2d18', '6b3f22'
LEAF_D, LEAF_L = '3f9a2c', 'a8e05a'


# ------------------------------------------------------------------ materials
def thatch_mat(axis='Y'):
    """Golden straw: bands of darker strand grooves running down-slope + noise; slight bump."""
    key = 'thatch_' + axis
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.9
    for nm in ('Specular IOR Level', 'Specular'):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = 0.15
            break
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = axis
    wave.inputs['Scale'].default_value = 9.0
    wave.inputs['Distortion'].default_value = 4.0
    wave.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], wave.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = hexrgb(THATCH_D) + (1,)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = hexrgb(THATCH) + (1,)
    nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.35
    nt.links.new(wave.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def foliage(dark=LEAF_D, light=LEAF_L, lo=0.15, hi=0.95):
    return mat_grad(dark, light, 0.85, lo, hi)


# ------------------------------------------------------------------ generic chunky pieces
def cbox(x0, y0, z0, x1, y1, z1, material, r=0.025, seg=3, taper=0.0):
    ob = box(x0, y0, z0, x1, y1, z1, material, taper=taper)
    rbevel(ob, r, seg)
    return ob


def ccyl(cx, cy, z0, rad, h, material, verts=16, r_top=None, axis='Z', bev=0.015):
    ob = cyl(cx, cy, z0, rad, h, material, verts=verts, r_top=r_top, axis=axis)
    rbevel(ob, bev, 2)
    return ob


def sblob(cx, cy, cz, rx, ry, rz, material, seed=0, jitter=0.06, subdiv=2):
    ob = blob(cx, cy, cz, rx, ry, rz, material, subdiv=subdiv, jitter=jitter, seed=seed)
    smooth(ob)
    return ob


def fence2(p0, p1, n_posts, post_h=0.2, post_w=0.07):
    pm, rm = mat(WOOD, 0.8), mat(WOOD_L, 0.8)
    (x0, y0), (x1, y1) = p0, p1
    for i in range(n_posts):
        t = i / (n_posts - 1)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        cbox(x - post_w / 2, y - post_w / 2, 0, x + post_w / 2, y + post_w / 2, post_h, pm, r=0.018)
    L = math.hypot(x1 - x0, y1 - y0)
    ang = math.atan2(y1 - y0, x1 - x0)
    for zr in (post_h * 0.42, post_h * 0.8):
        ob = cbox(0, -0.022, zr - 0.028, L, 0.022, zr + 0.028, rm, r=0.016)
        ob.rotation_euler = (0, 0, ang)
        ob.location = (x0, y0, 0)


def barrel(x, y, s=1.0):
    prof = [(0.085 * s, 0), (0.1 * s, 0.06 * s), (0.105 * s, 0.12 * s), (0.1 * s, 0.18 * s), (0.085 * s, 0.24 * s)]
    lathe(prof, mat(WOOD, 0.8), verts=14, cx=x, cy=y)
    for z in (0.045, 0.195):
        lathe([(0.099 * s, z * s), (0.104 * s, z * s + 0.012), (0.099 * s, z * s + 0.024)], mat('6e6a66', 0.5),
              verts=14, cx=x, cy=y)
    lathe([(0.08 * s, 0.235 * s), (0.0, 0.245 * s)], mat(WOOD_L, 0.8), verts=14, cx=x, cy=y)


def crate(x, y, z=0.0, s=0.18, rot=0.0):
    o = cbox(-s / 2, -s / 2, 0, s / 2, s / 2, s, mat('d9a464', 0.8), r=0.015)
    parts = [o]
    for zz in (0.0, s - 0.035):
        parts.append(cbox(-s / 2 - 0.006, -s / 2 - 0.006, zz, s / 2 + 0.006, s / 2 + 0.006, zz + 0.03, mat(WOOD_D, 0.8),
                          r=0.008))
    parts.append(cbox(-s / 2 + 0.01, -s / 2 + 0.01, s - 0.01, s / 2 - 0.01, s / 2 - 0.01, s + 0.008, mat('e8b878', 0.8),
                      r=0.01))
    bpy.context.view_layer.update()
    M = mathutils.Matrix.Translation((x, y, z)) @ mathutils.Matrix.Rotation(rot, 4, 'Z')
    for p in parts:
        p.matrix_world = M @ p.matrix_world


def sack(x, y, s=1.0, col='eadcb8'):
    sblob(x, y, 0.09 * s, 0.09 * s, 0.08 * s, 0.1 * s, mat(col, 0.95), seed=int(x * 50), jitter=0.05)
    ccyl(x, y, 0.17 * s, 0.035 * s, 0.05 * s, mat(col, 0.95), verts=8, r_top=0.05 * s)
    ccyl(x, y, 0.165 * s, 0.04 * s, 0.015, mat('a0662f', 0.8), verts=8)


def log_pile(x, y, axis='X', n=(3, 2, 1), r=0.06, L=0.28):
    for row, cnt in enumerate(n):
        for i in range(cnt):
            off = (i - (cnt - 1) / 2) * 2 * r * 1.02
            z = r + row * r * 1.7
            if axis == 'X':
                ccyl(x, y + off, z, r, L, mat(WOOD_D, 0.9), verts=10, axis='X', bev=0.01)
                cyl(x - 0.004, y + off, z, r * 0.8, 0.006, mat('ecc58e', 0.8), verts=10, axis='X')
            else:
                ccyl(x + off, y, z, r, L, mat(WOOD_D, 0.9), verts=10, axis='Y', bev=0.01)
                cyl(x + off, y - 0.004, z, r * 0.8, 0.006, mat('ecc58e', 0.8), verts=10, axis='Y')


def lantern(x, y, z):
    ccyl(x, y, z, 0.035, 0.07, mat('ffd36b', 0.4, emit=2.0), verts=8)
    ccyl(x, y, z + 0.07, 0.045, 0.02, mat('3a3a3a', 0.6), verts=8, r_top=0.01)


def flowers(x, y, z, n=4, spread=0.1, seed=0, axis='X'):
    r = random.Random(seed)
    for k in range(n):
        t = (k - (n - 1) / 2) / max(1, n - 1)
        fx = x + (t * spread if axis == 'X' else 0)
        fy = y + (t * spread if axis == 'Y' else 0)
        sblob(fx, fy, z, 0.035, 0.035, 0.03, foliage(), seed=k, jitter=0.1, subdiv=1)
        sblob(fx, fy, z + 0.03, 0.022, 0.022, 0.02, mat(r.choice(['ff5a6e', 'ffd23f', 'ffffff', 'ff8fc0']), 0.6),
              seed=k + 9, jitter=0.0, subdiv=2)


def window2(x, y, z, w, h, face, shutter='4fae4a', flower_box=True):
    """Oversized window with chunky frame, cross bars, shutters, flower box. face '-Y' or '-X'."""
    g = mat('9fdcf5', 0.1, spec=0.7)
    fm = mat(WOOD_D, 0.8)
    t = 0.035
    if face == '-Y':
        cbox(x - w / 2 - t, y - 0.035, z - h / 2 - t, x + w / 2 + t, y + 0.01, z + h / 2 + t, fm, r=0.012)
        box(x - w / 2, y - 0.045, z - h / 2, x + w / 2, y - 0.03, z + h / 2, g)
        cbox(x - 0.012, y - 0.055, z - h / 2, x + 0.012, y - 0.035, z + h / 2, fm, r=0.005)
        cbox(x - w / 2, y - 0.055, z - 0.012, x + w / 2, y - 0.035, z + 0.012, fm, r=0.005)
        if shutter:
            for sx in (x - w / 2 - t - w * 0.42, x + w / 2 + t):
                cbox(sx, y - 0.04, z - h / 2, sx + w * 0.42, y - 0.005, z + h / 2, mat(shutter, 0.8), r=0.01)
        if flower_box:
            cbox(x - w / 2 - t, y - 0.1, z - h / 2 - t - 0.07, x + w / 2 + t, y, z - h / 2 - t, mat(WOOD, 0.8), r=0.012)
            flowers(x, y - 0.05, z - h / 2 - t + 0.005, n=4, spread=w * 0.8, seed=int(x * 97), axis='X')
    else:
        cbox(x - 0.01, y - w / 2 - t, z - h / 2 - t, x + 0.035, y + w / 2 + t, z + h / 2 + t, fm, r=0.012)
        box(x - 0.045 + 0.015, y - w / 2, z - h / 2, x - 0.03 + 0.015, y + w / 2, z + h / 2, g)
        cbox(x - 0.04, y - 0.012, z - h / 2, x - 0.02, y + 0.012, z + h / 2, fm, r=0.005)
        cbox(x - 0.04, y - w / 2, z - 0.012, x - 0.02, y + w / 2, z + 0.012, fm, r=0.005)
        if shutter:
            for sy in (y - w / 2 - t - w * 0.42, y + w / 2 + t):
                cbox(x - 0.04, sy, z - h / 2, x - 0.005, sy + w * 0.42, z + h / 2, mat(shutter, 0.8), r=0.01)
        if flower_box:
            cbox(x - 0.1, y - w / 2 - t, z - h / 2 - t - 0.07, x, y + w / 2 + t, z - h / 2 - t, mat(WOOD, 0.8), r=0.012)
            flowers(x - 0.05, y, z - h / 2 - t + 0.005, n=4, spread=w * 0.8, seed=int(y * 97), axis='Y')


def door2(x, y, z, w, h, col='4fae4a', face='-Y'):
    fm = mat(WOOD_D, 0.8)
    if face == '-Y':
        cbox(x - w / 2 - 0.04, y - 0.04, z, x + w / 2 + 0.04, y + 0.01, z + h + 0.04, fm, r=0.015)
        cbox(x - w / 2, y - 0.06, z, x + w / 2, y - 0.03, z + h, mat(col, 0.7), r=0.012)
        for k in (1, 2):
            box(x - w / 2 + k * w / 3 - 0.004, y - 0.065, z + 0.02, x - w / 2 + k * w / 3 + 0.004, y - 0.055, z + h - 0.02,
                mat('3d8a38', 0.8))
        sblob(x + w * 0.3, y - 0.075, z + h * 0.45, 0.018, 0.012, 0.018, mat('ffd23f', 0.3), jitter=0)
        cbox(x - w / 2 - 0.1, y - 0.2, 0, x + w / 2 + 0.1, y + 0.01, z, mat(STONE, 0.9), r=0.02)


# ------------------------------------------------------------------ thatch roof (chunky straw rows)
def thatch_roof2(x0, x1, y0, y1, z_eave, z_ridge, overhang=0.24, rows=4, ridge_axis='Y', seed=0, thick=0.07,
                 material=None, rag_max=0.045, ridge_mat=None, ridge_r=0.1):
    """Each slope = `rows` overlapping chunky straw slabs with ragged lower edges; fat ridge roll on top."""
    rng = random.Random(seed)
    tm = material or thatch_mat('Y' if ridge_axis == 'Y' else 'X')
    rm = ridge_mat or tm
    if ridge_axis == 'Y':
        mid, half = (x0 + x1) / 2, (x1 - x0) / 2
        u0, u1 = y0 - overhang * 0.8, y1 + overhang * 0.8
    else:
        mid, half = (y0 + y1) / 2, (y1 - y0) / 2
        u0, u1 = x0 - overhang * 0.8, x1 + overhang * 0.8
    slope = (z_ridge - z_eave) / half
    for side in (-1, 1):
        # eave point (across coordinate a, height z) and ridge point
        a_e = mid + side * (half + overhang)
        z_e = z_eave - slope * overhang
        a_r, z_r = mid, z_ridge
        V = Vector((a_r - a_e, z_r - z_e))
        Lv = V.length
        Vn = V / Lv
        Wn = Vector((-Vn.y, Vn.x)) if side < 0 else Vector((Vn.y, -Vn.x))
        if Wn.y < 0:
            Wn = -Wn
        M = 14
        for k in range(rows):
            t0 = max(0.0, k / rows - 0.04)
            t1 = min(1.0, (k + 1) / rows + 0.12)
            woff = (k * 0.022) + 0.0
            verts, faces = [], []
            for i in range(M + 1):
                u = u0 + (u1 - u0) * i / M
                rag = rng.uniform(0.0, rag_max) if 0 < i < M else min(0.02, rag_max)
                for (tt, ww, rg) in ((t0, 0, rag), (t1, 0, 0), (t1, thick, 0), (t0, thick, rag)):
                    p = Vector((a_e, z_e)) + Vn * (tt * Lv - rg) + Wn * (ww + woff)
                    if ridge_axis == 'Y':
                        verts.append((p.x, u, p.y))
                    else:
                        verts.append((u, p.x, p.y))
            for i in range(M):
                a, b = i * 4, (i + 1) * 4
                faces += [(a + 0, b + 0, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2), (a + 2, b + 2, b + 3, a + 3),
                          (a + 3, b + 3, b + 0, a + 0)]
            faces += [(0, 1, 2, 3), (M * 4 + 3, M * 4 + 2, M * 4 + 1, M * 4 + 0)]
            ob = mesh_obj('thatch', verts, faces, tm)
            rbevel(ob, 0.02, 3)
    # ridge roll
    if ridge_axis == 'Y':
        ccyl(mid, u0 - 0.03, z_ridge + 0.06 * ridge_r / 0.1, ridge_r, (u1 - u0) + 0.06, rm, verts=12, axis='Y', bev=0.03)
    else:
        ccyl(u0 - 0.03, mid, z_ridge + 0.06 * ridge_r / 0.1, ridge_r, (u1 - u0) + 0.06, rm, verts=12, axis='X', bev=0.03)


# ================================================================== tiles (3D tufts only; ground is painted)
def tuft(x, y, s, seed, dark='4a9a2c', light='a6dc5c'):
    r = random.Random(seed)
    m = mat_grad(dark, light, 0.8, 0.0, 1.0)
    for k in range(r.randint(4, 6)):
        a = r.uniform(0, math.tau)
        lean = r.uniform(0.25, 0.55)
        h = s * r.uniform(0.75, 1.15)
        bx, by = x + math.cos(a) * s * 0.12, y + math.sin(a) * s * 0.12
        w = s * 0.2
        pa = a + math.pi / 2
        tip = (bx + math.cos(a) * h * lean, by + math.sin(a) * h * lean, h)
        mid = ((bx + tip[0]) / 2, (by + tip[1]) / 2, h * 0.5)
        ob = mesh_obj('blade', [(bx + math.cos(pa) * w, by + math.sin(pa) * w, 0), (bx - math.cos(pa) * w, by - math.sin(pa) * w, 0),
                                (mid[0] - math.cos(pa) * w * 0.6, mid[1] - math.sin(pa) * w * 0.6, mid[2]),
                                tip, (mid[0] + math.cos(pa) * w * 0.6, mid[1] + math.sin(pa) * w * 0.6, mid[2])],
                       [(0, 1, 2, 3, 4)], m)
        smooth(ob)


def build_tile_props(kind, variant=1):
    shadow_catcher(4, 0.5, 0.5)
    if kind not in ('grass', 'forest'):
        return dict(w=256, h=128, origin=(0, 0, 0), bottom_px=0, tile=True, paint=(kind, variant))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            r = random.Random(100 + variant)
            for t in range(1 + variant):
                x, y = r.uniform(0.1, 0.9), r.uniform(0.1, 0.9)
                tuft(dx + x, dy + y, 0.075, seed=t * 13 + variant)
            if kind == 'grass' and variant >= 2:
                for t in range(1):
                    x, y = r.uniform(0.15, 0.85), r.uniform(0.15, 0.85)
                    c = r.choice(['ffffff', 'ffe066', 'ff8fc0'])
                    cyl(dx + x, dy + y, 0.0, 0.007, 0.05, mat('3f8f2f'), verts=5)
                    sblob(dx + x, dy + y, 0.055, 0.028, 0.028, 0.016, mat(c, 0.6), seed=t, jitter=0.0)
                    sblob(dx + x, dy + y, 0.065, 0.011, 0.011, 0.008, mat('f5b82e', 0.6), seed=t, jitter=0.0)
    return dict(w=256, h=128, origin=(0, 0, 0), bottom_px=0, tile=True, paint=(kind, variant))


# ================================================================== field + carrots
FIELD = (0.17, 1.83, 0.17, 1.83)
ROWS = 5


def build_field2():
    x0, x1, y0, y1 = FIELD
    cbox(x0 - 0.02, y0 - 0.02, 0, x1 + 0.02, y1 + 0.02, 0.05, mat(SOIL, 0.95), r=0.03)
    ys = []
    for k in range(ROWS):
        yc = y0 + (y1 - y0) * (k + 0.5) / ROWS
        ys.append(yc)
        ob = ccyl(x0 + 0.05, yc, 0.045, 0.1, x1 - x0 - 0.1, mat(SOIL_L, 0.95), verts=12, axis='X', bev=0.03)
        ob.scale = (1, 1, 1)
    # flatten furrow cylinders into mounds
    for ob in [o for o in bpy.context.scene.objects if o.name.startswith('cyl')]:
        ob.scale.x = 0.55  # local X of an X-axis cylinder = world Z -> low rounded mound
    e = 0.07
    fence2((e, e), (2 - e, e), 6)
    fence2((e, e), (e, 2 - e), 6)
    fence2((2 - e, e), (2 - e, 2 - e), 6)
    fence2((e, 2 - e), (2 - e, 2 - e), 6)
    return ys


def carrot2(x, y, seed):
    r = random.Random(seed)
    # orange top poking out of the mound
    ox, oy = x - 0.035, y - 0.035   # orange top in front (toward the camera), leaves behind
    lathe([(0.07, 0.03), (0.078, 0.075), (0.066, 0.115), (0.04, 0.135), (0.0, 0.14)], mat('ff7f16', 0.5),
          verts=14, cx=ox, cy=oy)
    x, y = x + 0.02, y + 0.02
    # bushy leaves (behind / above the top)
    fm = foliage('3f9a2c', 'b4ea62', 0.1, 0.95)
    for k, (dx, dy, dz, s) in enumerate(((0.01, 0.03, 0.2, 0.065), (-0.035, 0.0, 0.17, 0.05), (0.04, -0.005, 0.165, 0.05),
                                         (0.0, 0.0, 0.25, 0.045))):
        sblob(x + dx, y + dy, dz, s, s, s * 1.15, fm, seed=seed * 5 + k, jitter=0.12, subdiv=2)
    for k in range(3):
        a = k * math.tau / 3 + r.uniform(0, 1)
        cyl(x + math.cos(a) * 0.01, y + math.sin(a) * 0.01, 0.1, 0.008, 0.08, mat('4f9e30'), verts=5)


def carrots_on(ys):
    x0, x1 = FIELD[0], FIELD[1]
    n = 6
    for ri, y in enumerate(ys):
        for i in range(n):
            carrot2(x0 + 0.14 + (x1 - x0 - 0.28) * i / (n - 1), y, seed=ri * 10 + i)


def build_field_sprite2():
    shadow_catcher(6, 1, 1)
    build_field2()
    return dict(w=512, h=320, origin=(0, 0, 0), bottom_px=0)


def build_field_carrots2():
    shadow_catcher(6, 1, 1)
    carrots_on(build_field2())
    return dict(w=512, h=320, origin=(0, 0, 0), bottom_px=0)


def build_carrots_only2():
    ys = build_field2()
    for ob in list(bpy.context.scene.objects):
        if ob.type == 'MESH':
            ob.is_holdout = True
    carrots_on(ys)
    return dict(w=512, h=320, origin=(0, 0, 0), bottom_px=0)


# ================================================================== house
def build_house2(overhang=0.26):
    shadow_catcher(8, 1, 1)
    x0, x1, y0, y1 = 0.36, 1.66, 0.5, 1.62
    zb, ze, zr = 0.1, 0.52, 1.12
    cbox(x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, zb, mat(STONE, 0.9), r=0.035)
    walls = gable_wall(x0, x1, y0, y1, zb, ze, zr, mat(PLASTER, 0.9), ridge_axis='Y')
    rbevel(walls, 0.02, 2)
    tm = mat(WOOD_D, 0.85)
    for x in (x0, x1):
        for y in (y0, y1):
            cbox(x - 0.045, y - 0.045, zb, x + 0.045, y + 0.045, ze, tm, r=0.015)
    cbox(x0 - 0.04, y0 - 0.045, ze - 0.06, x1 + 0.04, y0 + 0.01, ze, tm, r=0.012)
    cbox(x0 - 0.045, y0 - 0.04, ze - 0.06, x0 + 0.01, y1 + 0.04, ze, tm, r=0.012)
    xm = (x0 + x1) / 2
    # gable timber on -Y face
    cbox(xm - 0.03, y0 - 0.03, ze, xm + 0.03, y0 + 0.01, zr - 0.08, tm, r=0.01)
    thatch_roof2(x0, x1, y0, y1, ze, zr, overhang=overhang, rows=4, ridge_axis='Y', seed=3)
    door2(xm, y0, zb, 0.3, 0.42, col='4fae4a')
    lantern(xm + 0.25, y0 - 0.05, zb + 0.34)
    window2(x0 + 0.28, y0, zb + 0.24, 0.2, 0.2, '-Y', flower_box=True)
    window2(x1 - 0.28, y0, zb + 0.24, 0.2, 0.2, '-Y', flower_box=True)
    window2(x0, (y0 + y1) / 2, zb + 0.24, 0.26, 0.2, '-X', flower_box=True)
    # chimney (back slope)
    cbox(x1 - 0.42, y1 - 0.5, ze, x1 - 0.2, y1 - 0.28, zr + 0.3, mat(STONE, 0.9), r=0.03)
    cbox(x1 - 0.45, y1 - 0.53, zr + 0.26, x1 - 0.17, y1 - 0.25, zr + 0.34, mat('9c9488', 0.9), r=0.02)
    # props
    log_pile(0.12, 0.95, axis='X', n=(3, 2, 1), r=0.06, L=0.3)
    barrel(x1 + 0.16, y0 + 0.08)
    crate(x1 + 0.2, y0 + 0.36, 0, 0.17, rot=0.3)
    sack(x0 + 0.02, y0 - 0.26, 1.0)
    for k, (px, py) in enumerate(((xm + 0.03, 0.2), (xm - 0.07, 0.06))):
        cbox(px - 0.07, py - 0.05, 0, px + 0.07, py + 0.05, 0.02, mat('ddd6ca', 0.9), r=0.015)
    return dict(w=512, h=512, origin=(0, 0, 0), bottom_px=0)


# ================================================================== coop
def build_coop2(overhang=0.22):
    shadow_catcher(8, 1, 1)
    cbox(0.12, 0.12, 0, 1.88, 0.95, 0.02, mat('f0cc68', 0.95), r=0.01)  # straw yard
    e = 0.1
    fence2((e, e), (1.9, e), 7, post_h=0.17)
    fence2((e, e), (e, 0.98), 4, post_h=0.17)
    fence2((1.9, e), (1.9, 0.98), 4, post_h=0.17)
    x0, x1, y0, y1 = 0.38, 1.62, 1.0, 1.8
    zb, ze, zr = 0.16, 0.56, 0.98
    for x in (x0 + 0.07, x1 - 0.07):
        for y in (y0 + 0.07, y1 - 0.07):
            cbox(x - 0.045, y - 0.045, 0, x + 0.045, y + 0.045, zb + 0.02, mat(WOOD_D, 0.9), r=0.015)
    walls = gable_wall(x0, x1, y0, y1, zb, ze, zr, mat('d6955a', 0.85), ridge_axis='X')
    rbevel(walls, 0.02, 2)
    for k in range(1, 9):
        x = x0 + (x1 - x0) * k / 9
        box(x - 0.006, y0 - 0.01, zb + 0.02, x + 0.006, y0, ze - 0.02, mat('b0743a', 0.9))
    for x in (x0, x1):
        cbox(x - 0.04, y0 - 0.04, zb, x + 0.04, y0 + 0.04, ze, mat(WOOD_D, 0.85), r=0.015)
    thatch_roof2(x0, x1, y0, y1, ze, zr, overhang=overhang, rows=3, ridge_axis='X', seed=5)
    xm = (x0 + x1) / 2
    cbox(xm - 0.13, y0 - 0.03, zb, xm + 0.13, y0 + 0.005, zb + 0.28, mat(WOOD_D, 0.8), r=0.012)
    box(xm - 0.09, y0 - 0.04, zb + 0.01, xm + 0.09, y0 - 0.02, zb + 0.23, mat('2b1a0e', 0.9))
    ramp = cbox(xm - 0.12, -0.25, -0.012, xm + 0.12, 0.25, 0.012, mat(WOOD_L, 0.85), r=0.008)
    ramp.rotation_euler = (math.atan2(zb, 0.45), 0, 0)
    ramp.location = (0, y0 - 0.22, zb / 2 + 0.005)
    window2(x0, (y0 + y1) / 2, zb + 0.24, 0.16, 0.14, '-X', shutter='e2483d', flower_box=False)
    # props
    cbox(1.25, 0.32, 0, 1.72, 0.46, 0.09, mat(WOOD, 0.85), r=0.02)
    box(1.28, 0.35, 0.06, 1.69, 0.43, 0.095, mat('ffd86b', 0.9))
    lathe([(0.12, 0.0), (0.15, 0.08), (0.14, 0.09), (0.0, 0.07)], mat(WOOD_L, 0.9), verts=12, cx=0.42, cy=0.42)
    for k, (ex, ey) in enumerate(((0.38, 0.4), (0.46, 0.44), (0.42, 0.34))):
        sblob(ex, ey, 0.11, 0.04, 0.04, 0.05, mat('fff3dd', 0.5), seed=k, jitter=0.0)
    sack(1.78, 1.2, 0.9)
    crate(1.75, 1.6, 0, 0.16)
    lantern(x1 + 0.0, y0 - 0.06, ze - 0.12)
    return dict(w=512, h=448, origin=(0, 0, 0), bottom_px=0)


# ================================================================== trees
def build_pine2(scale=1.3, seed=1, dark='256e34', light='9ccf4a'):
    shadow_catcher(4, 0.5, 0.5)
    cx, cy, s = 0.5, 0.5, scale
    lathe([(0.09 * s, 0), (0.07 * s, 0.05 * s), (0.06 * s, 0.3 * s)], mat('7a4a22', 0.9), verts=8, cx=cx, cy=cy)
    tiers = [(0.16, 0.46, 0.5), (0.42, 0.38, 0.45), (0.65, 0.3, 0.4), (0.86, 0.21, 0.36)]
    fm = mat_grad(dark, light, 0.85, 0.05, 1.0)
    r = random.Random(seed)
    for i, (z, R, h) in enumerate(tiers):
        z, R, h = z * s, R * s, h * s
        prof = [(R * 0.55, z), (R * 0.93, z + 0.012 * s), (R, z + 0.045 * s), (R * 0.82, z + h * 0.3),
                (R * 0.5, z + h * 0.62), (R * 0.18, z + h * 0.88), (0.0, z + h)]
        lathe(prof, fm, verts=14, cx=cx, cy=cy, rot=r.uniform(0, 1))
    return dict(w=384, h=448, origin=(0, 0, 0), bottom_px=0, pivot=(192, 64))


def build_round_tree2(seed=2, dark='3f8f2a', light='b5e05a'):
    shadow_catcher(4, 0.5, 0.5)
    cx, cy = 0.5, 0.5
    lathe([(0.11, 0), (0.08, 0.06), (0.065, 0.3), (0.06, 0.5)], mat('8a5a2e', 0.9), verts=8, cx=cx, cy=cy)
    fm = mat_grad(dark, light, 0.85, 0.1, 0.95)
    for i, (dx, dy, z, rr) in enumerate(((0.0, 0.05, 0.86, 0.33), (-0.17, -0.1, 0.68, 0.25), (0.16, -0.12, 0.66, 0.24))):
        sblob(cx + dx, cy + dy, z, rr, rr, rr * 0.92, fm, seed=seed + i, jitter=0.05, subdiv=3)
    return dict(w=384, h=384, origin=(0, 0, 0), bottom_px=0, pivot=(192, 64))


# ================================================================== worker (chunky chibi, 1.25x)
def build_worker2():
    shadow_catcher(3, 0, 0)
    S = 1.25
    parts = []

    def P(ob):
        parts.append(ob)
        return ob
    skin, denim, shirt, boot = mat('f7c49c', 0.6), mat('3f7ee0', 0.7), mat('f04a3c', 0.7), mat('6b4226', 0.7)
    for sx in (-0.06, 0.06):
        P(sblob(sx * S, -0.01 * S, 0.03 * S, 0.05 * S, 0.065 * S, 0.035 * S, boot, jitter=0))
        P(ccyl(sx * S, 0, 0.04 * S, 0.045 * S, 0.12 * S, denim, verts=10, bev=0.01))
    P(sblob(0, 0, 0.25 * S, 0.12 * S, 0.1 * S, 0.12 * S, shirt, jitter=0))               # round torso
    P(sblob(0, -0.02 * S, 0.2 * S, 0.12 * S, 0.095 * S, 0.075 * S, denim, jitter=0))     # pants
    P(cbox(-0.075 * S, -0.105 * S, 0.17 * S, 0.075 * S, -0.06 * S, 0.3 * S, denim, r=0.02))  # bib
    for sx in (-1, 1):
        a = P(ccyl(sx * 0.125 * S, 0, 0.17 * S, 0.035 * S, 0.14 * S, shirt, verts=10, bev=0.01))
        P(sblob(sx * 0.13 * S, -0.005, 0.15 * S, 0.042 * S, 0.042 * S, 0.042 * S, skin, jitter=0))
        P(sblob(sx * 0.055 * S, -0.108 * S, 0.27 * S, 0.014 * S, 0.008 * S, 0.014 * S, mat('ffd23f', 0.3), jitter=0))
    # big head
    P(sblob(0, 0, 0.5 * S, 0.15 * S, 0.14 * S, 0.14 * S, skin, jitter=0, subdiv=3))
    for sx in (-0.05, 0.05):
        P(sblob(sx * S, -0.132 * S, 0.5 * S, 0.016 * S, 0.01 * S, 0.024 * S, mat('2b1c12', 0.3), jitter=0))
        P(sblob(sx * 1.7 * S, -0.115 * S, 0.45 * S, 0.026 * S, 0.008 * S, 0.016 * S, mat('ff8f80', 0.7), jitter=0))
    P(sblob(0, -0.14 * S, 0.46 * S, 0.02 * S, 0.015 * S, 0.017 * S, mat('eea07c', 0.6), jitter=0))
    P(sblob(0, 0.02 * S, 0.57 * S, 0.145 * S, 0.13 * S, 0.06 * S, mat('8a4f22', 0.9), jitter=0))  # hair
    # straw hat
    P(lathe([(0.26 * S, 0.6 * S), (0.27 * S, 0.615 * S), (0.2 * S, 0.63 * S), (0.12 * S, 0.64 * S),
             (0.12 * S, 0.72 * S), (0.1 * S, 0.76 * S), (0.0, 0.77 * S)], mat(THATCH, 0.85), verts=16))
    P(lathe([(0.123 * S, 0.638 * S), (0.123 * S, 0.672 * S)], mat('e2483d', 0.7), verts=16))
    rot = mathutils.Matrix.Rotation(math.radians(-45), 4, 'Z')
    bpy.context.view_layer.update()
    for ob in parts:
        ob.matrix_world = rot @ ob.matrix_world
    return dict(w=160, h=224, origin=(0, 0, 0), bottom_px=16, pivot=(80, 16))
