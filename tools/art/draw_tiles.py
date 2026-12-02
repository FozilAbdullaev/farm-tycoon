"""Ground tiles (128x128, seamless)."""
import math
import random

import numpy as np
from PIL import Image

from artlib import Canvas, PAL, hexc, shade, mix, alpha, periodic_noise, sprite

T = 128


def colorize(n, c0, c1):
    c0 = np.array(c0[:3], np.float32)
    c1 = np.array(c1[:3], np.float32)
    rgb = c0[None, None, :] + (c1 - c0)[None, None, :] * n[:, :, None]
    return rgb


def to_img(rgb):
    a = np.clip(rgb, 0, 255).astype(np.uint8)
    im = Image.fromarray(a, 'RGB').convert('RGBA')
    return im


def edge_weight(size=T, inner=10, ramp=30):
    idx = np.arange(size)
    e = np.minimum(idx, size - 1 - idx)
    ex = np.minimum(e[None, :], e[:, None]).astype(np.float32)
    w = np.clip((ex - inner) / ramp, 0, 1)
    return w * w * (3 - 2 * w)


def grass_base(variant, dark=False):
    common = periodic_noise(T, 48, 101, 3)
    var = periodic_noise(T, 48, 200 + variant * 17, 3)
    w = edge_weight()
    n = common * (1 - w) + var * w
    n = (n - 0.5) * 1.6 + 0.5
    n = np.clip(n, 0, 1)
    fine = periodic_noise(T, 4, 300, 2) - 0.5
    if dark:
        c0, c1 = hexc('3f7a33'), hexc('4f8f3a')
    else:
        c0, c1 = PAL['grass2'], PAL['grass1']
    rgb = colorize(n, c0, c1)
    rgb += fine[:, :, None] * 14
    return rgb


def blade_tuft(c, x, y, s, col_d, col_l, rng):
    """Small grass tuft: a few thin triangle blades, light from upper-left."""
    n = rng.randint(3, 5)
    for i in range(n):
        t = (i - (n - 1) / 2) / max(1, (n - 1) / 2)
        bx = x + t * s * 0.55
        tip = (bx + t * s * 0.6 + rng.uniform(-1, 1), y + s * (1.1 - abs(t) * 0.35) + rng.uniform(-1, 1))
        wdt = s * 0.16
        col = col_l if t < 0 else col_d
        c.poly([(bx - wdt, y), (bx + wdt, y), tip], col)


def wrap(fn):
    for dx in (-T, 0, T):
        for dy in (-T, 0, T):
            fn(dx, dy)


def grass_tile(variant):
    base = to_img(grass_base(variant))
    c = Canvas(T, T)
    rng = random.Random(500 + variant)
    dk = shade(PAL['grass3'], 0.92)
    lt = shade(PAL['grass1'], 1.18)
    margin = 12
    counts = {1: 5, 2: 6, 3: 7}
    for _ in range(counts[variant]):
        x = rng.uniform(margin, T - margin)
        y = rng.uniform(margin, T - margin - 8)
        s = rng.uniform(6, 9)
        c.ellipse(x, y, s * 0.7, s * 0.22, alpha(hexc('3d7a26'), 70))
        blade_tuft(c, x, y, s, dk, lt, rng)
    if variant == 2:
        # a few tiny flowers
        for _ in range(4):
            x = rng.uniform(margin + 4, T - margin - 4)
            y = rng.uniform(margin + 4, T - margin - 4)
            col = rng.choice([hexc('ffffff'), hexc('fff2a0'), hexc('ffd1e0')])
            for k in range(5):
                a = k * math.tau / 5
                c.circle(x + math.cos(a) * 1.7, y + math.sin(a) * 1.7, 1.4, col)
            c.circle(x, y, 1.1, hexc('f5b82e'))
    if variant == 3:
        # clover patch + pebble
        for _ in range(3):
            x = rng.uniform(margin + 6, T - margin - 6)
            y = rng.uniform(margin + 6, T - margin - 6)
            for k in range(3):
                a = k * math.tau / 3 + 0.3
                c.circle(x + math.cos(a) * 2.2, y + math.sin(a) * 2.2, 2.1, shade(PAL['grass2'], 0.86))
                c.circle(x + math.cos(a) * 2.2 - 0.4, y + math.sin(a) * 2.2 + 0.4, 1.2, shade(PAL['grass1'], 1.1))
        x, y = rng.uniform(30, 98), rng.uniform(30, 98)
        c.ellipse(x + 0.8, y - 0.8, 4.2, 2.6, alpha(hexc('2f5a1c'), 90))
        c.ellipse(x, y, 3.8, 2.6, PAL['stone'])
        c.ellipse(x - 0.9, y + 0.7, 2.2, 1.3, PAL['stone_l'])
    small = c.img.resize((T, T), Image.LANCZOS)
    base.alpha_composite(small)
    return base


