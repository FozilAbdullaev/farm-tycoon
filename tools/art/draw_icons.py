"""96x96 item/UI icons (center pivot, bold outline)."""
import math

from artlib import Canvas, PAL, hexc, shade, warm_dark, finish, sprite, facet_blob, facet_tone
from draw_nature import star
from draw_crops import leaf

S = 96
OLW = 3.6


def icon(fn):
    def wrapped():
        c = Canvas(S, S)
        fn(c)
        return finish(c, OLW)
    return wrapped


def reg(name):
    def deco(fn):
        sprite(name, S, S)(icon(fn))
        return fn
    return deco


GOLD, GOLD_D, GOLD_L = hexc('f2b52e'), hexc('d48a14'), hexc('ffe07a')


@reg('icon_coin')
def _(c):
    cx, cy = 48, 48
    c.circle(cx + 2, cy - 3, 38, GOLD_D)          # coin edge (thickness)
    c.circle(cx, cy, 38, GOLD)
    c.circle(cx - 1.5, cy + 1.5, 35, hexc('ffd447'))
    c.circle(cx, cy, 27, GOLD_D)
    c.circle(cx - 1, cy + 1, 25.5, GOLD)
    star(c, cx, cy, 17, 7.5, GOLD_D, hexc('ffe27a'))
    c.arc(cx, cy, 32, 32, 105, 165, hexc('fff6c8'), 3.5)
    c.circle(cx - 22, cy + 22, 3, hexc('ffffff'))


@reg('icon_xp')
def _(c):
    cx, cy = 48, 46
    base, dark, light = hexc('39a9ef'), hexc('1f7cc4'), hexc('8fd8ff')
    pts = []
    for i in range(10):
        a = math.radians(90 + i * 36)
        r = 42 if i % 2 == 0 else 19
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    c.poly(pts, dark)
    for i in range(0, 10, 2):
        tip = pts[i]
        lft = pts[(i + 1) % 10]
        rgt = pts[(i - 1) % 10]
        a = math.atan2(tip[1] - cy, tip[0] - cx)
        c.poly([(cx, cy), tip, lft], facet_tone(base, math.cos(a + 0.35) * 0.8, math.sin(a + 0.35) * 0.8, contrast=0.8))
        c.poly([(cx, cy), rgt, tip], facet_tone(base, math.cos(a - 0.35) * 0.8, math.sin(a - 0.35) * 0.8, contrast=0.8))
    c.circle(cx - 8, cy + 14, 3, hexc('ffffff', 230))


@reg('icon_wood')
def _(c):
    def log(x, y, l, r):
        # body going back-right
        c.poly([(x, y + r), (x + l, y + r + l * 0.32), (x + l, y - r + l * 0.32), (x, y - r)], hexc('8a5a2e'))
        c.poly([(x, y + r), (x + l, y + r + l * 0.32), (x + l, y + r * 0.2 + l * 0.32), (x, y + r * 0.2)], hexc('a8743e'))
        c.line([(x + 8, y - r * 0.4 + 3), (x + l - 4, y - r * 0.4 + l * 0.32)], hexc('6b4224'), 1.5)
        c.ellipse(x + l, y + l * 0.32, r * 0.55, r, hexc('7a4a22'))
        c.circle(x, y, r, hexc('e7c08a'))
        c.circle(x, y, r * 0.72, None, stroke=hexc('c99a5e'), sw=1.6)
        c.circle(x, y, r * 0.4, None, stroke=hexc('c99a5e'), sw=1.6)
        c.circle(x, y, r, None, stroke=hexc('8a5a2e'), sw=2.2)
    log(30, 50, 44, 13)
    log(22, 24, 44, 13)
    log(50, 24, 34, 13)


