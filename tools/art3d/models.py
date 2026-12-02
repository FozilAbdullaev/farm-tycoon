"""Procedural low-poly models. Each build_* function populates the (reset) scene and returns a render spec dict:
   {w, h, origin, bottom_px, pivot: (px, py) or None, post: optional callable(img)->img, hide_for: ...}
"""
import math
import random

import bpy
from mathutils import Vector

from lib3d import (mat, vcol_mat, hexrgb, mesh_obj, box, cyl, blob, prism_roof, gable_wall, lumpy, bevel,
                   shadow_catcher)

# palette (sRGB hex)
GRASS = ['5fae3a', '67b53e', '58a636', '63b03b', '52a033', '6dbb44']
DARK_PINE = '2f7d3b'
PINE = '3f9a46'
WOOD = 'a0662f'
WOOD_D = '7a4a22'
WOOD_L = 'c48a4c'
THATCH = 'e3ac3e'
THATCH_D = 'c99232'
THATCH_L = 'efc158'
STONE = 'b8b2a7'
PLASTER = 'f6ead0'
SOIL = '8a5a32'
SOIL_D = '6b4226'


def hsh(*a):
    h = 2166136261
    for v in a:
        h = ((h ^ (int(v) & 0xffffffff)) * 16777619) & 0xffffffff
    return h


# ============================================================ ground tiles
def ground_patch(ox, oy, colors, n=6, zamp=0.012, seed=1, name='ground'):
    """Periodic (1x1) low-poly ground: n x n lattice, z jitter + per-face colour periodic in tile space."""
    verts, faces, cols = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            ii, jj = i % n, j % n
            r = random.Random(hsh(seed, ii, jj))
            jx = (r.uniform(-0.25, 0.25) / n) if 0 < i < n and 0 < j < n else 0.0
            jy = (r.uniform(-0.25, 0.25) / n) if 0 < i < n and 0 < j < n else 0.0
            # border vertices: jitter only along the border so neighbours match (keep simple: none)
            z = r.uniform(0, zamp)
            verts.append((ox + i / n + jx, oy + j / n + jy, z))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            b, c, d = a + 1, a + n + 2, a + n + 1
            for k, tri in enumerate(((a, b, c), (a, c, d)) if (i + j) % 2 == 0 else ((a, b, d), (b, c, d))):
                faces.append(tri)
                r = random.Random(hsh(seed + 7, i, j, k))
                cols.append(r.choice(colors))
    return mesh_obj(name, verts, faces, vcol_mat(0.9), colors=cols)


def grass_tuft(x, y, s, seed, colors=('4f9e30', '5aad35', '8ad65a')):
    r = random.Random(seed)
    m = [mat(c, 0.8) for c in colors]
    for k in range(r.randint(3, 5)):
        a = r.uniform(0, math.tau)
        lean = r.uniform(0.2, 0.5)
        h = s * r.uniform(0.7, 1.1)
        bx, by = x + math.cos(a) * s * 0.15, y + math.sin(a) * s * 0.15
        w = s * 0.16
        pa = a + math.pi / 2
        tip = (bx + math.cos(a) * h * lean, by + math.sin(a) * h * lean, h)
        mesh_obj('blade', [(bx + math.cos(pa) * w, by + math.sin(pa) * w, 0),
                           (bx - math.cos(pa) * w, by - math.sin(pa) * w, 0), tip],
                 [(0, 1, 2)], m[k % len(m)])