@sprite('tile_grass_1', 128, 128)
def tile_grass_1():
    return grass_tile(1)


@sprite('tile_grass_2', 128, 128)
def tile_grass_2():
    return grass_tile(2)


@sprite('tile_grass_3', 128, 128)
def tile_grass_3():
    return grass_tile(3)


@sprite('tile_forest_floor', 128, 128)
def tile_forest_floor():
    n = periodic_noise(T, 32, 77, 3)
    n = np.clip((n - 0.5) * 1.7 + 0.5, 0, 1)
    rgb = colorize(n, hexc('3a7030'), hexc('4f8a3c'))
    fine = periodic_noise(T, 4, 78, 2) - 0.5
    rgb += fine[:, :, None] * 16
    base = to_img(rgb)
    c = Canvas(T, T)
    rng = random.Random(79)
    needles = []
    for _ in range(26):
        needles.append((rng.uniform(0, T), rng.uniform(0, T), rng.uniform(0, math.pi), rng.uniform(3, 6),
                        rng.choice([hexc('7a6a3a', 150), hexc('2e5a26', 170), hexc('8a7a45', 120)])))
    spots = [(rng.uniform(0, T), rng.uniform(0, T), rng.uniform(4, 9)) for _ in range(5)]
    tufts = [(rng.uniform(0, T), rng.uniform(0, T), rng.uniform(5, 8), rng.random()) for _ in range(6)]

    def draw(dx, dy):
        for x, y, r in spots:
            c.ellipse(x + dx, y + dy, r, r * 0.6, hexc('2c5a26', 70))
        for x, y, a, l, col in needles:
            c.line([(x + dx, y + dy), (x + dx + math.cos(a) * l, y + dy + math.sin(a) * l)], col, 0.8)
        for x, y, s, seed in tufts:
            blade_tuft(c, x + dx, y + dy, s, hexc('2f6428'), hexc('5d9a45'), random.Random(int(seed * 1000)))
    wrap(draw)
    base.alpha_composite(c.img.resize((T, T), Image.LANCZOS))
    return base


def sand_rgb():
    n = periodic_noise(T, 32, 41, 3)
    n = np.clip((n - 0.5) * 1.4 + 0.5, 0, 1)
    rgb = colorize(n, hexc('e9c77c'), hexc('f6dc9c'))
    fine = periodic_noise(T, 2, 42, 1) - 0.5
    rgb += fine[:, :, None] * 18
    return rgb


def sand_details(c, rng, ymin=0, ymax=T, wrap_y=True):
    dots = [(rng.uniform(0, T), rng.uniform(ymin, ymax), rng.uniform(0.6, 1.3),
             rng.choice([hexc('d4ad62', 200), hexc('fff0c4', 220), hexc('c99f55', 170)])) for _ in range(40)]
    shells = [(rng.uniform(16, T - 16), rng.uniform(ymin + 12, ymax - 12)) for _ in range(2)]

    def draw(dx, dy):
        for x, y, r, col in dots:
            c.circle(x + dx, y + dy, r, col)
    if wrap_y:
        wrap(draw)
    else:
        for dx in (-T, 0, T):
            draw(dx, 0)
    for x, y in shells:
        c.ellipse(x + 0.6, y - 0.6, 3.4, 2.2, hexc('b98d4c', 110))
        c.pieslice(x, y, 3.2, 2.8, 0, 180, hexc('fff6e6'))
        c.line([(x, y), (x - 1.8, y + 2)], hexc('e8c9a0'), 0.5)
        c.line([(x, y), (x + 1.8, y + 2)], hexc('e8c9a0'), 0.5)


@sprite('tile_sand', 128, 128)
def tile_sand():
    base = to_img(sand_rgb())
    c = Canvas(T, T)
    sand_details(c, random.Random(43))
    base.alpha_composite(c.img.resize((T, T), Image.LANCZOS))
    return base