@reg('icon_wheat')
def _(c):
    gold, gd, gl = PAL['thatch'], PAL['thatch_d'], hexc('fde49a')
    stems = [(-22, 44), (-10, 52), (0, 56), (10, 52), (22, 44)]
    bx, by = 48, 14
    for dx, h in stems:
        a = math.atan2(h, dx * 0.9)
        tx, ty = bx + dx, by + h + 10
        c.line([(bx + dx * 0.15, by), (tx, ty - 14)], hexc('d6a63a'), 2.6)
    for dx, h in stems:
        tx, ty = bx + dx, by + h + 10
        ang = math.atan2(ty - by, tx - bx)
        ca, sa = math.cos(ang), math.sin(ang)
        for j in range(5):
            px, py = tx - ca * j * 5.2, ty - sa * j * 5.2
            for side in (-1, 1):
                c.ellipse(px + side * 3.2 * sa, py - side * 3.2 * ca, 3.6, 4.4, gl if side < 0 else gold)
        c.line([(tx + ca * 2, ty + sa * 2), (tx + ca * 10, ty + sa * 12)], gd, 1.0)
    # tie
    c.rrect(bx - 11, by + 12, bx + 11, by + 20, 3, hexc('d9473b'))
    c.rect(bx + 1, by + 12, bx + 11, by + 20, hexc('b8362c'))


@reg('icon_carrot')
def _(c):
    orange, od, ol = hexc('f58a1f'), hexc('d0650f'), hexc('ffb45c')
    # leaves at top-right
    for (tx, ty, w) in ((78, 90, 10), (90, 74, 10), (86, 86, 9)):
        leaf(c, (62, 62), (tx, ty), w, hexc('8ad65a'), hexc('4f9e35'), bend=0.1)
    body = [(66, 66), (56, 74), (12, 14), (16, 12), (74, 56)]
    c.poly(body, orange)
    c.poly([(74, 56), (16, 12), (12, 14), (60, 64)], od)
    c.poly([(56, 74), (12, 14), (30, 44), (50, 66)], ol)
    for t in (0.3, 0.5, 0.7):
        x = 66 + (14 - 66) * t
        y = 66 + (13 - 66) * t
        w = 12 * (1 - t) + 3
        c.line([(x - w * 0.6, y + w * 0.6), (x - w * 0.1, y + w * 0.1)], od, 1.6)


@reg('icon_corn')
def _(c):
    # cob along diagonal
    ang = math.radians(50)
    ca, sa = math.cos(ang), math.sin(ang)
    x0, y0 = 30, 18
    for j in range(9):
        for k in range(-2, 3):
            px = x0 + ca * (8 + j * 6.4) - sa * k * 5.6
            py = y0 + sa * (8 + j * 6.4) + ca * k * 5.6
            w = 1 - (j / 9) ** 3 * 0.5
            if abs(k) == 2 and (j < 1 or j > 7):
                continue
            col = hexc('ffdd4a') if k < 0 else (hexc('f6c531') if k == 0 else hexc('e5a81f'))
            c.ellipse(px, py, 3.2 * w, 3.0 * w, col)
            c.circle(px - 1, py + 1, 1.0, hexc('fff1a8'))
    # husks
    leaf(c, (26, 14), (8, 64), 18, hexc('9be06a'), hexc('5cb83f'), bend=-0.15)
    leaf(c, (28, 12), (74, 18), 16, hexc('5cb83f'), hexc('3f8f2f'), bend=0.2)
    leaf(c, (26, 14), (40, 52), 14, hexc('8ad65a'), hexc('5cb83f'), bend=0.05)
    c.line([(24, 12), (14, 4)], hexc('6b8a2f'), 5)


@reg('icon_tomato')
def _(c):
    cx, cy = 48, 42
    c.ellipse(cx, cy, 36, 32, hexc('c62e22'))
    c.ellipse(cx - 3, cy + 2, 32, 29, hexc('e8402f'))
    c.ellipse(cx - 14, cy + 10, 12, 9, hexc('f46a55'))
    c.ellipse(cx - 16, cy + 14, 5, 3.5, hexc('ffd0c4'))
    c.arc(cx + 8, cy, 22, 24, 280, 350, hexc('a8231a'), 2.5)
    # calyx
    pts = []
    for i in range(10):
        a = math.radians(90 + i * 36)
        r = 18 if i % 2 == 0 else 6
        pts.append((cx + math.cos(a) * r, cy + 28 + math.sin(a) * r * 0.55))
    c.poly(pts, hexc('4f9e35'))
    c.poly([(cx, cy + 28)] + pts[3:8], hexc('3f8f2f'))
    c.rrect(cx - 3, cy + 28, cx + 3, cy + 42, 2, hexc('5cb83f'))


