"""Production models in the approved v2 style (stylized low-poly, chunky bevels, gradient foliage).

Every builder returns a spec dict: w, h (canvas px), origin (world point projected to (w/2, bottom_px)),
bottom_px, optional pivot (px from bottom-left; default (w/2, 0)).
Footprint sprites (bld_/deco_): N x N footprint on [0,N]^2, corner (0,0) at the canvas bottom-center.
Tile-centred objects (obj_/char_/animal_): modelled around the given center; pivot = ground contact point.
"""
import math
import random

import bpy
import bmesh
import mathutils
from mathutils import Vector, Matrix

from lib3d import (mat, hexrgb, mesh_obj, box, cyl, blob, gable_wall, shadow_catcher, mat_grad, smooth, rbevel,
                   lathe)
from models2 import (cbox, ccyl, sblob, fence2, barrel, crate, sack, log_pile, lantern, flowers, window2, door2,
                     thatch_roof2, thatch_mat, foliage, tuft, carrot2, build_field2, FIELD, ROWS,
                     WOOD, WOOD_D, WOOD_L, STONE, PLASTER, THATCH, THATCH_D, SOIL, SOIL_L, LEAF_D, LEAF_L)
import models2 as M2

FIELD_W, FIELD_H = 512, 384


# ------------------------------------------------------------------ generic helpers
class grab:
    """with grab() as g: ...  -> g.objs = objects created inside the block."""
    def __enter__(self):
        self.before = {o.name for o in bpy.context.scene.objects}
        return self

    def __exit__(self, *a):
        self.objs = [o for o in bpy.context.scene.objects if o.name not in self.before]


def xform(objs, M):
    bpy.context.view_layer.update()
    for ob in objs:
        ob.matrix_world = M @ ob.matrix_world


def about(pivot, R):
    p = Vector(pivot)
    return Matrix.Translation(p) @ R @ Matrix.Translation(-p)


def leaf(x, y, z, length, width, yaw, pitch, material, seed=0, thick=0.3):
    """Flattened ellipsoid leaf from base (x,y,z) pointing along yaw (deg from +X), pitched up by pitch deg."""
    ob = sblob(0, 0, 0, length / 2, width / 2, width * thick, material, seed=seed, jitter=0.05, subdiv=2)
    ya, pa = math.radians(yaw), math.radians(pitch)
    d = Vector((math.cos(ya) * math.cos(pa), math.sin(ya) * math.cos(pa), math.sin(pa)))
    ob.rotation_euler = (0, -pa, ya)
    ob.location = Vector((x, y, z)) + d * length * 0.45
    return ob


def extrude_poly(pts, thick, material, name='ext', bev=0.02, seg=3):
    """2D polygon (x, z) in the XZ plane, extruded along Y (front face normal = -Y)."""
    n = len(pts)
    v = [(p[0], -thick / 2, p[1]) for p in pts] + [(p[0], thick / 2, p[1]) for p in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, n + j, n + i))
    ob = mesh_obj(name, v, f, material)
    if bev:
        rbevel(ob, bev, seg)
    return ob


def torus_arc(R, r, a0, a1, material, seg=20, rseg=10, name='tor'):
    """Torus arc in the XZ plane around the origin (angles in radians, 0 = +X)."""
    vs, fs = [], []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        c = Vector((math.cos(a) * R, 0, math.sin(a) * R))
        rad = Vector((math.cos(a), 0, math.sin(a)))
        for k in range(rseg):
            b = k * math.tau / rseg
            vs.append(tuple(c + rad * math.cos(b) * r + Vector((0, 1, 0)) * math.sin(b) * r))
    for i in range(seg):
        for k in range(rseg):
            kk = (k + 1) % rseg
            fs.append((i * rseg + k, i * rseg + kk, (i + 1) * rseg + kk, (i + 1) * rseg + k))
    ob = mesh_obj(name, vs, fs, material)
    smooth(ob)
    return ob


def ribbed(ob, cx, cy, n=8, amt=0.08):
    """Radial ribs on a lathe object (pumpkin)."""
    for v in ob.data.vertices:
        dx, dy = v.co.x - cx, v.co.y - cy
        a = math.atan2(dy, dx)
        k = 1 + amt * (math.cos(n * a) * 0.5 + 0.5) - amt
        v.co.x, v.co.y = cx + dx * k, cy + dy * k
    return ob