def build_tile(kind, variant=1):
    """Renders the centre tile of a 3x3 periodic patch; returns spec with a diamond mask post-process."""
    if kind == 'grass':
        colors = GRASS
    elif kind == 'forest':
        colors = ['3f7a33', '467f36', '3a7030', '4b8a3c']
    elif kind == 'sand':
        colors = ['f3d58e', 'efcf86', 'f6dc9c', 'ebc97c']
    else:  # water
        colors = ['3fa9e0', '3aa3dc', '45afe4', '36a0d8']
    zamp = {'grass': 0.014, 'forest': 0.014, 'sand': 0.008, 'water': 0.004}[kind]
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            ground_patch(dx, dy, colors, n=6 if kind != 'water' else 4, zamp=zamp, seed=10 + variant)
            r = random.Random(100 + variant)
            if kind in ('grass', 'forest'):
                for t in range(4 + variant):
                    x, y = r.uniform(0.05, 0.95), r.uniform(0.05, 0.95)
                    grass_tuft(dx + x, dy + y, 0.07, seed=t * 13 + variant,
                               colors=('4f9e30', '5aad35', '8ad65a') if kind == 'grass' else ('2f6428', '3a7a30', '4f8f3a'))
                if variant == 2 and kind == 'grass':
                    for t in range(4):
                        x, y = r.uniform(0.1, 0.9), r.uniform(0.1, 0.9)
                        c = r.choice(['ffffff', 'ffe066', 'ff9ab8'])
                        cyl(dx + x, dy + y, 0.0, 0.006, 0.035, mat('3f8f2f'), verts=4)
                        blob(dx + x, dy + y, 0.04, 0.02, 0.02, 0.012, mat(c, 0.6), subdiv=1, jitter=0.0, seed=t)
            if kind == 'water':
                for t in range(3):
                    x, y = r.uniform(0.1, 0.9), r.uniform(0.1, 0.9)
                    box(dx + x - 0.08, dy + y - 0.006, 0.004, dx + x + 0.08, dy + y + 0.006, 0.008,
                        mat('bfeaff', 0.3))
    return dict(w=256, h=128, origin=(0, 0, 0), bottom_px=0, tile=True)


# ============================================================ helpers for props
def fence_run(p0, p1, n_posts, post_h=0.16, rail_mat=None, post_mat=None, name='fence'):
    rail_mat = rail_mat or mat(WOOD_L, 0.8)
    post_mat = post_mat or mat(WOOD, 0.8)
    (x0, y0), (x1, y1) = p0, p1
    for i in range(n_posts):
        t = i / (n_posts - 1)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        box(x - 0.025, y - 0.025, 0, x + 0.025, y + 0.025, post_h, post_mat, bev=0.006)
        # pointed cap
        cyl(x, y, post_h, 0.035, 0.03, post_mat, verts=4, r_top=0.0, rot=math.pi / 4)
    L = math.hypot(x1 - x0, y1 - y0)
    ang = math.atan2(y1 - y0, x1 - x0)
    for zr in (post_h * 0.45, post_h * 0.85):
        ob = box(0, -0.012, zr - 0.018, L, 0.012, zr + 0.018, rail_mat, bev=0.005)
        ob.rotation_euler = (0, 0, ang)
        ob.location = (x0, y0, 0)


def log(x, y, z, length, r, axis='X', bark=WOOD_D):
    cyl(x, y, z, r, length, mat(bark, 0.9), verts=7, axis=axis)
    # end cap (light wood) slightly proud
    if axis == 'X':
        cyl(x - 0.003, y, z, r * 0.86, 0.006, mat('e7c08a', 0.8), verts=7, axis='X')
    else:
        cyl(x, y - 0.003, z, r * 0.86, 0.006, mat('e7c08a', 0.8), verts=7, axis='Y')


