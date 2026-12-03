"""Painted smooth ground tiles (256x128 diamonds) for the stylized v2 look.

Colour fields are periodic in grid space (u, v in [0,1) per tile), so every tile tiles seamlessly; variant
detail is faded out toward the diamond edges so different variants also join without seams."""
import math

import numpy as np
from PIL import Image

W, H, SS = 256, 128, 2


def uv():
    w, h = W * SS, H * SS
    px = (np.arange(w) + 0.5) / SS
    py = (np.arange(h) + 0.5) / SS
    dx = px[None, :] - W / 2
    dy = H - py[:, None]
    u = (dx / 128 + dy / 64) / 2
    v = (dy / 64 - dx / 128) / 2
    return u, v


def pnoise(u, v, seed, terms=5, fmax=2):
    rng = np.random.RandomState(seed)
    acc = np.zeros(np.broadcast(u, v).shape)
    for _ in range(terms):
        fx, fy = rng.randint(-fmax, fmax + 1), rng.randint(-fmax, fmax + 1)
        if fx == 0 and fy == 0:
            fx = 1
        acc += np.sin(2 * math.pi * (fx * u + fy * v) + rng.uniform(0, math.tau)) / math.hypot(fx, fy)
    return acc / terms


def hexf(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def edge_fade(u, v):
    return np.clip(np.sin(math.pi * np.mod(u, 1)) * np.sin(math.pi * np.mod(v, 1)) * 2.2, 0, 1)


def blend(c0, c1, t):
    return c0[None, None, :] + (c1 - c0)[None, None, :] * np.clip(t, 0, 1)[:, :, None]


def paint(kind, variant=1):
    u, v = uv()
    if kind in ('grass', 'forest'):
        base, light, dark = (('78c850', '8cd65e', '6aba46') if kind == 'grass' else ('4c943c', '58a446', '3f8433'))
        n = 0.55 * pnoise(u, v, 11) + 0.45 * pnoise(u, v, 20 + variant) * edge_fade(u, v)
        col = blend(hexf(base), hexf(light), n * 1.6)
        col = np.where((n < 0)[:, :, None], blend(hexf(base), hexf(dark), -n * 1.6), col)
    elif kind == 'sand':
        n = 0.6 * pnoise(u, v, 31) + 0.4 * pnoise(u, v, 32 + variant) * edge_fade(u, v)
        col = blend(hexf('f4d690'), hexf('fbe3a8'), n * 1.4)
        col = np.where((n < 0)[:, :, None], blend(hexf('f4d690'), hexf('e9c67a'), -n * 1.4), col)
    elif kind == 'water':
        col = water_col(u, v, phase=0.0 if variant == 1 else 0.5)
    elif kind == 'shore':  # land (+v) sand, lake (-v) water, foam line between (horizontal-seamless along u)
        vb = 0.5 + 0.045 * np.sin(2 * math.pi * 2 * u) + 0.02 * np.sin(2 * math.pi * 3 * u + 1)
        vv = np.clip(v, 0.0, 0.9999)
        sand = paint_raw('sand', u, v)
        water = paint_raw('water', u, v)
        wet = np.clip(1 - (vv - vb) / 0.12, 0, 1) * (vv >= vb)
        sand = blend_arr(sand, hexf('d9b46a'), wet * 0.45)
        shallow = np.clip(1 - (vb - vv) / 0.3, 0, 1) * (vv < vb)
        water = blend_arr(water, hexf('8fe0f5'), shallow * 0.55)
        t = np.clip((vv - vb) * 400, 0, 1)
        col = water * (1 - t[:, :, None]) + sand * t[:, :, None]
        foam = np.exp(-((vv - vb + 0.012) / 0.02) ** 2)
        foam2 = np.exp(-((vv - vb + 0.08 + 0.01 * np.sin(2 * math.pi * 4 * u)) / 0.012) ** 2) * 0.6
        col = blend_arr(col, hexf('ffffff'), np.clip(foam + foam2, 0, 1) * 0.95)
    else:
        raise ValueError(kind)
    return to_img(col)


def paint_raw(kind, u, v):
    if kind == 'sand':
        n = 0.6 * pnoise(u, v, 31)
        col = blend(hexf('f4d690'), hexf('fbe3a8'), n * 1.4)
        return np.where((n < 0)[:, :, None], blend(hexf('f4d690'), hexf('e9c67a'), -n * 1.4), col)
    return water_col(u, v)


def water_col(u, v, phase=0.0):
    """phase shifts the ripple highlights inside the tile only (edges keep phase 0), so water_1/water_2 tiles
    swapped in a checkerboard stay seamless while the ripples appear to move."""
    warp = 2.2 * pnoise(u, v, 41, 6, 2)
    def bands(ph):
        b = 0.5 + 0.5 * np.sin(2 * math.pi * (2 * v + u + ph) + warp)
        return np.clip((b - 0.72) / 0.28, 0, 1) ** 2
    if phase:
        f = edge_fade(u, v) ** 0.7
        band = bands(0.0) * (1 - f) + bands(phase) * f
    else:
        band = bands(0.0)
    band = band * (0.5 + 0.5 * pnoise(u, v, 43, 4, 1))
    col = blend(hexf('3cb2ec'), hexf('2b9fe2'), 0.5 + 0.6 * pnoise(u, v, 42, 4, 1))
    return blend_arr(col, hexf('86d6f8'), np.clip(band, 0, 1) * 0.55)


def blend_arr(col, c1, t):
    return col + (c1[None, None, :] - col) * np.clip(t, 0, 1)[:, :, None]


def to_img(col):
    im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    return im.resize((W, H), Image.LANCZOS)
