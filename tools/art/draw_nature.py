"""Trees, rocks, bushes, signs and decorations."""
import math
import random

from artlib import (Canvas, PAL, hexc, shade, warm_dark, mix, alpha, finish, sprite, facet_blob, facet_cone,
                    facet_tone)
from draw_buildings import EDGE, gable_roof, clipped, courses, stone_wall, grass_tufts
from draw_crops import leaf

LEAF = hexc('5cb83f')
LEAF2 = hexc('4fa83a')


def trunk(c, x, y0, y1, w, col=None):
    col = col or hexc('8a5a2e')
    # root flare + taper
    pts = [(x - w * 0.9, y0), (x - w * 0.5, y0 + 6), (x - w * 0.38, y1), (x + w * 0.38, y1), (x + w * 0.5, y0 + 6),
           (x + w * 0.9, y0)]
    c.poly(pts, col)
    c.poly([(x + 0.5, y0), (x + w * 0.9, y0), (x + w * 0.5, y0 + 6), (x + w * 0.38, y1), (x + 0.5, y1)],
           warm_dark(col, 0.72))
    c.line([(x - w * 0.2, y0 + 8), (x - w * 0.15, y1 - 6)], shade(col, 1.18), 1.2)
    c.line([(x + w * 0.15, y0 + 12), (x + w * 0.2, y1 - 10)], warm_dark(col, 0.6), 1.0)


@sprite('obj_tree_1', 128, 200)
def obj_tree_1():
    W, H = 128, 200
    c = Canvas(W, H)
    trunk(c, 64, 8, 84, 18)
    # branch stubs
    c.line([(62, 62), (46, 80)], hexc('7a4c26'), 4)
    c.line([(66, 66), (82, 82)], hexc('6a4020'), 4)
    facet_blob(c, 64, 158, 36, 32, LEAF, n=8, seed=3, contrast=0.65, lift=0.05)
    facet_blob(c, 34, 118, 30, 28, LEAF2, n=8, seed=4, contrast=0.65)
    facet_blob(c, 94, 116, 30, 28, LEAF2, n=8, seed=5, contrast=0.65)
    facet_blob(c, 62, 124, 42, 36, LEAF, n=9, seed=6, contrast=0.65, lift=0.04)
    facet_blob(c, 76, 98, 26, 20, LEAF2, n=7, seed=7, contrast=0.65, lift=-0.02)
    facet_blob(c, 46, 96, 22, 18, LEAF2, n=7, seed=8, contrast=0.65)
    return finish(c, 3, shadow=(70, 10, 42, 11, 0.32))


def pine(c, cx, base_y, tiers, trunk_h, trunk_w, col, seed=0):
    tc = hexc('7a4a22')
    c.rect(cx - trunk_w / 2, base_y, cx + trunk_w / 2, base_y + trunk_h, tc)
    c.rect(cx + 1, base_y, cx + trunk_w / 2, base_y + trunk_h, warm_dark(tc, 0.72))
    inner = hexc('1d4a26')
    for i, (apex_y, bot_y, half) in enumerate(tiers):
        ax = cx + (i % 2) * 2 - 1
        tier = c.sub()
        edge = facet_cone(tier, (ax, apex_y), bot_y, half, col, n=7, seed=seed + i, jag=11,
                          contrast=0.85, droop=half * 0.3)
        if i > 0:
            # soft shadow this tier casts on the one below
            sh = c.sub()
            sh.poly(edge + [(p[0] + 2, p[1] - 9) for p in edge[::-1]], hexc('0f2a14', 90))
            sh.mask_to(c)
            c.img.alpha_composite(sh.img)
        c.outlined(tier, 1.3, inner)


@sprite('obj_tree_2', 128, 220)
def obj_tree_2():
    W, H = 128, 220
    c = Canvas(W, H)
    tiers = [(122, 40, 54), (160, 84, 45), (194, 124, 35), (217, 160, 24)]
    pine(c, 64, 8, tiers, 40, 14, hexc('3f9a46'), seed=20)
    return finish(c, 3, shadow=(70, 10, 42, 11, 0.32))


