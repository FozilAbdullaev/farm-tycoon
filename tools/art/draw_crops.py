"""Crop overlays (256x256, drawn over bld_field at the same position).

Rows are placed on the field's furrow ridges (ROWS_5, y from the bottom), x inside the soil area 20..236.
"""
import math
import random

from artlib import Canvas, PAL, hexc, shade, warm_dark, mix, alpha, finish, sprite, facet_blob, facet_tone

W = H = 256
ROWS_5 = [40, 78, 116, 154, 192]   # ridge centre lines (y from bottom) shared with bld_field
X0, X1 = 34, 222                    # plant column range
OLW = 2.0                           # outline width for crop rows (final px)

G = hexc('5cb83f')
GL = hexc('8ad65a')
GD = hexc('3f8f2f')
GDD = hexc('2f6f26')


def cols(n, jitter=0.0, rng=None, x0=X0, x1=X1):
    out = []
    for i in range(n):
        x = x0 + (x1 - x0) * (i / (n - 1) if n > 1 else 0.5)
        if rng is not None:
            x += rng.uniform(-jitter, jitter)
        out.append(x)
    return out


def bez(p0, p1, p2, t):
    a = (1 - t) ** 2
    b = 2 * (1 - t) * t
    cc = t * t
    return (a * p0[0] + b * p1[0] + cc * p2[0], a * p0[1] + b * p1[1] + cc * p2[1])