def window(x, y, z, w, h, face='-Y', frame=WOOD_D, shutter=None, box_flowers=False):
    """Window on a wall facing -Y (plane y) or -X (plane x)."""
    g = mat('8fd3f0', 0.15, spec=0.6)
    fm = mat(frame, 0.8)
    t = 0.02
    if face == '-Y':
        box(x - w / 2 - t, y - 0.02, z - h / 2 - t, x + w / 2 + t, y + 0.005, z + h / 2 + t, fm)
        box(x - w / 2, y - 0.03, z - h / 2, x + w / 2, y - 0.01, z + h / 2, g)
        box(x - 0.008, y - 0.035, z - h / 2, x + 0.008, y - 0.02, z + h / 2, fm)
        box(x - w / 2, y - 0.035, z - 0.008, x + w / 2, y - 0.02, z + 0.008, fm)
        if shutter:
            for sx in (x - w / 2 - t - w * 0.45, x + w / 2 + t):
                box(sx, y - 0.03, z - h / 2, sx + w * 0.45, y - 0.005, z + h / 2, mat(shutter, 0.8), bev=0.004)
        if box_flowers:
            box(x - w / 2 - t, y - 0.07, z - h / 2 - t - 0.05, x + w / 2 + t, y, z - h / 2 - t, mat(WOOD, 0.8), bev=0.005)
            r = random.Random(int(x * 100 + z * 10))
            for k in range(5):
                fx = x - w / 2 + k * w / 4
                blob(fx, y - 0.04, z - h / 2 - t + 0.005, 0.03, 0.025, 0.025, mat('4f9e30'), seed=k)
                blob(fx + 0.01, y - 0.05, z - h / 2 - t + 0.03, 0.018, 0.018, 0.016,
                     mat(r.choice(['e8475a', 'ffd23f', 'ffffff', 'ff8fb3']), 0.6), seed=k + 5)
    else:
        box(x - 0.005, y - w / 2 - t, z - h / 2 - t, x + 0.02, y + w / 2 + t, z + h / 2 + t, fm)
        box(x - 0.03, y - w / 2, z - h / 2, x - 0.01, y + w / 2, z + h / 2, g)
        box(x - 0.035, y - 0.008, z - h / 2, x - 0.02, y + 0.008, z + h / 2, fm)
        box(x - 0.035, y - w / 2, z - 0.008, x - 0.02, y + w / 2, z + 0.008, fm)
        if shutter:
            for sy in (y - w / 2 - t - w * 0.45, y + w / 2 + t):
                box(x - 0.03, sy, z - h / 2, x - 0.005, sy + w * 0.45, z + h / 2, mat(shutter, 0.8), bev=0.004)
        if box_flowers:
            box(x - 0.07, y - w / 2 - t, z - h / 2 - t - 0.05, x, y + w / 2 + t, z - h / 2 - t, mat(WOOD, 0.8), bev=0.005)
            r = random.Random(int(y * 100 + z * 10))
            for k in range(5):
                fy = y - w / 2 + k * w / 4
                blob(x - 0.04, fy, z - h / 2 - t + 0.005, 0.025, 0.03, 0.025, mat('4f9e30'), seed=k)
                blob(x - 0.05, fy + 0.01, z - h / 2 - t + 0.03, 0.018, 0.018, 0.016,
                     mat(r.choice(['e8475a', 'ffd23f', 'ffffff', 'ff8fb3']), 0.6), seed=k + 5)


def thatch_roof(x0, x1, y0, y1, z_eave, z_ridge, overhang=0.14, thick=0.12, seed=0, ridge_axis='X'):
    """Thick layered thatch: 3 stacked lumpy prisms -> stepped straw courses at the eaves, rounded by bevel."""
    cols = [THATCH_D, THATCH, THATCH_L]
    roof = None
    for k in range(3):
        oh = overhang - k * 0.07
        dz = k * 0.045
        ob = prism_roof(x0, x1, y0, y1, z_eave + dz, z_ridge + dz * 1.1, mat(cols[k], 0.95), overhang=oh,
                        thick=thick * (1 if k == 0 else 0.6), ridge_axis=ridge_axis)
        lumpy(ob, amount=0.014, seed=seed + k, cuts=4)
        bevel(ob, 0.03, 2, limit_angle=35)
        roof = roof or ob
    zr = z_ridge + 0.1
    if ridge_axis == 'X':
        ym = (y0 + y1) / 2
        cyl(x0 - overhang + 0.02, ym, zr - 0.04, 0.07, x1 - x0 + 2 * overhang - 0.04, mat(THATCH_D, 0.95),
            verts=7, axis='X', bev=0.015)
    else:
        xm = (x0 + x1) / 2
        cyl(xm, y0 - overhang + 0.02, zr - 0.04, 0.07, y1 - y0 + 2 * overhang - 0.04, mat(THATCH_D, 0.95),
            verts=7, axis='Y', bev=0.015)
    return roof


def soil_and_furrows(x0, x1, y0, y1, rows=5):
    box(x0, y0, 0, x1, y1, 0.03, mat(SOIL_D, 0.95))
    ys = []
    for k in range(rows):
        yc = y0 + (y1 - y0) * (k + 0.5) / rows
        ys.append(yc)
        w = (y1 - y0) / rows * 0.36
        # triangular ridge along X
        v = [(x0 + 0.03, yc - w, 0.03), (x1 - 0.03, yc - w, 0.03), (x1 - 0.03, yc, 0.085), (x0 + 0.03, yc, 0.085),
             (x0 + 0.03, yc + w, 0.03), (x1 - 0.03, yc + w, 0.03)]
        f = [(0, 1, 2, 3), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)]
        ob = mesh_obj('ridge', v, f, mat(SOIL, 0.95))
        lumpy(ob, 0.006, seed=k, cuts=3)
    return ys