@sprite('obj_pine_big', 192, 300)
def obj_pine_big():
    W, H = 192, 300
    c = Canvas(W, H)
    tiers = [(146, 46, 86), (192, 94, 74), (232, 140, 60), (266, 184, 46), (296, 222, 30)]
    pine(c, 96, 8, tiers, 46, 20, hexc('2f7d3b'), seed=30)
    return finish(c, 3, shadow=(104, 12, 66, 14, 0.32))


@sprite('obj_rock', 128, 100)
def obj_rock():
    W, H = 128, 100
    c = Canvas(W, H)
    st = PAL['stone']
    facet_blob(c, 60, 42, 46, 34, st, n=7, seed=41, jitter=0.16, contrast=0.85, peak=(-0.2, 0.35), squash_bottom=0.75)
    facet_blob(c, 100, 22, 18, 13, shade(st, 0.95), n=6, seed=42, jitter=0.15, contrast=0.85, squash_bottom=0.7)
    facet_blob(c, 24, 18, 12, 9, shade(st, 1.02), n=6, seed=43, jitter=0.15, contrast=0.85, squash_bottom=0.7)
    # moss
    for (x, y, r) in ((42, 70, 8), (54, 74, 6), (34, 64, 5)):
        facet_blob(c, x, y, r, r * 0.55, hexc('79b84a'), n=6, seed=int(x), rings=1, contrast=0.6)
    # crack
    c.line([(70, 54), (76, 44), (73, 34)], warm_dark(st, 0.55), 1.3)
    grass_tufts(c, [(14, 8), (112, 8)], 7)
    return finish(c, 3, shadow=(66, 12, 54, 12, 0.32))


@sprite('obj_bush', 128, 100)
def obj_bush():
    W, H = 128, 100
    c = Canvas(W, H)
    facet_blob(c, 64, 62, 34, 26, LEAF, n=8, seed=51, contrast=0.65, lift=0.05)
    facet_blob(c, 34, 40, 28, 24, LEAF2, n=8, seed=52, contrast=0.65)
    facet_blob(c, 94, 40, 28, 23, LEAF2, n=8, seed=53, contrast=0.65)
    facet_blob(c, 64, 34, 34, 25, LEAF, n=8, seed=54, contrast=0.65, lift=0.02)
    rng = random.Random(55)
    for (x, y) in ((40, 52), (56, 34), (84, 50), (74, 70), (98, 32), (30, 30), (60, 60)):
        c.circle(x, y, 4.2, hexc('d8343a'))
        c.circle(x - 1.3, y + 1.3, 1.4, hexc('ff9a9a'))
    return finish(c, 3, shadow=(68, 12, 54, 12, 0.32))


@sprite('obj_sign_sale', 128, 140)
def obj_sign_sale():
    W, H = 128, 140
    c = Canvas(W, H)
    wood, wd, wl = PAL['wood'], PAL['wood_d'], PAL['wood_l']
    # posts
    for px in (36, 84):
        c.rect(px, 6, px + 9, 92, wood, stroke=EDGE, sw=1.0)
        c.rect(px + 5, 6, px + 9, 92, wd)
        c.poly([(px, 92), (px + 4.5, 97), (px + 9, 92)], wl, stroke=EDGE, sw=1.0)
    # board
    bx0, bx1, by0, by1 = 18, 110, 52, 132
    c.rrect(bx0, by0, bx1, by1, 6, wd, stroke=EDGE, sw=1.2)
    c.rrect(bx0 + 4, by0 + 4, bx1 - 4, by1 - 4, 4, wl)
    for i in range(1, 4):
        y = by0 + 4 + (by1 - by0 - 8) * i / 4
        c.line([(bx0 + 4, y), (bx1 - 4, y)], warm_dark(wl, 0.8), 1.0, round_caps=False)
    for (nx, ny) in ((bx0 + 9, by0 + 9), (bx1 - 9, by0 + 9), (bx0 + 9, by1 - 9), (bx1 - 9, by1 - 9)):
        c.circle(nx, ny, 2.2, hexc('6e6a66'))
    # coin
    cx, cy, r = 64, 92, 26
    c.circle(cx, cy, r + 2.5, OLc := hexc('3a2618'))
    c.circle(cx, cy, r, hexc('e8a520'))
    c.circle(cx - 1.5, cy + 1.5, r - 2.5, hexc('ffd447'))
    c.circle(cx, cy, r - 7, hexc('f2b52e'))
    c.circle(cx - 1, cy + 1, r - 8.5, hexc('ffd447'))
    star(c, cx, cy, 11, 4.8, hexc('e8a520'), hexc('fff0a0'))
    c.arc(cx, cy, r - 3.5, r - 3.5, 110, 160, hexc('fff6c8'), 2.2)
    grass_tufts(c, [(30, 4), (98, 5), (64, 3)], 8)
    return finish(c, 3, shadow=(68, 8, 46, 8, 0.3))


