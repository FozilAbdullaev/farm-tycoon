"""Worker character frames and ambient animals."""
import math

from artlib import Canvas, PAL, hexc, shade, warm_dark, finish, sprite

SKIN, SKIN_D = PAL['skin'], PAL['skin_d']
DENIM, DENIM_D, DENIM_L = hexc('3f74c9'), hexc('2f5a9e'), hexc('6a98e0')
SHIRT, SHIRT_D = hexc('e2483d'), hexc('b8342b')
BOOT, BOOT_D = hexc('6b4226'), hexc('4a2c18')
HAIR = hexc('7a4a22')


def worker(frame):
    W, H = 96, 128
    c = Canvas(W, H)
    cx = 48
    bob = 0 if frame == 0 else 2
    # legs/boots: (dx, lift, forward)
    if frame == 0:
        legs = [(-7, 0, 0), (7, 0, 0)]
        arms = [(-1, 0), (1, 0)]
    elif frame == 1:
        legs = [(-7, -1, 1), (7, 4, 0)]   # left foot forward (lower), right lifted
        arms = [(-1, 1), (1, -1)]
    else:
        legs = [(-7, 4, 0), (7, -1, 1)]
        arms = [(-1, -1), (1, 1)]
    # back-most first: lifted leg behind
    for dx, lift, fwd in sorted(legs, key=lambda l: -l[1]):
        lx = cx + dx
        by = 4 + lift
        top = 46 + bob
        c.poly([(lx - 6.5, by + 8), (lx + 6.5, by + 8), (lx + 6, top), (lx - 6, top)], DENIM if dx < 0 else DENIM_D)
        c.rect(lx - 6.5, by + 8, lx + 6.5, by + 12, DENIM_D)
        # boot
        bw = 8.5 + fwd
        c.rrect(lx - bw, by, lx + bw, by + 10, 4, BOOT)
        c.rrect(lx - bw, by, lx + bw, by + 3.5, 1.5, BOOT_D)
        c.rrect(lx - bw + 2, by + 6, lx, by + 9, 1.5, shade(BOOT, 1.2))
    y0 = 40 + bob
    # arms behind torso (sleeves), swing via hand offset
    for side, swing in arms:
        sx = cx + side * 18
        hx = cx + side * 25 + (-side * 3 if swing > 0 else 0)
        hy = y0 + 10 + (swing * -3)
        col = SHIRT if side < 0 else SHIRT_D
        c.poly([(sx - 6, y0 + 32), (sx + 6, y0 + 32), (hx + 5.5, hy + 8), (hx - 5.5, hy + 8)], col)
        c.circle(hx, hy + 4, 6, SKIN if side < 0 else SKIN_D)
        c.circle(hx - 1.2 * side, hy + 5, 3, shade(SKIN, 1.1))
    # torso: shirt
    c.rrect(cx - 19, y0, cx + 19, y0 + 36, 10, SHIRT)
    c.rrect(cx + 3, y0, cx + 19, y0 + 36, 9, SHIRT_D)
    c.rect(cx + 3, y0, cx + 9, y0 + 36, SHIRT_D)
    # overalls bib + pants top
    c.rrect(cx - 17, y0 - 4, cx + 17, y0 + 14, 5, DENIM)
    c.rect(cx - 12, y0 + 8, cx + 12, y0 + 28, DENIM)
    c.rect(cx + 2, y0 - 4, cx + 17, y0 + 14, DENIM_D)
    c.rect(cx + 2, y0 + 8, cx + 12, y0 + 28, DENIM_D)
    c.rrect(cx - 6, y0 + 14, cx + 6, y0 + 22, 2, DENIM_D)   # pocket
    c.rrect(cx - 6, y0 + 20, cx + 6, y0 + 22, 1, DENIM_L)
    # straps
    for side in (-1, 1):
        c.poly([(cx + side * 12, y0 + 28), (cx + side * 8, y0 + 28), (cx + side * 10, y0 + 37), (cx + side * 15, y0 + 37)],
               DENIM if side < 0 else DENIM_D)
        c.circle(cx + side * 10, y0 + 26, 2.2, hexc('f2c94c'))
    # head
    hy = 88 + bob
    c.circle(cx, hy, 21, SKIN)
    c.pieslice(cx, hy, 21, 21, 300, 420, SKIN_D)
    c.circle(cx, hy, 21, None)
    for side in (-1, 1):
        c.ellipse(cx + side * 21, hy - 1, 4.5, 6, SKIN if side < 0 else SKIN_D)
    # hair fringe
    c.poly([(cx - 20, hy + 8), (cx - 14, hy + 2), (cx - 8, hy + 7), (cx - 2, hy + 3), (cx + 6, hy + 7), (cx + 13, hy + 2),
            (cx + 20, hy + 8), (cx + 18, hy + 15), (cx - 18, hy + 15)], HAIR)
    # face
    for side in (-1, 1):
        c.ellipse(cx + side * 8, hy - 1, 2.6, 3.6, hexc('3a2618'))
        c.circle(cx + side * 8 - 0.8, hy + 0.6, 0.9, hexc('ffffff'))
        c.ellipse(cx + side * 13, hy - 7, 4, 2.6, hexc('f28a7a', 150))
    c.ellipse(cx, hy - 5, 3, 2.4, SKIN_D)
    c.arc(cx, hy - 8, 6, 4, 200, 340, hexc('3a2618'), 1.5)
    # straw hat
    hb = hy + 12
    c.ellipse(cx, hb, 34, 9.5, PAL['thatch_d'])
    c.ellipse(cx - 1.5, hb + 1.5, 32, 7.5, PAL['thatch'])
    c.poly([(cx - 17, hb + 2), (cx + 17, hb + 2), (cx + 14, hb + 20), (cx - 14, hb + 20)], PAL['thatch'])
    c.poly([(cx + 2, hb + 2), (cx + 17, hb + 2), (cx + 14, hb + 20), (cx + 2, hb + 20)], PAL['thatch_d'])
    c.ellipse(cx, hb + 20, 14, 4.2, shade(PAL['thatch'], 1.12))
    c.rect(cx - 16.4, hb + 3, cx + 16.4, hb + 8, hexc('e2483d'))
    c.rect(cx + 2, hb + 3, cx + 16.4, hb + 8, hexc('b8342b'))
    for k in range(-3, 4):
        c.line([(cx + k * 9, hb - 6), (cx + k * 10, hb + 7)], warm_dark(PAL['thatch_d'], 0.85), 0.7)
    return finish(c, 3, shadow=(cx + 2, 5, 22, 5.5, 0.32))


