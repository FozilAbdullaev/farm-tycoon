"""Painted FX sprites (64x64): soft glowing sparkle and a cartoon dust puff matching the 3D renders' palette."""
import math

import numpy as np
from PIL import Image

N, SS = 64, 4


def _grid():
    n = N * SS
    c = (np.arange(n) + 0.5) / SS - N / 2
    return np.meshgrid(c, -c)


def _img(rgb, a):
    out = np.zeros(a.shape + (4,), np.float32)
    out[..., :3] = rgb
    out[..., 3] = np.clip(a, 0, 1)
    im = Image.fromarray((out * 255).astype(np.uint8), 'RGBA')
    return im.resize((N, N), Image.LANCZOS)


def sparkle():
    x, y = _grid()
    r = np.hypot(x, y)
    # 4-point star: |x|^p + |y|^p style pinched diamond, long vertical/horizontal rays
    def ray(ax, ay, L, w):
        return np.clip(1 - (np.abs(ax) / L + np.abs(ay) / w * (1 + np.abs(ax) / L * 6)), 0, 1)
    star = np.maximum(ray(x, y, 30, 9), ray(y, x, 30, 9))
    diag = np.maximum(ray((x + y) / 1.414, (x - y) / 1.414, 17, 5), ray((x - y) / 1.414, (x + y) / 1.414, 17, 5))
    core = np.clip(1 - r / 12, 0, 1)
    glow = np.exp(-(r / 17) ** 2) * 0.6
    a = np.clip(star * 1.6 + diag * 1.2 + core * 1.5 + glow, 0, 1)
    t = np.clip(star * 1.2 + core * 2, 0, 1)[..., None]
    rgb = np.array([1.0, 0.82, 0.3]) * (1 - t) + np.array([1.0, 1.0, 0.93]) * t
    return _img(rgb, a)


def dust():
    x, y = _grid()
    puffs = [(-10, -6, 13), (8, -7, 12), (0, 4, 14), (-15, 4, 8), (16, 3, 8)]
    a = np.zeros_like(x)
    shade = np.zeros_like(x)
    for (cx, cy, rr) in puffs:
        d = np.hypot(x - cx, y - cy) / rr
        m = np.clip((1 - d) * 6, 0, 1)
        # lit from the upper-left
        lit = np.clip(0.55 + 0.45 * (-(x - cx) * 0.5 + (y - cy)) / rr, 0, 1)
        shade = np.where(m > a, lit, shade)
        a = np.maximum(a, m)
    lo = np.array([0.82, 0.74, 0.62])
    hi = np.array([1.0, 0.97, 0.9])
    rgb = lo * (1 - shade[..., None]) + hi * shade[..., None]
    return _img(rgb, a * 0.92)
