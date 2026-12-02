"""Contact sheet + scene mockup for judging the sprite set."""
import os
import random

from PIL import Image, ImageDraw, ImageFont

from manifest import MANIFEST

PX = 128  # px per world unit (PPU)


def _font(size, bold=False):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else
              '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def checker(w, h, s=8, a=(118, 118, 118), b=(138, 138, 138)):
    im = Image.new('RGBA', (w, h), a + (255,))
    d = ImageDraw.Draw(im)
    for y in range(0, h, s):
        for x in range((y // s) % 2 * s, w, 2 * s):
            d.rectangle([x, y, x + s - 1, y + s - 1], fill=b + (255,))
    return im


def load(folder, name):
    p = os.path.join(folder, name + '.png')
    return Image.open(p).convert('RGBA') if os.path.exists(p) else None


def contact_sheet(folder, out):
    font = _font(13)
    head = _font(20, True)
    groups = [('Tiles', 'tile_'), ('Buildings', 'bld_'), ('Decorations', 'deco_'), ('Crops', 'crop_'),
              ('Objects', 'obj_'), ('Characters & animals', ('char_', 'animal_')), ('Icons', 'icon_'),
              ('UI', 'ui_'), ('FX', 'fx_')]
    sheet_w = 2100
    blocks = []
    y = 10
    for title, pref in groups:
        items = [m for m in MANIFEST if m[0].startswith(pref)]
        x = 10
        row_h = 0
        placements = []
        title_y = y
        y += 30
        for name, w, h, _c, _d in items:
            cw, ch = max(w, 110) + 12, h + 26
            if x + cw > sheet_w - 10:
                x = 10
                y += row_h + 8
                row_h = 0
            placements.append((name, x, y, w, h, cw))
            x += cw + 8
            row_h = max(row_h, ch)
        blocks.append((title, title_y, placements))
        y += row_h + 14
    H = y + 10
    sheet = Image.new('RGBA', (sheet_w, H), (52, 52, 56, 255))
    d = ImageDraw.Draw(sheet)
    for title, ty, placements in blocks:
        d.text((12, ty + 4), title, fill=(255, 230, 170, 255), font=head)
        for name, x, y, w, h, cw in placements:
            bg = checker(cw, h + 6)
            sheet.alpha_composite(bg, (x, y))
            im = load(folder, name)
            if im is not None:
                sheet.alpha_composite(im, (x + (cw - w) // 2, y + 3))
            else:
                d.rectangle([x, y, x + cw, y + h], outline=(255, 0, 255, 255), width=3)
            d.text((x + 2, y + h + 8), name, fill=(235, 235, 235, 255), font=font)
    sheet.convert('RGB').save(out)


def nine_slice(im, b, w, h):
    W, H = im.size
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    xs = [(0, b, 0, b), (b, W - b, b, w - b), (W - b, W, w - b, w)]
    ys = [(0, b, 0, b), (b, H - b, b, h - b), (H - b, H, h - b, h)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if dx1 <= dx0 or dy1 <= dy0:
                continue
            part = im.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.BILINEAR)
            out.alpha_composite(part, (dx0, dy0))
    return out


def scene_mockup(folder, out):
    rng = random.Random(7)
    x_min, x_max = -1.75, 9.5
    y_min, y_max = -4.0, 10.0
    Wpx, Hpx = int((x_max - x_min) * PX), int((y_max - y_min) * PX)
    img = Image.new('RGBA', (Wpx, Hpx), (0x4f, 0x8a, 0x3c, 255))
    cache = {}

    def S(name):
        if name not in cache:
            cache[name] = load(folder, name)
        return cache[name]

    def to_px(wx, wy):
        return (wx - x_min) * PX, (y_max - wy) * PX

    clear_x0, clear_x1, clear_y1 = 0, 8, 8
    # ground
    for ty in range(int(y_min) - 1, int(y_max) + 1):
        for tx in range(int(x_min) - 1, int(x_max) + 1):
            if ty >= 0:
                if tx < clear_x0 or tx >= clear_x1 or ty >= clear_y1:
                    name = 'tile_forest_floor'
                else:
                    name = rng.choice(['tile_grass_1', 'tile_grass_1', 'tile_grass_2', 'tile_grass_3'])
            elif ty == -1:
                name = 'tile_sand'
            elif ty == -2:
                name = 'tile_shore'
            else:
                name = rng.choice(['tile_water_1', 'tile_water_2']) if False else 'tile_water_1'
            t = S(name)
            if t is None:
                continue
            px, py = to_px(tx, ty + 1)
            img.alpha_composite(t, (int(round(px)), int(round(py))))
    # locked plot tint demo (top-right plot region)
    objs = []  # (wy, wx, name, sub_order)

    def add(name, wx, wy, k=0):
        objs.append((wy, k, wx, name))

    add('bld_field', 1, 1)
    add('crop_wheat_3', 1, 1, 1)
    add('bld_field', 3, 1)
    add('crop_carrot_3', 3, 1, 1)
    add('bld_field', 5, 1)
    add('crop_corn_2', 5, 1, 1)
    add('bld_warehouse', 1, 5)
    add('bld_house', 3, 5)
    add('bld_barn', 6.5, 5)
    add('bld_coop', 7, 2.6)
    add('obj_tree_1', 4.5, 3.2)
    add('obj_bush', 0.5, 3.5)
    add('obj_rock', 7.5, 0.2)
    add('deco_flowerbed', 4.5, 5.1)
    add('deco_scarecrow', 2.0, 3.1)
    add('deco_well', 5.5, 3.6)
    add('char_worker_idle', 2.1, 0.55)
    add('char_worker_walk1', 4.0, 3.0)
    add('animal_chicken', 6.0, 2.5)
    add('animal_chicken', 6.4, 2.25)
    add('animal_cow', 7.9, 4.3)
    add('obj_sign_sale', 5.0, 7.3)
    add('obj_tree_2', 1.2, 7.6)
    add('obj_tree_1', 6.8, 7.4)
    # forest border
    for wy in [i * 0.55 + 0.1 for i in range(int((y_max + 1) / 0.55))]:
        for wx in (-1.3 + rng.uniform(-0.2, 0.2), -0.35 + rng.uniform(-0.2, 0.2)):
            add(rng.choice(['obj_pine_big', 'obj_tree_2', 'obj_pine_big']), wx, wy + rng.uniform(-0.1, 0.1))
        for wx in (8.5 + rng.uniform(-0.15, 0.15), 9.4 + rng.uniform(-0.2, 0.2)):
            add(rng.choice(['obj_pine_big', 'obj_tree_2', 'obj_pine_big']), wx, wy + rng.uniform(-0.1, 0.1))
    for wx in [i * 0.62 - 1.5 for i in range(20)]:
        for wy in (8.4 + rng.uniform(-0.1, 0.1), 9.2 + rng.uniform(-0.1, 0.1)):
            if wy < 9.3:
                add(rng.choice(['obj_pine_big', 'obj_tree_2', 'obj_tree_1']), wx + rng.uniform(-0.15, 0.15), wy)
    objs.sort(key=lambda o: (-o[0], o[1]))
    for wy, k, wx, name in objs:
        s = S(name)
        if s is None:
            continue
        px, py = to_px(wx, wy)
        img.alpha_composite(s, (int(round(px - s.width / 2)), int(round(py - s.height))))
    # floating bubble above wheat field
    b = S('ui_bubble')
    ic = S('icon_wheat')
    if b is not None and ic is not None:
        px, py = to_px(2, 3.0)
        bx, by = int(px - b.width / 2), int(py - b.height)
        img.alpha_composite(b, (bx, by))
        img.alpha_composite(ic.resize((64, 64), Image.LANCZOS), (bx + 16, by + 30))
    scale = 1080 / Wpx
    img = img.resize((1080, int(Hpx * scale)), Image.LANCZOS)
    # HUD overlay (screen space)
    hud(img, S)
    img.convert('RGB').save(out)


def hud(img, S):
    d = ImageDraw.Draw(img)
    f = _font(30, True)
    panel = S('ui_panel_dark')
    if panel is None:
        return
    for i, (icon, text) in enumerate((('icon_coin', '1 250'), ('icon_xp', 'Ур. 4'), ('icon_storage', '23/60'))):
        x = 24 + i * 352
        p = nine_slice(panel, 40, 330, 84)
        img.alpha_composite(p, (x, 20))
        ic = S(icon).resize((76, 76), Image.LANCZOS)
        img.alpha_composite(ic, (x + 6, 24))
        if icon == 'icon_xp':
            bg = nine_slice(S('ui_bar_bg'), 14, 200, 30)
            fill = nine_slice(S('ui_bar_fill'), 14, 120, 30)
            tint = Image.new('RGBA', fill.size, (110, 200, 255, 255))
            from PIL import ImageChops
            fill = ImageChops.multiply(fill, tint)
            img.alpha_composite(bg, (x + 100, 50))
            img.alpha_composite(fill, (x + 100, 50))
            d.text((x + 110, 22), text, fill=(255, 255, 255, 255), font=_font(22, True))
        else:
            d.text((x + 100, 40), text, fill=(255, 255, 255, 255), font=f)
    # bottom buttons
    names = [('ui_button_green', 'icon_build'), ('ui_button_yellow', 'icon_orders'), ('ui_button_blue', 'icon_worker'),
             ('ui_button_gray', 'icon_settings')]
    for i, (bn, ic) in enumerate(names):
        x = 60 + i * 250
        y = img.height - 150
        bt = nine_slice(S(bn), 28, 200, 116)
        img.alpha_composite(bt, (x, y))
        icon = S(ic).resize((84, 84), Image.LANCZOS)
        img.alpha_composite(icon, (x + 58, y + 10))
    badge = S('ui_badge')
    img.alpha_composite(badge, (60 + 250 + 170, img.height - 166))