@sprite('char_worker_idle', 96, 128)
def char_worker_idle():
    return worker(0)


@sprite('char_worker_walk1', 96, 128)
def char_worker_walk1():
    return worker(1)


@sprite('char_worker_walk2', 96, 128)
def char_worker_walk2():
    return worker(2)


@sprite('animal_chicken', 64, 64)
def animal_chicken():
    W, H = 64, 64
    c = Canvas(W, H)
    white, wd, wl = hexc('ffffff'), hexc('d9dde2'), hexc('ffffff')
    # legs
    for lx in (28, 36):
        c.line([(lx, 6), (lx, 16)], hexc('f2a21f'), 2.0)
        c.line([(lx - 4, 5), (lx + 2, 5)], hexc('f2a21f'), 1.8)
    # tail
    c.poly([(42, 22), (56, 42), (58, 30), (50, 20)], wd)
    c.poly([(42, 24), (52, 44), (54, 34)], white)
    # body
    c.ellipse(34, 23, 17, 13, wd)
    c.ellipse(32, 25, 15.5, 11.5, white)
    # wing
    c.ellipse(37, 23, 9, 6.5, hexc('eceff2'))
    c.arc(37, 23, 9, 6.5, 200, 340, wd, 1.2)
    c.line([(32, 21), (42, 20)], wd, 0.8)
    # head
    c.circle(19, 37, 9, white)
    c.pieslice(19, 37, 9, 9, 290, 380, hexc('eef0f3'))
    # comb
    for (x, y, r) in ((15, 46, 3.2), (19, 47.5, 3.6), (23, 46, 3)):
        c.circle(x, y, r, hexc('e8413a'))
    # beak + wattle
    c.poly([(11, 39), (4, 36), (11, 34)], hexc('f6b51f'))
    c.poly([(11, 36.5), (4, 36), (11, 34)], hexc('e09a10'))
    c.ellipse(12, 30.5, 2.4, 3.4, hexc('e8413a'))
    c.circle(16, 39.5, 1.8, hexc('2b1c12'))
    c.circle(15.5, 40.2, 0.6, hexc('ffffff'))
    return finish(c, 2.2, shadow=(34, 5, 18, 4, 0.3))