def star(c, cx, cy, r_out, r_in, col_d, col_l, n=5, rot=90):
    pts = []
    for i in range(n * 2):
        a = math.radians(rot + i * 180 / n)
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    c.poly(pts, col_d)
    # facet: light triangles on left half of each arm
    for i in range(0, n * 2, 2):
        tip = pts[i]
        left = pts[(i + 1) % (n * 2)]
        c.poly([(cx, cy), tip, left], col_l)
    return pts


# ------------------------------------------------------------ decorations
@sprite('deco_flowerbed', 128, 110)
def deco_flowerbed():
    W, H = 128, 110
    c = Canvas(W, H)
    x0, x1 = 12, 116
    fy0, fy1 = 8, 22    # front plank face
    back = 66
    # soil top
    c.poly([(x0, fy1), (x1, fy1), (x1 - 2, back), (x0 + 2, back)], PAL['soil'])
    # back + side border tops
    c.rect(x0 + 2, back - 4, x1 - 2, back + 3, PAL['wood_l'], stroke=EDGE, sw=1.0)
    c.rect(x0, fy1, x0 + 6, back + 2, PAL['wood_l'], stroke=EDGE, sw=1.0)
    c.rect(x1 - 6, fy1, x1, back + 2, PAL['wood'], stroke=EDGE, sw=1.0)
    rng = random.Random(61)
    colors = [(hexc('e8475a'), hexc('b8303f')), (hexc('ffd23f'), hexc('e0a91a')), (hexc('f78fb3'), hexc('d9638d')),
              (hexc('9b6bd6'), hexc('7748b0')), (hexc('ffffff'), hexc('d9d4cc')), (hexc('ff8a3d'), hexc('d9621a'))]
    rows = [(58, 6), (44, 6), (30, 5)]
    for ry, n in rows:
        row = c.sub()
        for i in range(n):
            x = x0 + 14 + (x1 - x0 - 28) * i / (n - 1) + rng.uniform(-3, 3) + (6 if ry == 44 else 0)
            x = min(x1 - 12, x)
            y = ry + rng.uniform(-2, 2)
            h = rng.uniform(16, 24)
            col, cold = rng.choice(colors)
            row.ellipse(x + 1, y - 1, 6, 2, hexc('2a1608', 80))
            row.line([(x, y), (x, y + h)], hexc('3f8f2f'), 1.4)
            leaf(row, (x, y + 3), (x - 8, y + 10), 4.5, hexc('8ad65a'), hexc('5cb83f'), bend=-0.2)
            leaf(row, (x, y + 5), (x + 8, y + 11), 4.5, hexc('5cb83f'), hexc('3f8f2f'), bend=0.2)
            fx, fy = x, y + h
            for k in range(6):
                a = k * math.tau / 6 + 0.25
                row.ellipse(fx + math.cos(a) * 4.2, fy + math.sin(a) * 3.6, 3.6, 3.2,
                            col if math.cos(a) < 0.3 else cold)
            row.circle(fx, fy, 2.4, hexc('f5b82e') if col != hexc('ffd23f') else hexc('b86a1a'))
        c.outlined(row, 1.6)
    # front plank face
    c.rect(x0, fy0, x1, fy1, PAL['wood'], stroke=EDGE, sw=1.2)
    c.rect(x0, fy1 - 3.5, x1, fy1, PAL['wood_l'])
    for xx in (x0 + 34, x0 + 70):
        c.line([(xx, fy0), (xx, fy1)], PAL['wood_d'], 1.0, round_caps=False)
    return finish(c, 3, shadow=(68, 9, 58, 9, 0.3))