@reg('icon_pumpkin')
def _(c):
    cx, cy = 48, 40
    from draw_crops import pumpkin
    pumpkin(c, cx, cy - 30, 40, 30, PAL['roof'], hexc('c4622a'), hexc('ffc07a'))
    c.rrect(cx - 5, cy + 26, cx + 5, cy + 44, 3, hexc('6b8a2f'))
    c.rect(cx + 1, cy + 26, cx + 5, cy + 44, hexc('4f6a20'))
    leaf(c, (cx + 4, cy + 30), (cx + 30, cy + 44), 14, hexc('8ad65a'), hexc('4f9e35'), bend=0.2)


@reg('icon_egg')
def _(c):
    cx, cy = 48, 44
    pts = []
    for i in range(64):
        a = i / 64 * math.tau
        r = 1.0
        x = math.cos(a) * 30
        y = math.sin(a) * 38
        if y > 0:
            x *= 1 - y / 38 * 0.22
        pts.append((cx + x, cy + y))
    c.poly(pts, hexc('e8d5b5'))
    c.poly([(cx + (p[0] - cx) * 0.93 - 2, cy + (p[1] - cy) * 0.95 + 2) for p in pts], hexc('fff3dd'))
    c.ellipse(cx - 11, cy + 14, 7, 11, hexc('ffffff'))
    c.circle(cx + 10, cy - 10, 2, hexc('e6cfa8'))
    c.circle(cx + 4, cy - 20, 1.5, hexc('e6cfa8'))


@reg('icon_milk')
def _(c):
    cx = 48
    glass = [(cx - 20, 8), (cx + 20, 8), (cx + 22, 14), (cx + 22, 50), (cx + 10, 66), (cx + 10, 78), (cx - 10, 78),
             (cx - 10, 66), (cx - 22, 50), (cx - 22, 14)]
    c.poly(glass, hexc('dfe9f0'))
    milk = [(cx - 19, 10), (cx + 19, 10), (cx + 20, 14), (cx + 20, 50), (cx + 8, 64), (cx - 8, 64), (cx - 20, 50),
            (cx - 20, 14)]
    c.poly(milk, hexc('ffffff'))
    c.poly([(cx + 6, 10), (cx + 19, 10), (cx + 20, 14), (cx + 20, 50), (cx + 8, 64), (cx + 4, 64)], hexc('e3edf5'))
    c.rect(cx - 21, 24, cx + 21, 42, hexc('3f8fd6'))
    c.rect(cx + 6, 24, cx + 21, 42, hexc('2f6fb4'))
    c.circle(cx - 4, 33, 5, hexc('ffffff'))
    c.rect(cx - 15, 14, cx - 10, 56, hexc('ffffff', 200))
    # cap
    c.rrect(cx - 13, 74, cx + 13, 88, 4, hexc('3f8fd6'))
    c.rrect(cx + 2, 74, cx + 13, 88, 4, hexc('2f6fb4'))
    c.rect(cx - 13, 78, cx + 13, 80, hexc('2a5f9e'))


@reg('icon_bread')
def _(c):
    cx, cy = 48, 40
    c.ellipse(cx + 2, cy - 4, 42, 24, hexc('a8581e'))
    c.ellipse(cx, cy, 41, 26, hexc('d1823a'))
    c.ellipse(cx - 2, cy + 6, 36, 18, hexc('e59a4a'))
    c.ellipse(cx - 12, cy + 12, 14, 6, hexc('f6c07e'))
    for k in range(-2, 3):
        x = cx + k * 14
        c.line([(x - 6, cy - 2), (x + 5, cy + 16)], hexc('a8581e'), 3.2)
        c.line([(x - 5, cy - 1), (x + 3, cy + 12)], hexc('f6d39a'), 1.2)