# ============================================================ field + carrots
FIELD_SOIL = (0.16, 1.84, 0.16, 1.84)


def build_field(with_fence=True):
    x0, x1, y0, y1 = FIELD_SOIL
    ys = soil_and_furrows(x0, x1, y0, y1, rows=5)
    if with_fence:
        e = 0.07
        fence_run((e, e), (2 - e, e), 6)
        fence_run((e, e), (e, 2 - e), 6)
        fence_run((2 - e, e), (2 - e, 2 - e), 6)
        fence_run((e, 2 - e), (2 - e, 2 - e), 6)
    return ys


def carrot_plant(x, y, seed, ripe=True):
    r = random.Random(seed)
    if ripe:
        cyl(x, y, 0.05, 0.035, 0.05, mat('f08a24', 0.7), verts=7, r_top=0.028)
    lm = [mat('5cb83f', 0.8), mat('4aa334', 0.8), mat('7cd04a', 0.8)]
    for k in range(5):
        a = k * math.tau / 5 + r.uniform(-0.3, 0.3)
        lean = r.uniform(0.35, 0.6)
        h = r.uniform(0.14, 0.19)
        tip = (x + math.cos(a) * h * lean, y + math.sin(a) * h * lean, 0.09 + h)
        blob((x + tip[0]) / 2, (y + tip[1]) / 2, (0.1 + tip[2]) / 2, 0.035, 0.035, h * 0.5, lm[k % 3],
             subdiv=1, jitter=0.2, seed=seed * 7 + k).rotation_euler = (
            math.cos(a + math.pi / 2) * -lean * 0.9, math.sin(a + math.pi / 2) * -lean * 0.9 * -1, 0)


def build_carrots(ys):
    x0, x1 = FIELD_SOIL[0], FIELD_SOIL[1]
    n = 6
    for ri, y in enumerate(ys):
        for i in range(n):
            x = x0 + 0.13 + (x1 - x0 - 0.26) * i / (n - 1)
            carrot_plant(x, y, seed=ri * 10 + i)


def build_field_sprite():
    shadow_catcher(6, 1, 1)
    build_field()
    return dict(w=512, h=320, origin=(0, 0, 0), bottom_px=0)


def build_field_carrots_combined():
    shadow_catcher(6, 1, 1)
    ys = build_field()
    build_carrots(ys)
    return dict(w=512, h=320, origin=(0, 0, 0), bottom_px=0)


def build_carrots_only():
    """Field geometry present as holdout (cuts occluded plant pixels, e.g. behind the front fence)."""
    ys = build_field()
    for ob in list(bpy.context.scene.objects):
        if ob.type == 'MESH':
            ob.is_holdout = True
    build_carrots(ys)
    return dict(w=512, h=320, origin=(0, 0, 0), bottom_px=0)