def shingle_mat(light, dark, axis='Z', scale=11.0, name=None):
    """Roof shingles: horizontal bands (light/dark) with mild noise."""
    key = name or 'sh_%s_%s_%s' % (light, dark, axis)
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.8
    for nm in ('Specular IOR Level', 'Specular'):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = 0.2
            break
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = axis
    wave.wave_profile = 'SAW'
    wave.inputs['Scale'].default_value = scale
    wave.inputs['Distortion'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], wave.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hexrgb(dark) + (1,)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = hexrgb(light) + (1,)
    nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    nt.links.new(wave.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def tiled_roof(x0, x1, y0, y1, ze, zr, light, dark, overhang=0.14, rows=5, ridge_axis='Y', seed=0, ridge=None):
    sm = mat(light, 0.75)
    thatch_roof2(x0, x1, y0, y1, ze, zr, overhang=overhang, rows=rows, ridge_axis=ridge_axis, seed=seed, thick=0.05,
                 material=shingle_mat(light, dark), rag_max=0.0, ridge_mat=mat(ridge or dark, 0.8), ridge_r=0.06)
    return sm


def planks_face(x0, x1, y, z0, z1, n, material, face='-Y', w=0.012):
    """Vertical batten strips on a wall face (face '-Y' at y, or '-X' with x0..x1 meaning y-range at x=y)."""
    for k in range(1, n):
        t = k / n
        if face == '-Y':
            x = x0 + (x1 - x0) * t
            box(x - w, y - 0.012, z0, x + w, y + 0.002, z1, material)
        else:
            yy = x0 + (x1 - x0) * t
            box(y - 0.012, yy - w, z0, y + 0.002, yy + w, z1, material)


def hay_bale(x, y, z=0.0, sx=0.3, sy=0.2, sz=0.18, rot=0.0):
    ob = cbox(-sx / 2, -sy / 2, 0, sx / 2, sy / 2, sz, thatch_mat('X'), r=0.045)
    b1 = cbox(-sx * 0.3 - 0.012, -sy / 2 - 0.006, -0.003, -sx * 0.3 + 0.012, sy / 2 + 0.006, sz + 0.006, mat('a0662f'), r=0.004)
    b2 = cbox(sx * 0.3 - 0.012, -sy / 2 - 0.006, -0.003, sx * 0.3 + 0.012, sy / 2 + 0.006, sz + 0.006, mat('a0662f'), r=0.004)
    xform([ob, b1, b2], Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z'))


def milk_can(x, y, s=1.0):
    prof = [(0.07 * s, 0), (0.075 * s, 0.02 * s), (0.075 * s, 0.16 * s), (0.05 * s, 0.2 * s), (0.04 * s, 0.24 * s),
            (0.048 * s, 0.25 * s), (0.048 * s, 0.27 * s), (0.0, 0.275 * s)]
    lathe(prof, mat('c9d3dc', 0.35, spec=0.6), verts=16, cx=x, cy=y)
    lathe([(0.077 * s, 0.1 * s), (0.077 * s, 0.13 * s)], mat('4f86c6', 0.5), verts=16, cx=x, cy=y)


def flower_patch(x, y, n, spread, seed, z=0.0, cols=('ff5a6e', 'ffd23f', 'ffffff', 'ff8fc0', 'b07cff'), s=1.0):
    r = random.Random(seed)
    lm = foliage('3f8f2a', '8fd052')
    for k in range(n):
        fx, fy = x + r.uniform(-spread, spread), y + r.uniform(-spread, spread)
        h = r.uniform(0.05, 0.1) * s
        sblob(fx, fy, z + h * 0.5, 0.04 * s, 0.04 * s, h * 0.6, lm, seed=k, jitter=0.15, subdiv=1)
        c = mat(r.choice(cols), 0.6)
        for j in range(5):
            a = j * math.tau / 5 + r.uniform(0, 1)
            sblob(fx + math.cos(a) * 0.022 * s, fy + math.sin(a) * 0.022 * s, z + h + 0.02 * s, 0.019 * s, 0.019 * s,
                  0.012 * s, c, jitter=0, subdiv=1)
        sblob(fx, fy, z + h + 0.028 * s, 0.013 * s, 0.013 * s, 0.01 * s, mat('ffb22e', 0.5), jitter=0, subdiv=1)


# ================================================================== field + crops
def field_rows():
    x0, x1, y0, y1 = FIELD
    return [y0 + (y1 - y0) * (k + 0.5) / ROWS for k in range(ROWS)]


def build_field():
    shadow_catcher(6, 1, 1)
    build_field2()
    return dict(w=FIELD_W, h=FIELD_H, origin=(0, 0, 0), bottom_px=0)


def _sprout(x, y, seed, col=('3f9a2c', 'a8e05a'), s=1.0, n=2):
    r = random.Random(seed)
    s *= 1.5
    fm = foliage(*col, 0.0, 1.0)
    cyl(x, y, 0.06, 0.007 * s, 0.05 * s, mat('5aa83a'), verts=5)
    a0 = r.uniform(0, 360)
    for k in range(n):
        leaf(x, y, 0.09 * s + 0.02, 0.075 * s, 0.045 * s, a0 + k * 360 / n, 30, fm, seed=seed + k)


def _wheat_clump(x, y, seed, stage):
    r = random.Random(seed)
    if stage == 2:
        gm = foliage('3c8f2a', '9fd65a', 0.0, 1.0)
    else:
        gm = mat_grad('b5822a', 'ffd75e', 0.8, 0.0, 1.0)
    em = mat_grad('d39a2c', 'ffe27a', 0.6, 0.0, 1.0) if stage == 3 else gm
    n = 7 if stage == 3 else 6
    H = 0.36 if stage == 3 else 0.24
    for k in range(n):
        a = k * math.tau / n + r.uniform(-0.3, 0.3)
        rr = 0.03 if k else 0.0
        bx, by = x + math.cos(a) * rr, y + math.sin(a) * rr
        h = H * r.uniform(0.85, 1.1)
        lean = r.uniform(0.0, 0.18)
        tx, ty = bx + math.cos(a) * lean * h, by + math.sin(a) * lean * h
        st = cyl(0, 0, 0, 0.011, h, gm, verts=6, r_top=0.007)
        d = Vector((tx - bx, ty - by, h))
        st.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        st.location = (bx, by, 0.05)
        if stage == 3:
            e = sblob(0, 0, 0, 0.026, 0.026, 0.075, em, seed=seed + k, jitter=0.08, subdiv=2)
            e.rotation_euler = st.rotation_euler
            e.location = (tx, ty, 0.05 + h + 0.04)
            # awns
            for j in range(3):
                aw = cyl(0, 0, 0, 0.003, 0.07, mat('ffe27a', 0.7), verts=4, r_top=0.0005)
                aw.rotation_euler = (r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), 0)
                aw.location = (tx, ty, 0.05 + h + 0.08)
        else:
            leaf(bx, by, 0.05 + h * 0.3, 0.12, 0.03, math.degrees(a), 45, gm, seed=seed + k)


def _carrot_leaves(x, y, seed, s):
    fm = foliage('3f9a2c', 'b4ea62', 0.1, 0.95)
    for k, (dx, dy, dz, rr) in enumerate(((0.01, 0.03, 0.2, 0.065), (-0.035, 0.0, 0.17, 0.05), (0.04, -0.005, 0.165, 0.05),
                                          (0.0, 0.0, 0.25, 0.045))):
        sblob(x + dx * s, y + dy * s, 0.05 + (dz - 0.05) * s, rr * s, rr * s, rr * s * 1.15, fm, seed=seed * 5 + k,
              jitter=0.12, subdiv=2)


def _corn_plant(x, y, seed, stage):
    r = random.Random(seed)
    gm = foliage('2f7f2a', '9fd65a', 0.0, 1.0)
    H = 0.3 if stage == 2 else 0.6
    ccyl(x, y, 0.04, 0.022, H, mat_grad('3c8f2a', '8fcf52', 0.8), verts=8, r_top=0.014, bev=0.006)
    nl = 4 if stage == 2 else 6
    a0 = r.uniform(0, 360)
    for k in range(nl):
        z = 0.08 + (H - 0.06) * k / nl
        leaf(x, y, z, 0.22 if stage == 3 else 0.18, 0.075, a0 + k * 137, 25 - k * 4, gm, seed=seed + k, thick=0.22)
    if stage == 3:
        for k, (dz, a) in enumerate(((0.28, a0 + 40), (0.38, a0 + 220))):
            ca = math.radians(a)
            cx, cy = x + math.cos(ca) * 0.04, y + math.sin(ca) * 0.04
            cob = sblob(0, 0, 0, 0.042, 0.042, 0.1, mat_grad('e8a51f', 'ffd94a', 0.5), seed=k, jitter=0.03, subdiv=2)
            cob.rotation_euler = (0, -math.radians(20) * 0, 0)
            d = Vector((math.cos(ca) * 0.4, math.sin(ca) * 0.4, 1))
            cob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
            cob.location = (cx, cy, dz)
            for j in range(3):
                leaf(cx, cy, dz - 0.07, 0.11, 0.035, a + (j - 1) * 50, 70, gm, seed=j)
        # tassel
        tm = mat('f2cf6a', 0.7)
        for j in range(5):
            aj = j * math.tau / 5
            t = cyl(0, 0, 0, 0.006, 0.08, tm, verts=4, r_top=0.002)
            t.rotation_euler = (math.cos(aj) * 0.7, math.sin(aj) * 0.7, 0)
            t.location = (x, y, 0.04 + H)


def _tomato_plant(x, y, seed, stage):
    r = random.Random(seed)
    fm = foliage('2f7f2a', '8fd052', 0.1, 0.95)
    ccyl(x + 0.05, y + 0.05, 0.0, 0.01, 0.42 if stage == 3 else 0.34, mat(WOOD_L, 0.8), verts=6, bev=0.004)
    for k, (dx, dy, dz, rr) in enumerate(((0.0, 0.02, 0.2, 0.085), (-0.06, -0.02, 0.15, 0.07), (0.06, -0.03, 0.16, 0.07),
                                          (0.0, 0.0, 0.28, 0.07))):
        s = 1.0 if stage == 3 else 0.85
        sblob(x + dx * s, y + dy * s, 0.04 + dz * s, rr * s, rr * s, rr * s * 0.95, fm, seed=seed * 7 + k, jitter=0.1)
    if stage == 3:
        red = mat('f0362a', 0.3, spec=0.5)
        spots = ((-0.07, -0.07, 0.13), (0.04, -0.09, 0.19), (-0.02, -0.08, 0.27), (0.09, -0.02, 0.12), (-0.1, 0.0, 0.22))
        for k, (dx, dy, dz) in enumerate(spots):
            rr = r.uniform(0.036, 0.044)
            sblob(x + dx, y + dy, 0.04 + dz, rr, rr, rr * 0.88, red, jitter=0, subdiv=2)
            sblob(x + dx, y + dy, 0.04 + dz + rr * 0.85, 0.016, 0.016, 0.006, mat('3c8f2a'), jitter=0, subdiv=1)
    else:
        gr = mat('a6d65a', 0.4)
        for k, (dx, dy, dz) in enumerate(((-0.06, -0.07, 0.14), (0.05, -0.08, 0.2))):
            sblob(x + dx, y + dy, 0.04 + dz, 0.022, 0.022, 0.02, gr, jitter=0, subdiv=2)


def _pumpkin(x, y, rr, col, seed):
    ob = lathe([(0.0, 0.0), (rr * 0.6, 0.005), (rr * 0.95, rr * 0.35), (rr, rr * 0.75), (rr * 0.8, rr * 1.2),
                (rr * 0.25, rr * 1.4), (0.0, rr * 1.35)], mat_grad(col[0], col[1], 0.55), verts=24, cx=x, cy=y)
    ribbed(ob, x, y, 8, 0.12)
    ccyl(x, y, rr * 1.3, rr * 0.12, rr * 0.35, mat('6b8a2a', 0.8), verts=6, r_top=rr * 0.08, bev=0.004)


def _pumpkin_plant(x, y, seed, stage):
    r = random.Random(seed)
    fm = foliage('2f7f2a', '8fd052', 0.0, 1.0)
    a0 = r.uniform(-20, 20)
    nl = 4 if stage == 2 else 5
    for k in range(nl):
        a = a0 - 30 + k * 150 / (nl - 1)
        L = 0.17 if stage == 2 else 0.2
        ca = math.radians(a)
        bx, by = x + math.cos(ca) * 0.07, y + math.sin(ca) * 0.07
        leaf(bx, by, 0.07, L, L * 0.85, a, 18, fm, seed=seed + k, thick=0.18)
    if stage == 2:
        _pumpkin(x - 0.03, y - 0.05, 0.06, ('5d9a2c', 'a8d860'), seed)
    else:
        _pumpkin(x - 0.05, y - 0.07, 0.15, ('e0661a', 'ffa23a'), seed)


def crop_plants(crop, stage):
    x0, x1 = FIELD[0], FIELD[1]
    ys = field_rows()
    per = {'wheat': 6, 'carrot': 6, 'corn': 5, 'tomato': 4, 'pumpkin': 3}[crop]
    for ri, y in enumerate(ys):
        if crop == 'pumpkin' and stage >= 2 and ri % 2 == 1:
            continue  # pumpkins need room: every other row (stage 1 still shows all sprouts)
        for i in range(per):
            m = 0.14 if per >= 5 else 0.2
            x = x0 + m + (x1 - x0 - 2 * m) * i / (per - 1)
            seed = ri * 17 + i * 3
            if crop == 'pumpkin' and stage >= 2:
                x += (0.08 if (ri // 2) % 2 else -0.08)
            if stage == 1:
                if crop == 'wheat':
                    tuft(x, y, 0.2, seed, dark='4a9a2c', light='b4ea62')
                elif crop == 'corn':
                    _sprout(x, y, seed, s=1.2, n=3)
                elif crop == 'pumpkin':
                    _sprout(x, y, seed, s=1.25, n=3)
                else:
                    _sprout(x, y, seed, s=1.0, n=3 if crop == 'tomato' else 2)
            elif crop == 'wheat':
                _wheat_clump(x, y + 0.02, seed, stage)
            elif crop == 'carrot':
                if stage == 2:
                    _carrot_leaves(x + 0.02, y + 0.02, seed, 0.75)
                else:
                    carrot2(x, y, seed)
            elif crop == 'corn':
                _corn_plant(x, y + 0.03, seed, stage)
            elif crop == 'tomato':
                _tomato_plant(x, y + 0.02, seed, stage)
            elif crop == 'pumpkin':
                _pumpkin_plant(x, y + 0.02, seed, stage)


def lift_tufts(z=0.05):
    """tuft() puts blades at z=0; the furrow mounds are ~0.05 high -> lift them."""
    for o in bpy.context.scene.objects:
        if o.name.startswith('blade'):
            o.location.z += z


# ================================================================== buildings (2x2 -> 512 px wide)
def build_house():
    M2.build_house2(overhang=0.15)
    return dict(w=512, h=512, origin=(0, 0, 0), bottom_px=0)


def build_coop():
    M2.build_coop2(overhang=0.13)
    return dict(w=512, h=448, origin=(0, 0, 0), bottom_px=0)


def build_warehouse():
    shadow_catcher(8, 1, 1)
    x0, x1, y0, y1 = 0.3, 1.72, 0.48, 1.68
    zb, ze, zr = 0.08, 0.62, 1.08
    cbox(x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, zb, mat(STONE, 0.9), r=0.03)
    walls = gable_wall(x0, x1, y0, y1, zb, ze, zr, mat('c98a4a', 0.85), ridge_axis='X')
    rbevel(walls, 0.02, 2)
    bm = mat(WOOD_D, 0.85)
    planks_face(x0, x1, y0, zb, ze, 9, mat('a86a34', 0.9), '-Y', w=0.006)
    planks_face(y0, y1, x0, zb, ze, 7, mat('a86a34', 0.9), '-X', w=0.006)
    for x in (x0, x1):
        for y in (y0, y1):
            cbox(x - 0.045, y - 0.045, zb, x + 0.045, y + 0.045, ze, bm, r=0.015)
    cbox(x0 - 0.04, y0 - 0.045, ze - 0.06, x1 + 0.04, y0 + 0.01, ze, bm, r=0.012)
    tiled_roof(x0, x1, y0, y1, ze, zr, 'e8813a', 'b85a25', overhang=0.14, rows=4, ridge_axis='X', seed=7, ridge='9c4a20')
    # big double barn door on -Y face with X braces
    xm = (x0 + x1) / 2
    dw, dh = 0.5, 0.44
    cbox(xm - dw / 2 - 0.05, y0 - 0.04, zb, xm + dw / 2 + 0.05, y0 + 0.01, zb + dh + 0.05, bm, r=0.015)
    for sgn in (-1, 1):
        xa, xb = (xm - dw / 2, xm - 0.006) if sgn < 0 else (xm + 0.006, xm + dw / 2)
        cbox(xa, y0 - 0.06, zb, xb, y0 - 0.03, zb + dh, mat('e2483d', 0.75), r=0.01)
        L = math.hypot(xb - xa, dh)
        for ang in (math.atan2(dh, xb - xa), -math.atan2(dh, xb - xa)):
            o = cbox(-L / 2 + 0.02, -0.012, -0.018, L / 2 - 0.02, 0.012, 0.018, mat('fff4dc', 0.8), r=0.006)
            o.rotation_euler = (0, -ang, 0)
            o.location = ((xa + xb) / 2, y0 - 0.07, zb + dh / 2)
        cbox(xa, y0 - 0.075, zb + dh - 0.04, xb, y0 - 0.05, zb + dh, mat('fff4dc', 0.8), r=0.006)
        cbox(xa, y0 - 0.075, zb, xb, y0 - 0.05, zb + 0.04, mat('fff4dc', 0.8), r=0.006)
    # hay-loft window on the -X gable
    ym = (y0 + y1) / 2
    cbox(x0 - 0.04, ym - 0.13, ze + 0.02, x0 + 0.01, ym + 0.13, ze + 0.24, bm, r=0.012)
    box(x0 - 0.05, ym - 0.1, ze + 0.04, x0 - 0.03, ym + 0.1, ze + 0.22, mat('2b1a0e', 0.9))
    cbox(x0 - 0.1, ym - 0.08, ze + 0.04, x0 - 0.04, ym + 0.08, ze + 0.1, thatch_mat('X'), r=0.02)
    cbox(x0 - 0.06, ym - 0.03, ze + 0.24, x0 + 0.01, ym + 0.03, ze + 0.32, bm, r=0.01)
    window2(x0, y0 + 0.28, zb + 0.28, 0.16, 0.16, '-X', shutter='e2483d', flower_box=False)
    lantern(xm + dw / 2 + 0.12, y0 - 0.05, zb + 0.4)
    # props: crates, sacks, barrel
    crate(0.22, 0.24, 0, 0.2, rot=0.15)
    crate(0.45, 0.22, 0, 0.18, rot=-0.2)
    crate(0.3, 0.25, 0.2, 0.16, rot=0.4)
    sack(1.86, 0.36, 1.0)
    sack(1.9, 0.62, 0.9, col='e2cfa0')
    barrel(1.86, 0.98)
    stone_path(xm, y0 - 0.08, 0.32)
    return dict(w=512, h=512, origin=(0, 0, 0), bottom_px=0)


def stone_path(xm, ytop, w):
    r = random.Random(3)
    y = ytop
    while y > 0.05:
        for dx in (-w / 4, w / 4):
            cx = xm + dx + r.uniform(-0.03, 0.03)
            ob = lathe([(0.07, 0.0), (0.075, 0.01), (0.06, 0.02), (0.0, 0.022)], mat('ddd6ca', 0.9), verts=10, cx=cx,
                       cy=y - 0.08)
            ob.scale = (1, 0.8, 1)
        y -= 0.17


def build_sawmill():
    shadow_catcher(8, 1, 1)
    # wooden deck
    cbox(0.2, 0.35, 0, 1.8, 1.75, 0.07, mat('c98a4a', 0.85), r=0.02)
    for k in range(1, 8):
        y = 0.35 + 1.4 * k / 8
        box(0.22, y - 0.005, 0.068, 1.78, y + 0.005, 0.074, mat('a86a34', 0.9))
    x0, x1, y0, y1 = 0.3, 1.7, 0.5, 1.65
    ze, zr = 0.72, 1.06
    bm = mat(WOOD_D, 0.85)
    # back + right walls (half-open shed)
    cbox(x0, y1 - 0.06, 0.07, x1, y1, ze, mat('b0743a', 0.85), r=0.012)
    cbox(x1 - 0.06, y0 + 0.35, 0.07, x1, y1, ze, mat('b0743a', 0.85), r=0.012)
    planks_face(x0, x1, y1 - 0.06, 0.07, ze, 10, mat('8a5a2e', 0.9), '-Y', w=0.006)
    for x in (x0, x1):
        for y in (y0, y1):
            cbox(x - 0.05, y - 0.05, 0.07, x + 0.05, y + 0.05, ze, bm, r=0.015)
    cbox(x0 - 0.05, y0 - 0.05, ze - 0.07, x1 + 0.05, y0 + 0.02, ze, bm, r=0.012)
    cbox(x0 - 0.05, y0 - 0.05, ze - 0.07, x0 + 0.02, y1 + 0.05, ze, bm, r=0.012)
    tiled_roof(x0, x1, y0, y1, ze, zr, 'c0703a', '8a4a22', overhang=0.12, rows=4, ridge_axis='X', seed=9, ridge='6b3a1c')
    # saw bench + log + blade
    cbox(0.6, 0.95, 0.07, 1.45, 1.2, 0.3, mat(WOOD, 0.85), r=0.02)
    for x in (0.65, 1.4):
        for y in (0.98, 1.17):
            pass
    ccyl(0.45, 1.075, 0.38, 0.09, 0.62, mat_grad('6e4120', '9c6a3a', 0.9), verts=12, axis='X', bev=0.01)
    cyl(0.445, 1.075, 0.38, 0.075, 0.006, mat('ecc58e', 0.8), verts=12, axis='X')
    blade = lathe([(0.17, -0.008), (0.17, 0.008), (0.03, 0.012), (0.0, 0.012)], mat('d9dde2', 0.25, spec=0.8), verts=24)
    hub = lathe([(0.03, -0.014), (0.03, 0.014), (0.0, 0.014)], mat('e2483d', 0.5), verts=12)
    for o in (blade, hub):
        o.rotation_euler = (math.radians(90), 0, 0)
        o.location = (1.2, 1.075, 0.32)
    # teeth ring
    for k in range(16):
        a = k * math.tau / 16
        t = box(-0.012, -0.006, -0.012, 0.012, 0.006, 0.012, mat('b8bec6', 0.3, spec=0.8))
        t.rotation_euler = (0, -a, 0)
        t.location = (1.2 + math.cos(a) * 0.175, 1.075, 0.32 + math.sin(a) * 0.175)
    # sawdust
    sblob(1.25, 0.82, 0.07, 0.18, 0.12, 0.03, mat('f0d19a', 0.95), seed=3, jitter=0.1)
    # log pile outside (-X) and plank stack (front)
    log_pile(0.12, 1.15, axis='Y', n=(3, 2, 1), r=0.07, L=0.5)
    for k in range(4):
        cbox(1.2, 0.08 + k * 0.0, 0.0 + k * 0.035, 1.82, 0.32, 0.03 + k * 0.035, mat('e0b070' if k % 2 else 'd09a5a', 0.85),
             r=0.008)
    # stump with axe
    ccyl(0.38, 0.22, 0, 0.11, 0.14, mat('8a5a2e', 0.9), verts=12, bev=0.012)
    cyl(0.38, 0.22, 0.14, 0.095, 0.004, mat('ecc58e', 0.8), verts=12)
    h = cbox(-0.012, -0.012, 0, 0.012, 0.012, 0.22, mat(WOOD_L), r=0.006)
    hd = cbox(-0.05, -0.012, 0.17, 0.02, 0.012, 0.22, mat('9aa3ad', 0.3, spec=0.7), r=0.006)
    xform([h, hd], Matrix.Translation((0.4, 0.22, 0.12)) @ Matrix.Rotation(math.radians(25), 4, 'Y'))
    return dict(w=512, h=512, origin=(0, 0, 0), bottom_px=0)


def build_bakery():
    shadow_catcher(8, 1, 1)
    x0, x1, y0, y1 = 0.42, 1.68, 0.48, 1.62
    zb, ze, zr = 0.1, 0.56, 1.12
    cbox(x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, zb, mat(STONE, 0.9), r=0.035)
    walls = gable_wall(x0, x1, y0, y1, zb, ze, zr, mat('fbe3c0', 0.9), ridge_axis='Y')
    rbevel(walls, 0.02, 2)
    tm = mat('8a4f22', 0.85)
    for x in (x0, x1):
        for y in (y0, y1):
            cbox(x - 0.045, y - 0.045, zb, x + 0.045, y + 0.045, ze, tm, r=0.015)
    cbox(x0 - 0.04, y0 - 0.045, ze - 0.06, x1 + 0.04, y0 + 0.01, ze, tm, r=0.012)
    cbox(x0 - 0.045, y0 - 0.04, ze - 0.06, x0 + 0.01, y1 + 0.04, ze, tm, r=0.012)
    tiled_roof(x0, x1, y0, y1, ze, zr, 'ee8a3c', 'c0602a', overhang=0.14, rows=5, ridge_axis='Y', seed=11, ridge='a04a1e')
    xm = (x0 + x1) / 2
    door2(xm + 0.18, y0, zb, 0.26, 0.4, col='8a4f22')
    # shop window with bread on display + striped awning
    wx = x0 + 0.3
    window2(wx, y0, zb + 0.24, 0.26, 0.2, '-Y', shutter=None, flower_box=False)
    for k in range(3):
        b = sblob(wx - 0.08 + k * 0.08, y0 - 0.07, zb + 0.13, 0.04, 0.025, 0.022, mat_grad('b8692a', 'f0b25a', 0.6),
                  jitter=0.02)
    awning(wx, y0, zb + 0.42, 0.42, 'f6f1e6', 'e2483d')
    # round sign with a loaf
    cbox(xm + 0.18 - 0.02, y0 - 0.2, ze - 0.03, xm + 0.18 + 0.02, y0, ze - 0.0, tm, r=0.008)
    sg = ccyl(xm + 0.18, y0 - 0.17, ze - 0.2, 0.09, 0.02, mat('fff4dc', 0.8), verts=16, axis='Y', bev=0.006)
    sg.location = (xm + 0.18, y0 - 0.17 + 0.01, ze - 0.12)
    sg.rotation_euler = (math.radians(90), 0, 0)
    sblob(xm + 0.18, y0 - 0.19, ze - 0.12, 0.06, 0.02, 0.035, mat_grad('b8692a', 'f0b25a', 0.6), jitter=0.02)
    # brick oven dome on the -X side
    oy = (y0 + y1) / 2 + 0.05
    cbox(0.04, oy - 0.25, 0, 0.42, oy + 0.25, 0.12, mat(STONE, 0.9), r=0.03)
    dome = lathe([(0.2, 0.12), (0.19, 0.2), (0.15, 0.29), (0.08, 0.34), (0.0, 0.355)], mat_grad('b5532e', 'e07a4a', 0.85),
                 verts=18, cx=0.23, cy=oy)
    lathe([(0.04, 0.32), (0.04, 0.48), (0.05, 0.48), (0.05, 0.5), (0.0, 0.5)], mat('9c9488', 0.9), verts=10, cx=0.25,
          cy=oy + 0.06)
    cbox(0.02, oy - 0.08, 0.12, 0.08, oy + 0.08, 0.26, mat('2b1a0e', 0.9), r=0.03)
    # big chimney
    cbox(x1 - 0.42, y1 - 0.42, ze, x1 - 0.18, y1 - 0.2, zr + 0.34, mat('c86a45', 0.9), r=0.03)
    cbox(x1 - 0.45, y1 - 0.45, zr + 0.3, x1 - 0.15, y1 - 0.17, zr + 0.38, mat('9c9488', 0.9), r=0.02)
    # props: flour sacks, bread basket on a bench
    sack(x1 + 0.12, y0 + 0.2, 1.0, col='f6f1e6')
    sack(x1 + 0.16, y0 + 0.45, 0.9, col='f6f1e6')
    cbox(0.45, 0.12, 0, 0.95, 0.26, 0.12, mat(WOOD, 0.85), r=0.02)
    basket(0.6, 0.19, 0.12)
    basket(0.82, 0.19, 0.12)
    return dict(w=512, h=576, origin=(0, 0, 0), bottom_px=0)


def awning(x, y, z, w, c1, c2, n=6, face='-Y', depth=0.16):
    for k in range(n):
        xa = x - w / 2 + w * k / n
        xb = xa + w / n
        if face == '-Y':
            ob = mesh_obj('awn', [(xa, y, z), (xb, y, z), (xb, y - depth, z - 0.09), (xa, y - depth, z - 0.09)],
                          [(0, 1, 2, 3)], mat(c1 if k % 2 == 0 else c2, 0.8))
        else:
            ob = mesh_obj('awn', [(y, xa, z), (y, xb, z), (y - depth, xb, z - 0.09), (y - depth, xa, z - 0.09)],
                          [(0, 1, 2, 3)], mat(c1 if k % 2 == 0 else c2, 0.8))
        sol = ob.modifiers.new('sol', 'SOLIDIFY')
        sol.thickness = 0.015
        rbevel(ob, 0.006, 2)
        # scalloped edge
        cx = (xa + xb) / 2
        p = (cx, y - depth, z - 0.1) if face == '-Y' else (y - depth, cx, z - 0.1)
        sblob(p[0], p[1], p[2], 0.035 if face == '-Y' else 0.012, 0.012 if face == '-Y' else 0.035, 0.025,
              mat(c1 if k % 2 == 0 else c2, 0.8), jitter=0, subdiv=2)


def basket(x, y, z, fill='bread'):
    with grab() as g:
        lathe([(0.06, 0.0), (0.085, 0.05), (0.09, 0.06), (0.0, 0.055)], mat('c98a4a', 0.9), verts=14, cx=x, cy=y)
        if fill == 'bread':
            for k, (dx, dy) in enumerate(((-0.025, 0.0), (0.025, 0.01), (0.0, -0.02))):
                sblob(x + dx, y + dy, 0.065, 0.035, 0.022, 0.022, mat_grad('b8692a', 'f0b25a', 0.6), jitter=0.02)
    xform(g.objs, Matrix.Translation((0, 0, z)))


def gambrel_profile(x0, x1, ze, zk, zr, inset):
    xm = (x0 + x1) / 2
    return [(x0, ze), (x0 + inset, zk), (xm, zr), (x1 - inset, zk), (x1, ze)]


def prism_xz(profile, y0, y1, material, zb=None):
    """Closed prism: polygon (x, z) extruded along Y; if zb given, the profile is closed down to zb."""
    pts = list(profile)
    if zb is not None:
        pts = [(pts[0][0], zb)] + pts + [(pts[-1][0], zb)]
    n = len(pts)
    v = [(p[0], y0, p[1]) for p in pts] + [(p[0], y1, p[1]) for p in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, n + j, n + i))
    return mesh_obj('prism', v, f, material)


def slab_roof_from_profile(profile, y0, y1, material, thick=0.07, overhang=0.12, eave_ext=0.12):
    """Roof slabs along each segment of an (x, z) profile (outward-offset), extended along Y by overhang."""
    for i in range(len(profile) - 1):
        (ax, az), (bx, bz) = profile[i], profile[i + 1]
        d = Vector((bx - ax, bz - az))
        L = d.length
        dn = d / L
        nrm = Vector((-dn.y, dn.x))
        if nrm.y < 0:
            nrm = -nrm
        a = Vector((ax, az)) - dn * (eave_ext if i == 0 else thick * 0.9)
        b = Vector((bx, bz)) + dn * (eave_ext if i == len(profile) - 2 else thick * 0.9)
        quad = [a, b, b + nrm * thick, a + nrm * thick]
        v = [(p.x, y0 - overhang, p.y) for p in quad] + [(p.x, y1 + overhang, p.y) for p in quad]
        f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        ob = mesh_obj('groof', v, f, material)
        rbevel(ob, 0.02, 3)


def build_barn():
    shadow_catcher(10, 1.5, 1.5)
    x0, x1, y0, y1 = 0.55, 2.45, 0.75, 2.65
    zb, ze, zk, zr = 0.1, 0.75, 1.18, 1.42
    cbox(x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, zb, mat(STONE, 0.9), r=0.035)
    prof = gambrel_profile(x0, x1, ze, zk, zr, 0.3)
    walls = prism_xz(prof, y0, y1, mat('c8423a', 0.85), zb=zb)
    rbevel(walls, 0.02, 2)
    planks_face(y0, y1, x0, zb, ze, 12, mat('a8342e', 0.9), '-X', w=0.007)
    wt = mat('fff4dc', 0.8)
    # white corner trims
    for x in (x0, x1):
        for y in (y0, y1):
            cbox(x - 0.04, y - 0.04, zb, x + 0.04, y + 0.04, ze, wt, r=0.012)
    slab_roof_from_profile(prof, y0, y1, shingle_mat('6f7d8c', '4c5866', name='barnroof'), overhang=0.12, eave_ext=0.14)
    # gable (-Y) trim along the profile
    for i in range(len(prof) - 1):
        (ax, az), (bx, bz) = prof[i], prof[i + 1]
        L = math.hypot(bx - ax, bz - az)
        o = cbox(-L / 2, -0.02, -0.025, L / 2, 0.02, 0.025, wt, r=0.008)
        o.rotation_euler = (0, -math.atan2(bz - az, bx - ax), 0)
        o.location = ((ax + bx) / 2, y0 - 0.03, (az + bz) / 2 - 0.03)
    # big door with X braces
    xm = (x0 + x1) / 2
    dw, dh = 0.72, 0.58
    cbox(xm - dw / 2 - 0.05, y0 - 0.04, zb, xm + dw / 2 + 0.05, y0 + 0.01, zb + dh + 0.05, wt, r=0.015)
    for sgn in (-1, 1):
        xa, xb = (xm - dw / 2, xm - 0.008) if sgn < 0 else (xm + 0.008, xm + dw / 2)
        cbox(xa, y0 - 0.06, zb, xb, y0 - 0.03, zb + dh, mat('b5372f', 0.8), r=0.01)
        L = math.hypot(xb - xa, dh)
        for ang in (math.atan2(dh, xb - xa), -math.atan2(dh, xb - xa)):
            o = cbox(-L / 2 + 0.03, -0.012, -0.022, L / 2 - 0.03, 0.012, 0.022, wt, r=0.006)
            o.rotation_euler = (0, -ang, 0)
            o.location = ((xa + xb) / 2, y0 - 0.07, zb + dh / 2)
        for zz in (zb, zb + dh - 0.045):
            cbox(xa, y0 - 0.075, zz, xb, y0 - 0.05, zz + 0.045, wt, r=0.006)
        cbox(xa if sgn < 0 else xb - 0.045, y0 - 0.075, zb, (xa + 0.045) if sgn < 0 else xb, y0 - 0.05, zb + dh, wt, r=0.006)
    # hay loft
    lz = ze + 0.1
    cbox(xm - 0.2, y0 - 0.04, lz, xm + 0.2, y0 + 0.01, lz + 0.32, wt, r=0.012)
    box(xm - 0.16, y0 - 0.05, lz + 0.03, xm + 0.16, y0 - 0.03, lz + 0.29, mat('2b1a0e', 0.9))
    hay_bale(xm, y0 - 0.02, lz + 0.03, sx=0.26, sy=0.12, sz=0.1)
    cbox(xm - 0.03, y0 - 0.25, lz + 0.42, xm + 0.03, y0 + 0.01, lz + 0.47, mat(WOOD_D), r=0.01)
    # windows on -X
    for yy in (y0 + 0.45, y1 - 0.45):
        cbox(x0 - 0.04, yy - 0.15, zb + 0.25, x0 + 0.01, yy + 0.15, zb + 0.52, wt, r=0.012)
        box(x0 - 0.05, yy - 0.12, zb + 0.28, x0 - 0.03, yy + 0.12, zb + 0.49, mat('9fdcf5', 0.1, spec=0.7))
        cbox(x0 - 0.06, yy - 0.012, zb + 0.28, x0 - 0.035, yy + 0.012, zb + 0.49, wt, r=0.005)
    # weather vane
    ccyl(xm, (y0 + y1) / 2, zr + 0.05, 0.012, 0.25, mat('3a3a3a', 0.5), verts=6)
    sblob(xm, (y0 + y1) / 2, zr + 0.3, 0.07, 0.02, 0.04, mat('3a3a3a', 0.5), jitter=0)
    # props: hay bales, trough, milk cans, fence
    hay_bale(0.32, 0.45, 0, rot=0.3)
    hay_bale(0.3, 0.78, 0, rot=-0.1)
    hay_bale(0.34, 0.6, 0.18, rot=0.2)
    cbox(2.3, 0.2, 0, 2.85, 0.45, 0.14, mat(WOOD, 0.85), r=0.025)
    box(2.34, 0.24, 0.12, 2.81, 0.41, 0.143, mat('5cc2ef', 0.1, spec=0.6))
    milk_can(2.78, 0.75)
    milk_can(2.8, 0.98, 0.9)
    fence2((0.12, 1.2), (0.12, 2.85), 5, post_h=0.2)
    fence2((0.12, 2.85), (0.5, 2.85), 2, post_h=0.2)
    return dict(w=768, h=704, origin=(0, 0, 0), bottom_px=0)


def build_dairy():
    shadow_catcher(8, 1, 1)
    x0, x1, y0, y1 = 0.35, 1.68, 0.5, 1.62
    zb, ze, zr = 0.1, 0.58, 1.0
    cbox(x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, zb, mat(STONE, 0.9), r=0.035)
    walls = gable_wall(x0, x1, y0, y1, zb, ze, zr, mat('f7f4ee', 0.9), ridge_axis='X')
    rbevel(walls, 0.02, 2)
    tm = mat('3d6fa8', 0.8)
    for x in (x0, x1):
        for y in (y0, y1):
            cbox(x - 0.045, y - 0.045, zb, x + 0.045, y + 0.045, ze, tm, r=0.015)
    cbox(x0 - 0.04, y0 - 0.045, ze - 0.06, x1 + 0.04, y0 + 0.01, ze, tm, r=0.012)
    cbox(x0 - 0.045, y0 - 0.04, ze - 0.06, x0 + 0.01, y1 + 0.04, ze, tm, r=0.012)
    # half-timber diagonals on the -Y wall
    for xa, xb in ((x0 + 0.05, x0 + 0.3), (x1 - 0.05, x1 - 0.3)):
        L = math.hypot(xb - xa, ze - zb - 0.08)
        ang = math.atan2(ze - zb - 0.08, xb - xa)
        o = cbox(-L / 2, -0.015, -0.02, L / 2, 0.015, 0.02, tm, r=0.006)
        o.rotation_euler = (0, -ang, 0)
        o.location = ((xa + xb) / 2, y0 - 0.015, (zb + ze - 0.06) / 2)
    tiled_roof(x0, x1, y0, y1, ze, zr, '5a96d6', '3a6fae', overhang=0.14, rows=4, ridge_axis='X', seed=13, ridge='2f5a8f')
    xm = (x0 + x1) / 2
    door2(xm, y0, zb, 0.28, 0.4, col='4f86c6')
    window2(x0 + 0.22, y0, zb + 0.26, 0.17, 0.17, '-Y', shutter='4f86c6', flower_box=True)
    window2(x1 - 0.22, y0, zb + 0.26, 0.17, 0.17, '-Y', shutter='4f86c6', flower_box=True)
    window2(x0, (y0 + y1) / 2, zb + 0.26, 0.22, 0.17, '-X', shutter='4f86c6', flower_box=False)
    # round gable window (-X)
    ym = (y0 + y1) / 2
    o = ccyl(x0 - 0.02, ym, ze + 0.16, 0.08, 0.04, tm, verts=16, axis='X', bev=0.008)
    o.location = (x0 - 0.03, ym, ze + 0.16)
    o2 = cyl(x0 - 0.035, ym, ze + 0.16, 0.06, 0.01, mat('9fdcf5', 0.1, spec=0.7), verts=16, axis='X')
    # props: milk cans, cheese wheels on a bench, churn
    milk_can(x1 + 0.12, y0 + 0.05)
    milk_can(x1 + 0.15, y0 + 0.3, 0.9)
    milk_can(x1 + 0.1, y0 + 0.55, 0.95)
    cbox(0.08, 0.55, 0, 0.3, 1.3, 0.14, mat(WOOD, 0.85), r=0.02)
    with grab() as g:
        for k, yy in enumerate((0.7, 0.92, 1.14)):
            lathe([(0.08, 0.0), (0.085, 0.02), (0.085, 0.05), (0.08, 0.07), (0.0, 0.07)], mat('ffcf3f', 0.6), verts=18,
                  cx=0.19, cy=yy)
    xform(g.objs, Matrix.Translation((0, 0, 0.14)))
    stone_path(xm, y0 - 0.08, 0.3)
    return dict(w=512, h=512, origin=(0, 0, 0), bottom_px=0)


def build_kitchen():
    shadow_catcher(8, 1, 1)
    x0, x1, y0, y1 = 0.4, 1.66, 0.5, 1.62
    zb, ze, zr = 0.1, 0.56, 1.1
    cbox(x0 - 0.06, y0 - 0.06, 0, x1 + 0.06, y1 + 0.06, zb, mat(STONE, 0.9), r=0.035)
    walls = gable_wall(x0, x1, y0, y1, zb, ze, zr, mat('f9d9c8', 0.9), ridge_axis='Y')
    rbevel(walls, 0.02, 2)
    tm = mat('8a4f22', 0.85)
    for x in (x0, x1):
        for y in (y0, y1):
            cbox(x - 0.045, y - 0.045, zb, x + 0.045, y + 0.045, ze, tm, r=0.015)
    cbox(x0 - 0.04, y0 - 0.045, ze - 0.06, x1 + 0.04, y0 + 0.01, ze, tm, r=0.012)
    cbox(x0 - 0.045, y0 - 0.04, ze - 0.06, x0 + 0.01, y1 + 0.04, ze, tm, r=0.012)
    tiled_roof(x0, x1, y0, y1, ze, zr, 'e05a48', 'b0382e', overhang=0.14, rows=5, ridge_axis='Y', seed=17, ridge='8a2a22')
    xm = (x0 + x1) / 2
    door2(xm - 0.2, y0, zb, 0.26, 0.4, col='e2483d')
    wx = xm + 0.22
    window2(wx, y0, zb + 0.24, 0.26, 0.2, '-Y', shutter=None, flower_box=False)
    awning(wx, y0, zb + 0.42, 0.44, 'fff4dc', '6fbf4a')
    # pie on the window sill
    pie_model(wx, y0 - 0.08, zb + 0.13, 0.065)
    window2(x0, (y0 + y1) / 2, zb + 0.24, 0.24, 0.18, '-X', shutter='6fbf4a', flower_box=True)
    # gable heart-shaped round window
    o = ccyl(xm, y0 - 0.02, ze + 0.17, 0.07, 0.04, tm, verts=16, axis='Y', bev=0.008)
    o.location = (xm, y0 + 0.02, ze + 0.17)
    cyl(xm, y0 - 0.025, ze + 0.17, 0.052, 0.01, mat('ffd36b', 0.4, emit=0.6), verts=16, axis='Y').location = (xm, y0 - 0.025 + 0.01, ze + 0.17)
    # chimney
    cbox(x1 - 0.4, y1 - 0.45, ze, x1 - 0.18, y1 - 0.23, zr + 0.28, mat('c86a45', 0.9), r=0.03)
    cbox(x1 - 0.43, y1 - 0.48, zr + 0.24, x1 - 0.15, y1 - 0.2, zr + 0.32, mat('9c9488', 0.9), r=0.02)
    # outdoor table with pies + stools
    cbox(1.05, 0.12, 0.17, 1.6, 0.36, 0.21, mat(WOOD_L, 0.8), r=0.015)
    for (px, py) in ((1.09, 0.16), (1.56, 0.16), (1.09, 0.32), (1.56, 0.32)):
        cbox(px - 0.02, py - 0.02, 0, px + 0.02, py + 0.02, 0.17, mat(WOOD_D), r=0.006)
    box(1.08, 0.13, 0.21, 1.57, 0.35, 0.215, mat('f6f1e6', 0.9))
    pie_model(1.2, 0.24, 0.215, 0.075)
    pie_model(1.44, 0.24, 0.215, 0.075)
    ccyl(0.82, 0.25, 0, 0.06, 0.13, mat(WOOD, 0.85), verts=10, bev=0.01)
    pumpkin_pile(0.2, 0.5)
    return dict(w=512, h=544, origin=(0, 0, 0), bottom_px=0)


def pie_model(x, y, z, r):
    o = [lathe([(r * 0.8, 0.0), (r, r * 0.35), (r * 1.02, r * 0.4), (r * 0.9, r * 0.45), (0.0, r * 0.5)],
               mat_grad('c07a2a', 'f2b45a', 0.7), verts=20, cx=x, cy=y)]
    o.append(lathe([(r * 0.88, r * 0.42), (r * 0.6, r * 0.5), (0.0, r * 0.52)], mat('e07020', 0.5), verts=20, cx=x, cy=y))
    for k in (-1, 0, 1):
        o.append(cbox(x + k * r * 0.45 - r * 0.07, y - r * 0.85, r * 0.5, x + k * r * 0.45 + r * 0.07, y + r * 0.85,
                      r * 0.62, mat('f6c46e', 0.7), r=r * 0.05))
        o.append(cbox(x - r * 0.85, y + k * r * 0.45 - r * 0.07, r * 0.5, x + r * 0.85, y + k * r * 0.45 + r * 0.07,
                      r * 0.62, mat('f6c46e', 0.7), r=r * 0.05))
    xform(o, Matrix.Translation((0, 0, z)))
    return o


def pumpkin_pile(x, y):
    _pumpkin(x, y, 0.1, ('e0661a', 'ffa23a'), 1)
    _pumpkin(x + 0.06, y + 0.2, 0.08, ('e0661a', 'ffa23a'), 2)
    _pumpkin(x + 0.2, y - 0.05, 0.07, ('e8a020', 'ffd050'), 3)


# ================================================================== decorations (1x1 footprint -> 256 px wide)
def build_flowerbed():
    shadow_catcher(4, 0.5, 0.5)
    a, b = 0.14, 0.86
    cbox(a, a, 0, b, b, 0.1, mat('b8b0a2', 0.9), r=0.035)
    box(a + 0.05, a + 0.05, 0.05, b - 0.05, b - 0.05, 0.105, mat(SOIL_L, 0.95))
    flower_patch(0.5, 0.5, 12, 0.24, seed=5, z=0.1, s=1.6)
    return dict(w=256, h=224, origin=(0, 0, 0), bottom_px=0)


def build_scarecrow():
    shadow_catcher(4, 0.5, 0.5)
    cx, cy = 0.5, 0.5
    pm = mat(WOOD_D, 0.85)
    sblob(cx, cy, 0.0, 0.14, 0.14, 0.03, mat('b0743a', 0.95), jitter=0.1, seed=2)  # straw/dirt mound
    with grab() as g:
        ccyl(0, 0, 0, 0.025, 0.85, pm, verts=8, bev=0.006)
        cbox(-0.33, -0.02, 0.56, 0.33, 0.02, 0.6, pm, r=0.008)
        shirt = mat('e2483d', 0.85)
        # shirt body + sleeves
        cbox(-0.12, -0.07, 0.3, 0.12, 0.07, 0.62, shirt, r=0.04)
        for s in (-1, 1):
            ccyl(s * 0.12, 0, 0.58, 0.045, 0.16, shirt, verts=10, axis='X', bev=0.01).location = (
                min(s * 0.12, s * 0.28), 0, 0.58)
            for j in range(4):
                st = cyl(0, 0, 0, 0.007, 0.08, thatch_mat('X'), verts=4, r_top=0.002)
                st.rotation_euler = (0.6 * (j - 1.5), math.radians(-90 * s + 20 * (j - 1.5)), 0)
                st.location = (s * 0.3, 0, 0.58)
        # patches + overalls
        cbox(-0.12, -0.075, 0.3, 0.12, 0.07, 0.42, mat('3f7ee0', 0.8), r=0.03)
        cbox(-0.05, -0.08, 0.44, 0.0, -0.065, 0.5, mat('ffd23f', 0.8), r=0.008)
        # sack head
        sblob(0, 0, 0.73, 0.11, 0.1, 0.11, mat('e8d3a2', 0.95), jitter=0.04, seed=3)
        for s in (-1, 1):
            sblob(s * 0.04, -0.095, 0.75, 0.016, 0.008, 0.016, mat('2b1c12', 0.5), jitter=0)
        cbox(-0.04, -0.1, 0.68, 0.04, -0.09, 0.69, mat('2b1c12', 0.5), r=0.003)
        sblob(0, -0.1, 0.72, 0.016, 0.01, 0.014, mat('f07a2a', 0.6), jitter=0)
        # straw hat
        lathe([(0.2, 0.8), (0.21, 0.812), (0.15, 0.825), (0.09, 0.83), (0.09, 0.9), (0.07, 0.93), (0.0, 0.935)],
              mat(THATCH, 0.85), verts=16)
        lathe([(0.093, 0.828), (0.093, 0.86)], mat('4f86c6', 0.7), verts=16)
    xform(g.objs, Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(-45), 4, 'Z'))
    return dict(w=256, h=352, origin=(0, 0, 0), bottom_px=0)


def build_well():
    shadow_catcher(4, 0.5, 0.5)
    cx, cy = 0.5, 0.5
    sm = mat_grad('9a9488', 'd8d1c4', 0.9)
    r = random.Random(7)
    # ring of chunky stones (3 courses)
    for c in range(3):
        n = 11
        for k in range(n):
            a = (k + 0.5 * c) * math.tau / n
            ob = cbox(-0.06, -0.05, 0, 0.06, 0.05, 0.085, sm, r=0.022)
            ob.rotation_euler = (0, 0, a + math.pi / 2)
            ob.location = (cx + math.cos(a) * 0.27, cy + math.sin(a) * 0.27, c * 0.088)
    cyl(cx, cy, 0.0, 0.25, 0.22, mat('2a5d7a', 0.2, spec=0.5), verts=20)
    cyl(cx, cy, 0.2, 0.235, 0.005, mat('3fa9e0', 0.05, spec=0.8), verts=20)
    # posts + roof
    pm = mat(WOOD_D, 0.85)
    for s in (-1, 1):
        cbox(cx - 0.03 + s * 0.27, cy - 0.03, 0.0, cx + 0.03 + s * 0.27, cy + 0.03, 0.7, pm, r=0.01)
    ccyl(cx - 0.3, cy, 0.48, 0.025, 0.6, mat(WOOD_L), verts=8, axis='X', bev=0.006)
    tiled_roof(cx - 0.3, cx + 0.3, cy - 0.17, cy + 0.17, 0.66, 0.86, 'c0703a', '8a4a22', overhang=0.06, rows=2,
               ridge_axis='X', seed=21, ridge='6b3a1c')
    # rope + bucket
    cyl(cx + 0.05, cy, 0.3, 0.006, 0.18, mat('d8c08a'), verts=5)
    lathe([(0.045, 0.0), (0.055, 0.08), (0.0, 0.07)], mat(WOOD, 0.85), verts=12, cx=cx + 0.05, cy=cy).location.z = 0.24
    # crank handle
    cbox(cx + 0.3, cy - 0.012, 0.42, cx + 0.38, cy + 0.012, 0.44, mat('6e6a66', 0.5), r=0.005)
    # bucket on the ground
    lathe([(0.05, 0.0), (0.065, 0.1), (0.0, 0.09)], mat(WOOD, 0.85), verts=12, cx=0.18, cy=0.2)
    return dict(w=256, h=352, origin=(0, 0, 0), bottom_px=0)


# ================================================================== obstacles / props (tile-centred)
def build_tree_round(seed=2):
    s = M2.build_round_tree2(seed=seed, dark='33792c', light='86c24a')
    return s


def build_pine(scale=1.3, seed=1):
    return M2.build_pine2(scale=scale, seed=seed)


def build_pine_big():
    spec = M2.build_pine2(scale=1.9, seed=4, dark='1f5f2e', light='86c048')
    spec.update(w=512, h=640, pivot=(256, 64))
    return spec


def build_rock():
    shadow_catcher(4, 0.5, 0.5)
    sm = mat_grad('77716a', 'bdb6a8', 0.85, 0.0, 1.0)
    for k, (dx, dy, rx, ry, rz) in enumerate(((0.02, 0.06, 0.26, 0.22, 0.24), (-0.2, -0.12, 0.14, 0.13, 0.13),
                                             (0.2, -0.14, 0.11, 0.1, 0.09))):
        o = blob(0.5 + dx, 0.5 + dy, rz * 0.55, rx, ry, rz, sm, subdiv=2, jitter=0.16, seed=k + 3, flat_bottom=0.55)
        rbevel(o, 0.012, 2)
        for p in o.data.polygons:
            p.use_smooth = False
    # moss cap
    sblob(0.48, 0.58, 0.33, 0.12, 0.1, 0.04, foliage('4a9a2c', '9fd65a'), seed=9, jitter=0.2, subdiv=2)
    return dict(w=256, h=256, origin=(0, 0, 0), bottom_px=0, pivot=(128, 64))


def build_bush():
    shadow_catcher(4, 0.5, 0.5)
    fm = mat_grad('2f7f2a', '86c94e', 0.85, 0.05, 0.95)
    for k, (dx, dy, z, rr) in enumerate(((0.0, 0.06, 0.2, 0.22), (-0.16, -0.08, 0.15, 0.16), (0.16, -0.1, 0.14, 0.15),
                                         (0.0, -0.14, 0.12, 0.13))):
        sblob(0.5 + dx, 0.5 + dy, z, rr, rr, rr * 0.85, fm, seed=k + 11, jitter=0.06, subdiv=3)
    r = random.Random(3)
    for k in range(8):
        a = r.uniform(-2.6, 0.9)
        el = r.uniform(0.2, 0.9)
        x = 0.5 + math.cos(a) * 0.2 * math.cos(el)
        y = 0.5 + math.sin(a) * 0.2 * math.cos(el)
        sblob(x, y, 0.15 + 0.18 * math.sin(el), 0.025, 0.025, 0.025, mat('e2304a', 0.35, spec=0.5), jitter=0)
    return dict(w=256, h=256, origin=(0, 0, 0), bottom_px=0, pivot=(128, 64))


def build_sign_sale():
    """For-sale sign standing on a grid corner (plot center); origin = post base."""
    shadow_catcher(4, 0, 0)
    with grab() as g:
        pm = mat(WOOD_D, 0.85)
        cbox(-0.035, -0.035, 0, 0.035, 0.035, 0.62, pm, r=0.01)
        cbox(-0.27, -0.04, 0.3, 0.27, 0.0, 0.62, mat('d9a05a', 0.8), r=0.025)
        for z in (0.4, 0.52):
            box(-0.26, -0.045, z - 0.004, 0.26, -0.035, z + 0.004, mat('b0743a', 0.9))
        cbox(-0.28, -0.05, 0.6, 0.28, 0.01, 0.65, mat('a8692e', 0.8), r=0.015)
        coin = lathe([(0.105, -0.02), (0.11, 0.0), (0.105, 0.02), (0.08, 0.025), (0.0, 0.022)],
                     mat_grad('e8a11f', 'ffd94a', 0.3), verts=24)
        coin.rotation_euler = (math.radians(90), 0, 0)
        coin.location = (0, -0.055, 0.46)
        st = extrude_poly(star_pts(0.05, 0.022), 0.012, mat('fff1a8', 0.3), bev=0.003)
        st.location = (0, -0.085, 0.46)
        sblob(0, 0, 0.0, 0.08, 0.08, 0.03, mat('7a5a30', 0.95), jitter=0.1)
    xform(g.objs, Matrix.Rotation(math.radians(-45), 4, 'Z'))
    return dict(w=192, h=224, origin=(0, 0, 0), bottom_px=24, pivot=(96, 24))


def star_pts(R, r, n=5, rot=90):
    pts = []
    for k in range(2 * n):
        a = math.radians(rot) + k * math.pi / n
        rr = R if k % 2 == 0 else r
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    return pts


# ================================================================== worker (faces screen-right, 3/4)
def build_worker(phase=0):
    """phase 0 idle, +1 / -1 walk frames (legs/arms swing). Front = -Y (screen down-right)."""
    shadow_catcher(3, 0, 0)
    S = 1.25
    skin, denim, shirt, boot = mat('f7c49c', 0.6), mat('3f7ee0', 0.7), mat('f04a3c', 0.7), mat('6b4226', 0.7)
    sw = math.radians(28) * phase
    hip_z = 0.16 * S
    drop = hip_z * (1 - math.cos(sw)) if phase else 0.0
    groups = []
    for sx, ang in ((-0.06, sw), (0.06, -sw)):
        with grab() as g:
            sblob(sx * S, -0.012 * S, 0.03 * S, 0.05 * S, 0.068 * S, 0.035 * S, boot, jitter=0)
            ccyl(sx * S, 0, 0.04 * S, 0.045 * S, 0.14 * S, denim, verts=10, bev=0.01)
        xform(g.objs, about((sx * S, 0, hip_z), Matrix.Rotation(ang, 4, 'X')))
        groups += g.objs
    with grab() as body:
        sblob(0, 0, 0.25 * S, 0.12 * S, 0.1 * S, 0.12 * S, shirt, jitter=0)
        sblob(0, -0.01 * S, 0.2 * S, 0.12 * S, 0.095 * S, 0.075 * S, denim, jitter=0)
        cbox(-0.075 * S, -0.105 * S, 0.17 * S, 0.075 * S, -0.06 * S, 0.3 * S, denim, r=0.02)
        for sx in (-1, 1):
            sblob(sx * 0.055 * S, -0.108 * S, 0.27 * S, 0.014 * S, 0.008 * S, 0.014 * S, mat('ffd23f', 0.3), jitter=0)
            cbox(sx * 0.055 * S - 0.012, -0.1 * S, 0.27 * S, sx * 0.055 * S + 0.012, 0.09 * S, 0.37 * S, denim, r=0.008)
        sblob(0, 0, 0.5 * S, 0.15 * S, 0.14 * S, 0.14 * S, skin, jitter=0, subdiv=3)
        for sx in (-0.05, 0.05):
            sblob(sx * S, -0.132 * S, 0.5 * S, 0.016 * S, 0.01 * S, 0.024 * S, mat('2b1c12', 0.3), jitter=0)
            sblob(sx * 1.7 * S, -0.115 * S, 0.45 * S, 0.026 * S, 0.008 * S, 0.016 * S, mat('ff8f80', 0.7), jitter=0)
        sblob(0, -0.14 * S, 0.46 * S, 0.02 * S, 0.015 * S, 0.017 * S, mat('eea07c', 0.6), jitter=0)
        cbox(-0.03 * S, -0.142 * S, 0.418 * S, 0.03 * S, -0.128 * S, 0.428 * S, mat('b0503a', 0.6), r=0.004)  # smile
        sblob(0, 0.02 * S, 0.57 * S, 0.145 * S, 0.13 * S, 0.06 * S, mat('8a4f22', 0.9), jitter=0)
        lathe([(0.26 * S, 0.6 * S), (0.27 * S, 0.615 * S), (0.2 * S, 0.63 * S), (0.12 * S, 0.64 * S),
               (0.12 * S, 0.72 * S), (0.1 * S, 0.76 * S), (0.0, 0.77 * S)], mat(THATCH, 0.85), verts=16)
        lathe([(0.123 * S, 0.638 * S), (0.123 * S, 0.672 * S)], mat('e2483d', 0.7), verts=16)
    groups += body.objs
    for sx in (-1, 1):
        with grab() as g:
            ccyl(sx * 0.125 * S, 0, 0.17 * S, 0.035 * S, 0.14 * S, shirt, verts=10, bev=0.01)
            sblob(sx * 0.13 * S, -0.005, 0.15 * S, 0.042 * S, 0.042 * S, 0.042 * S, skin, jitter=0)
        xform(g.objs, about((sx * 0.125 * S, 0, 0.31 * S), Matrix.Rotation(sx * sw * 1.1, 4, 'X')))
        groups += g.objs
    if drop:
        xform(groups, Matrix.Translation((0, 0, -drop + 0.004)))
    return dict(w=160, h=224, origin=(0, 0, 0), bottom_px=16, pivot=(80, 16))


# ================================================================== animals (face screen-right, 3/4)
def build_chicken():
    shadow_catcher(3, 0, 0)
    wm = mat_grad('e8dccb', 'ffffff', 0.7, 0.0, 1.0)
    sblob(0, 0.01, 0.15, 0.1, 0.13, 0.1, wm, jitter=0)                      # body
    sblob(0, 0.13, 0.22, 0.06, 0.05, 0.08, wm, jitter=0.05, seed=2)          # tail
    sblob(0.0, -0.09, 0.27, 0.07, 0.07, 0.075, wm, jitter=0)                 # head
    for s in (-1, 1):
        sblob(s * 0.095, 0.02, 0.16, 0.025, 0.08, 0.055, wm, jitter=0)       # wings
        sblob(s * 0.035, -0.145, 0.29, 0.011, 0.006, 0.014, mat('1e140c', 0.3), jitter=0)
        ccyl(s * 0.04, 0.0, 0.0, 0.012, 0.08, mat('f5a623', 0.6), verts=6, bev=0.003)
        sblob(s * 0.04, -0.02, 0.008, 0.025, 0.035, 0.01, mat('f5a623', 0.6), jitter=0)
    beak = cyl(0, 0, 0, 0.03, 0.06, mat('ffb21f', 0.5), verts=8, r_top=0.0)
    beak.rotation_euler = (math.radians(90), 0, 0)
    beak.location = (0, -0.14, 0.26)
    for k, (dy, dz, rr) in enumerate(((-0.11, 0.35, 0.022), (-0.08, 0.36, 0.025), (-0.05, 0.345, 0.02))):
        sblob(0, dy, dz, 0.012, rr, rr, mat('e8312a', 0.5), jitter=0)
    sblob(0, -0.15, 0.22, 0.012, 0.012, 0.022, mat('e8312a', 0.5), jitter=0)
    return dict(w=96, h=96, origin=(0, 0, 0), bottom_px=14, pivot=(48, 14))


def build_cow():
    shadow_catcher(3, 0, 0)
    wm = mat('fbf8f2', 0.75)
    bk = mat('2e2a28', 0.75)
    pk = mat('f3a5a0', 0.6)
    body = cbox(-0.17, -0.3, 0.24, 0.17, 0.3, 0.5, wm, r=0.1, seg=4)
    # spots (flattened blobs pushed onto the body sides)
    for k, (x, y, z, rx, ry, rz) in enumerate(((-0.168, 0.05, 0.4, 0.02, 0.1, 0.07), (-0.168, -0.17, 0.33, 0.02, 0.06, 0.05),
                                              (0.168, 0.12, 0.36, 0.02, 0.11, 0.08), (0.0, 0.18, 0.5, 0.1, 0.08, 0.012),
                                              (-0.05, -0.1, 0.5, 0.07, 0.06, 0.012))):
        sblob(x, y, z, rx, ry, rz, bk, jitter=0.15, seed=k)
    for sx in (-0.1, 0.1):
        for sy in (-0.2, 0.2):
            ccyl(sx, sy, 0.0, 0.045, 0.28, wm, verts=10, bev=0.01)
            ccyl(sx, sy, 0.0, 0.047, 0.05, bk, verts=10, bev=0.01)
    sblob(0, 0.1, 0.22, 0.07, 0.07, 0.04, pk, jitter=0)  # udder
    # head
    sblob(0, -0.36, 0.53, 0.11, 0.12, 0.11, wm, jitter=0)
    sblob(0, -0.45, 0.47, 0.09, 0.06, 0.07, pk, jitter=0)
    for s in (-1, 1):
        sblob(s * 0.04, -0.505, 0.48, 0.014, 0.008, 0.012, mat('8a4a44', 0.5), jitter=0)
        sblob(s * 0.055, -0.455, 0.585, 0.018, 0.01, 0.024, mat('1e140c', 0.3), jitter=0)
        ear = sblob(s * 0.14, -0.33, 0.6, 0.06, 0.025, 0.03, wm, jitter=0)
        ear.rotation_euler = (0, s * 0.3, 0)
        h = ccyl(0, 0, 0, 0.016, 0.07, mat('f2e6c8', 0.5), verts=6, r_top=0.006, bev=0.003)
        h.rotation_euler = (0, s * 0.6, 0)
        h.location = (s * 0.07, -0.34, 0.63)
    sblob(-0.06, -0.32, 0.6, 0.05, 0.05, 0.025, bk, jitter=0.1)
    # tail
    t = ccyl(0, 0.3, 0.45, 0.012, 0.25, wm, verts=6, bev=0.003)
    t.rotation_euler = (math.radians(160), 0, 0)
    t.location = (0, 0.3, 0.46)
    sblob(0, 0.36, 0.22, 0.025, 0.025, 0.04, bk, jitter=0)
    return dict(w=224, h=192, origin=(0, 0, 0), bottom_px=40, pivot=(112, 40))