@reg('icon_cheese')
def _(c):
    top = [(10, 46), (62, 76), (88, 52), (38, 32)]
    front = [(10, 46), (38, 32), (38, 8), (10, 22)]
    side = [(38, 32), (88, 52), (88, 28), (38, 8)]
    c.poly(side, hexc('e5a923'))
    c.poly(front, hexc('f2c13c'))
    c.poly(top, hexc('ffdf6e'))
    for (x, y, r) in ((60, 34, 6), (76, 38, 4), (50, 22, 4.5), (70, 22, 3.5)):
        c.ellipse(x, y, r, r * 1.1, hexc('c48a14'))
        c.ellipse(x + 0.8, y - 0.8, r * 0.7, r * 0.8, hexc('d89c1c'))
    for (x, y, r) in ((24, 28, 4.5), (20, 38, 3)):
        c.ellipse(x, y, r, r * 1.1, hexc('d49a1e'))
    for (x, y, r) in ((50, 54, 6), (66, 64, 3.5)):
        c.ellipse(x, y, r * 1.3, r * 0.7, hexc('e9b83a'))
    c.line([(14, 47), (60, 74)], hexc('fff2b8'), 2)


@reg('icon_pie')
def _(c):
    cx, cy = 48, 46
    c.ellipse(cx + 1, cy - 10, 42, 20, hexc('9a5a24'))
    c.rect(cx - 41, cy - 10, cx + 43, cy, hexc('b8752f'))
    c.ellipse(cx, cy, 42, 22, hexc('e2a457'))
    # crimps
    for i in range(22):
        a = i / 22 * math.tau
        c.circle(cx + math.cos(a) * 38, cy + math.sin(a) * 19, 4.6, hexc('f0be72') if math.sin(a) > -0.2 else hexc('d79a4c'))
    c.ellipse(cx, cy + 1, 32, 15, hexc('d8641f'))
    c.ellipse(cx - 3, cy + 3, 27, 11, hexc('ec7b2a'))
    # whipped cream dollop
    c.ellipse(cx, cy + 6, 9, 6, hexc('fff8ec'))
    c.ellipse(cx - 1, cy + 10, 6, 4, hexc('ffffff'))
    c.ellipse(cx, cy + 13, 3, 2.5, hexc('ffffff'))
    c.ellipse(cx - 14, cy + 6, 4, 2, hexc('ffa05a'))


@reg('icon_worker')
def _(c):
    cx = 48
    # shoulders
    c.rrect(cx - 34, 4, cx + 34, 34, 14, hexc('e2483d'))
    c.rrect(cx - 22, 4, cx + 22, 26, 6, hexc('3f74c9'))
    c.rect(cx + 2, 4, cx + 22, 26, hexc('2f5a9e'))
    for s in (-1, 1):
        c.circle(cx + s * 13, 20, 2.6, hexc('f2c94c'))
    # head
    hy = 46
    c.circle(cx, hy, 21, PAL['skin'])
    c.pieslice(cx, hy, 21, 21, 300, 420, PAL['skin_d'])
    for s in (-1, 1):
        c.ellipse(cx + s * 8, hy - 1, 2.8, 3.8, hexc('3a2618'))
        c.ellipse(cx + s * 13, hy - 7, 4, 2.6, hexc('f28a7a', 150))
    c.arc(cx, hy - 8, 7, 4.5, 200, 340, hexc('3a2618'), 2)
    c.poly([(cx - 20, hy + 8), (cx - 12, hy + 3), (cx, hy + 7), (cx + 12, hy + 3), (cx + 20, hy + 8), (cx + 18, hy + 14),
            (cx - 18, hy + 14)], hexc('7a4a22'))
    hb = hy + 12
    c.ellipse(cx, hb, 40, 10, PAL['thatch_d'])
    c.ellipse(cx - 1.5, hb + 1.5, 37, 8, PAL['thatch'])
    c.poly([(cx - 19, hb + 2), (cx + 19, hb + 2), (cx + 15, hb + 24), (cx - 15, hb + 24)], PAL['thatch'])
    c.poly([(cx + 2, hb + 2), (cx + 19, hb + 2), (cx + 15, hb + 24), (cx + 2, hb + 24)], PAL['thatch_d'])
    c.ellipse(cx, hb + 24, 15, 4.5, shade(PAL['thatch'], 1.12))
    c.rect(cx - 18.4, hb + 3, cx + 18.4, hb + 9, hexc('e2483d'))