# ============================================================ house
def build_house():
    shadow_catcher(8, 1, 1)
    x0, x1, y0, y1 = 0.3, 1.72, 0.38, 1.6
    zb, ze, zr = 0.08, 0.62, 1.12
    # stone foundation
    box(x0 - 0.05, y0 - 0.05, 0, x1 + 0.05, y1 + 0.05, zb, mat(STONE, 0.9), bev=0.02)
    gable_wall(x0, x1, y0, y1, zb, ze, zr, mat(PLASTER, 0.9), ridge_axis='Y')
    # timber frame on the visible faces (-X gable face and -Y long face)
    tm = mat(WOOD_D, 0.85)
    for x in (x0, x1):  # corner posts
        for y in (y0, y1):
            box(x - 0.035, y - 0.035, zb, x + 0.035, y + 0.035, ze, tm)
    box(x0 - 0.03, y0 - 0.03, ze - 0.05, x1 + 0.03, y0 + 0.01, ze, tm)            # -Y top beam
    box(x0 - 0.03, y0 - 0.03, zb, x0 + 0.01, y1 + 0.03, zb + 0.04, tm)             # -X sill
    box(x0 - 0.03, y0 - 0.03, zb, x1 + 0.03, y0 + 0.01, zb + 0.04, tm)             # -Y sill
    # gable (ridge along Y -> gable faces -Y and +Y): visible gable on -Y
    roof = thatch_roof(x0, x1, y0, y1, ze, zr, overhang=0.16, thick=0.12, seed=3, ridge_axis='Y')
    # door on -Y gable face, windows
    xm = (x0 + x1) / 2
    box(xm - 0.13, y0 - 0.03, zb, xm + 0.13, y0 + 0.005, zb + 0.4, mat(WOOD_D, 0.8))
    box(xm - 0.1, y0 - 0.045, zb, xm + 0.1, y0 - 0.02, zb + 0.36, mat('5f9e44', 0.7), bev=0.008)
    blob(xm + 0.06, y0 - 0.055, zb + 0.18, 0.012, 0.012, 0.012, mat('f2c94c', 0.3), seed=1)
    box(xm - 0.2, y0 - 0.16, 0, xm + 0.2, y0, zb, mat(STONE, 0.9), bev=0.015)  # step
    window(x0 + 0.27, y0, zb + 0.3, 0.2, 0.2, '-Y', shutter='5f9e44', box_flowers=True)
    window(x1 - 0.27, y0, zb + 0.3, 0.2, 0.2, '-Y', shutter='5f9e44', box_flowers=True)
    # round attic window in gable
    cyl(xm, y0 - 0.01, ze + 0.16, 0.085, 0.03, mat(WOOD_D), verts=10, axis='Y')
    cyl(xm, y0 - 0.025, ze + 0.16, 0.06, 0.02, mat('8fd3f0', 0.15), verts=10, axis='Y')
    # windows on the -X long side
    for yy in (y0 + 0.35, y1 - 0.35):
        window(x0, yy, zb + 0.3, 0.2, 0.2, '-X', shutter='5f9e44', box_flowers=False)
    # chimney through the +X slope (back)
    box(x1 - 0.35, y1 - 0.45, ze, x1 - 0.17, y1 - 0.27, zr + 0.25, mat(STONE, 0.9), bev=0.015)
    box(x1 - 0.38, y1 - 0.48, zr + 0.22, x1 - 0.14, y1 - 0.24, zr + 0.29, mat('8f897f', 0.9), bev=0.01)
    # props: barrel, log pile, path stones
    cyl(x1 + 0.12, y0 + 0.1, 0, 0.09, 0.2, mat(WOOD, 0.8), verts=10, r_top=0.085, bev=0.01)
    for (lx, lz, ly) in ((0.06, 0.05, 0.55), (0.06, 0.05, 0.67), (0.06, 0.05, 0.79), (0.06, 0.15, 0.61), (0.06, 0.15, 0.73)):
        log(lx, ly, lz, 0.22, 0.055, axis='X')
    for k, (px, py) in enumerate(((xm + 0.05, 0.18), (xm - 0.06, 0.08))):
        blob(px, py, 0.0, 0.07, 0.05, 0.02, mat('d6d1c8', 0.9), seed=k, jitter=0.15)
    for k, (tx, ty) in enumerate(((0.15, 0.2), (1.85, 0.3), (1.9, 1.5))):
        grass_tuft(tx, ty, 0.07, seed=k)
    return dict(w=512, h=512, origin=(0, 0, 0), bottom_px=0)