@sprite('deco_scarecrow', 128, 200)
def deco_scarecrow():
    W, H = 128, 200
    c = Canvas(W, H)
    cx = 64
    wood, wd = PAL['wood'], PAL['wood_d']
    # post
    c.rect(cx - 4, 6, cx + 4, 150, wood)
    c.rect(cx + 0.5, 6, cx + 4, 150, wd)
    # crossbar
    c.rect(18, 112, 110, 119, wood)
    c.rect(18, 112, 110, 114.5, wd)
    # pants (patched blue)
    c.poly([(cx - 18, 44), (cx + 18, 44), (cx + 16, 82), (cx - 16, 82)], hexc('5a7fbf'))
    c.poly([(cx + 1, 44), (cx + 18, 44), (cx + 16, 82), (cx + 1, 82)], hexc('46679f'))
    c.rect(cx - 1, 44, cx + 1, 70, hexc('3a548a'))
    c.rect(cx - 14, 52, cx - 6, 60, hexc('d9a62e'))
    for (sx, sgn) in ((cx - 12, -1), (cx + 12, 1)):
        for k in range(4):
            c.line([(sx, 46), (sx + sgn * (k - 1.5) * 2.5, 34)], PAL['thatch'], 1.6)
    # shirt (plaid red)
    shirt = [(cx - 22, 78), (cx + 22, 78), (cx + 24, 124), (cx - 24, 124)]
    sh = c.sub()
    sh.poly(shirt, hexc('d9473b'))
    sh.poly([(cx + 2, 78), (cx + 22, 78), (cx + 24, 124), (cx + 2, 124)], hexc('b8362c'))
    for k in range(-3, 4):
        sh.line([(cx + k * 8, 76), (cx + k * 8, 126)], hexc('8f2a22', 140), 2.0, round_caps=False)
    for k in range(6):
        sh.line([(cx - 26, 82 + k * 8), (cx + 26, 82 + k * 8)], hexc('f6c0a0', 110), 1.6, round_caps=False)
    msk = c.sub()
    msk.poly(shirt, (255, 255, 255, 255))
    sh.mask_to(msk)
    c.img.alpha_composite(sh.img)
    # sleeves on crossbar
    for sgn in (-1, 1):
        sl = [(cx + sgn * 20, 106), (cx + sgn * 50, 108), (cx + sgn * 50, 124), (cx + sgn * 20, 124)]
        c.poly(sl, hexc('d9473b') if sgn < 0 else hexc('b8362c'))
        for k in range(3):
            c.line([(cx + sgn * (26 + k * 9), 106), (cx + sgn * (26 + k * 9), 124)], hexc('8f2a22', 140), 1.6)
        # straw hands
        hx = cx + sgn * 50
        for k in range(5):
            a = math.radians((0 if sgn > 0 else 180) + (k - 2) * 18)
            c.line([(hx, 116), (hx + math.cos(a) * 10, 116 + math.sin(a) * 10)], PAL['thatch'] if k % 2 else
                   PAL['thatch_d'], 2.0)
    # belt rope
    c.rect(cx - 22, 78, cx + 22, 83, hexc('c49a5a'))
    # head (burlap)
    c.circle(cx, 140, 20, hexc('e3c48c'))
    c.pieslice(cx, 140, 20, 20, 280, 420, hexc('c9a86e'))
    c.circle(cx - 7, 143, 3.2, hexc('3a2618'))
    c.circle(cx + 7, 143, 3.2, hexc('3a2618'))
    c.arc(cx, 136, 9, 6, 200, 340, hexc('3a2618'), 1.6)
    for k in range(5):
        x = cx - 8 + k * 4
        y = 136 - 6 * math.sin(math.radians(200 + k * 35)) * -1
        c.line([(x, 131.5), (x, 128)], hexc('3a2618'), 0.9)
    c.circle(cx - 12, 136, 3, hexc('f2a07a', 160))
    c.circle(cx + 12, 136, 3, hexc('f2a07a', 160))
    # straw hat
    c.ellipse(cx, 156, 34, 9, PAL['thatch_d'])
    c.ellipse(cx - 2, 157.5, 31, 6.5, PAL['thatch'])
    c.poly([(cx - 17, 157), (cx + 17, 157), (cx + 13, 180), (cx - 13, 180)], PAL['thatch'])
    c.poly([(cx + 2, 157), (cx + 17, 157), (cx + 13, 180), (cx + 2, 180)], PAL['thatch_d'])
    c.ellipse(cx, 180, 13, 4, shade(PAL['thatch'], 1.1))
    c.rect(cx - 16.5, 159, cx + 16.5, 165, hexc('d9473b'))
    c.rect(cx + 2, 159, cx + 16.5, 165, hexc('b8362c'))
    grass_tufts(c, [(54, 5), (74, 4)], 8)
    return finish(c, 3, shadow=(70, 8, 40, 8, 0.3))