def leaf(c, base, tip, width, col_l, col_d, bend=0.25, n=8):
    """Two-tone leaf from base to tip, curved by `bend` (fraction of length, + = bend right)."""
    mx, my = (base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2
    dx, dy = tip[0] - base[0], tip[1] - base[1]
    L = math.hypot(dx, dy) + 1e-6
    nx, ny = dy / L, -dx / L  # right-hand normal
    ctrl = (mx + nx * bend * L, my + ny * bend * L)
    spine = [bez(base, ctrl, tip, i / n) for i in range(n + 1)]
    left, right = [], []
    for i, p in enumerate(spine):
        t = i / n
        if 0 < i < n:
            q = spine[i + 1]
            pr = spine[i - 1]
            tx, ty = q[0] - pr[0], q[1] - pr[1]
            tl = math.hypot(tx, ty) + 1e-6
            px, py = -ty / tl, tx / tl
        else:
            px, py = -ny, nx
            px, py = -dy / L, dx / L
        w = width * math.sin(math.pi * min(1, t * 1.1)) ** 0.8 * 0.5
        left.append((p[0] + px * w, p[1] + py * w))
        right.append((p[0] - px * w, p[1] - py * w))
    c.poly(left + spine[::-1], col_l)
    c.poly(spine + right[::-1], col_d)
    c.line(spine, warm_dark(col_d, 0.85), max(0.6, width * 0.07), round_caps=False)


def soil_shadow(c, x, y, rx, ry=None):
    c.ellipse(x + 2, y - 1, rx, ry or rx * 0.35, hexc('2a1608', 80))


def mound(c, x, y, r):
    c.ellipse(x, y, r, r * 0.45, shade(PAL['soil'], 0.85))
    c.ellipse(x - r * 0.2, y + r * 0.1, r * 0.6, r * 0.25, PAL['soil_l'])


# ------------------------------------------------------------ generic sprouts
def sprout(c, x, y, s, kind, rng):
    soil_shadow(c, x, y, 6 * s / 10 + 3)
    mound(c, x, y, 5 + s * 0.2)
    if kind == 'blades':  # wheat / corn
        for k in range(3):
            a = math.radians(90 + (k - 1) * 22 + rng.uniform(-6, 6))
            l = s * (1.3 if k == 1 else 1.0)
            leaf(c, (x + (k - 1) * 1.2, y), (x + math.cos(a) * l, y + math.sin(a) * l), s * 0.32,
                 GL if k < 2 else G, G if k < 2 else GD, bend=0.12 * (k - 1))
    elif kind == 'round':  # pumpkin cotyledons
        c.line([(x, y), (x, y + s * 0.6)], GD, 1.6)
        for side in (-1, 1):
            cx, cy = x + side * s * 0.5, y + s * 0.75
            c.ellipse(cx, cy, s * 0.5, s * 0.32, GL if side < 0 else G)
            c.ellipse(cx + side * 1, cy - 1.2, s * 0.32, s * 0.15, G if side < 0 else GD)
    else:  # two-leaf sprout (carrot, tomato)
        c.line([(x, y), (x, y + s * 0.6)], GD, 1.5)
        leaf(c, (x, y + s * 0.55), (x - s * 0.75, y + s * 1.05), s * 0.42, GL, G, bend=-0.15)
        leaf(c, (x, y + s * 0.55), (x + s * 0.75, y + s * 1.05), s * 0.42, G, GD, bend=0.15)
        if kind == 'carrot':
            leaf(c, (x, y + s * 0.6), (x + 0.5, y + s * 1.35), s * 0.28, GL, G, bend=0.05)


def rows_render(draw_plant, rows=ROWS_5, ncols=5, seed=0, jitter=3.0, outline=OLW, x0=X0, x1=X1, stagger=0.0):
    c = Canvas(W, H)
    rng = random.Random(seed)
    for ri, ry in enumerate(reversed(rows)):
        row = c.sub()
        off = stagger if ri % 2 else 0.0
        xs = cols(ncols, jitter, rng, x0 + off, x1 + off)
        for x in xs:
            draw_plant(row, x, ry + rng.uniform(-1.5, 1.5), rng)
        c.outlined(row, outline)
    return finish(c, 0)


# ============================================================ wheat
def wheat_blade_clump(c, x, y, h, rng, col_l=GL, col=G, col_d=GD):
    soil_shadow(c, x, y, 10)
    n = 6
    for k in range(n):
        t = (k - (n - 1) / 2) / ((n - 1) / 2)
        a = math.radians(90 + t * 28 + rng.uniform(-6, 6))
        l = h * (1 - abs(t) * 0.25) * rng.uniform(0.85, 1.05)
        cl = col_l if t < 0 else (col if t < 0.5 else col_d)
        cd = col if t < 0 else col_d
        leaf(c, (x + t * 4, y), (x + math.cos(a) * l + t * 3, y + math.sin(a) * l), 4.2, cl, cd, bend=t * 0.22)


def wheat_ripe_clump(c, x, y, h, rng):
    soil_shadow(c, x, y, 11)
    gold, gold_d, gold_l = PAL['thatch'], PAL['thatch_d'], hexc('fbe08a')
    stalk = hexc('d6a63a')
    n = 5
    heads = []
    for k in range(n):
        t = (k - (n - 1) / 2) / ((n - 1) / 2)
        a = math.radians(90 + t * 20 + rng.uniform(-5, 5))
        l = h * (1 - abs(t) * 0.18) * rng.uniform(0.88, 1.04)
        top = (x + t * 4 + math.cos(a) * l, y + math.sin(a) * l)
        c.line([(x + t * 3, y), top], stalk if t < 0.3 else warm_dark(stalk, 0.82), 1.6)
        heads.append((top, a, t))
    # leaves (golden-green)
    leaf(c, (x, y), (x - 13, y + h * 0.45), 4.5, hexc('d9c25a'), hexc('b9a03e'), bend=-0.2)
    leaf(c, (x, y), (x + 14, y + h * 0.4), 4.5, hexc('c7ad45'), hexc('a88f35'), bend=0.2)
    for top, a, t in sorted(heads, key=lambda q: -q[0][1]):
        # ear: stack of kernels along the stalk direction
        ca, sa = math.cos(a), math.sin(a)
        for j in range(5):
            px = top[0] - ca * j * 3.0
            py = top[1] - sa * j * 3.0
            for side in (-1, 1):
                kx = px + side * 2.0 * sa
                ky = py - side * 2.0 * ca
                c.ellipse(kx, ky, 2.3, 2.9, gold_l if side < 0 else gold)
        c.line([(top[0] + ca * 2, top[1] + sa * 2), (top[0] + ca * 9, top[1] + sa * 10)], gold_d, 0.7)
        c.line([(top[0] + ca * 1 - 1.5, top[1] + sa * 2), (top[0] + ca * 6 - 4, top[1] + sa * 9)], gold_d, 0.6)


@sprite('crop_wheat_1', 256, 256)
def crop_wheat_1():
    return rows_render(lambda c, x, y, r: sprout(c, x, y, 9, 'blades', r), ncols=7, seed=1, jitter=2)


def wheat_row(c, ry, rng, ripe):
    """A dense band of stalks along one furrow (reads as a wheat field when rows stack)."""
    c.rrect(X0 - 10, ry - 4, X1 + 10, ry + 3, 3, hexc('2a1608', 70))
    stalks = []
    layers = ((24, 1.0, 0.0), (21, 0.8, 4.5)) if ripe else ((17, 1.0, 0.0),)
    for n, hf, xo in layers:
        for i in range(n):
            x = X0 - 8 + xo + (X1 - X0 + 16 - xo) * i / (n - 1) + rng.uniform(-2.5, 2.5)
            h = (34 if ripe else 26) * hf * rng.uniform(0.86, 1.06)
            lean = rng.uniform(-0.3, 0.3) if ripe else rng.uniform(-0.18, 0.18)
            stalks.append((x, h, lean))
    if ripe:
        gold, gold_d, gold_l = hexc('e8b032'), hexc('b8801c'), hexc('f8d460')
        stalk_c = hexc('d6a63a')
        # golden body of the row (lush, no gaps)
        pts = [(X0 - 6, ry + 2)] + [(x + lean * h * 0.5, ry + h * (0.5 if i % 2 else 0.62)) for i, (x, h, lean) in enumerate(stalks)] + [(X1 + 6, ry + 2)]
        c.poly(pts, hexc('d9ac3e'))
        # base leaves mass
        for x, h, lean in stalks:
            leaf(c, (x, ry), (x - 8, ry + h * 0.45), 4.2, hexc('e2c35a'), hexc('c4a23e'), bend=-0.2)
            leaf(c, (x, ry), (x + 8, ry + h * 0.4), 4.2, hexc('cfae48'), hexc('b08f34'), bend=0.2)
        for x, h, lean in stalks:
            tx, ty = x + lean * h, ry + h
            c.line([(x, ry), (tx, ty - 6)], stalk_c, 1.5)
        for x, h, lean in stalks:
            tx, ty = x + lean * h, ry + h
            ang = math.atan2(h, lean * h)
            ca, sa = math.cos(ang), math.sin(ang)
            for j in range(5):
                px, py = tx - ca * j * 2.6, ty - sa * j * 2.6
                k = 0.7 + 0.3 * min(1, j / 2)
                for side in (-1, 1):
                    c.ellipse(px + side * 1.8 * k * sa, py - side * 1.8 * k * ca, 2.0 * k, 2.4, gold_l if side < 0 else gold)
            c.ellipse(tx - ca * 5 + 0.6, ty - sa * 5, 0.9, 5, gold_d)
            # awns
            c.line([(tx, ty), (tx + ca * 7 - 1.5, ty + sa * 8)], gold_d, 0.6)
            c.line([(tx, ty), (tx + ca * 7 + 1.5, ty + sa * 8)], gold_d, 0.6)
    else:
        for x, h, lean in stalks:
            for k in range(3):
                t = k - 1
                leaf(c, (x + t * 1.5, ry), (x + lean * h + t * 6, ry + h * (1 - abs(t) * 0.25)), 3.6,
                     GL if t < 0 else (G if t == 0 else GD), G if t < 0 else GD, bend=t * 0.18)


def wheat_render(ripe, seed):
    c = Canvas(W, H)
    rng = random.Random(seed)
    for ry in reversed(ROWS_5):
        row = c.sub()
        wheat_row(row, ry, rng, ripe)
        c.outlined(row, 1.8)
    return finish(c, 0)


@sprite('crop_wheat_2', 256, 256)
def crop_wheat_2():
    return wheat_render(False, 2)


@sprite('crop_wheat_3', 256, 256)
def crop_wheat_3():
    return wheat_render(True, 3)


# ============================================================ carrot
def carrot_top(c, x, y, h, rng, ripe=False):
    soil_shadow(c, x, y, 10)
    if ripe:
        orange, od = hexc('f08a24'), hexc('c9621a')
        mound(c, x, y - 1, 9)
        c.poly([(x - 5.5, y + 4), (x + 5.5, y + 4), (x + 4, y - 1.5), (x, y - 3.5), (x - 4, y - 1.5)], orange)
        c.poly([(x + 1, y + 4), (x + 5.5, y + 4), (x + 4, y - 1.5), (x, y - 3.5)], od)
        c.ellipse(x, y + 4, 5.5, 1.8, hexc('ffb060'))
        c.line([(x - 3, y + 1), (x - 1, y + 0.5)], od, 0.7)
    n = 5
    for k in range(n):
        t = (k - (n - 1) / 2) / ((n - 1) / 2)
        a = math.radians(90 + t * 38 + rng.uniform(-6, 6))
        l = h * (1 - abs(t) * 0.2) * rng.uniform(0.85, 1.05)
        bx, by = x + t * 2, y + (4 if ripe else 1)
        tx, ty = bx + math.cos(a) * l, by + math.sin(a) * l
        c.line([(bx, by), (tx, ty)], GD, 1.4)
        # feathery leaflets
        for j in range(1, 5):
            f = j / 4.6
            px, py = bx + (tx - bx) * f, by + (ty - by) * f
            for side in (-1, 1):
                ang = a + side * 0.9
                ll = 5.5 * (1.1 - f * 0.5)
                col = (GL if side < 0 else G) if t <= 0 else (G if side < 0 else GD)
                leaf(c, (px, py), (px + math.cos(ang) * ll, py + math.sin(ang) * ll), 3.6, col, warm_dark(col, 0.85),
                     bend=0.0, n=4)
        c.ellipse(tx, ty, 3.2, 2.4, GL if t <= 0 else G)


@sprite('crop_carrot_1', 256, 256)
def crop_carrot_1():
    return rows_render(lambda c, x, y, r: sprout(c, x, y, 8, 'carrot', r), ncols=6, seed=4)


@sprite('crop_carrot_2', 256, 256)
def crop_carrot_2():
    return rows_render(lambda c, x, y, r: carrot_top(c, x, y, 20, r), ncols=6, seed=5)


@sprite('crop_carrot_3', 256, 256)
def crop_carrot_3():
    return rows_render(lambda c, x, y, r: carrot_top(c, x, y, 26, r, ripe=True), ncols=6, seed=6)


# ============================================================ corn
def corn_plant(c, x, y, h, rng, ripe=False):
    soil_shadow(c, x, y, 9)
    stalk_l, stalk_d = hexc('7cc34a'), hexc('4f9a33')
    c.poly([(x - 2.6, y), (x + 2.6, y), (x + 1.6, y + h), (x - 1.6, y + h)], stalk_d)
    c.poly([(x - 2.6, y), (x, y), (x, y + h), (x - 1.6, y + h)], stalk_l)
    for j in range(1, 4):
        c.line([(x - 2.4, y + h * j / 4), (x + 2.4, y + h * j / 4)], GDD, 0.8)
    # leaves alternating
    for j, f in enumerate((0.18, 0.38, 0.58, 0.78)):
        side = -1 if j % 2 == 0 else 1
        by = y + h * f
        l = h * (0.5 - f * 0.15)
        tip = (x + side * l, by + l * 0.25 - (4 if f > 0.5 else 0))
        leaf(c, (x, by), tip, 6.0, GL if side < 0 else G, G if side < 0 else GD, bend=side * 0.25)
    if ripe:
        # cob on the right
        cx, cy = x + 5, y + h * 0.48
        c.poly([(cx - 3, cy - 7), (cx + 5, cy - 7), (cx + 9, cy + 12), (cx + 2, cy + 18), (cx - 4, cy + 6)],
               hexc('6fbf45'))
        for k in range(5):
            for side in (0, 1):
                kx = cx + 2 + side * 3.2 + k * 0.9
                ky = cy - 2 + k * 3.4
                c.ellipse(kx, ky, 1.9, 1.8, hexc('ffd84a') if side == 0 else hexc('f2b52e'))
        leaf(c, (cx - 2, cy - 7), (cx - 4, cy + 12), 5, hexc('8ad65a'), hexc('5cb83f'), bend=-0.1)
        leaf(c, (cx + 5, cy - 7), (cx + 11, cy + 9), 4.5, hexc('5cb83f'), hexc('3f8f2f'), bend=0.1)
    # top tassel / leaves
    if ripe:
        for k in range(5):
            a = math.radians(90 + (k - 2) * 24)
            c.line([(x, y + h), (x + math.cos(a) * 9, y + h + math.sin(a) * 9)], hexc('e0b24a'), 1.4)
            c.circle(x + math.cos(a) * 9, y + h + math.sin(a) * 9, 1.3, hexc('f2c94c'))
    else:
        leaf(c, (x, y + h - 2), (x - 5, y + h + 10), 5, GL, G, bend=-0.1)
        leaf(c, (x, y + h - 2), (x + 6, y + h + 8), 5, G, GD, bend=0.1)


@sprite('crop_corn_1', 256, 256)
def crop_corn_1():
    return rows_render(lambda c, x, y, r: sprout(c, x, y, 12, 'blades', r), ncols=5, seed=7)


@sprite('crop_corn_2', 256, 256)
def crop_corn_2():
    return rows_render(lambda c, x, y, r: corn_plant(c, x, y, 40, r), ncols=5, seed=8, stagger=8, x1=X1 - 8)


@sprite('crop_corn_3', 256, 256)
def crop_corn_3():
    return rows_render(lambda c, x, y, r: corn_plant(c, x, y, 50, r, ripe=True), ncols=5, seed=9, stagger=8,
                       x1=X1 - 8)


# ============================================================ tomato
def tomato_plant(c, x, y, h, rng, fruit=None):
    soil_shadow(c, x, y, 13)
    # stake
    c.poly([(x + 5, y - 2), (x + 8, y - 2), (x + 8, y + h + 2), (x + 5, y + h + 4)], PAL['wood'])
    c.poly([(x + 6.5, y - 2), (x + 8, y - 2), (x + 8, y + h + 2), (x + 6.5, y + h + 3)], PAL['wood_d'])
    seed = rng.randint(0, 9999)
    facet_blob(c, x - 6, y + h * 0.42, 10, 11, G, n=7, seed=seed, rings=1, contrast=0.8)
    facet_blob(c, x + 6, y + h * 0.4, 10, 10, G, n=7, seed=seed + 1, rings=1, contrast=0.8)
    facet_blob(c, x, y + h * 0.72, 11, 10, G, n=7, seed=seed + 2, rings=1, contrast=0.8)
    c.line([(x + 4, y + h * 0.5), (x + 9, y + h * 0.52)], hexc('e8d9a8'), 1.0)
    if fruit:
        col, cold, coll, r = fruit
        spots = [(-7, 0.32), (6, 0.28), (-1, 0.55), (8, 0.62), (-8, 0.7)]
        for (dx, fy) in spots:
            fx, fy2 = x + dx + rng.uniform(-1, 1), y + h * fy
            c.circle(fx, fy2, r, col)
            c.pieslice(fx, fy2, r, r, 250, 360, cold)
            c.pieslice(fx, fy2, r, r, 0, 20, cold)
            c.circle(fx - r * 0.35, fy2 + r * 0.35, r * 0.3, coll)
            c.poly([(fx - 2, fy2 + r - 0.5), (fx, fy2 + r + 2), (fx + 2, fy2 + r - 0.5)], GD)


@sprite('crop_tomato_1', 256, 256)
def crop_tomato_1():
    return rows_render(lambda c, x, y, r: sprout(c, x, y, 10, 'two', r), ncols=5, seed=10)


@sprite('crop_tomato_2', 256, 256)
def crop_tomato_2():
    return rows_render(lambda c, x, y, r: tomato_plant(c, x, y, 34, r, (hexc('8fd05a'), hexc('64a83e'), hexc('c4ec9a'), 3.0)),
                       ncols=5, seed=11)


@sprite('crop_tomato_3', 256, 256)
def crop_tomato_3():
    return rows_render(lambda c, x, y, r: tomato_plant(c, x, y, 38, r, (hexc('e8402f'), hexc('b52a1f'), hexc('ff9c8a'), 4.6)),
                       ncols=5, seed=12)


# ============================================================ pumpkin
PUMPKIN_ROWS = [ROWS_5[0], ROWS_5[2], ROWS_5[4]]


def pumpkin_leaf(c, x, y, r, rng):
    facet_blob(c, x, y, r, r * 0.72, G, n=6, seed=rng.randint(0, 9999), rings=1, contrast=0.9, jitter=0.18)
    c.line([(x, y - r * 0.4), (x - r * 0.4, y + r * 0.3)], GD, 0.8)
    c.line([(x, y - r * 0.4), (x + r * 0.45, y + r * 0.25)], GD, 0.8)


def pumpkin(c, x, y, rw, rh, col, col_d, col_l):
    """Ribbed pumpkin, base at y: outer lobes darker/lighter by side, grooves between lobes."""
    cy = y + rh
    groove = warm_dark(col_d, 0.75)
    c.ellipse(x, cy, rw, rh, col_d)
    lobes = [(-0.58, 0.44, shade(col, 1.1)), (0.58, 0.44, warm_dark(col, 0.8)),
             (-0.27, 0.46, shade(col, 1.05)), (0.27, 0.46, warm_dark(col, 0.9)), (0.0, 0.42, col)]
    for dx, wf, tone in lobes:
        c.ellipse(x + dx * rw, cy, rw * wf, rh * (0.97 - abs(dx) * 0.1), tone)
    for dx in (-0.42, -0.13, 0.13, 0.42):
        xx = x + dx * rw
        pts = [(xx + dx * rw * 0.22 * math.cos(math.pi * (k / 8 - 0.5)), cy + rh * 0.86 * math.sin(math.pi * (k / 8 - 0.5)))
               for k in range(9)]
        c.line(pts, groove, max(0.8, rw * 0.04))
    c.ellipse(x - rw * 0.32, cy + rh * 0.38, rw * 0.14, rh * 0.2, col_l)
    c.poly([(x - 2.5, cy + rh - 2), (x + 2.5, cy + rh - 2), (x + 4.5, cy + rh + 6), (x + 1, cy + rh + 7)], hexc('6b8a2f'))
    c.line([(x + 4, cy + rh + 5), (x + 9, cy + rh + 8)], GD, 1.0)


def pumpkin_plant(c, x, y, rng, stage):
    soil_shadow(c, x, y, 18, 6)
    # vines
    for side in (-1, 1):
        pts = [(x + side * k * 6, y + 2 + math.sin(k * 1.3) * 3) for k in range(5)]
        c.line(pts, GD, 1.6)
    if stage == 2:
        pumpkin_leaf(c, x - 12, y + 12, 11, rng)
        pumpkin_leaf(c, x + 13, y + 10, 10, rng)
        pumpkin_leaf(c, x, y + 22, 11, rng)
        pumpkin(c, x + 4, y - 1, 8, 6, hexc('8cc84a'), hexc('5f9e35'), hexc('c4ec9a'))
        for (fx, fy) in ((x - 20, y + 2), (x + 24, y + 18)):
            for k in range(5):
                a = k * math.tau / 5 + 0.3
                c.ellipse(fx + math.cos(a) * 2.6, fy + math.sin(a) * 2.6, 2.4, 2.4, hexc('ffd23f'))
            c.circle(fx, fy, 1.6, hexc('f29a1f'))
    else:
        pumpkin_leaf(c, x - 18, y + 16, 11, rng)
        pumpkin_leaf(c, x + 18, y + 18, 10, rng)
        pumpkin_leaf(c, x + 2, y + 26, 10, rng)
        pumpkin(c, x, y - 2, 17, 12, PAL['roof'], hexc('c4622a'), hexc('ffc07a'))


@sprite('crop_pumpkin_1', 256, 256)
def crop_pumpkin_1():
    return rows_render(lambda c, x, y, r: sprout(c, x, y, 12, 'round', r), rows=PUMPKIN_ROWS, ncols=3, seed=13,
                       x0=52, x1=204)


@sprite('crop_pumpkin_2', 256, 256)
def crop_pumpkin_2():
    return rows_render(lambda c, x, y, r: pumpkin_plant(c, x, y, r, 2), rows=PUMPKIN_ROWS, ncols=3, seed=14,
                       x0=56, x1=200)


@sprite('crop_pumpkin_3', 256, 256)
def crop_pumpkin_3():
    return rows_render(lambda c, x, y, r: pumpkin_plant(c, x, y, r, 3), rows=PUMPKIN_ROWS, ncols=3, seed=15,
                       x0=58, x1=198)