@reg('icon_build')
def _(c):
    ang = math.radians(-45)
    # handle diagonal from bottom-left to top-right
    c.poly([(14, 20), (22, 12), (66, 56), (58, 64)], hexc('b97a3e'))
    c.poly([(22, 12), (66, 56), (62, 60), (18, 16)], hexc('8a5a2e'))
    c.poly([(14, 20), (18, 16), (62, 60), (58, 64)], hexc('d9a066'))
    c.rrect(10, 10, 24, 24, 3, hexc('7a4a22'))
    # head perpendicular at top-right
    head = [(44, 70), (70, 44), (84, 58), (58, 84)]
    c.poly(head, hexc('8f98a3'))
    c.poly([(44, 70), (58, 84), (64, 78), (50, 64)], hexc('c9d0d8'))
    c.poly([(70, 44), (84, 58), (78, 64), (64, 50)], hexc('6e7782'))
    c.poly([(84, 58), (90, 64), (64, 90), (58, 84)], hexc('5c646e'))
    c.poly([(50, 76), (56, 82), (60, 78), (54, 72)], hexc('eef2f6'))


@reg('icon_warehouse')
def _(c):
    x, y, s = 12, 8, 56
    col = hexc('c98a4e')
    c.poly([(x, y + s), (x + s, y + s), (x + s + 18, y + s + 18), (x + 18, y + s + 18)], hexc('e0a868'))
    c.poly([(x + s, y), (x + s + 18, y + 18), (x + s + 18, y + s + 18), (x + s, y + s)], hexc('9a6234'))
    c.rect(x, y, x + s, y + s, col)
    for i in range(1, 4):
        c.line([(x, y + s * i / 4), (x + s, y + s * i / 4)], hexc('a8703c'), 1.6, round_caps=False)
    c.rect(x, y, x + s, y + s, None, stroke=hexc('7a4a22'), sw=7)
    c.line([(x + 5, y + 5), (x + s - 5, y + s - 5)], hexc('7a4a22'), 7)
    c.line([(x + s + 4, y + 8), (x + s + 4, y + s + 4)], hexc('7a4a22'), 3)
    c.line([(x + 8, y + s + 4), (x + s + 4, y + s + 4)], hexc('b8783c'), 3)
    c.line([(x + 4, y + s - 2), (x + s - 4, y + s - 2)], hexc('e8b47a'), 1.6)


@reg('icon_orders')
def _(c):
    c.rrect(16, 6, 80, 86, 8, hexc('a0662f'))
    c.rrect(16, 6, 78, 84, 8, hexc('c48a4c'))
    c.rect(24, 12, 72, 74, hexc('fffaf0'))
    c.rect(60, 12, 72, 74, hexc('f1e8d6'))
    for i, y in enumerate((60, 46, 32, 20)):
        c.rrect(30, y - 1.5, 38, y + 5, 1.5, hexc('5cb83f') if i < 2 else hexc('d9d2c4'))
        c.rrect(42, y, 66, y + 3.5, 1.5, hexc('9a8f7e'))
    c.rrect(34, 72, 62, 86, 4, hexc('b8bec6'))
    c.rrect(34, 72, 62, 78, 3, hexc('8a929c'))
    c.circle(48, 84, 3, hexc('6e7782'))


