"""UI 9-slice sprites and FX. Corner radii stay inside the SPEC 9-slice borders."""
import math

import numpy as np
from PIL import Image, ImageFilter

from artlib import Canvas, PAL, hexc, shade, warm_dark, finish, sprite, downsample, shadow_layer

BORDER = {'ui_panel': 40, 'ui_panel_dark': 40, 'ui_button': 28, 'ui_bar': 14, 'ui_slot': 24, 'ui_tab': 24}


@sprite('ui_panel', 128, 128)
def ui_panel():
    c = Canvas(128, 128)
    c.rrect(0, 0, 128, 128, 32, hexc('5e3a18'))
    c.rrect(1.5, 1.5, 126.5, 126.5, 30.5, hexc('8a5a2b'))
    c.rrect(2.5, 4, 125.5, 126.5, 30, hexc('a06d38'))     # lit top of the rim
    c.rrect(2.5, 2.5, 125.5, 122, 30, hexc('8a5a2b'))
    c.rrect(6, 6, 122, 122, 26, hexc('6e4520'))           # inner rim edge
    c.rrect(7.5, 7.5, 120.5, 120.5, 24.5, hexc('fff4dc'))
    c.rrect(7.5, 112, 120.5, 120.5, 8, hexc('e8d6b4'))   # subtle inner shadow at top
    c.rrect(7.5, 7.5, 120.5, 116, 24.5, hexc('fff4dc'))
    return downsample(c)


@sprite('ui_panel_dark', 128, 128)
def ui_panel_dark():
    c = Canvas(128, 128)
    c.rrect(0, 0, 128, 128, 32, hexc('2a180a', 235))
    c.img = c.img  # keep
    inner = Canvas(128, 128)
    inner.rrect(4, 4, 124, 124, 28, hexc('4a2e18', 255))
    # composite inner with partial alpha: replace region (avoid double blending)
    a = np.asarray(inner.img, dtype=np.float32)
    b = np.asarray(c.img, dtype=np.float32)
    m = a[:, :, 3:4] / 255.0
    out = b * (1 - m) + np.concatenate([a[:, :, :3], np.full_like(a[:, :, :1], 205)], axis=2) * m
    c.img = Image.fromarray(out.astype(np.uint8), 'RGBA')
    return downsample(c)


BUTTONS = {
    'green': (hexc('6cc04a'), hexc('3f8a2a'), hexc('a6e47e')),
    'yellow': (hexc('ffc93c'), hexc('d08a12'), hexc('ffe9a0')),
    'red': (hexc('ec5444'), hexc('a82a20'), hexc('ff9a8c')),
    'blue': (hexc('45a3e6'), hexc('276aa8'), hexc('9ad4ff')),
    'gray': (hexc('b8b8b4'), hexc('7a7a76'), hexc('e6e6e2')),
}


def button(col, dark, light):
    W, H = 128, 96
    c = Canvas(W, H)
    r = 24
    c.rrect(0, 0, W, H, r, hexc('3a2618'))
    c.rrect(2, 2, W - 2, H - 2, r - 2, dark)            # lip (bottom 8px visible)
    c.rrect(2, 10, W - 2, H - 2, r - 2, col)            # face
    c.rrect(5, 12, W - 5, H - 5, r - 5, col)
    # gloss: lighter upper half
    c.rrect(8, H * 0.52, W - 8, H - 6, r - 8, shade(col, 1.18))
    c.rrect(14, H - 14, W - 14, H - 8, 3, hexc('ffffff', 110))
    # bottom inner shade of the face
    c.rrect(4, 10, W - 4, 18, 6, shade(col, 0.93))
    return downsample(c)


for _n, (_c, _d, _l) in BUTTONS.items():
    sprite('ui_button_' + _n, 128, 96)(lambda _c=_c, _d=_d, _l=_l: button(_c, _d, _l))


@sprite('ui_bar_bg', 64, 32)
def ui_bar_bg():
    c = Canvas(64, 32)
    c.rrect(0, 0, 64, 32, 13, hexc('3a2618'))
    c.rrect(2, 2, 62, 30, 11, hexc('5a3a1e'))
    c.rrect(3, 3, 61, 26, 10, hexc('6e4a28'))
    c.rrect(3, 22, 61, 29, 6, hexc('47290f'))
    return downsample(c)