@sprite('deco_well', 128, 180)
def deco_well():
    W, H = 128, 180
    c = Canvas(W, H)
    cx = 64
    rx, top_y, ry = 44, 62, 15
    # posts (behind body top)
    for px in (cx - 38, cx + 30):
        c.rect(px, 50, px + 8, 138, PAL['wood'], stroke=EDGE, sw=1.0)
        c.rect(px + 4.5, 50, px + 8, 138, PAL['wood_d'])
    # body: front half-cylinder of stones
    body = c.sub()
    body.rect(cx - rx, 14, cx + rx, top_y, PAL['stone'])
    body.ellipse(cx, 14, rx, ry, PAL['stone'])
    stones = c.sub()
    stone_wall(stones, cx - rx, 0, cx + rx, top_y, seed=81, row_h=11)
    for i in range(12):
        f = i / 12
        stones.rect(cx - rx + 2 * rx * (0.55 + f * 0.45), 0, cx - rx + 2 * rx * (0.55 + (f + 0.09) * 0.45), top_y,
                    hexc('2a1608', int(8 + 50 * f)))
        stones.rect(cx - rx + 2 * rx * (0.12 - f * 0.12), 0, cx - rx + 2 * rx * (0.12 - (f - 0.09) * 0.12), top_y,
                    hexc('2a1608', int(30 * f)))
    stones.mask_to(body)
    c.img.alpha_composite(stones.img)
    # rim
    c.ellipse(cx, top_y, rx + 2, ry + 2, PAL['stone_l'], stroke=EDGE, sw=1.0)
    c.ellipse(cx, top_y - 1, rx - 7, ry - 5, hexc('3a3a44'))
    c.ellipse(cx, top_y - 3, rx - 12, ry - 9, hexc('2b6fa0'))
    c.ellipse(cx - 8, top_y - 2, 8, 2, hexc('6fc0ea'))
    # crank axle
    c.rect(cx - 34, 118, cx + 34, 124, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.rect(cx - 12, 114, cx + 12, 128, hexc('a07848'), stroke=EDGE, sw=1.0)
    for k in range(4):
        c.line([(cx - 12 + k * 7, 114), (cx - 12 + k * 7 + 3, 128)], hexc('c9a06a'), 1.0)
    c.line([(cx + 38, 121), (cx + 46, 121), (cx + 46, 110)], PAL['wood_d'], 3)
    # rope + bucket
    c.line([(cx + 4, 114), (cx + 4, 92)], hexc('c9a06a'), 1.6)
    c.poly([(cx - 7, 76), (cx + 15, 76), (cx + 13, 94), (cx - 5, 94)], PAL['wood'], stroke=EDGE, sw=1.0)
    c.poly([(cx + 5, 76), (cx + 15, 76), (cx + 13, 94), (cx + 5, 94)], PAL['wood_d'])
    c.rect(cx - 6, 80, cx + 14, 82.5, hexc('7a7570'))
    c.ellipse(cx + 4, 94, 9, 2.8, hexc('4a8fc8'), stroke=EDGE, sw=0.9)
    c.arc(cx + 4, 94, 10, 9, 0, 180, hexc('6e6a66'), 1.2)
    # roof
    gable_roof(c, cx, 54, 134, 20, 18, 'planks', hexc('c4622a'), hexc('a24d20'), seed=82)
    grass_tufts(c, [(20, 8), (110, 9)], 8)
    return finish(c, 3, shadow=(70, 10, 52, 10, 0.3))
