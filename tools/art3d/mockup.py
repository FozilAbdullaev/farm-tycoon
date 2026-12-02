"""Compose an isometric scene from the proto renders (GridToWorld from SPEC_ISO, 1 unit = 128 px)."""
import json
import os
import random

from PIL import Image

PX = 128


def compose(folder, out, W=1080, H=1350, scale=0.75):
    def S(n):
        p = os.path.join(folder, n + '.png')
        return Image.open(p).convert('RGBA') if os.path.exists(p) else None
    piv = {}
    pp = os.path.join(folder, 'pivots.json')
    if os.path.exists(pp):
        piv = {d['name']: (d['px'], d['py']) for d in json.load(open(pp))['items']}
    # viewport in world units
    vw, vh = W / (PX * scale), H / (PX * scale)
    cx, cy = 0.6, 4.4
    vx0, vy1 = cx - vw / 2, cy + vh / 2
    big = Image.new('RGBA', (int(vw * PX), int(vh * PX)), (0x4f, 0x8a, 0x3c, 255))

    def g2w(x, y):
        return x - y, (x + y) * 0.5

    def to_px(wx, wy):
        return (wx - vx0) * PX, (vy1 - wy) * PX

    grass = [S('tile_grass_1'), S('tile_grass_3'), S('tile_grass_2')]
    forest = S('tile_forest_floor')
    shore = S('tile_shore')
    if forest is None and S('tile_grass_2') is not None:
        forest = S('tile_grass_2')
        r, g, b, a = forest.split()
        forest = Image.merge('RGBA', [c.point(lambda v: int(v * 0.68)) for c in (r, g, b)] + [a])
    sand, water = S('tile_sand'), S('tile_water_1')
    rng = random.Random(3)
    N = 10
    for s in range(60, -40, -1):          # back-to-front by x+y
        for x in range(-14, 26):
            y = s - x
            if y < -14 or y > 26:
                continue
            if y < 0:
                if shore is not None:
                    t = sand if y == -1 else (shore if y == -2 else water)
                else:
                    t = sand if y == -1 else water
            elif 0 <= x < N and y < N:
                t = rng.choice(grass)
            else:
                t = forest
            if t is None:
                continue
            wx, wy = g2w(x + 0.5, y + 0.5)
            px, py = to_px(wx, wy)
            if -300 < px < big.width + 300 and -200 < py < big.height + 200:
                big.alpha_composite(t, (int(round(px - t.width / 2)), int(round(py - t.height / 2))))
    objs = []  # (sort_wy, name, x, y, kind)

    def bld(name, x, y, n):
        objs.append((g2w(x + n / 2, y + n / 2)[1], name, x, y, 'fp'))

    def unit(name, x, y):
        objs.append((g2w(x + 0.5, y + 0.5)[1], name, x, y, 'unit'))
    bld('bld_house', 4 if folder.endswith('v2') else 5, 6, 2)
    bld('bld_coop', 7, 5, 2) if S('bld_coop') is not None and folder.endswith('v2') else bld('bld_coop', 1, 6, 2)
    bld('bld_field_carrot_3_combined', 2, 2, 2)
    bld('bld_field', 5, 2, 2)
    objs.append((g2w(6, 3)[1] - 0.001, 'crop_carrot_3', 5, 2, 'fp'))
    unit('char_worker_idle', 4, 4)
    unit('char_worker_idle', 7.3, 1.2)
    unit('obj_tree_1', 8, 3 if folder.endswith('v2') else 4)
    unit('obj_tree_1', 0, 4)
    unit('obj_tree_2', 8, 8)
    for x in range(-4, 16):
        for y in range(-1, 16):
            inside = 0 <= x < N and 0 <= y < N
            if inside or y < 0:
                continue
            if rng.random() < 0.55:
                unit('obj_tree_2' if rng.random() < 0.8 else 'obj_tree_1', x + rng.uniform(-0.2, 0.2),
                     y + rng.uniform(-0.2, 0.2))
    objs.sort(key=lambda o: -o[0])
    for _, name, x, y, kind in objs:
        im = S(name)
        if im is None:
            continue
        if kind == 'fp':
            wx, wy = g2w(x, y)
            ax, ay = im.width / 2, 0
        else:
            wx, wy = g2w(x + 0.5, y + 0.5)
            ax, ay = piv.get(name, (im.width / 2, 0))
        px, py = to_px(wx, wy)
        big.alpha_composite(im, (int(round(px - ax)), int(round(py - (im.height - ay)))))
    big = big.resize((W, H), Image.LANCZOS)
    big.convert('RGB').save(out)
