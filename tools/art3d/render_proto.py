#!/usr/bin/env python3
"""Phase-1 isometric low-poly prototype renders -> docs/proto3d/ (+ mockup_iso.png).

Run from the project root:
    tools/art3d/setup.sh                      # once: creates tools/art3d/.venv with bpy (Blender 5.x, Cycles + OIDN)
    tools/art3d/.venv/bin/python tools/art3d/render_proto.py [names...] [--mockup-only] [--samples N]
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'docs', 'proto3d')

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import lib3d  # noqa: E402
import models as M  # noqa: E402

JOBS = {
    'tile_grass_1': lambda: M.build_tile('grass', 1),
    'tile_grass_2': lambda: M.build_tile('grass', 2),
    'tile_grass_3': lambda: M.build_tile('grass', 3),
    'tile_sand': lambda: M.build_tile('sand', 1),
    'tile_water_1': lambda: M.build_tile('water', 1),
    'bld_field': M.build_field_sprite,
    'crop_carrot_3': M.build_carrots_only,
    'bld_field_carrot_3_combined': M.build_field_carrots_combined,
    'bld_house': M.build_house,
    'bld_coop': M.build_coop,
    'obj_tree_2': lambda: M.build_pine(scale=1.3, seed=1),
    'obj_tree_1': lambda: M.build_round_tree(seed=2),
    'char_worker_idle': M.build_worker,
}


def diamond_mask(img, grow=1.0):
    w, h = img.size
    sc = 4
    m = Image.new('L', (w * sc, h * sc), 0)
    g = grow * sc
    ImageDraw.Draw(m).polygon([(w * sc / 2, -g), (w * sc + 2 * g, h * sc / 2), (w * sc / 2, h * sc + g),
                               (-2 * g, h * sc / 2)], fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    out = img.copy()
    out.putalpha(m)
    return out


def render_job(name, samples=None):
    lib3d.reset()
    spec = JOBS[name]()
    lib3d.setup_camera(spec['w'], spec['h'], spec['origin'], spec['bottom_px'])
    img, dt = lib3d.render(os.path.join(OUT, name + '.png'), spec['w'], spec['h'], samples)
    if spec.get('tile'):
        img = diamond_mask(img)
    img.save(os.path.join(OUT, name + '.png'), optimize=True)
    return spec, dt


def main(argv):
    os.makedirs(OUT, exist_ok=True)
    samples = None
    if '--samples' in argv:
        samples = int(argv[argv.index('--samples') + 1])
    names = [a for a in argv if not a.startswith('--') and a in JOBS]
    if '--mockup-only' not in argv:
        log = {}
        piv_path = os.path.join(OUT, 'pivots.json')
        pivots = {d['name']: {'px': d['px'], 'py': d['py']} for d in json.load(open(piv_path))['items']} \
            if os.path.exists(piv_path) else {}
        for name in (names or list(JOBS)):
            spec, dt = render_job(name, samples)
            log[name] = round(dt, 1)
            if not spec.get('tile'):
                px, py = spec.get('pivot') or (spec['w'] / 2, 0)
                pivots[name] = {'px': px, 'py': py}
            print('%-30s %4dx%-4d %6.1fs' % (name, spec['w'], spec['h'], dt), flush=True)
        json.dump({'items': [{'name': k, 'px': v['px'], 'py': v['py']} for k, v in sorted(pivots.items())]},
                  open(piv_path, 'w'), indent=1)
        with open(os.path.join(OUT, 'render_times.json'), 'a') as f:
            f.write(json.dumps({'time': time.strftime('%H:%M'), 'samples': samples or lib3d.SAMPLES, 'ss': lib3d.SS,
                                'renders': log}) + '\n')
    import mockup
    mockup.compose(OUT, os.path.join(OUT, 'mockup_iso.png'))
    print('wrote mockup_iso.png')


if __name__ == '__main__':
    main(sys.argv[1:])