def water_img(frame):
    n = periodic_noise(T, 32, 61, 3)
    n2 = periodic_noise(T, 64, 62, 2)
    if frame == 2:
        n = np.roll(n, (6, 10), axis=(0, 1))
        n2 = np.roll(n2, (-4, 6), axis=(0, 1))
    m = np.clip((n * 0.6 + n2 * 0.4 - 0.5) * 1.6 + 0.5, 0, 1)
    rgb = colorize(m, PAL['water_d'], PAL['water'])
    base = to_img(rgb)
    c = Canvas(T, T)
    rng = random.Random(63)
    waves = [(rng.uniform(0, T), rng.uniform(0, T), rng.uniform(5, 10)) for _ in range(7)]
    sparks = [(rng.uniform(0, T), rng.uniform(0, T)) for _ in range(5)]
    off = (0, 0) if frame == 1 else (5, 3)

    def draw(dx, dy):
        for i, (x, y, l) in enumerate(waves):
            ox, oy = (off if i % 2 == 0 else (-off[0], off[1] * 0.5))
            xx, yy = x + dx + ox, y + dy + oy
            pts = [(xx - l + k * l / 4, yy + math.sin(k / 8 * math.tau) * 1.4) for k in range(9)]
            c.line(pts, hexc('9fe0ff', 120), 1.2)
        for i, (x, y) in enumerate(sparks):
            if (i + frame) % 2 == 0:
                c.ellipse(x + dx, y + dy, 2.2, 0.9, hexc('ffffff', 160))
    wrap(draw)
    base.alpha_composite(c.img.resize((T, T), Image.LANCZOS))
    return base


@sprite('tile_water_1', 128, 128)
def tile_water_1():
    return water_img(1)


@sprite('tile_water_2', 128, 128)
def tile_water_2():
    return water_img(2)


@sprite('tile_shore', 128, 128)
def tile_shore():
    # top half: sand (same pixels as tile_sand so the row above continues), bottom: water
    sand = np.asarray(tile_sand().convert('RGB'), np.float32)
    water = np.asarray(water_img(1).convert('RGB'), np.float32)
    ys = np.arange(T)[:, None]  # image rows, 0 = top
    xs = np.arange(T)[None, :]
    # boundary in image rows (from top); period 64 for horizontal seamlessness
    bnd = 66 + 3.5 * np.sin(xs / 64.0 * math.tau) + 1.5 * np.sin(xs / 32.0 * math.tau + 1.0)
    # wet sand darkening above boundary
    wet = np.clip(1 - (bnd - ys) / 14.0, 0, 1) * (ys < bnd)
    sand2 = sand * (1 - 0.22 * wet[:, :, None]) + np.array([-6, -4, 4]) * wet[:, :, None]
    # shallow water lighter near shore
    shallow = np.clip(1 - (ys - bnd) / 26.0, 0, 1) * (ys >= bnd)
    water2 = water * (1 - 0.35 * shallow[:, :, None]) + np.array([120, 200, 215]) * 0.35 * shallow[:, :, None]
    t = np.clip(ys - bnd + 0.5, 0, 1)
    rgb = sand2 * (1 - t[:, :, None]) + water2 * t[:, :, None]
    base = to_img(rgb)
    c = Canvas(T, T)

    def foam_line(off_y, w, col, phase=0.0, amp=1.0):
        pts = []
        for i in range(-8, T + 9):
            x = i
            yb = 66 + 3.5 * math.sin(x / 64.0 * math.tau) + 1.5 * math.sin(x / 32.0 * math.tau + 1.0)
            yb += off_y + amp * math.sin(x / 16.0 * math.tau + phase)
            pts.append((x, T - yb))
        c.line(pts, col, w, round_caps=False)

    foam_line(0.5, 4.2, hexc('ffffff', 235))
    foam_line(-1.6, 1.2, hexc('fff8e8', 160), 1.0, 0.6)
    foam_line(8.5, 1.6, hexc('dff6ff', 170), 2.0, 1.6)
    rng = random.Random(64)
    for _ in range(9):
        x = rng.uniform(0, T)
        yb = 66 + 3.5 * math.sin(x / 64.0 * math.tau) + 1.5 * math.sin(x / 32.0 * math.tau + 1.0) + rng.uniform(4, 14)
        for dx in (-T, 0, T):
            c.circle(x + dx, T - yb, rng.uniform(0.8, 1.6), hexc('ffffff', 190))
    base.alpha_composite(c.img.resize((T, T), Image.LANCZOS))
    return base