@reg('icon_land')
def _(c):
    panels = [[(8, 18), (34, 10), (34, 80), (8, 88)], [(34, 10), (62, 18), (62, 88), (34, 80)],
              [(62, 18), (88, 10), (88, 80), (62, 88)]]
    cols = [hexc('f7e7bf'), hexc('e6d2a2'), hexc('f7e7bf')]
    for p, col in zip(panels, cols):
        c.poly(p, col)
    # land masses
    c.ellipse(28, 54, 14, 18, hexc('7cc84a'))
    c.ellipse(50, 40, 16, 12, hexc('6ab33e'))
    c.ellipse(72, 62, 10, 14, hexc('7cc84a'))
    c.ellipse(66, 30, 8, 6, hexc('3fa9e0'))
    # dashed path
    pts = [(20, 30), (30, 40), (40, 48), (52, 54), (62, 60)]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        c.line([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)], hexc('a0662f'), 2.2)
    # X
    c.line([(64, 58), (76, 70)], hexc('d9473b'), 5)
    c.line([(64, 70), (76, 58)], hexc('d9473b'), 5)
    for p in panels:
        c.poly(p, None, stroke=hexc('b89a64'), sw=1.4)
    c.poly(panels[1], hexc('3a2010', 22))


@reg('icon_settings')
def _(c):
    cx, cy = 48, 48
    teeth = 8
    pts = []
    for i in range(teeth * 4):
        a = i / (teeth * 4) * math.tau + math.pi / 8
        r = 40 if (i % 4) in (1, 2) else 30
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    c.poly(pts, hexc('7d8792'))
    c.poly([(cx + (p[0] - cx) * 0.94 - 1.5, cy + (p[1] - cy) * 0.94 + 1.5) for p in pts], hexc('a7b1bc'))
    c.circle(cx, cy, 24, hexc('8f99a4'))
    c.circle(cx - 1.5, cy + 1.5, 21, hexc('b9c2cc'))
    c.circle(cx, cy, 11, hexc('3a2618'))
    c.circle(cx + 1, cy - 1, 11, hexc('5c646e'))
    c.circle(cx, cy, 9, hexc('4a5058'))
    c.arc(cx, cy, 30, 30, 110, 160, hexc('e8eef4'), 3)


@reg('icon_clock')
def _(c):
    cx, cy = 48, 44
    for s in (-1, 1):
        c.circle(cx + s * 24, cy + 32, 9, hexc('d9473b'))
        c.circle(cx + s * 24 - 2, cy + 34, 4, hexc('f07a6a'))
    c.line([(cx - 22, cy - 34), (cx - 28, cy - 42)], hexc('7a4a22'), 5)
    c.line([(cx + 22, cy - 34), (cx + 28, cy - 42)], hexc('7a4a22'), 5)
    c.circle(cx, cy, 38, hexc('d9473b'))
    c.circle(cx - 1.5, cy + 1.5, 35, hexc('ec5b4b'))
    c.circle(cx, cy, 29, hexc('e8dfd0'))
    c.circle(cx - 1, cy + 1, 28, hexc('fffaf0'))
    for i in range(12):
        a = i / 12 * math.tau
        r0 = 22 if i % 3 else 19
        c.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * 25, cy + math.sin(a) * 25)],
               hexc('6b5a48'), 2.2 if i % 3 == 0 else 1.4)
    c.line([(cx, cy), (cx, cy + 19)], hexc('3a2618'), 4)
    c.line([(cx, cy), (cx + 13, cy - 7)], hexc('3a2618'), 4)
    c.circle(cx, cy, 4, hexc('d9473b'))


@reg('icon_check')
def _(c):
    pts = [(10, 50), (24, 64), (40, 48), (76, 86), (90, 72), (40, 20)]
    c.poly(pts, hexc('3e9a2e'))
    c.poly([(10, 50), (24, 64), (40, 48), (76, 86), (82, 80), (40, 34), (24, 50)], hexc('7cd04a'))
    c.poly([(24, 64), (40, 48), (76, 86), (72, 84), (40, 54)], hexc('b6ee8a'))


@reg('icon_lock')
def _(c):
    cx = 48
    c.arc(cx, 54, 20, 22, 0, 180, hexc('8f98a3'), 9)
    c.arc(cx, 54, 20, 22, 20, 160, hexc('c9d0d8'), 3)
    c.rect(cx - 24, 46, cx - 16, 56, hexc('8f98a3'))
    c.rect(cx + 16, 46, cx + 24, 56, hexc('7a838e'))
    c.rrect(cx - 32, 8, cx + 32, 56, 9, GOLD_D)
    c.rrect(cx - 32, 12, cx + 30, 56, 9, GOLD)
    c.rrect(cx - 28, 40, cx + 26, 52, 5, hexc('ffd447'))
    c.circle(cx, 34, 7, hexc('7a4a14'))
    c.poly([(cx - 3.5, 34), (cx + 3.5, 34), (cx + 4.5, 18), (cx - 4.5, 18)], hexc('7a4a14'))