@sprite('animal_cow', 128, 110)
def animal_cow():
    W, H = 128, 110
    c = Canvas(W, H)
    white, wd = hexc('fbfbf8'), hexc('dcdcd6')
    blk = hexc('2e2a28')
    hoof = hexc('4a3a30')
    # far legs (darker)
    for lx in (46, 94):
        c.rrect(lx - 5, 10, lx + 5, 46, 3, wd)
        c.rrect(lx - 5, 8, lx + 5, 16, 2, warm_dark(hoof, 0.8))
    # tail
    c.line([(108, 70), (114, 56), (113, 36)], wd, 2.2)
    c.ellipse(113, 33, 3.5, 5, blk)
    # body
    body = c.sub()
    body.rrect(30, 34, 110, 80, 20, white)
    sp = c.sub()
    sp.rrect(30, 34, 110, 80, 20, white)
    sp.rect(30, 34, 110, 46, wd)
    sp.ellipse(86, 66, 16, 12, blk)
    sp.ellipse(56, 48, 13, 10, blk)
    sp.ellipse(104, 48, 8, 10, blk)
    sp.ellipse(48, 76, 9, 6, blk)
    sp.ellipse(70, 80, 18, 4, hexc('ffffff'))
    sp.mask_to(body)
    c.img.alpha_composite(sp.img)
    # udder
    c.ellipse(90, 34, 9, 6, hexc('f5a7b0'))
    for tx in (85, 90, 95):
        c.rect(tx - 1.2, 26, tx + 1.2, 31, hexc('e88994'))
    # near legs
    for lx in (38, 86):
        c.rrect(lx - 6, 8, lx + 6, 46, 3, white)
        c.rrect(lx + 1, 8, lx + 6, 46, 3, wd)
        c.rrect(lx - 6, 6, lx + 6, 14, 2, hoof)
    # head
    c.ellipse(24, 74, 15, 16, white)
    c.pieslice(24, 74, 15, 16, 280, 400, wd)
    c.ellipse(28, 84, 7, 6, blk)
    # horns
    c.poly([(17, 88), (12, 98), (21, 90)], hexc('f3e6c6'))
    c.poly([(29, 89), (34, 98), (32, 88)], hexc('e0cfa4'))
    # ears
    c.ellipse(8, 84, 7, 3.5, white)
    c.ellipse(8, 84, 4.5, 2, hexc('f5a7b0'))
    c.ellipse(39, 86, 6, 3, wd)
    # snout
    c.ellipse(17, 62, 12, 9, hexc('f5b3ba'))
    c.ellipse(17, 60, 10, 6, hexc('ee9ea7'))
    c.ellipse(12, 63, 2, 2.6, hexc('a5555f'))
    c.ellipse(21, 63, 2, 2.6, hexc('a5555f'))
    # eyes
    c.ellipse(17, 76, 2.4, 3, hexc('2b1c12'))
    c.circle(16.3, 77, 0.8, hexc('ffffff'))
    c.ellipse(29, 77, 2.2, 2.8, hexc('2b1c12'))
    # bell
    c.rect(34, 58, 44, 62, hexc('d9473b'))
    c.poly([(36, 58), (42, 58), (44, 50), (34, 50)], hexc('f2c94c'))
    return finish(c, 2.6, shadow=(70, 8, 46, 7, 0.3))
