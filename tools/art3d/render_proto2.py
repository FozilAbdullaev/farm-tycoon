#!/usr/bin/env python3
"""Phase-1b stylized prototype -> docs/proto3d/v2/ + docs/proto3d/mockup_iso_v2.png.
    tools/art3d/.venv/bin/python tools/art3d/render_proto2.py [names...] [--mockup-only]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'docs', 'proto3d', 'v2')

import lib3d  # noqa: E402
import models2 as M  # noqa: E402
import ground2  # noqa: E402
from render_proto import diamond_mask  # noqa: E402

JOBS = {
    'tile_grass_1': lambda: M.build_tile_props('grass', 1),
    'tile_grass_2': lambda: M.build_tile_props('grass', 2),
    'tile_grass_3': lambda: M.build_tile_props('grass', 3),
    'tile_forest_floor': lambda: M.build_tile_props('forest', 1),
    'tile_sand': ('sand', 1),
    'tile_water_1': ('water', 1),
    'tile_shore': ('shore', 1),
    'bld_field': M.build_field_sprite2,
    'crop_carrot_3': M.build_carrots_only2,
    'bld_field_carrot_3_combined': M.build_field_carrots2,
    'bld_house': M.build_house2,
    'bld_coop': M.build_coop2,
    'obj_tree_2': M.build_pine2,
    'obj_tree_1': M.build_round_tree2,
    'char_worker_idle': M.build_worker2,
}


def run(name):
    job = JOBS[name]
    path = os.path.join(OUT, name + '.png')
    if isinstance(job, tuple):
        diamond_mask(ground2.paint(*job)).save(path)
        return None, 0.0
    lib3d.reset()
    lib3d.setup_world_v2()
    spec = job()
    lib3d.setup_camera(spec['w'], spec['h'], spec['origin'], spec['bottom_px'])
    holdout = any(o.type == 'MESH' and o.is_holdout for o in __import__('bpy').context.scene.objects)
    if holdout:
        img, dt = lib3d.render(path, spec['w'], spec['h'])
    else:
        img, dt = lib3d.render_split(path, spec['w'], spec['h'])
    if spec.get('tile'):
        base = ground2.paint(*spec['paint'])
        base.alpha_composite(img)
        img = diamond_mask(base)
    img.save(path, optimize=True)
    return spec, dt


def main(argv):
    os.makedirs(OUT, exist_ok=True)
    names = [a for a in argv if a in JOBS] or list(JOBS)
    if '--mockup-only' not in argv:
        pp = os.path.join(OUT, 'pivots.json')
        piv = {d['name']: d for d in json.load(open(pp))['items']} if os.path.exists(pp) else {}
        times = {}
        for n in names:
            spec, dt = run(n)
            times[n] = round(dt, 1)
            if spec and not spec.get('tile'):
                px, py = spec.get('pivot') or (spec['w'] / 2, 0)
                piv[n] = {'name': n, 'px': px, 'py': py}
            print('%-30s %6.1fs' % (n, dt), flush=True)
        json.dump({'items': [piv[k] for k in sorted(piv)]}, open(pp, 'w'), indent=1)
        json.dump(times, open(os.path.join(OUT, 'render_times.json'), 'w'), indent=1)
    import mockup
    mockup.compose(OUT, os.path.join(ROOT, 'docs', 'proto3d', 'mockup_iso_v2.png'))
    print('wrote mockup_iso_v2.png')


if __name__ == '__main__':
    main(sys.argv[1:])