@sprite('ui_bar_fill', 64, 32)
def ui_bar_fill():
    c = Canvas(64, 32)
    c.rrect(0, 0, 64, 32, 12, hexc('d2d2d2'))
    c.rrect(0, 3, 64, 32, 12, hexc('f2f2f2'))
    c.rrect(1.5, 4, 62.5, 30.5, 11, hexc('ffffff'))
    c.rrect(6, 21, 58, 27, 3, hexc('ffffff'))
    c.rrect(1.5, 4, 62.5, 10, 6, hexc('e8e8e8'))
    return downsample(c)


@sprite('ui_slot', 96, 96)
def ui_slot():
    c = Canvas(96, 96)
    c.rrect(0, 0, 96, 96, 20, hexc('c9a878'))
    c.rrect(0, 2, 96, 96, 20, hexc('a8845a'))
    c.rrect(3, 3, 93, 93, 17, hexc('e9d6b0'))
    c.rrect(3, 3, 93, 87, 17, hexc('f2e3c4'))
    return downsample(c)


@sprite('ui_tab', 128, 64)
def ui_tab():
    c = Canvas(128, 64)
    c.rrect(0, -24, 128, 64, 20, hexc('5e3a18'))
    c.rrect(2, -24, 126, 62, 18, hexc('8a5a2b'))
    c.rrect(5, -24, 123, 59, 15, hexc('fff4dc'))
    c.rrect(5, -24, 123, 52, 15, hexc('f7e8c8'))
    c.rrect(5, -24, 123, 50, 15, hexc('fff4dc'))
    return downsample(c)


@sprite('ui_bubble', 96, 110)
def ui_bubble():
    W, H = 96, 110
    c = Canvas(W, H)
    body = c.sub()
    body.rrect(4, 22, 92, 106, 26, hexc('ffffff'))
    body.poly([(36, 26), (60, 26), (48, 6)], hexc('ffffff'))
    shade_l = c.sub()
    shade_l.rrect(4, 22, 92, 40, 12, hexc('e6eef2'))
    shade_l.poly([(40, 28), (60, 28), (48, 6)], hexc('e6eef2'))
    shade_l.mask_to(body)
    body.img.alpha_composite(shade_l.img)
    body.rrect(14, 92, 50, 98, 3, hexc('ffffff'))
    c.img.alpha_composite(body.img)
    return finish(c, 3.0, shadow=(50, 8, 14, 3, 0.25))


@sprite('ui_badge', 48, 48)
def ui_badge():
    c = Canvas(48, 48)
    c.circle(24, 24, 22, hexc('ffffff'))
    c.circle(24, 24, 18.5, hexc('c62e22'))
    c.circle(23, 25, 17, hexc('e8402f'))
    c.ellipse(19, 32, 8, 4, hexc('ff8a7a'))
    return finish(c, 1.5)


@sprite('ui_shadow', 128, 64)
def ui_shadow():
    return shadow_layer(128, 64, 64, 32, 52, 22, opacity=0.55, blur=9, color=(0, 0, 0))


@sprite('fx_sparkle', 64, 64)
def fx_sparkle():
    W = 64
    glow = shadow_layer(W, W, 32, 32, 16, 16, opacity=0.55, blur=7, color=(255, 236, 140))
    c = Canvas(W, W)
    pts = []
    for i in range(8):
        a = math.radians(90 + i * 45)
        r = 28 if i % 2 == 0 else 6.5
        if i % 4 == 2:
            r = 20
        pts.append((32 + math.cos(a) * r, 32 + math.sin(a) * r))
    c.poly(pts, hexc('ffe066'))
    c.poly([(32 + (p[0] - 32) * 0.62, 32 + (p[1] - 32) * 0.62) for p in pts], hexc('fff6c2'))
    c.circle(32, 32, 5, hexc('ffffff'))
    for (x, y, r) in ((50, 50, 3), (14, 18, 2.2)):
        c.circle(x, y, r, hexc('fff6c2'))
    glow.alpha_composite(downsample(c))
    return glow


@sprite('fx_dust', 64, 64)
def fx_dust():
    c = Canvas(64, 64)
    puffs = [(24, 26, 13), (40, 24, 12), (32, 38, 13), (16, 34, 8), (48, 36, 8)]
    for (x, y, r) in puffs:
        c.circle(x + 1.5, y - 2, r, hexc('c9b08a', 200))
    for (x, y, r) in puffs:
        c.circle(x, y, r, hexc('eadcc0', 230))
    for (x, y, r) in puffs:
        c.circle(x - r * 0.25, y + r * 0.28, r * 0.55, hexc('fbf3e2', 230))
    im = downsample(c)
    return im.filter(ImageFilter.GaussianBlur(0.6))
