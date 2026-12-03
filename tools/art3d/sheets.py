"""Contact sheet (docs/art_preview.png) and a full isometric scene mockup (docs/proto3d/mockup_full.png),
composited exactly like the game places sprites (SPEC_ISO GridToWorld, PPU 128, pivots.json)."""
import json
import os
import random

from PIL import Image, ImageDraw, ImageFont

PX = 128
ORDER = ['tile_', 'bld_', 'crop_', 'deco_', 'obj_', 'char_', 'animal_', 'icon_', 'fx_', 'ui_']


def _font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def contact_sheet(folder, out):
    names = sorted(f[:-4] for f in os.listdir(folder) if f.endswith('.png'))
    names.sort(key=lambda n: (next((i for i, p in enumerate(ORDER) if n.startswith(p)), 99), n))
    font = _font(13)
    rows = []  # (cell size, names)
    big = [n for n in names if n.startswith('bld_') or n.startswith('crop_')]
    mid = [n for n in names if n.startswith(('tile_', 'deco_', 'obj_', 'char_', 'animal_'))]
    small = [n for n in names if n.startswith(('icon_', 'fx_', 'ui_'))]
    W = 1800
    sections = [(big, 250), (mid, 160), (small, 104)]
    H = 0
    layout = []
    for group, cell in sections:
        cols = W // (cell + 10)
        for i, n in enumerate(group):
            layout.append((n, cell, (i % cols) * (cell + 10) + 10, H + (i // cols) * (cell + 26) + 10))
        H += ((len(group) + cols - 1) // cols) * (cell + 26) + 24
    sheet = Image.new('RGBA', (W, H), (206, 214, 196, 255))
    d = ImageDraw.Draw(sheet)
    for n, cell, x, y in layout:
        im = Image.open(os.path.join(folder, n + '.png')).convert('RGBA')
        s = min(cell / im.width, cell / im.height, 1.0 if not n.startswith(('icon_', 'fx_')) else 1.0)
        t = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        d.rectangle([x, y, x + cell, y + cell], fill=(190, 199, 180, 255))
        sheet.alpha_composite(t, (x + (cell - t.width) // 2, y + cell - t.height))
        d.text((x + 2, y + cell + 3), n, fill=(40, 40, 40, 255), font=font)
    sheet.convert('RGB').save(out)


def _load_pivots(folder):
    p = os.path.join(folder, 'pivots.json')
    if not os.path.exists(p):
        return {}
    return {d['name']: (d['px'], d['py']) for d in json.load(open(p))['items']}


def g2w(x, y):
    return x - y, (x + y) * 0.5


def mockup_full(folder, out, scale=0.5):
    cache = {}

    def S(n):
        if n not in cache:
            p = os.path.join(folder, n + '.png')
            cache[n] = Image.open(p).convert('RGBA') if os.path.exists(p) else None
        return cache[n]
    piv = _load_pivots(folder)
    G = 16  # owned clearing [0,G)^2
    # viewport (world units)
    vx0, vx1, vy0, vy1 = -14.5, 21.5, -5.2, 17.0
    big = Image.new('RGBA', (int((vx1 - vx0) * PX), int((vy1 - vy0) * PX)), (0x4f, 0x8a, 0x3c, 255))

    def to_px(wx, wy):
        return (wx - vx0) * PX, (vy1 - wy) * PX

    rng = random.Random(5)
    grass = ['tile_grass_1'] * 6 + ['tile_grass_2'] * 3 + ['tile_grass_3'] * 2
    for s in range(70, -40, -1):
        for x in range(-16, 46):
            y = s - x
            if y < -20 or y > 34:
                continue
            if y == -1:
                t = 'tile_sand'
            elif y == -2:
                t = 'tile_shore'
            elif y < -2:
                t = 'tile_water_1' if (x + y) % 2 == 0 else 'tile_water_2'
            elif 0 <= x < G and y < G:
                t = rng.choice(grass)
            else:
                t = 'tile_forest_floor'
            im = S(t)
            if im is None:
                continue
            px, py = to_px(*g2w(x + 0.5, y + 0.5))
            if -300 < px < big.width + 300 and -200 < py < big.height + 200:
                big.alpha_composite(im, (int(round(px - im.width / 2)), int(round(py - im.height / 2))))
    flat, objs = [], []

    def bld(name, x, y, n, crop=None):
        if name == 'bld_field':
            flat.append((y, x, name, crop))
        else:
            objs.append((g2w(x + n / 2, y + n / 2)[1], name, x, y, 'fp'))

    def unit(name, x, y, flip=False):
        objs.append((g2w(x, y)[1], name, x, y, 'flip' if flip else 'unit'))

    bld('bld_barn', 1, 11, 3)
    bld('bld_house', 5, 12, 2)
    bld('bld_warehouse', 8, 12, 2)
    bld('bld_bakery', 11, 12, 2)
    bld('bld_coop', 1, 7, 2)
    bld('bld_kitchen', 13, 8, 2)
    bld('bld_sawmill', 13, 4, 2)
    bld('bld_dairy', 10, 8, 2)
    bld('bld_field', 4, 7, 2, 'crop_wheat_3')
    bld('bld_field', 7, 7, 2, 'crop_corn_3')
    bld('bld_field', 4, 3, 2, 'crop_carrot_3')
    bld('bld_field', 7, 3, 2, 'crop_tomato_3')
    bld('bld_field', 10, 3, 2, 'crop_pumpkin_3')
    bld('bld_field', 4, 0, 2, 'crop_wheat_1')
    bld('bld_field', 7, 0, 2, 'crop_corn_2')
    bld('deco_well', 7, 10, 1)
    bld('deco_flowerbed', 10, 11, 1)
    bld('deco_flowerbed', 4, 11, 1)
    bld('deco_scarecrow', 6, 5, 1)
    bld('deco_flowerbed', 12, 1, 1)
    unit('obj_tree_1', 1.5, 3.5)
    unit('obj_tree_2', 14.5, 12.5)
    unit('obj_rock', 2.5, 1.5)
    unit('obj_bush', 0.5, 5.5)
    unit('obj_bush', 15.5, 1.5)
    unit('obj_tree_1', 15.5, 7.5)
    unit('char_worker_idle', 6.5, 9.6)
    unit('char_worker_walk1', 9.6, 6.3)
    unit('char_worker_walk2', 3.3, 5.6, flip=True)
    unit('char_worker_idle', 12.4, 6.6, flip=True)
    for (cx, cy) in ((1.3, 6.2), (2.0, 5.8), (3.4, 6.6)):
        unit('animal_chicken', cx, cy, flip=rng.random() < 0.5)
    unit('animal_cow', 0.8, 9.9)
    unit('animal_cow', 3.6, 10.2, flip=True)
    unit('obj_sign_sale', 17, 4)
    bld('bld_dock', 9, -3, 3)
    unit('obj_ship', 12.2, -4.6)
    for k, (px, py) in enumerate(((13, 10), (13, 11), (14, 11), (15, 11), (7, 9), (6, 9), (8, 9))):
        flat.append((py, px, 'deco_path_%d' % (k % 3 + 1), None))
    # forest ring
    for x in range(-12, 32):
        for y in range(0, 32):
            inside = 0 <= x < G and 0 <= y < G
            if inside:
                continue
            depth = max(-x if x < 0 else 0, x - G + 1 if x >= G else 0, y - G + 1 if y >= G else 0)
            if x >= G and y < 6 and depth < 5:
                continue  # leave room for the for-sale sign
            dens = 0.3 if depth == 1 else 0.65 if depth == 2 else 0.9
            if rng.random() < dens:
                n = 'obj_pine_big' if depth >= 2 and rng.random() < 0.6 else ('obj_tree_2' if rng.random() < 0.75 else 'obj_tree_1')
                unit(n, x + 0.5 + rng.uniform(-0.25, 0.25), y + 0.5 + rng.uniform(-0.25, 0.25), flip=rng.random() < 0.5)
    for y, x, name, crop in sorted(flat, key=lambda f: -(f[0] + f[1])):
        for n in (name, crop):
            im = S(n) if n else None
            if im is None:
                continue
            px, py = to_px(*g2w(x, y))
            big.alpha_composite(im, (int(round(px - im.width / 2)), int(round(py - im.height))))
    objs.sort(key=lambda o: -o[0])
    for _, name, x, y, kind in objs:
        im = S(name)
        if im is None:
            continue
        ax, ay = piv.get(name, (im.width / 2, 0))
        if kind == 'flip':
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            ax = im.width - ax
        px, py = to_px(*g2w(x, y))
        big.alpha_composite(im, (int(round(px - ax)), int(round(py - (im.height - ay)))))
    big = big.resize((int(big.width * scale), int(big.height * scale)), Image.LANCZOS)
    big.convert('RGB').save(out)
