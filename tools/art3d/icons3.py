"""3D item icons (96x96, 3/4 view). Each builder models the item around the origin; render_all fits the camera."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from lib3d import mat, mat_grad, cyl, box, lathe, smooth, rbevel, mesh_obj
from models2 import cbox, ccyl, sblob, thatch_mat, foliage, log_pile, WOOD, WOOD_D, WOOD_L, THATCH
from models3 import (grab, xform, extrude_poly, torus_arc, ribbed, star_pts, leaf, pie_model, _pumpkin, milk_can)

GOLD = ('e09a1a', 'ffd94a')


def face(objs, yaw=18, tilt=22, pre=None):
    """Turn something modelled facing -Y toward the camera, with a bit of 3/4 yaw and a backward tilt."""
    M = Matrix.Rotation(math.radians(-45 + yaw), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X')
    if pre is not None:
        M = M @ pre
    xform(objs, M)


def disc_y(prof, material, verts=32):
    """Lathe around Z then lay it so its top faces -Y (toward the viewer before face())."""
    ob = lathe(prof, material, verts=verts)
    ob.rotation_euler = (math.radians(90), 0, 0)
    return ob


# ------------------------------------------------------------------ items
def i_coin():
    with grab() as g:
        disc_y([(0.0, -0.06), (0.4, -0.06), (0.43, -0.03), (0.43, 0.03), (0.4, 0.06), (0.33, 0.065), (0.31, 0.045),
                (0.0, 0.045)], mat_grad(*GOLD, 0.3), 40)
        st = extrude_poly(star_pts(0.2, 0.09), 0.06, mat_grad('f0b020', 'fff1a0', 0.3), bev=0.012)
        st.location = (0, -0.05, 0)
    face(g.objs, yaw=25, tilt=15)


def i_xp():
    with grab() as g:
        extrude_poly(star_pts(0.5, 0.24), 0.18, mat_grad('f2a81a', 'ffe45c', 0.35), bev=0.06, seg=4)
        st = extrude_poly(star_pts(0.2, 0.1), 0.05, mat('fff6c0', 0.3), bev=0.015)
        st.location = (0, -0.09, 0.02)
    face(g.objs, yaw=20, tilt=12)


def i_wood():
    log_pile(0, 0, axis='Y', n=(3, 2), r=0.14, L=0.7)


def i_wheat():
    gm = mat_grad('c98a1e', 'ffd75e', 0.7, 0.0, 1.0)
    r = random.Random(3)
    with grab() as g:
        for k in range(9):
            a = (k - 4) * 0.09
            st = ccyl(0, 0, 0, 0.018, 0.75, gm, verts=6, bev=0.004)
            st.rotation_euler = (0, a, 0)
            st.location = (math.sin(a) * -0.32, (k % 3 - 1) * 0.02, 0)
            e = sblob(0, 0, 0, 0.045, 0.04, 0.13, mat_grad('d39a2c', 'ffe27a', 0.6), seed=k, jitter=0.08)
            e.rotation_euler = (0, a, 0)
            e.location = (math.sin(a) * -0.32 + math.sin(a) * 0.8, (k % 3 - 1) * 0.02, math.cos(a) * 0.8)
        cbox(-0.09, -0.06, 0.25, 0.09, 0.06, 0.33, mat('e2483d', 0.7), r=0.02)
    face(g.objs, yaw=10, tilt=5, pre=Matrix.Translation((0, 0, -0.4)))


def i_carrot():
    with grab() as g:
        ob = lathe([(0.0, 0.0), (0.05, 0.08), (0.11, 0.35), (0.14, 0.6), (0.12, 0.68), (0.0, 0.7)],
                   mat_grad('e86410', 'ff9a3a', 0.45), verts=16)
        fm = foliage('3f9a2c', 'b4ea62', 0.0, 1.0)
        for k, a in enumerate((-30, 0, 30)):
            l = leaf(0, 0, 0.66, 0.32, 0.1, 90, 90, fm, seed=k)
            l.rotation_euler = (0, -math.radians(90 - a), math.radians(90))
            l.location = (math.sin(math.radians(a)) * 0.14, 0, 0.66 + 0.14)
    xform(g.objs, Matrix.Rotation(math.radians(-35), 4, 'Y'))
    face(g.objs, yaw=0, tilt=0)


def i_corn():
    with grab() as g:
        cob = sblob(0, 0, 0.42, 0.15, 0.15, 0.4, mat_grad('e8a51f', 'ffd94a', 0.45), jitter=0.02, subdiv=3)
        # kernel bumps
        for k in range(60):
            a = (k % 10) * math.tau / 10 + (k // 10) * 0.3
            zz = 0.12 + (k // 10) * 0.12
            rr = 0.15 * math.sqrt(max(0.05, 1 - ((zz - 0.42) / 0.4) ** 2))
            sblob(math.cos(a) * rr, math.sin(a) * rr, zz, 0.035, 0.035, 0.035, mat('ffd23f', 0.4), jitter=0, subdiv=1)
        hm = foliage('3c8f2a', '9fd65a', 0.0, 1.0)
        for k, a in enumerate((200, 300, 60)):
            l = leaf(0, 0, 0.05, 0.6, 0.2, a, 62, hm, seed=k, thick=0.15)
    xform(g.objs, Matrix.Rotation(math.radians(-30), 4, 'Y'))
    face(g.objs, yaw=0, tilt=0)


def i_tomato():
    with grab() as g:
        sblob(0, 0, 0.3, 0.33, 0.33, 0.28, mat_grad('c8201a', 'ff5a3a', 0.3), jitter=0, subdiv=3)
        fm = mat('3c8f2a', 0.7)
        for k in range(5):
            leaf(0, 0, 0.56, 0.16, 0.06, k * 72, -15, fm, seed=k)
        ccyl(0, 0, 0.55, 0.025, 0.1, fm, verts=6, bev=0.006)
        sblob(-0.12, -0.2, 0.42, 0.06, 0.03, 0.04, mat('ffb0a0', 0.2), jitter=0)
    face(g.objs, yaw=0, tilt=0)


def i_pumpkin():
    _pumpkin(0, 0, 0.36, ('d0560f', 'ffa23a'), 1)
    leaf(0.05, 0, 0.48, 0.25, 0.2, 30, 10, foliage('3c8f2a', '9fd65a'), seed=2, thick=0.15)


def egg_prof(R, H, n=18):
    """Smooth egg silhouette (wider at the bottom)."""
    pts = []
    for k in range(n + 1):
        th = math.pi * k / n
        z = H * (1 - math.cos(th)) / 2
        r = R * math.sin(th) * (1 - 0.18 * (z / H))
        pts.append((max(r, 0.0), z))
    return pts


def i_egg():
    em = mat_grad('ecdcc4', 'fffaf0', 0.45)
    with grab() as g:
        lathe(egg_prof(0.2, 0.46), mat_grad('c98a5a', 'eab88a', 0.5), verts=32)
    xform(g.objs, Matrix.Translation((0.2, 0.25, 0.0)) @ Matrix.Rotation(math.radians(-20), 4, 'X'))
    with grab() as g2:
        lathe(egg_prof(0.25, 0.58), em, verts=32)
    xform(g2.objs, Matrix.Rotation(math.radians(28), 4, 'Y'))
    xform(g.objs + g2.objs, Matrix.Rotation(math.radians(-10), 4, 'Z'))


def i_milk():
    with grab() as g:
        lathe([(0.0, 0.0), (0.2, 0.0), (0.22, 0.03), (0.22, 0.45), (0.18, 0.55), (0.1, 0.65), (0.09, 0.75),
               (0.0, 0.75)], mat('ffffff', 0.25, spec=0.5), verts=24)
        lathe([(0.103, 0.72), (0.103, 0.82), (0.0, 0.82)], mat('3f7ee0', 0.5), verts=16)
        lathe([(0.225, 0.18), (0.225, 0.36)], mat('3f7ee0', 0.6), verts=24)
        lathe([(0.226, 0.235), (0.226, 0.3)], mat('ffffff', 0.6), verts=24)
    face(g.objs, yaw=0, tilt=0)


def i_bread():
    with grab() as g:
        sblob(0, 0, 0.17, 0.45, 0.25, 0.2, mat_grad('a85a1e', 'f0b25a', 0.6, 0.0, 1.0), jitter=0.02, subdiv=3)
        for k in (-1, 0, 1):
            o = sblob(k * 0.22, 0, 0.36, 0.035, 0.17, 0.02, mat('ffe0a0', 0.8), jitter=0)
            o.rotation_euler = (0, 0, 0.5)
    face(g.objs, yaw=35, tilt=0)


def i_cheese():
    with grab() as g:
        pts = [(0.0, 0.0), (0.75, 0.0), (0.0, 0.42)]
        w = extrude_poly([(-0.35, 0.0), (0.4, 0.0), (0.4, 0.32)], 0.5, mat_grad('f0b020', 'ffdc5a', 0.5), bev=0.03)
        w.rotation_euler = (0, 0, 0)
        for (x, z, r) in ((0.15, 0.1, 0.06), (0.3, 0.2, 0.04), (-0.05, 0.05, 0.035)):
            h = cyl(x, -0.252, z, r, 0.02, mat('d08a10', 0.6), verts=12, axis='Y')
            h.location = (x, -0.25, z)
        for (y, z, r) in ((0.1, 0.12, 0.05), (-0.12, 0.2, 0.04)):
            h = cyl(0.402, y, z, r, 0.02, mat('d08a10', 0.6), verts=12, axis='X')
            h.location = (0.395, y, z)
    face(g.objs, yaw=-10, tilt=10)


def i_pie():
    with grab() as g:
        lathe([(0.0, -0.03), (0.4, -0.03), (0.46, 0.06), (0.0, 0.06)], mat('7ab8e8', 0.4), verts=28)
        pie_model(0, 0, 0.0, 0.42)
    xform(g.objs, Matrix.Rotation(math.radians(-18), 4, 'X'))


def i_worker():
    S = 2.2
    skin = mat('f7c49c', 0.6)
    with grab() as g:
        sblob(0, 0, 0.12 * S, 0.14 * S, 0.11 * S, 0.1 * S, mat('f04a3c', 0.7), jitter=0)
        cbox(-0.08 * S, -0.115 * S, 0.06 * S, 0.08 * S, -0.06 * S, 0.2 * S, mat('3f7ee0', 0.7), r=0.03)
        sblob(0, 0, 0.36 * S, 0.15 * S, 0.14 * S, 0.14 * S, skin, jitter=0, subdiv=3)
        for sx in (-0.05, 0.05):
            sblob(sx * S, -0.132 * S, 0.36 * S, 0.016 * S, 0.01 * S, 0.024 * S, mat('2b1c12', 0.3), jitter=0)
            sblob(sx * 1.7 * S, -0.115 * S, 0.31 * S, 0.026 * S, 0.008 * S, 0.016 * S, mat('ff8f80', 0.7), jitter=0)
        sblob(0, -0.14 * S, 0.32 * S, 0.02 * S, 0.015 * S, 0.017 * S, mat('eea07c', 0.6), jitter=0)
        sblob(0, 0.02 * S, 0.43 * S, 0.145 * S, 0.13 * S, 0.06 * S, mat('8a4f22', 0.9), jitter=0)
        lathe([(0.26 * S, 0.46 * S), (0.27 * S, 0.475 * S), (0.2 * S, 0.49 * S), (0.12 * S, 0.5 * S),
               (0.12 * S, 0.58 * S), (0.1 * S, 0.62 * S), (0.0, 0.63 * S)], mat(THATCH, 0.85), verts=20)
        lathe([(0.123 * S, 0.498 * S), (0.123 * S, 0.532 * S)], mat('e2483d', 0.7), verts=20)
    face(g.objs, yaw=10, tilt=0)


def i_build():
    with grab() as g:
        h = ccyl(0, 0, -0.5, 0.06, 0.75, mat_grad('8a4f22', 'd09a5a', 0.7), verts=10, bev=0.02)
        cbox(-0.08, -0.08, -0.2, 0.08, 0.08, -0.1, mat('e2483d', 0.6), r=0.02)
        cbox(-0.32, -0.1, 0.2, 0.22, 0.1, 0.38, mat_grad('7d8794', 'd5dbe2', 0.3, spec=0.6), r=0.04)
        o = cbox(0.2, -0.07, 0.22, 0.42, 0.07, 0.36, mat_grad('7d8794', 'd5dbe2', 0.3, spec=0.6), r=0.03, taper=0.0)
    xform(g.objs, Matrix.Rotation(math.radians(-35), 4, 'Y'))
    face(g.objs, yaw=0, tilt=10)


def crate_model(s=0.7, open_top=False):
    wm = mat_grad('b77a3a', 'e0aa64', 0.8)
    dm = mat(WOOD_D, 0.8)
    h = s
    cbox(-s / 2, -s / 2, 0, s / 2, s / 2, h, wm, r=0.03)
    if not open_top:
        cbox(-s / 2 + 0.04, -s / 2 + 0.04, h - 0.02, s / 2 - 0.04, s / 2 - 0.04, h + 0.03, mat_grad('c08848', 'e8b878', 0.8),
             r=0.015)
    if open_top:
        box(-s / 2 + 0.05, -s / 2 + 0.05, h - 0.06, s / 2 - 0.05, s / 2 - 0.05, h + 0.001, mat('5a3a1e', 0.9))
    for z in (0.0, h - 0.08):
        cbox(-s / 2 - 0.015, -s / 2 - 0.015, z, s / 2 + 0.015, s / 2 + 0.015, z + 0.08, dm, r=0.02)
    for (x, y) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        cbox(x * s / 2 - 0.05, y * s / 2 - 0.05, 0, x * s / 2 + 0.05, y * s / 2 + 0.05, h, dm, r=0.02)
    # diagonal braces on the two visible faces
    L = math.hypot(s, h - 0.16)
    a = math.atan2(h - 0.16, s)
    o = cbox(-L / 2, -0.02, -0.04, L / 2, 0.02, 0.04, dm, r=0.015)
    o.rotation_euler = (0, -a, 0)
    o.location = (0, -s / 2 - 0.01, h / 2)
    o = cbox(-0.02, -L / 2, -0.04, 0.02, L / 2, 0.04, dm, r=0.015)
    o.rotation_euler = (a, 0, 0)
    o.location = (-s / 2 - 0.01, 0, h / 2)


def i_warehouse():
    crate_model(0.7)


def i_storage():
    cm = mat_grad('b88a4e', 'e8c088', 0.85)
    s, h = 0.7, 0.5
    cbox(-s / 2, -s / 2, 0, s / 2, s / 2, h, cm, r=0.02)
    box(-s / 2 + 0.03, -s / 2 + 0.03, h - 0.02, s / 2 - 0.03, s / 2 - 0.03, h + 0.002, mat('6a4a26', 0.9))
    # open flaps
    for (cx, cy, rx, ry, ax) in ((0, -s / 2, s, 0.0, 'x-'), (-s / 2, 0, 0.0, s, 'y-'), (0, s / 2, s, 0.0, 'x+'),
                                 (s / 2, 0, 0.0, s, 'y+')):
        if ax[0] == 'x':
            f = cbox(-s / 2, -0.01, 0, s / 2, 0.01, 0.24, cm, r=0.008)
            f.rotation_euler = (math.radians(-50 if ax[1] == '-' else 50), 0, 0)
        else:
            f = cbox(-0.01, -s / 2, 0, 0.01, s / 2, 0.24, cm, r=0.008)
            f.rotation_euler = (0, math.radians(50 if ax[1] == '-' else -50), 0)
        f.location = (cx, cy, h)
    # goodies peeking out
    sblob(-0.08, 0.05, h + 0.04, 0.12, 0.12, 0.1, mat_grad('c8201a', 'ff5a3a', 0.3), jitter=0)
    with grab() as g:
        _pumpkin(0.12, 0.08, 0.11, ('d0560f', 'ffa23a'), 1)
    xform(g.objs, Matrix.Translation((0, 0, h - 0.05)))
    cbox(-0.12, -s / 2 - 0.012, 0.18, 0.12, -s / 2 + 0.01, 0.32, mat('fff4dc', 0.8), r=0.01)


def i_orders():
    with grab() as g:
        cbox(-0.33, -0.03, 0, 0.33, 0.03, 0.85, mat_grad('8a4f22', 'c08040', 0.7), r=0.04)
        cbox(-0.27, -0.06, 0.06, 0.27, -0.03, 0.74, mat('fffaf0', 0.8), r=0.01)
        cbox(-0.14, -0.09, 0.7, 0.14, 0.02, 0.84, mat_grad('8d96a2', 'd5dbe2', 0.3, spec=0.6), r=0.025)
        for k in range(4):
            z = 0.58 - k * 0.13
            cbox(-0.2, -0.07, z - 0.022, -0.12, -0.055, z + 0.022, mat('6fbf4a', 0.6), r=0.008)
            cbox(-0.08, -0.07, z - 0.012, 0.2 - (k % 2) * 0.06, -0.06, z + 0.012, mat('9aa3ad', 0.7), r=0.005)
    face(g.objs, yaw=15, tilt=8)


def i_land():
    with grab() as g:
        cols = ('9fdc6a', '7cc84a', '9fdc6a')
        W, Hh = 0.27, 0.8
        for k in range(3):
            x0 = -0.4 + k * W
            ang = 0.35 if k % 2 == 0 else -0.35
            p = cbox(0, -0.012, 0, W, 0.012, Hh, mat(cols[k], 0.8), r=0.008)
            o = []
            if k == 1:
                o.append(cbox(0.03, -0.03, 0.08, 0.17, -0.012, 0.22, mat('3fa9e0', 0.6), r=0.01))
            if k == 0:
                o.append(cbox(0.05, -0.03, 0.45, 0.2, -0.012, 0.7, mat('f3d58e', 0.8), r=0.01))
            if k == 2:
                o.append(cbox(0.06, -0.03, 0.3, 0.2, -0.012, 0.55, mat('4f9a3e', 0.8), r=0.01))
            M = Matrix.Translation((x0, -0.05 * (k % 2), 0)) @ Matrix.Rotation(-ang * 0.4, 4, 'Z')
            xform([p] + o, M)
        pin = sblob(0.0, -0.1, 0.66, 0.07, 0.07, 0.07, mat('e2302a', 0.3, spec=0.5), jitter=0)
        cyl(0.0, -0.1, 0.5, 0.012, 0.16, mat('9aa3ad', 0.4), verts=6)
    face(g.objs, yaw=10, tilt=25)


def gear_pts(R, r, teeth=8):
    pts = []
    for k in range(teeth * 4):
        a = k * math.tau / (teeth * 4)
        rr = R if (k % 4) in (1, 2) else r
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    return pts


def i_settings():
    with grab() as g:
        extrude_poly(gear_pts(0.5, 0.38, 8), 0.2, mat_grad('6f7a88', 'c5ced8', 0.35, spec=0.5), bev=0.03)
        c = cyl(0, 0, 0, 0.15, 0.03, mat('4a5462', 0.5), verts=20, axis='Y')
        c.location = (0, -0.1 - 0.0, 0)
        c.rotation_euler = (math.radians(90), 0, 0)
        c.location = (0, -0.1, 0)
    face(g.objs, yaw=20, tilt=15)


def i_clock():
    with grab() as g:
        disc_y([(0.0, -0.08), (0.45, -0.08), (0.5, 0.0), (0.48, 0.08), (0.4, 0.09), (0.38, 0.06), (0.0, 0.06)],
               mat_grad('c8302a', 'ff6a50', 0.4), 40)
        d = disc_y([(0.0, 0.0), (0.39, 0.0), (0.39, 0.065), (0.0, 0.065)], mat('fffaf0', 0.6), 40)
        for k in range(12):
            a = k * math.tau / 12
            t = cbox(-0.015, -0.01, -0.04, 0.015, 0.01, 0.04 if k % 3 else 0.06, mat('5a4a3a'), r=0.006)
            t.rotation_euler = (0, -a + math.pi / 2, 0)
            t.location = (math.cos(a) * 0.31, -0.075, math.sin(a) * 0.31)
        h1 = cbox(-0.025, -0.012, 0, 0.025, 0.012, 0.25, mat('3a3028'), r=0.01)
        h1.location = (0, -0.09, 0)
        h2 = cbox(-0.025, -0.012, 0, 0.025, 0.012, 0.18, mat('3a3028'), r=0.01)
        h2.rotation_euler = (0, math.radians(-110), 0)
        h2.location = (0, -0.09, 0)
        sblob(0, -0.1, 0, 0.04, 0.02, 0.04, mat('ffd23f', 0.3), jitter=0)
    face(g.objs, yaw=20, tilt=12)


def i_check():
    pts = [(-0.5, 0.05), (-0.3, 0.25), (-0.12, 0.07), (0.32, 0.55), (0.52, 0.35), (-0.12, -0.33)]
    with grab() as g:
        extrude_poly(pts, 0.2, mat_grad('2f9a35', '7ee06a', 0.35), bev=0.06, seg=4)
    face(g.objs, yaw=20, tilt=12)


def i_close():
    w, L = 0.14, 0.52
    pts = [(-w, w), (-w, L), (w, L), (w, w), (L, w), (L, -w), (w, -w), (w, -L), (-w, -L), (-w, -w), (-L, -w), (-L, w)]
    with grab() as g:
        o = extrude_poly(pts, 0.2, mat_grad('c0281f', 'ff6a4a', 0.35), bev=0.06, seg=4)
        o.rotation_euler = (0, math.radians(45), 0)
    face(g.objs, yaw=20, tilt=12)


def i_upgrade():
    pts = [(-0.18, -0.5), (0.18, -0.5), (0.18, 0.05), (0.42, 0.05), (0.0, 0.52), (-0.42, 0.05), (-0.18, 0.05)]
    with grab() as g:
        extrude_poly(pts, 0.22, mat_grad('2f9a35', '7ee06a', 0.35), bev=0.06, seg=4)
    face(g.objs, yaw=20, tilt=12)


def i_lock():
    with grab() as g:
        cbox(-0.36, -0.15, -0.45, 0.36, 0.15, 0.1, mat_grad('d08a10', 'ffd24a', 0.3, spec=0.5), r=0.08)
        torus_arc(0.22, 0.065, 0.0, math.pi, mat_grad('8d96a2', 'e5e9ee', 0.25, spec=0.7), seg=20).location = (0, 0, 0.12)
        for s in (-1, 1):
            ccyl(s * 0.22, 0, 0.0, 0.065, 0.14, mat('c5ced8', 0.25, spec=0.7), verts=10, bev=0.01)
        sblob(0, -0.16, -0.12, 0.06, 0.02, 0.06, mat('4a3410', 0.5), jitter=0)
        cbox(-0.025, -0.17, -0.3, 0.025, -0.14, -0.12, mat('4a3410', 0.5), r=0.01)
    face(g.objs, yaw=20, tilt=10)


def i_quest():
    with grab() as g:
        pm = mat_grad('e8cf9a', 'fff0c8', 0.8)
        cbox(-0.34, -0.02, -0.38, 0.34, 0.02, 0.38, pm, r=0.015)
        for z in (-0.4, 0.4):
            ccyl(-0.42, 0, z, 0.075, 0.84, pm, verts=14, axis='X', bev=0.01).location = (-0.42, 0, z)
            for s in (-1, 1):
                cyl(s * 0.44, 0, z, 0.04, 0.05, mat(WOOD_D), verts=10, axis='X').location = (
                    s * 0.44 - (0.05 if s > 0 else 0) + (0.0 if s > 0 else -0.04), 0, z)
        for k in range(4):
            z = 0.2 - k * 0.13
            cbox(-0.22, -0.04, z - 0.012, 0.22 - (k % 2) * 0.1, -0.02, z + 0.012, mat('a07850', 0.8), r=0.005)
        o = sblob(0.18, -0.04, -0.3, 0.07, 0.02, 0.07, mat('e2302a', 0.4), jitter=0.05)
    face(g.objs, yaw=15, tilt=15)


def i_ship():
    from models3 import build_ship
    build_ship(reverse=False, catcher=False)


def i_boost():
    pts = [(0.12, 0.55), (-0.3, -0.02), (-0.04, -0.02), (-0.16, -0.55), (0.3, 0.08), (0.04, 0.08)]
    with grab() as g:
        extrude_poly(pts, 0.2, mat_grad('f08a10', 'ffe45c', 0.3), bev=0.05, seg=4)
    face(g.objs, yaw=20, tilt=12)


def i_daily():
    red = mat_grad('b8221a', 'f04a3c', 0.45)
    gold = mat_grad('e0a01a', 'ffe060', 0.35)
    with grab() as g:
        cbox(-0.36, -0.36, 0.0, 0.36, 0.36, 0.5, red, r=0.04)
        cbox(-0.4, -0.4, 0.46, 0.4, 0.4, 0.62, red, r=0.04)
        cbox(-0.08, -0.41, 0.0, 0.08, 0.41, 0.63, gold, r=0.02)
        cbox(-0.41, -0.08, 0.0, 0.41, 0.08, 0.63, gold, r=0.02)
        for s in (-1, 1):
            l = sblob(s * 0.15, 0, 0.72, 0.15, 0.07, 0.1, gold, jitter=0)
            l.rotation_euler = (0, s * 0.5, 0)
        sblob(0, 0, 0.68, 0.07, 0.07, 0.07, gold, jitter=0)
    face(g.objs, yaw=0, tilt=0)


def i_move():
    a, w, h = 0.55, 0.09, 0.2
    pts = [(-w, w), (-w, a - h), (-h, a - h), (0, a), (h, a - h), (w, a - h), (w, w), (a - h, w), (a - h, h), (a, 0),
           (a - h, -h), (a - h, -w), (w, -w), (w, -(a - h)), (h, -(a - h)), (0, -a), (-h, -(a - h)), (-w, -(a - h)),
           (-w, -w), (-(a - h), -w), (-(a - h), -h), (-a, 0), (-(a - h), h), (-(a - h), w)]
    with grab() as g:
        extrude_poly(pts, 0.18, mat_grad('2f6fc0', '6fb0f0', 0.35), bev=0.04, seg=3)
    face(g.objs, yaw=20, tilt=12)


def i_demolish():
    """Trash bin (red) - universal 'remove' symbol."""
    bm = mat_grad('b8221a', 'f04a3c', 0.45)
    with grab() as g:
        lathe([(0.26, 0.0), (0.3, 0.65), (0.0, 0.65)], bm, verts=24)
        for k in range(8):
            a = k * math.tau / 8
            o = cbox(-0.025, -0.012, 0.08, 0.025, 0.012, 0.58, mat('8a1812', 0.5), r=0.01)
            o.rotation_euler = (0, 0, a)
            o.location = (math.cos(a) * 0.282, math.sin(a) * 0.282, 0)
        lathe([(0.34, 0.65), (0.34, 0.72), (0.3, 0.75), (0.0, 0.75)], mat_grad('c0c8d2', 'f0f3f6', 0.3, spec=0.6), verts=24)
        ccyl(0, 0, 0.74, 0.06, 0.07, mat('8d96a2', 0.3), verts=12, bev=0.01)
    face(g.objs, yaw=0, tilt=0)


def i_music():
    m = mat_grad('6a3fc0', 'a87cff', 0.35)
    with grab() as g:
        for x in (-0.25, 0.25):
            h = sblob(x - 0.07, 0, -0.35 + (0.08 if x > 0 else 0), 0.14, 0.09, 0.1, m, jitter=0)
            h.rotation_euler = (0, 0.4, 0)
            cbox(x, -0.035, -0.35 + (0.08 if x > 0 else 0), x + 0.05, 0.035, 0.4 + (0.08 if x > 0 else 0), m, r=0.015)
        bar = cbox(-0.27, -0.045, 0.3, 0.3, 0.045, 0.42, m, r=0.02)
        bar.rotation_euler = (0, -0.14, 0)
    face(g.objs, yaw=20, tilt=12)


def i_sound():
    m = mat_grad('2f6fc0', '6fb0f0', 0.35)
    with grab() as g:
        cbox(-0.5, -0.08, -0.14, -0.3, 0.08, 0.14, m, r=0.03)
        extrude_poly([(-0.32, -0.14), (-0.05, -0.38), (-0.05, 0.38), (-0.32, 0.14)], 0.2, m, bev=0.03)
        for R in (0.2, 0.38):
            torus_arc(R, 0.04, -0.8, 0.8, mat_grad('2f9a35', '7ee06a', 0.35), seg=14).location = (0.0, 0, 0)
    face(g.objs, yaw=20, tilt=12)


ICONS = {
    'icon_coin': i_coin, 'icon_xp': i_xp, 'icon_wood': i_wood, 'icon_wheat': i_wheat, 'icon_carrot': i_carrot,
    'icon_corn': i_corn, 'icon_tomato': i_tomato, 'icon_pumpkin': i_pumpkin, 'icon_egg': i_egg, 'icon_milk': i_milk,
    'icon_bread': i_bread, 'icon_cheese': i_cheese, 'icon_pie': i_pie, 'icon_worker': i_worker, 'icon_build': i_build,
    'icon_warehouse': i_warehouse, 'icon_orders': i_orders, 'icon_land': i_land, 'icon_settings': i_settings,
    'icon_clock': i_clock, 'icon_check': i_check, 'icon_lock': i_lock, 'icon_upgrade': i_upgrade, 'icon_quest': i_quest,
    'icon_close': i_close, 'icon_storage': i_storage,
    'icon_ship': i_ship, 'icon_boost': i_boost, 'icon_daily': i_daily, 'icon_move': i_move, 'icon_demolish': i_demolish,
    'icon_music': i_music, 'icon_sound': i_sound,
}
