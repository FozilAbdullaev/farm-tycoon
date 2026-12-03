#!/usr/bin/env python3
"""Production driver: renders every game sprite (SPEC §4 adapted by SPEC_ISO) in the v2 stylized-3D look.

    bash tools/art3d/setup.sh                                  # once: venv with bpy (Blender as a module)
    tools/art3d/.venv/bin/python tools/art3d/render_all.py     # everything (~25-35 min on 4 cores)
    tools/art3d/.venv/bin/python tools/art3d/render_all.py bld_house icon_coin   # only these (+ sheets)
    tools/art3d/.venv/bin/python tools/art3d/render_all.py --group icon         # by prefix
    tools/art3d/.venv/bin/python tools/art3d/render_all.py --sheets             # only contact sheet + mockup

Outputs: Assets/FarmTycoon/Resources/FarmTycoon/Sprites/<name>.png, .../pivots.json (all non-tile, non-ui sprites),
docs/art_preview.png (contact sheet), docs/proto3d/mockup_full.png (scene). ui_* sprites are not touched.
"""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'Assets', 'FarmTycoon', 'Resources', 'FarmTycoon', 'Sprites')
CACHE = os.path.join(HERE, '.cache')

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import lib3d  # noqa: E402
import ground2  # noqa: E402
import models2 as M2  # noqa: E402
import models3 as M  # noqa: E402
import icons3  # noqa: E402
import fx2d  # noqa: E402
import sheets  # noqa: E402

CROPS = ['wheat', 'carrot', 'corn', 'tomato', 'pumpkin']

JOBS = {}


def job(name, kind, fn=None, **kw):
    JOBS[name] = dict(kind=kind, fn=fn, **kw)


# tiles ------------------------------------------------------------------------------------------
for v in (1, 2, 3):
    job('tile_grass_%d' % v, 'tile', lambda v=v: M2.build_tile_props('grass', v))
job('tile_forest_floor', 'tile', lambda: M2.build_tile_props('forest', 2))
job('tile_sand', 'paint', args=('sand', 1))
job('tile_water_1', 'paint', args=('water', 1))
job('tile_water_2', 'paint', args=('water', 2))
job('tile_shore', 'paint', args=('shore', 1))
# buildings --------------------------------------------------------------------------------------
job('bld_field', 'model', M.build_field)
for n in ('warehouse', 'house', 'sawmill', 'coop', 'bakery', 'barn', 'dairy', 'kitchen'):
    job('bld_' + n, 'model', getattr(M, 'build_' + n))
for c in CROPS:
    for st in (1, 2, 3):
        job('crop_%s_%d' % (c, st), 'crop', crop=c, stage=st)
# decorations / obstacles / props ----------------------------------------------------------------
job('deco_flowerbed', 'model', M.build_flowerbed)
job('deco_scarecrow', 'model', M.build_scarecrow)
job('deco_well', 'model', M.build_well)
job('obj_tree_1', 'model', M.build_tree_round)
job('obj_tree_2', 'model', M.build_pine)
job('obj_rock', 'model', M.build_rock)
job('obj_bush', 'model', M.build_bush)
job('obj_sign_sale', 'model', M.build_sign_sale)
job('obj_pine_big', 'model', M.build_pine_big)
# v2 wave: dock, ship, paths, clouds ---------------------------------------------------------------
job('bld_dock', 'model', lambda: M.build_dock(False))
job('bld_dock_broken', 'model', lambda: M.build_dock(True))
job('obj_ship', 'model', lambda: M.build_ship(False))
job('obj_ship_r', 'model', lambda: M.build_ship(True))
for v in (1, 2, 3):
    job('deco_path_%d' % v, 'model', lambda v=v: M.build_path(v))
    job('fx_cloud_%d' % v, 'model', lambda v=v: M.build_cloud(v), alpha=0.9)
# characters / animals ---------------------------------------------------------------------------
job('char_worker_idle', 'model', lambda: M.build_worker(0))
job('char_worker_walk1', 'model', lambda: M.build_worker(1))
job('char_worker_walk2', 'model', lambda: M.build_worker(-1))
job('animal_chicken', 'model', M.build_chicken)
job('animal_cow', 'model', M.build_cow)
# icons / fx -------------------------------------------------------------------------------------
for n, fn in icons3.ICONS.items():
    job(n, 'icon', fn)
job('fx_sparkle', 'fx', fx2d.sparkle)
job('fx_dust', 'fx', fx2d.dust)


# ------------------------------------------------------------------------------------------------
def scene_start():
    lib3d.reset()
    lib3d.setup_world_v2()


def render_model(name, j):
    scene_start()
    spec = j['fn']()
    lib3d.setup_camera(spec['w'], spec['h'], spec['origin'], spec['bottom_px'])
    img, dt = lib3d.render_split(os.path.join(CACHE, name), spec['w'], spec['h'])
    px, py = spec.get('pivot') or (spec['w'] / 2, 0)
    return img, dt, (px, py)


def render_tile(name, j):
    scene_start()
    spec = j['fn']()
    lib3d.setup_camera(spec['w'], spec['h'], spec['origin'], spec['bottom_px'])
    img, dt = lib3d.render_split(os.path.join(CACHE, name), spec['w'], spec['h'])
    base = ground2.paint(*spec['paint'])
    base.alpha_composite(img)
    return M2_diamond(base), dt, None


def M2_diamond(img):
    from render_proto import diamond_mask
    return diamond_mask(img)


_FIELD_PLAIN = {}


def _field_scene():
    scene_start()
    with M.grab() as g:
        M.build_field2()
    lib3d.setup_camera(M.FIELD_W, M.FIELD_H, (0, 0, 0), 0)
    return g.objs