# ============================================================ coop
def build_coop():
    shadow_catcher(8, 1, 1)
    # fenced run on the front (-Y) half
    straw = mat('e6c060', 0.95)
    box(0.12, 0.12, 0, 1.88, 0.9, 0.012, straw)
    e = 0.1
    fence_run((e, e), (1.9, e), 7, post_h=0.13)
    fence_run((e, e), (e, 0.95), 4, post_h=0.13)
    fence_run((1.9, e), (1.9, 0.95), 4, post_h=0.13)
    # hut on stilts at the back
    x0, x1, y0, y1 = 0.35, 1.65, 0.95, 1.8
    zb, ze, zr = 0.16, 0.6, 0.95
    for x in (x0 + 0.06, x1 - 0.06):
        for y in (y0 + 0.06, y1 - 0.06):
            box(x - 0.035, y - 0.035, 0, x + 0.035, y + 0.035, zb, mat(WOOD_D, 0.9))
    walls = gable_wall(x0, x1, y0, y1, zb, ze, zr, mat('c98a4e', 0.85), ridge_axis='X')
    # vertical planks hint on -Y face
    for k in range(1, 12):
        x = x0 + (x1 - x0) * k / 12
        box(x - 0.006, y0 - 0.008, zb, x + 0.006, y0, ze, mat('9a6234', 0.9))
    for x in (x0, x1):
        box(x - 0.03, y0 - 0.03, zb, x + 0.03, y0 + 0.03, ze, mat(WOOD_D, 0.85))
    thatch_roof(x0, x1, y0, y1, ze, zr, overhang=0.14, thick=0.1, seed=5, ridge_axis='X')
    # hen door + ramp
    xm = (x0 + x1) / 2
    box(xm - 0.11, y0 - 0.02, zb, xm + 0.11, y0 + 0.002, zb + 0.24, mat(WOOD_D, 0.8))
    box(xm - 0.08, y0 - 0.03, zb, xm + 0.08, y0 - 0.01, zb + 0.2, mat('2b1a0e', 0.9))
    ramp = mesh_obj('ramp', [(xm - 0.1, y0, zb), (xm + 0.1, y0, zb), (xm + 0.1, y0 - 0.42, 0.01), (xm - 0.1, y0 - 0.42, 0.01)],
                    [(0, 1, 2, 3)], mat(WOOD_L, 0.85))
    for k in range(1, 5):
        t = k / 5
        box(xm - 0.1, y0 - 0.42 * t - 0.012, zb * (1 - t) + 0.01, xm + 0.1, y0 - 0.42 * t + 0.012, zb * (1 - t) + 0.03,
            mat(WOOD_D, 0.85))
    # nest window on -X gable
    window(x0, (y0 + y1) / 2, zb + 0.28, 0.16, 0.14, '-X', frame=WOOD_D)
    # feed trough + egg basket
    box(1.25, 0.3, 0, 1.7, 0.42, 0.08, mat(WOOD, 0.85), bev=0.01)
    box(1.27, 0.32, 0.05, 1.68, 0.40, 0.085, mat('f2d06b', 0.9))
    cyl(0.4, 0.4, 0, 0.13, 0.08, mat(WOOD_L, 0.9), verts=9, r_top=0.15)
    for k, (ex, ey) in enumerate(((0.36, 0.38), (0.44, 0.42), (0.4, 0.33))):
        blob(ex, ey, 0.1, 0.035, 0.035, 0.045, mat('fff3dd', 0.5), seed=k, jitter=0.0)
    return dict(w=512, h=448, origin=(0, 0, 0), bottom_px=0)


# ============================================================ trees
def build_pine(scale=1.0, seed=0, col=DARK_PINE):
    shadow_catcher(4, 0.5, 0.5)
    cx, cy = 0.5, 0.5
    s = scale
    cyl(cx, cy, 0, 0.07 * s, 0.3 * s, mat('7a4a22', 0.9), verts=6, r_top=0.05 * s)
    tiers = [(0.2, 0.44, 0.5), (0.45, 0.36, 0.45), (0.68, 0.28, 0.4), (0.88, 0.19, 0.36)]
    r = random.Random(seed)
    cols = [col, '2f7d3b', '378a41', '3c9446']
    for i, (z, rad, h) in enumerate(tiers):
        # skirt ring (slightly drooping lower rim) + cone, gives a distinct tier edge
        ob = cyl(cx, cy, (z - 0.05) * s, rad * s, h * s, mat(cols[i % 4] if i else col, 0.85), verts=8,
                 r_top=0.0, rot=r.uniform(0, 1))
        cyl(cx, cy, (z - 0.08) * s, rad * 0.98 * s, 0.05 * s, mat('25622e', 0.9), verts=8, r_top=rad * s,
            rot=ob.rotation_euler.z)
        lumpy(ob, 0.012 * s, seed=seed + i, cuts=1)
    return dict(w=384, h=448, origin=(0, 0, 0), bottom_px=0, pivot=(192, 64))