@reg('icon_upgrade')
def _(c):
    pts = [(48, 90), (88, 46), (64, 46), (64, 8), (32, 8), (32, 46), (8, 46)]
    c.poly(pts, hexc('3e9a2e'))
    c.poly([(48, 90), (8, 46), (32, 46), (32, 8), (48, 8), (48, 90)], hexc('7cd04a'))
    c.poly([(48, 90), (88, 46), (64, 46), (64, 8), (48, 8)], hexc('5cb83f'))
    c.poly([(48, 84), (16, 50), (24, 50)], hexc('b6ee8a'))


@reg('icon_quest')
def _(c):
    paper, pd = hexc('f7e7bf'), hexc('d9c08a')
    c.rect(22, 16, 74, 80, paper)
    c.rect(60, 16, 74, 80, hexc('ecd7a6'))
    for y in (64, 54, 44, 34):
        c.rrect(30, y, 62 if y != 34 else 50, y + 3.5, 1.5, hexc('a68c5e'))
    # rolls
    for y in (80, 16):
        c.rrect(14, y - 7, 82, y + 7, 7, pd)
        c.rrect(14, y - 2, 82, y + 7, 6, paper)
        c.circle(14, y, 7, hexc('c4a870'))
        c.circle(82, y, 7, hexc('c4a870'))
        c.circle(82, y, 3, hexc('a68c5e'))
    # wax seal
    c.circle(64, 24, 11, hexc('b8302b'))
    c.circle(62.5, 25.5, 9, hexc('d9473b'))
    star(c, 63, 25, 6, 2.6, hexc('a8231a'), hexc('ef6a5a'))
    c.poly([(58, 15), (54, 4), (60, 8), (64, 4), (63, 15)], hexc('b8302b'))


@reg('icon_close')
def _(c):
    def bar(a):
        ca, sa = math.cos(a), math.sin(a)
        L, w = 38, 11
        pts = [(48 + ca * L - sa * w, 48 + sa * L + ca * w), (48 + ca * L + sa * w, 48 + sa * L - ca * w),
               (48 - ca * L + sa * w, 48 - sa * L - ca * w), (48 - ca * L - sa * w, 48 - sa * L + ca * w)]
        c.poly(pts, hexc('c62e22'))
        pts2 = [(48 + ca * L - sa * w, 48 + sa * L + ca * w), (48 + ca * L, 48 + sa * L),
                (48 - ca * L, 48 - sa * L), (48 - ca * L - sa * w, 48 - sa * L + ca * w)]
        c.poly(pts2, hexc('ec5444'))
    bar(math.radians(45))
    bar(math.radians(-45))
    c.circle(48, 48, 6, hexc('e8402f'))


@reg('icon_storage')
def _(c):
    box, bd, bl = hexc('d6a063'), hexc('b07a40'), hexc('e9bd85')
    # back flap
    c.poly([(26, 64), (70, 64), (78, 84), (34, 84)], bd)
    # inside
    c.poly([(14, 56), (66, 56), (82, 70), (30, 70)], hexc('7a5028'))
    # body
    c.poly([(66, 10), (82, 24), (82, 70), (66, 56)], bd)
    c.rect(14, 10, 66, 56, box)
    c.rect(36, 10, 44, 56, bl)
    # front flaps opened
    c.poly([(14, 56), (66, 56), (58, 72), (6, 72)], bl)
    c.poly([(66, 56), (82, 70), (92, 58), (74, 46)], hexc('c48c4f'))
    c.line([(20, 30), (34, 30)], hexc('8a5a2e'), 2)
    c.line([(20, 24), (30, 24)], hexc('8a5a2e'), 2)