def render_crop(name, j):
    """Overlay that sits on bld_field: plants (field as hold-out) + the plants' shadows on the soil, derived from
    (field+plants) vs (field only) renders."""
    t0 = time.time()
    tmp = os.path.join(CACHE, name)
    if 'F' not in _FIELD_PLAIN:
        _field_scene()
        _FIELD_PLAIN['F'], _ = lib3d.render(tmp, M.FIELD_W, M.FIELD_H)
    F = _FIELD_PLAIN['F']
    field_objs = _field_scene()
    M.crop_plants(j['crop'], j['stage'])
    if j['crop'] == 'wheat' and j['stage'] == 1:
        M.lift_tufts(0.05)
    C, _ = lib3d.render(tmp, M.FIELD_W, M.FIELD_H)
    for o in field_objs:
        o.is_holdout = True
    P, _ = lib3d.render(tmp, M.FIELD_W, M.FIELD_H)
    f = np.asarray(F, np.float32) / 255
    c = np.asarray(C, np.float32) / 255
    p = np.asarray(P, np.float32) / 255
    lum = lambda a: a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
    d = np.array([22, 12, 6], np.float32) / 255
    ld = d[0] * 0.3 + d[1] * 0.59 + d[2] * 0.11
    a = (lum(f) - lum(c)) / np.maximum(lum(f) - ld, 0.02)
    a = np.clip((a - 0.05) / 0.95, 0, 0.7) * (f[..., 3] > 0.5) * (1 - p[..., 3])
    sh = np.zeros_like(p)
    sh[..., :3] = d
    sh[..., 3] = a
    out = Image.fromarray((sh * 255).astype(np.uint8), 'RGBA')
    out.alpha_composite(P)
    return out, time.time() - t0, (M.FIELD_W / 2, 0)


ICON_SS = 4


def render_icon(name, j, size=96):
    scene_start()
    j['fn']()
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    xs, ys, pts = [], [], []
    for ob in sc.objects:
        if ob.type != 'MESH' or ob.is_shadow_catcher:
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        for v in me.vertices:
            w = ev.matrix_world @ v.co
            pts.append(w)
            xs.append(w.dot(lib3d.CAM_RIGHT))
            ys.append(w.dot(lib3d.CAM_UP))
        ev.to_mesh_clear()
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    ext = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.16
    sc.render.resolution_x = sc.render.resolution_y = size * ICON_SS
    cam_d = bpy.data.cameras.new('IconCam')
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = ext
    cam = bpy.data.objects.new('IconCam', cam_d)
    sc.collection.objects.link(cam)
    cam.rotation_euler = lib3d.CAM_ROT
    center = lib3d.CAM_RIGHT * cx + lib3d.CAM_UP * cy
    cam.location = center - lib3d.CAM_DIR * 40
    cam_d.clip_end = 100
    sc.camera = cam
    sc.cycles.samples = 64
    tmp = os.path.join(CACHE, name + '.tmp.png')
    sc.render.filepath = tmp
    t = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t
    big = Image.open(tmp).convert('RGBA')
    os.remove(tmp)
    sc.cycles.samples = lib3d.SAMPLES
    # soft dark-brown rim so 3D icons read on cream panels and on the green world alike
    rad = 2 * ICON_SS
    al = big.getchannel('A').filter(ImageFilter.MaxFilter(2 * rad + 1)).filter(ImageFilter.GaussianBlur(1.2))
    rim = Image.new('RGBA', big.size, (78, 48, 26, 0))
    rim.putalpha(al.point(lambda v: int(v * 0.85)))
    rim.alpha_composite(big)
    return rim.resize((size, size), Image.LANCZOS), dt, (size / 2, size / 2)


def run(name):
    j = JOBS[name]
    k = j['kind']
    t0 = time.time()
    if k == 'paint':
        img, piv = M2_diamond(ground2.paint(*j['args'])), None
    elif k == 'tile':
        img, _, piv = render_tile(name, j)
    elif k == 'model':
        img, _, piv = render_model(name, j)
        if j.get('alpha'):
            img.putalpha(img.getchannel('A').point(lambda v: int(v * j['alpha'])))
    elif k == 'crop':
        img, _, piv = render_crop(name, j)
    elif k == 'icon':
        img, _, piv = render_icon(name, j)
    elif k == 'fx':
        img = j['fn']()
        piv = (img.width / 2, img.height / 2)
    img.save(os.path.join(OUT, name + '.png'), optimize=True)
    return piv, time.time() - t0


def main(argv):
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    groups = [argv[i + 1] for i, a in enumerate(argv) if a == '--group']
    names = [a for a in argv if a in JOBS]
    names += [n for n in JOBS if any(n.startswith(g) for g in groups)]
    if not names and not groups and '--sheets' not in argv:
        names = list(JOBS)
    pp = os.path.join(OUT, 'pivots.json')
    piv = {}
    if os.path.exists(pp):
        piv = {d['name']: d for d in json.load(open(pp))['items']}
    total = time.time()
    for n in names:
        p, dt = run(n)
        if p is not None:
            piv[n] = {'name': n, 'px': round(float(p[0]), 1), 'py': round(float(p[1]), 1)}
        print('%-26s %6.1fs' % (n, dt), flush=True)
        json.dump({'items': [piv[k] for k in sorted(piv)]}, open(pp, 'w'), indent=1)
    if names:
        print('rendered %d sprites in %.1f min' % (len(names), (time.time() - total) / 60))
    sheets.contact_sheet(OUT, os.path.join(ROOT, 'docs', 'art_preview.png'))
    sheets.mockup_full(OUT, os.path.join(ROOT, 'docs', 'proto3d', 'mockup_full.png'))
    print('wrote docs/art_preview.png, docs/proto3d/mockup_full.png')


if __name__ == '__main__':
    main(sys.argv[1:])