def build_round_tree(seed=0):
    shadow_catcher(4, 0.5, 0.5)
    cx, cy = 0.5, 0.5
    cyl(cx, cy, 0, 0.08, 0.45, mat('8a5a2e', 0.9), verts=6, r_top=0.055)
    cyl(cx, cy, 0.3, 0.025, 0.2, mat('8a5a2e', 0.9), verts=5, r_top=0.01).rotation_euler = (0.6, 0, 0.8)
    leaves = ['5cb83f', '66c044', '52a838']
    blobs = [(0, 0, 0.75, 0.36, 0.36, 0.32), (-0.18, 0.12, 0.62, 0.24, 0.24, 0.22), (0.16, -0.15, 0.6, 0.24, 0.24, 0.22),
             (0.05, 0.12, 0.98, 0.24, 0.24, 0.2)]
    for i, (dx, dy, z, rx, ry, rz) in enumerate(blobs):
        blob(cx + dx, cy + dy, z, rx, ry, rz, mat(leaves[i % 3], 0.85), subdiv=1, jitter=0.12, seed=seed + i)
    return dict(w=384, h=384, origin=(0, 0, 0), bottom_px=0, pivot=(192, 64))


# ============================================================ worker
def build_worker():
    shadow_catcher(3, 0, 0)
    # model centred at origin, facing the camera (toward -X-Y)
    face = math.radians(-135)  # +X axis of the model rotated to face camera direction? we build facing -Y then rotate
    parts = []

    def P(ob):
        parts.append(ob)
        return ob
    skin, denim, shirt, boot = mat('f5c39b', 0.7), mat('3f74c9', 0.8), mat('e2483d', 0.8), mat('6b4226', 0.8)
    for sx in (-0.055, 0.055):
        P(box(sx - 0.04, -0.06, 0, sx + 0.04, 0.05, 0.05, boot, bev=0.012))
        P(cyl(sx, 0, 0.04, 0.038, 0.17, denim, verts=6))
    P(box(-0.1, -0.06, 0.19, 0.1, 0.06, 0.38, shirt, bev=0.03, taper=0.0))
    P(box(-0.085, -0.075, 0.18, 0.085, 0.0, 0.33, denim, bev=0.01))          # bib
    P(box(-0.105, -0.065, 0.17, 0.105, 0.065, 0.24, denim, bev=0.02))        # pants top
    for sx in (-1, 1):
        a = P(cyl(sx * 0.125, 0, 0.2, 0.032, 0.17, shirt, verts=6))
        P(blob(sx * 0.13, -0.005, 0.19, 0.035, 0.035, 0.035, skin, seed=3))
        P(box(sx * 0.06 - 0.012, -0.078, 0.3, sx * 0.06 + 0.012, -0.07, 0.38, denim))  # strap
        P(blob(sx * 0.055, -0.08, 0.3, 0.012, 0.008, 0.012, mat('f2c94c', 0.3), seed=4, jitter=0))
    P(blob(0, 0, 0.5, 0.11, 0.105, 0.11, skin, subdiv=2, jitter=0.02, seed=5))
    for sx in (-0.04, 0.04):
        P(blob(sx, -0.1, 0.51, 0.013, 0.008, 0.018, mat('2b1c12', 0.4), seed=6, jitter=0))
        P(blob(sx * 1.6, -0.085, 0.47, 0.02, 0.006, 0.014, mat('f28a7a', 0.7), seed=6, jitter=0))
    P(blob(0, -0.11, 0.48, 0.016, 0.012, 0.014, mat('e8a27e', 0.7), seed=7, jitter=0))
    P(box(-0.1, -0.06, 0.53, 0.1, 0.08, 0.6, mat('7a4a22', 0.9), bev=0.02))  # hair
    # straw hat
    P(cyl(0, 0, 0.58, 0.21, 0.025, mat(THATCH, 0.9), verts=12, r_top=0.19))
    P(cyl(0, 0, 0.6, 0.11, 0.1, mat(THATCH, 0.9), verts=10, r_top=0.09))
    P(cyl(0, 0, 0.6, 0.112, 0.03, mat('e2483d', 0.8), verts=10))
    # rotate whole figure to face camera: built facing -Y; camera looks along +X+Y so face (-1,-1) -> rotate -45 deg
    import mathutils
    rot = mathutils.Matrix.Rotation(math.radians(-45), 4, 'Z')
    bpy.context.view_layer.update()
    for ob in parts:
        ob.matrix_world = rot @ ob.matrix_world
    return dict(w=128, h=176, origin=(0, 0, 0), bottom_px=16, pivot=(64, 16))
