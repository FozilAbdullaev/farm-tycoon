"""Buildings (3/4 top-down view, bottom-center pivot)."""
import math
import random

from artlib import (Canvas, PAL, hexc, shade, warm_dark, mix, alpha, finish, sprite, facet_blob)

OL = hexc('3a2618')
EDGE = hexc('3a2618', 210)   # internal edge lines
EW = 1.3                     # internal edge width (final px)


# ============================================================ generic helpers
def clipped(c, face, draw_fn):
    tex = c.sub()
    draw_fn(tex)
    m = c.sub()
    m.poly(face, (255, 255, 255, 255))
    tex.mask_to(m)
    c.img.alpha_composite(tex.img)


def norm(v):
    l = math.hypot(v[0], v[1]) + 1e-9
    return (v[0] / l, v[1] / l)


def courses(t, face, d, n, spacing, col, w, amp=0.0, period=12.0, alt=True, jitter=0.0, seed=0, start=0.0):
    """Parallel (optionally scalloped) lines across `face`, direction d, stacked along n."""
    rng = random.Random(seed)
    d = norm(d)
    n = norm(n)
    xs = [p[0] for p in face]
    ys = [p[1] for p in face]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    L = (max(xs) - min(xs)) + (max(ys) - min(ys))
    k0 = int(-L / spacing) - 1
    for k in range(k0, -k0 + 1):
        off = k * spacing + start
        ph = (period / 2 if (alt and k % 2) else 0) + rng.uniform(-jitter, jitter) * period
        pts = []
        steps = int(2 * L / 2.0)
        for i in range(steps + 1):
            s = -L + i * 2.0
            bump = -amp * abs(math.sin(math.pi * (s + ph) / period)) if amp else 0
            ox = cx + n[0] * (off + bump) + d[0] * s
            oy = cy + n[1] * (off + bump) + d[1] * s
            pts.append((ox, oy))
        t.line(pts, col, w, round_caps=False)


def strands(t, face, d, count, length, col, w, seed=0):
    rng = random.Random(seed)
    d = norm(d)
    xs = [p[0] for p in face]
    ys = [p[1] for p in face]
    for _ in range(count):
        x = rng.uniform(min(xs), max(xs))
        y = rng.uniform(min(ys), max(ys))
        l = length * rng.uniform(0.6, 1.2)
        t.line([(x, y), (x + d[0] * l, y + d[1] * l)], col, w)


def thatch_face(t, face, course_dir, up_dir, base, seed, spacing=15):
    """Fluffy straw: irregular layered courses + lots of straw strands running down-slope."""
    rng = random.Random(seed)
    d = norm(course_dir)
    n = norm(up_dir)
    xs = [p[0] for p in face]
    ys = [p[1] for p in face]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    L = (max(xs) - min(xs)) + (max(ys) - min(ys))
    dark = warm_dark(base, 0.74)
    light = shade(base, 1.25)
    # strands first (down-slope = -n)
    for _ in range(int(L * L / 60)):
        x = rng.uniform(min(xs), max(xs))
        y = rng.uniform(min(ys), max(ys))
        l = rng.uniform(4, 9)
        col = rng.choice([warm_dark(base, 0.86), warm_dark(base, 0.9), shade(base, 1.12)])
        t.line([(x, y), (x - n[0] * l + d[0] * rng.uniform(-1, 1), y - n[1] * l + d[1] * rng.uniform(-1, 1))],
               col, 0.8)
    k0 = int(-L / spacing) - 1
    for k in range(k0, -k0 + 1):
        off = k * spacing
        ph = rng.uniform(0, 10)
        pts_d, pts_l = [], []
        s = -L
        while s <= L:
            # irregular scallops: varying period and depth
            per = 11 + 3 * math.sin(s * 0.21 + k)
            amp = 4.0 * (0.65 + 0.45 * math.sin(s * 0.13 + k * 1.7 + ph))
            bump = -amp * abs(math.sin(math.pi * (s + ph) / per))
            pts_d.append((cx + n[0] * (off + bump) + d[0] * s, cy + n[1] * (off + bump) + d[1] * s))
            pts_l.append((cx + n[0] * (off + bump + 2.4) + d[0] * s, cy + n[1] * (off + bump + 2.4) + d[1] * s))
            s += 1.5
        # soft shadow band beneath each course edge
        band = pts_d + [(p[0] - n[0] * 4, p[1] - n[1] * 4) for p in pts_d[::-1]]
        t.poly(band, alpha(dark, 70))
        t.line(pts_d, dark, 1.8, round_caps=False)
        t.line(pts_l, light, 1.0, round_caps=False)


def puffy_edge(c, pts, r, col_top, col_bot, step=None, seed=0, closed=False):
    """Chain of overlapping blobs along a polyline: a thick, rounded thatch edge."""
    rng = random.Random(seed)
    step = step or r * 1.05
    centers = []
    segs = list(zip(pts[:-1], pts[1:]))
    for p0, p1 in segs:
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n = max(1, int(L / step))
        for i in range(n):
            t = i / n
            centers.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    centers.append(pts[-1])
    for (x, y) in centers:
        rr = r * rng.uniform(0.92, 1.08)
        c.circle(x + 0.8, y - 1.6, rr, col_bot)
    for (x, y) in centers:
        rr = r * rng.uniform(0.92, 1.08)
        c.ellipse(x - 0.6, y + 0.6, rr * 0.86, rr * 0.8, col_top)
    for (x, y) in centers:
        c.line([(x - r * 0.3, y - r * 0.2), (x - r * 0.15, y - r * 0.85)], warm_dark(col_bot, 0.85), 0.8)
        c.line([(x + r * 0.25, y - r * 0.1), (x + r * 0.35, y - r * 0.8)], warm_dark(col_bot, 0.85), 0.8)


def wall_shading(c, x0, y0, x1, y1, top_shadow=14, ao=8):
    """Eave shadow band at top + ground AO at the bottom + slight right-side darkening."""
    for i in range(int(top_shadow)):
        a = int(70 * (1 - i / top_shadow) ** 1.6)
        c.rect(x0, y1 - i - 1, x1, y1 - i, hexc('3a2010', a))
    for i in range(int(ao)):
        a = int(55 * (1 - i / ao) ** 1.5)
        c.rect(x0, y0 + i, x1, y0 + i + 1, hexc('3a2010', a))
    w = x1 - x0
    for i in range(10):
        c.rect(x0 + w * (0.62 + i * 0.038), y0, x0 + w * (0.62 + (i + 1) * 0.038), y1, hexc('3a2010', 3 + i * 2))


def plank_wall(c, x0, y0, x1, y1, base, spacing=11, vertical=False, seed=1):
    rng = random.Random(seed)
    c.rect(x0, y0, x1, y1, base)
    if vertical:
        x = x0
        while x < x1:
            w = min(spacing, x1 - x)
            c.rect(x, y0, x + w, y1, shade(base, rng.uniform(0.93, 1.06)))
            c.line([(x, y0), (x, y1)], warm_dark(base, 0.62), 1.0, round_caps=False)
            x += spacing
    else:
        y = y0
        while y < y1:
            h = min(spacing, y1 - y)
            c.rect(x0, y, x1, y + h, shade(base, rng.uniform(0.93, 1.06)))
            c.line([(x0, y + h), (x1, y + h)], warm_dark(base, 0.62), 1.0, round_caps=False)
            c.line([(x0, y + h - 1.4), (x1, y + h - 1.4)], shade(base, 1.12), 0.6, round_caps=False)
            # a few board joints
            for _ in range(2):
                jx = rng.uniform(x0 + 8, x1 - 8)
                c.line([(jx, y), (jx, y + h)], warm_dark(base, 0.7), 0.8, round_caps=False)
            y += spacing


def stone_wall(c, x0, y0, x1, y1, base=None, seed=3, row_h=10):
    base = base or PAL['stone']
    rng = random.Random(seed)
    c.rect(x0, y0, x1, y1, warm_dark(base, 0.62))
    y = y0
    r = 0
    while y < y1 - 1:
        h = min(row_h, y1 - y)
        x = x0 - (rng.uniform(0, 8) if r % 2 else 0)
        while x < x1:
            w = rng.uniform(12, 20)
            xa, xb = max(x0, x + 0.8), min(x1, x + w - 0.8)
            if xb - xa > 2:
                col = shade(base, rng.uniform(0.9, 1.1))
                c.rrect(xa, y + 0.8, xb, y + h - 0.8, 3, col)
                c.rrect(xa + 1, y + h * 0.5, xb - 1, y + h - 1.2, 2.5, shade(col, 1.12))
            x += w
        y += h
        r += 1


def timber_frame(c, x0, y0, x1, y1, col=None, w=5):
    col = col or PAL['wood_d']
    c.rect(x0, y0, x0 + w, y1, col)
    c.rect(x1 - w, y0, x1, y1, col)
    c.rect(x0, y1 - w, x1, y1, col)


def window(c, cx, cy, w, h, frame=None, shutters=None, box=False, arch=False, panes=True, seed=0):
    frame = frame or PAL['wood_d']
    fw = 3.2
    if shutters:
        sw = w * 0.42
        for sx in (cx - w / 2 - fw - sw, cx + w / 2 + fw):
            c.rect(sx, cy - h / 2, sx + sw, cy + h / 2, shutters, stroke=EDGE, sw=1.0)
            c.line([(sx + sw / 2, cy - h / 2 + 2), (sx + sw / 2, cy + h / 2 - 2)], warm_dark(shutters, 0.75), 0.9)
            c.line([(sx + 1.5, cy - h / 2 + 3), (sx + sw - 1.5, cy + h / 2 - 3)], warm_dark(shutters, 0.8), 0.9)
    if arch:
        c.rect(cx - w / 2 - fw, cy - h / 2 - fw, cx + w / 2 + fw, cy + h / 2 - w / 2, frame, stroke=EDGE, sw=1.0)
        c.ellipse(cx, cy + h / 2 - w / 2, w / 2 + fw, w / 2 + fw, frame, stroke=EDGE, sw=1.0)
        c.rect(cx - w / 2 - fw + 1, cy + h / 2 - w / 2 - 2, cx + w / 2 + fw - 1, cy + h / 2 - w / 2 + 1, frame)
        gl = c.sub()
        gl.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2 - w / 2, PAL['glass'])
        gl.ellipse(cx, cy + h / 2 - w / 2, w / 2, w / 2, PAL['glass'])
        face = None
    else:
        c.rect(cx - w / 2 - fw, cy - h / 2 - fw, cx + w / 2 + fw, cy + h / 2 + fw, frame, stroke=EDGE, sw=1.0)
        gl = c.sub()
        gl.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, PAL['glass'])
    # glass shading: dark top band + diagonal shine
    sh = c.sub()
    sh.rect(cx - w / 2, cy + h / 2 - h * 0.35, cx + w / 2, cy + h / 2 + w, PAL['glass_d'])
    sh.poly([(cx - w * 0.5, cy - h * 0.1), (cx - w * 0.1, cy + h * 0.4), (cx + w * 0.12, cy + h * 0.4),
             (cx - w * 0.28, cy - h * 0.1)], hexc('d8f2ff'))
    sh.poly([(cx + w * 0.05, cy - h * 0.5), (cx + w * 0.4, cy - h * 0.05), (cx + w * 0.5, cy - h * 0.05),
             (cx + w * 0.5, cy - h * 0.2), (cx + w * 0.2, cy - h * 0.5)], hexc('b8e6fb'))
    sh.mask_to(gl)
    gl.img.alpha_composite(sh.img)
    c.img.alpha_composite(gl.img)
    if panes:
        c.rect(cx - 1.3, cy - h / 2, cx + 1.3, cy + h / 2 + (w / 2 if arch else 0), frame)
        c.rect(cx - w / 2, cy - 1.3, cx + w / 2, cy + 1.3, frame)
    # sill
    c.rect(cx - w / 2 - fw - 2, cy - h / 2 - fw - 3, cx + w / 2 + fw + 2, cy - h / 2 - fw + 0.5,
           PAL['wood_l'], stroke=EDGE, sw=0.9)
    if box:
        rng = random.Random(seed)
        bx0, bx1 = cx - w / 2 - fw, cx + w / 2 + fw
        by1 = cy - h / 2 - fw - 3
        by0 = by1 - 8
        for i in range(9):
            fx = bx0 + 2 + i * (bx1 - bx0 - 4) / 8
            c.circle(fx, by1 + rng.uniform(1, 4), 3.2, PAL['leaf_d'])
        for i in range(7):
            fx = bx0 + 4 + i * (bx1 - bx0 - 8) / 6
            col = rng.choice([hexc('e8475a'), hexc('ffd23f'), hexc('f78fb3'), hexc('ffffff')])
            c.circle(fx, by1 + rng.uniform(3, 7), 2.4, col)
        c.rect(bx0, by0, bx1, by1, PAL['wood'], stroke=EDGE, sw=1.0)
        c.rect(bx0, by1 - 2, bx1, by1, PAL['wood_l'])


def door(c, cx, y0, w, h, col, arch=True, frame=None, knob=True, planks=True, step=True):
    frame = frame or PAL['wood_d']
    fw = 3.5
    if arch:
        c.rect(cx - w / 2 - fw, y0, cx + w / 2 + fw, y0 + h - w / 2, frame, stroke=EDGE, sw=1.0)
        c.ellipse(cx, y0 + h - w / 2, w / 2 + fw, w / 2 + fw, frame, stroke=EDGE, sw=1.0)
        c.rect(cx - w / 2 - fw + 1, y0 + h - w / 2 - 2, cx + w / 2 + fw - 1, y0 + h - w / 2 + 1, frame)
        body = c.sub()
        body.rect(cx - w / 2, y0, cx + w / 2, y0 + h - w / 2, col)
        body.ellipse(cx, y0 + h - w / 2, w / 2, w / 2, col)
    else:
        c.rect(cx - w / 2 - fw, y0, cx + w / 2 + fw, y0 + h + fw, frame, stroke=EDGE, sw=1.0)
        body = c.sub()
        body.rect(cx - w / 2, y0, cx + w / 2, y0 + h, col)
    tex = c.sub()
    if planks:
        n = max(2, int(w / 8))
        for i in range(1, n):
            x = cx - w / 2 + i * w / n
            tex.line([(x, y0), (x, y0 + h + 10)], warm_dark(col, 0.72), 1.0, round_caps=False)
    tex.rect(cx - w / 2, y0 + h * 0.3, cx + w / 2, y0 + h * 0.3 + 3, warm_dark(col, 0.8))
    tex.rect(cx - w / 2, y0 + h * 0.72, cx + w / 2, y0 + h * 0.72 + 3, warm_dark(col, 0.8))
    tex.rect(cx - w / 2, y0 + h - 6, cx + w / 2, y0 + h + w, hexc('2a1608', 60))
    tex.rect(cx + w * 0.25, y0, cx + w / 2, y0 + h + w, hexc('2a1608', 35))
    tex.mask_to(body)
    body.img.alpha_composite(tex.img)
    c.img.alpha_composite(body.img)
    if knob:
        c.circle(cx + w * 0.3, y0 + h * 0.45, 2.4, hexc('f2c94c'), stroke=EDGE, sw=0.8)
    if step:
        c.rrect(cx - w / 2 - 8, y0 - 6, cx + w / 2 + 8, y0 + 1, 2.5, PAL['stone'], stroke=EDGE, sw=1.0)
        c.rect(cx - w / 2 - 7, y0 - 1.5, cx + w / 2 + 7, y0 + 0.5, PAL['stone_l'])


# ------------------------------------------------------------ roofs
def gable_roof(c, cx, half, eave_y, rise, depth, style, base_l, base_r, lip=True, seed=0):
    """Front-gable roof (ridge runs away from the viewer). Returns key points."""
    L = (cx - half, eave_y)
    A = (cx, eave_y + rise)
    R = (cx + half, eave_y)
    Lb, Ab, Rb = (L[0], L[1] + depth), (A[0], A[1] + depth), (R[0], R[1] + depth)
    left = [L, A, Ab, Lb]
    right = [A, R, Rb, Ab]
    c.poly(left, base_l)
    c.poly(right, base_r)
    dl = (A[0] - L[0], A[1] - L[1])
    dr = (R[0] - A[0], R[1] - A[1])
    up = (0, 1)
    if style == 'thatch':
        for face, nd, b, sd in ((left, dl, base_l, 1), (right, (-dr[0], -dr[1]), base_r, 2)):
            clipped(c, face, lambda t, nd=nd, b=b, sd=sd, face=face: thatch_face(t, face, up, nd, b, seed + sd))
    elif style == 'tiles':
        for face, d, b, sd in ((left, dl, base_l, 1), (right, dr, base_r, 2)):
            clipped(c, face, lambda t, d=d, b=b, sd=sd: (
                courses(t, face, d, up, 11, warm_dark(b, 0.72), 1.6, amp=4.0, period=11, seed=seed + sd),
                courses(t, face, d, up, 11, shade(b, 1.2), 1.0, amp=4.0, period=11, seed=seed + sd, start=-2.2)))
    elif style == 'planks':
        for face, d, b, sd in ((left, dl, base_l, 1), (right, dr, base_r, 2)):
            clipped(c, face, lambda t, d=d, b=b, sd=sd: (
                courses(t, face, up, d, 12, warm_dark(b, 0.66), 1.3, seed=seed + sd),))
    # ridge line
    c.line([A, Ab], warm_dark(base_r, 0.7), 1.2)
    if style == 'thatch':
        c.poly(left, None, stroke=EDGE, sw=EW)
        c.poly(right, None, stroke=EDGE, sw=EW)
        # ridge cap: puffy straw bundle along the ridge
        puffy_edge(c, [Ab, (A[0], A[1] + 2)], 7.0, shade(PAL['thatch'], 1.1), warm_dark(PAL['thatch_d'], 0.85), seed=seed + 9)
    if lip and style == 'thatch':
        tl, td = shade(PAL['thatch'], 1.1), PAL['thatch_d']
        # side eaves (running back) then the front rake on top
        puffy_edge(c, [Lb, L], 6.5, shade(base_l, 1.02), warm_dark(base_l, 0.8), seed=seed + 5)
        puffy_edge(c, [Rb, R], 6.5, warm_dark(base_r, 0.95), warm_dark(base_r, 0.72), seed=seed + 6)
        puffy_edge(c, [(L[0] - 2, L[1] - 3), (A[0], A[1] - 2)], 7.5, tl, td, seed=seed + 7)
        puffy_edge(c, [(R[0] + 2, R[1] - 3), (A[0], A[1] - 2)], 7.5, shade(PAL['thatch'], 1.0), td, seed=seed + 8)
        c.circle(A[0], A[1] - 1, 8.5, tl)
        c.circle(A[0] + 1, A[1] - 3, 6, shade(PAL['thatch'], 1.18))
    elif lip:
        lip_w = 6
        if style == 'tiles':
            top_c, bot_c = shade(base_l, 1.08), warm_dark(base_r, 0.75)
        else:
            top_c, bot_c = shade(base_l, 1.05), warm_dark(base_r, 0.72)
        Lx = (L[0] - 3, L[1] - lip_w * 0.9)
        Rx = (R[0] + 3, R[1] - lip_w * 0.9)
        band = [Lx, (L[0] - 3, L[1] + 1), (A[0], A[1] + 2), (R[0] + 3, R[1] + 1), Rx, (A[0], A[1] - lip_w)]
        c.poly(band, bot_c, stroke=EDGE, sw=1.0)
        c.poly([(L[0] - 3, L[1] - 1), (L[0] - 3, L[1] + 1), (A[0], A[1] + 2), (A[0], A[1] - lip_w * 0.45)], top_c)
        c.poly([(A[0], A[1] - lip_w * 0.45), (A[0], A[1] + 2), (R[0] + 3, R[1] + 1), (R[0] + 3, R[1] - 1)],
               shade(bot_c, 1.08))
    if style == 'thatch':
        return dict(L=L, A=A, R=R, Lb=Lb, Ab=Ab, Rb=Rb)
    c.poly(left + [], None, stroke=EDGE, sw=EW)
    c.poly(right, None, stroke=EDGE, sw=EW)
    return dict(L=L, A=A, R=R, Lb=Lb, Ab=Ab, Rb=Rb)


def hip_roof(c, x0, x1, eave_y, ridge_y, depth, inset, style, base, seed=0, lip=True):
    """Hip roof with ridge running left-right. Front face + lit left hip + dark right hip."""
    back_y = eave_y + depth
    FL, FR = (x0, eave_y), (x1, eave_y)
    RL, RR = (x0 + inset, ridge_y), (x1 - inset, ridge_y)
    BL, BR = (x0, back_y), (x1, back_y)
    front = [FL, FR, RR, RL]
    lhip = [FL, RL, BL]
    rhip = [FR, BR, RR]
    cf = base
    cl = shade(base, 1.14)
    cr = warm_dark(base, 0.74)
    c.poly(lhip, cl)
    c.poly(rhip, cr)
    c.poly(front, cf)
    up = (0, 1)
    side = (1, 0)
    if style == 'tiles':
        for face, b, sd in ((front, cf, 1), (lhip, cl, 2), (rhip, cr, 3)):
            clipped(c, face, lambda t, b=b, sd=sd, face=face: (
                courses(t, face, side, up, 12, warm_dark(b, 0.72), 1.7, amp=4.5, period=13, seed=seed + sd),
                courses(t, face, side, up, 12, shade(b, 1.2), 1.0, amp=4.5, period=13, seed=seed + sd, start=-2.4)))
    elif style == 'thatch':
        for face, b, sd in ((front, cf, 1), (lhip, cl, 2), (rhip, cr, 3)):
            clipped(c, face, lambda t, b=b, sd=sd, face=face: thatch_face(t, face, side, up, b, seed + sd))
    elif style == 'shingles':
        for face, b, sd in ((front, cf, 1), (lhip, cl, 2), (rhip, cr, 3)):
            clipped(c, face, lambda t, b=b, sd=sd, face=face: (
                courses(t, face, side, up, 10, warm_dark(b, 0.7), 1.4, seed=seed + sd),))
    # ridge
    c.line([RL, RR], warm_dark(base, 0.6), 2.4)
    if style == 'thatch':
        puffy_edge(c, [RL, RR], 7.0, shade(PAL['thatch'], 1.1), warm_dark(PAL['thatch_d'], 0.85), seed=seed + 9)
    for f in (lhip, rhip, front):
        c.poly(f, None, stroke=EDGE, sw=EW)
    if lip:
        lw = 9 if style == 'thatch' else 7
        if style == 'thatch':
            puffy_edge(c, [BL, FL], 6.5, shade(cl, 1.0), warm_dark(cl, 0.8), seed=seed + 5)
            puffy_edge(c, [BR, FR], 6.5, warm_dark(cr, 0.98), warm_dark(cr, 0.75), seed=seed + 6)
            puffy_edge(c, [(x0 - 2, eave_y - 2), (x1 + 2, eave_y - 2)], 7.5, shade(PAL['thatch'], 1.08),
                       PAL['thatch_d'], seed=seed + 7)
        else:
            c.rect(x0 - 3, eave_y - lw, x1 + 3, eave_y + 1, warm_dark(base, 0.62), stroke=EDGE, sw=1.0)
            c.rect(x0 - 3, eave_y - lw * 0.45, x1 + 3, eave_y + 1, warm_dark(base, 0.85))
    return dict(FL=FL, FR=FR, RL=RL, RR=RR, BL=BL, BR=BR)


def chimney(c, x, y_base, w, h, base=None, brick=False):
    base = base or PAL['stone']
    top = y_base + h
    # side face (darker, right)
    c.poly([(x + w, y_base), (x + w + 6, y_base + 4), (x + w + 6, top + 4), (x + w, top)], warm_dark(base, 0.7),
           stroke=EDGE, sw=1.0)
    face = [(x, y_base), (x + w, y_base), (x + w, top), (x, top)]
    c.poly(face, base, stroke=EDGE, sw=1.0)
    if brick:
        clipped(c, face, lambda t: (
            courses(t, face, (1, 0), (0, 1), 6, warm_dark(base, 0.7), 1.0),))
        for k in range(int(h / 6)):
            yy = y_base + k * 6
            off = 0 if k % 2 else 5
            for xx in range(int(x + off), int(x + w), 10):
                c.line([(xx, yy), (xx, yy + 6)], warm_dark(base, 0.7), 0.8, round_caps=False)
    else:
        rng = random.Random(int(x))
        for k in range(int(h / 9)):
            for j in range(2):
                sx = x + 2 + j * (w - 4) / 2 + (3 if k % 2 else 0)
                c.rrect(sx, y_base + k * 9 + 1.5, min(x + w - 1.5, sx + (w - 6) / 2), y_base + k * 9 + 8, 2,
                        shade(base, rng.uniform(0.9, 1.12)))
    # cap
    c.rect(x - 3, top - 2, x + w + 3, top + 4, warm_dark(base, 0.8), stroke=EDGE, sw=1.0)
    c.poly([(x - 3, top + 4), (x + w + 3, top + 4), (x + w + 9, top + 8), (x + 3, top + 8)], shade(base, 1.1),
           stroke=EDGE, sw=1.0)
    c.poly([(x + 1, top + 5), (x + w + 1, top + 5), (x + w + 5, top + 7.5), (x + 5, top + 7.5)], hexc('2b1c12'))


def crate(c, x, y, s, col=None):
    col = col or PAL['wood_l']
    # top face
    c.poly([(x, y + s), (x + s, y + s), (x + s + s * 0.25, y + s + s * 0.3), (x + s * 0.25, y + s + s * 0.3)],
           shade(col, 1.12), stroke=EDGE, sw=1.0)
    c.poly([(x + s, y), (x + s + s * 0.25, y + s * 0.3), (x + s + s * 0.25, y + s + s * 0.3), (x + s, y + s)],
           warm_dark(col, 0.72), stroke=EDGE, sw=1.0)
    c.rect(x, y, x + s, y + s, col, stroke=EDGE, sw=1.0)
    c.rect(x + 2.5, y + 2.5, x + s - 2.5, y + s - 2.5, None, stroke=warm_dark(col, 0.7), sw=1.0)
    c.line([(x + 3, y + 3), (x + s - 3, y + s - 3)], warm_dark(col, 0.7), 1.6)


def sack(c, x, y, w, h, col=None):
    col = col or hexc('e6d3a8')
    c.poly([(x, y), (x + w, y), (x + w * 1.02, y + h * 0.6), (x + w * 0.78, y + h), (x + w * 0.22, y + h),
            (x - w * 0.02, y + h * 0.6)], col, stroke=EDGE, sw=1.0)
    c.poly([(x + w * 0.55, y), (x + w, y), (x + w * 1.02, y + h * 0.6), (x + w * 0.78, y + h), (x + w * 0.6, y + h * 0.7)],
           warm_dark(col, 0.82))
    c.poly([(x + w * 0.3, y + h), (x + w * 0.7, y + h), (x + w * 0.62, y + h * 1.18), (x + w * 0.38, y + h * 1.18)],
           col, stroke=EDGE, sw=1.0)
    c.line([(x + w * 0.28, y + h * 0.95), (x + w * 0.72, y + h * 0.95)], PAL['wood_d'], 1.4)


def barrel(c, x, y, w, h, col=None):
    col = col or PAL['wood']
    c.rrect(x, y, x + w, y + h, w * 0.25, col, stroke=EDGE, sw=1.0)
    c.rrect(x + w * 0.55, y + 1, x + w - 1, y + h - 1, w * 0.2, warm_dark(col, 0.8))
    c.rrect(x + 2, y + 2, x + w * 0.35, y + h - 2, w * 0.15, shade(col, 1.12))
    for yy in (y + h * 0.22, y + h * 0.75):
        c.rect(x, yy, x + w, yy + 2.6, hexc('6e6a66'))
    c.ellipse(x + w / 2, y + h, w / 2 - 1, w * 0.18, shade(col, 1.1), stroke=EDGE, sw=1.0)


def log_end(c, x, y, r, col=None):
    col = col or PAL['wood']
    c.circle(x, y, r, hexc('e7c08a'), stroke=EDGE, sw=1.0)
    c.circle(x, y, r * 0.66, None, stroke=hexc('c99a5e'), sw=0.9)
    c.circle(x, y, r * 0.33, None, stroke=hexc('c99a5e'), sw=0.9)


def log_pile(c, x, y, r, rows=(3, 2, 1), length=26):
    """Logs seen end-on with a bit of bark length going back (up-right)."""
    for ri, n in enumerate(rows):
        for i in range(n):
            lx = x + i * 2 * r + ri * r
            ly = y + r + ri * r * 1.7
            c.poly([(lx, ly + r), (lx + length * 0.35, ly + r + length * 0.5), (lx + length * 0.35, ly - r + length * 0.5),
                    (lx, ly - r)], PAL['wood_d'], stroke=EDGE, sw=1.0)
            c.poly([(lx, ly + r), (lx + length * 0.35, ly + r + length * 0.5), (lx + length * 0.3, ly + length * 0.5),
                    (lx, ly)], PAL['wood'])
    for ri, n in enumerate(rows):
        for i in range(n):
            log_end(c, x + i * 2 * r + ri * r, y + r + ri * r * 1.7, r)


def hay_bale(c, x, y, w, h):
    top = [(x, y + h), (x + w, y + h), (x + w + w * 0.2, y + h + h * 0.35), (x + w * 0.2, y + h + h * 0.35)]
    c.poly(top, shade(PAL['thatch'], 1.12), stroke=EDGE, sw=1.0)
    c.poly([(x + w, y), (x + w + w * 0.2, y + h * 0.35), (x + w + w * 0.2, y + h + h * 0.35), (x + w, y + h)],
           PAL['thatch_d'], stroke=EDGE, sw=1.0)
    c.rect(x, y, x + w, y + h, PAL['thatch'], stroke=EDGE, sw=1.0)
    rng = random.Random(int(x * 7 + y))
    for _ in range(14):
        sx = rng.uniform(x + 2, x + w - 2)
        sy = rng.uniform(y + 2, y + h - 3)
        c.line([(sx, sy), (sx + rng.uniform(-2, 2), sy + 4)], PAL['thatch_d'], 0.8)
    for fx in (x + w * 0.3, x + w * 0.7):
        c.rect(fx - 1, y, fx + 1, y + h, hexc('a0662f'))
        c.line([(fx, y + h), (fx + w * 0.2, y + h + h * 0.35)], hexc('a0662f'), 2.0)


def foundation(c, x0, x1, y0, h=10):
    c.rect(x0 - 3, y0, x1 + 3, y0 + h, PAL['stone_d'], stroke=EDGE, sw=1.0)
    rng = random.Random(int(x0 + x1))
    x = x0 - 2
    while x < x1 + 2:
        w = rng.uniform(10, 18)
        c.rrect(x + 0.7, y0 + 1, min(x1 + 2, x + w - 0.7), y0 + h - 1, 2.5, shade(PAL['stone'], rng.uniform(0.92, 1.08)))
        x += w


def bshadow(W, rx_frac=0.47, ry=22, dx=10, y=16, op=0.32):
    return (W / 2 + dx, y, W * rx_frac, ry, op)


def grass_tufts(c, pts, s=7):
    rng = random.Random(len(pts))
    for (x, y) in pts:
        for i in range(4):
            t = (i - 1.5) / 1.5
            col = PAL['grass3'] if t > 0 else PAL['leaf']
            c.poly([(x + t * s * 0.5 - 1.2, y), (x + t * s * 0.5 + 1.2, y), (x + t * s * 0.9, y + s * (1 - abs(t) * 0.3))],
                   col, stroke=None)


# ============================================================ buildings
@sprite('bld_field', 256, 256)
def bld_field():
    W, H = 256, 256
    c = Canvas(W, H)
    # soil bed (slightly larger than the soil area so the fence sits on its edge)
    soil = PAL['soil']
    c.rrect(14, 12, 242, 216, 10, warm_dark(soil, 0.82))
    c.rrect(18, 16, 238, 212, 8, soil)
    # furrows: 5 raised ridges (centres match draw_crops.ROWS_5)
    from draw_crops import ROWS_5
    for i, ry in enumerate(reversed(ROWS_5)):
        # trench shadow above (behind) each ridge
        c.rrect(24, ry + 6, 232, ry + 15, 6, warm_dark(soil, 0.7))
        c.rrect(22, ry - 13, 234, ry + 10, 9, PAL['soil_l'])
        c.rrect(22, ry - 13, 234, ry - 2, 8, shade(soil, 0.96))
        c.rrect(26, ry + 1, 230, ry + 8, 4, shade(PAL['soil_l'], 1.08))
        rng = random.Random(i)
        for _ in range(16):
            x = rng.uniform(30, 226)
            y = ry + rng.uniform(-9, 6)
            c.ellipse(x, y, rng.uniform(1.2, 2.4), rng.uniform(0.8, 1.5), warm_dark(soil, rng.choice([0.7, 1.0])))
            if rng.random() < 0.35:
                c.ellipse(x + 1, y + 1, 1.0, 0.7, shade(PAL['soil_l'], 1.18))
    # fence: back rail, side rails, front rail with posts
    wood, wd, wl = PAL['wood'], PAL['wood_d'], PAL['wood_l']

    def post(x, y, h=24, w=8):
        c.rect(x - w / 2, y, x + w / 2, y + h, wood, stroke=EDGE, sw=1.0)
        c.rect(x + w * 0.1, y, x + w / 2, y + h, warm_dark(wood, 0.8))
        c.poly([(x - w / 2, y + h), (x, y + h + 4), (x + w / 2, y + h)], wl, stroke=EDGE, sw=1.0)

    def hrail(x0, x1, y, t=5):
        c.rect(x0, y, x1, y + t, wl, stroke=EDGE, sw=1.0)
        c.rect(x0, y, x1, y + t * 0.4, warm_dark(wood, 0.9))

    # back fence (y ~ 214)
    hrail(8, 248, 224, 5)
    hrail(8, 248, 214, 5)
    for x in (10, 58, 106, 150, 198, 246):
        post(x, 208, 26, 7)
    # side fences: vertical rails drawn as posts columns
    for side_x in (8, 248):
        c.rect(side_x - 3, 20, side_x + 3, 214, wl, stroke=EDGE, sw=1.0)
        c.rect(side_x, 20, side_x + 3, 214, warm_dark(wood, 0.85))
        for y in (40, 90, 140, 190):
            post(side_x, y - 2, 16, 8)
    # front fence (lowest, in front of soil)
    hrail(4, 252, 14, 6)
    hrail(4, 252, 4, 5)
    for x in (8, 54, 100, 156, 202, 248):
        post(x, 0, 26, 9)
    return finish(c, 3, shadow=(W / 2 + 4, 12, W * 0.5, 14, 0.22))


# ------------------------------------------------------------ house
@sprite('bld_house', 256, 300)
def bld_house():
    W, H = 256, 300
    c = Canvas(W, H)
    x0, x1, y0, y1 = 44, 212, 18, 104
    # side props behind walls: firewood stack left
    log_pile(c, 6, 14, 7, rows=(3, 2, 1), length=22)
    foundation(c, x0, x1, y0 - 2, 10)
    wall = PAL['plaster']
    c.rect(x0, y0 + 8, x1, y1, wall, stroke=EDGE, sw=EW)
    wall_shading(c, x0, y0 + 8, x1, y1, 12, 6)
    timber_frame(c, x0, y0 + 8, x1, y1, PAL['wood_d'], 6)
    # gable triangle (wall)
    half_wall = (x1 - x0) / 2
    cx = W / 2
    rise = 62
    half_roof = 104
    gable_h = rise * (half_wall / half_roof)
    c.poly([(x0, y1), (x1, y1), (cx, y1 + gable_h)], shade(wall, 0.97), stroke=EDGE, sw=EW)
    c.poly([(cx + 4, y1), (x1, y1), (cx + 4, y1 + gable_h - 4)], hexc('3a2010', 20))
    c.rect(x0, y1 - 1, x1, y1 + 4, PAL['wood_d'])
    # gable round window
    c.circle(cx, y1 + 24, 11, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.circle(cx, y1 + 24, 7.5, PAL['glass'])
    c.pieslice(cx, y1 + 24, 7.5, 7.5, 20, 160, PAL['glass_d'])
    c.line([(cx - 7.5, y1 + 24), (cx + 7.5, y1 + 24)], PAL['wood_d'], 1.6)
    c.line([(cx, y1 + 16.5), (cx, y1 + 31.5)], PAL['wood_d'], 1.6)
    # roof
    gable_roof(c, cx, half_roof, y1 - 6, rise, 112, 'thatch', PAL['thatch'], PAL['thatch_d'], seed=11)
    # chimney on right slope (toward back)
    chimney(c, 168, 196, 20, 46, PAL['stone'])
    # door + windows
    door(c, cx, y0 + 8, 36, 60, hexc('5f9e44'), arch=True)
    # lantern next to door
    c.rect(cx + 26, y0 + 58, cx + 28, y0 + 66, PAL['wood_d'])
    c.rrect(cx + 23, y0 + 48, cx + 31, y0 + 59, 2, hexc('ffd36b'), stroke=EDGE, sw=0.9)
    window(c, 82, 66, 26, 26, shutters=hexc('5f9e44'), box=True, seed=1)
    window(c, 174, 66, 26, 26, shutters=hexc('5f9e44'), box=True, seed=2)
    # front details
    barrel(c, 218, 18, 22, 28)
    grass_tufts(c, [(40, 12), (236, 14), (100, 10)])
    # path stones
    for (px, py, r) in ((cx - 6, 6, 5), (cx + 7, 3, 4.5)):
        c.ellipse(px, py, r * 1.3, r * 0.7, PAL['stone_l'], stroke=EDGE, sw=0.8)
    return finish(c, 3, shadow=bshadow(W))


# ------------------------------------------------------------ warehouse
@sprite('bld_warehouse', 256, 300)
def bld_warehouse():
    W, H = 256, 300
    c = Canvas(W, H)
    x0, x1, y0, y1 = 30, 226, 16, 124
    foundation(c, x0, x1, y0 - 2, 9)
    plank_wall(c, x0, y0 + 7, x1, y1, PAL['wood'], spacing=12, seed=5)
    c.rect(x0, y0 + 7, x1, y1, None, stroke=EDGE, sw=EW)
    wall_shading(c, x0, y0 + 7, x1, y1, 14, 6)
    # corner posts
    for px in (x0, x1 - 9):
        c.rect(px, y0 + 7, px + 9, y1, PAL['wood_d'], stroke=EDGE, sw=1.0)
        c.rect(px + 1.5, y0 + 7, px + 4, y1, shade(PAL['wood_d'], 1.15))
    roof = hip_roof(c, x0 - 14, x1 + 14, y1 - 4, 272, 104, 54, 'tiles', PAL['roof'], seed=21)
    # roof dormer / vent
    vx, vy = W / 2, 196
    c.poly([(vx - 22, vy), (vx + 22, vy), (vx + 22, vy + 26), (vx, vy + 40), (vx - 22, vy + 26)], PAL['wood'],
           stroke=EDGE, sw=1.0)
    for i in range(4):
        c.rect(vx - 14, vy + 5 + i * 6, vx + 14, vy + 8 + i * 6, PAL['wood_d'])
    c.poly([(vx - 28, vy + 24), (vx, vy + 44), (vx + 28, vy + 24), (vx + 28, vy + 30), (vx, vy + 50), (vx - 28, vy + 30)],
           PAL['roof_d'], stroke=EDGE, sw=1.0)
    c.poly([(vx - 28, vy + 30), (vx, vy + 50), (vx, vy + 44), (vx - 28, vy + 24)], PAL['roof_l'])
    # big double door
    dx0, dx1, dy0, dy1 = W / 2 - 40, W / 2 + 40, y0 + 7, y0 + 92
    c.rect(dx0 - 5, dy0, dx1 + 5, dy1 + 5, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.rect(dx0, dy0, dx1, dy1, hexc('4a2a12'))
    for (a, b) in ((dx0, W / 2 - 1), (W / 2 + 1, dx1)):
        dc = hexc('c97a3a')
        c.rect(a, dy0, b, dy1, dc, stroke=EDGE, sw=1.0)
        for i in range(1, 4):
            xx = a + (b - a) * i / 4
            c.line([(xx, dy0), (xx, dy1)], warm_dark(dc, 0.72), 1.0, round_caps=False)
        c.rect(a + 3, dy0 + 3, b - 3, dy1 - 3, None, stroke=hexc('8a4f22'), sw=3.5)
        c.line([(a + 4, dy0 + 4), (b - 4, dy1 - 4)], hexc('8a4f22'), 4)
        c.line([(a + 4, dy1 - 4), (b - 4, dy0 + 4)], hexc('8a4f22'), 4)
    c.rect(dx0, dy1 - 10, dx1, dy1, hexc('2a1608', 60))
    c.rect(W / 2 - 1, dy0, W / 2 + 1, dy1, hexc('2a1608'))
    # small windows
    window(c, 56, 84, 18, 18, panes=True)
    window(c, 200, 84, 18, 18, panes=True)
    # crates & sacks
    crate(c, 2, 8, 26)
    crate(c, 8, 34, 18, hexc('d8a35f'))
    sack(c, 222, 6, 22, 26)
    sack(c, 236, 4, 16, 20, hexc('d9c597'))
    return finish(c, 3, shadow=bshadow(W))


# ------------------------------------------------------------ sawmill
@sprite('bld_sawmill', 256, 280)
def bld_sawmill():
    W, H = 256, 280
    c = Canvas(W, H)
    x0, x1, y0 = 34, 222, 16
    top = 128
    # back wall (shadowed interior)
    plank_wall(c, x0 + 4, y0 + 30, x1 - 4, top, warm_dark(PAL['wood'], 0.62), spacing=12, vertical=True, seed=8)
    c.rect(x0 + 4, y0 + 30, x1 - 4, top, hexc('1a0e06', 60))
    # floor platform
    c.poly([(x0 - 6, y0), (x1 + 6, y0), (x1 + 2, y0 + 32), (x0 - 2, y0 + 32)], PAL['wood_l'], stroke=EDGE, sw=1.0)
    for i in range(1, 6):
        yy = y0 + i * 5.3
        c.line([(x0 - 6 + i * 0.7, yy), (x1 + 6 - i * 0.7, yy)], warm_dark(PAL['wood_l'], 0.78), 0.9, round_caps=False)
    c.rect(x0 - 6, y0 - 7, x1 + 6, y0, PAL['wood_d'], stroke=EDGE, sw=1.0)
    # posts
    for px in (x0, x1 - 9):
        c.rect(px, y0, px + 9, top, PAL['wood'], stroke=EDGE, sw=1.0)
        c.rect(px + 5, y0, px + 9, top, PAL['wood_d'])
    # saw bench
    bx0, bx1, by = 70, 186, y0 + 40
    c.rect(bx0 + 6, y0 + 10, bx0 + 14, by, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.rect(bx1 - 14, y0 + 10, bx1 - 6, by, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.poly([(bx0, by), (bx1, by), (bx1 + 6, by + 10), (bx0 + 6, by + 10)], PAL['wood_l'], stroke=EDGE, sw=1.0)
    c.rect(bx0, by - 6, bx1, by, PAL['wood'], stroke=EDGE, sw=1.0)
    # log on bench
    c.rrect(bx0 + 8, by + 6, bx0 + 62, by + 20, 6, PAL['wood'], stroke=EDGE, sw=1.0)
    c.rrect(bx0 + 10, by + 13, bx0 + 60, by + 18, 3, shade(PAL['wood'], 1.15))
    log_end(c, bx0 + 8, by + 13, 7)
    # circular saw blade
    sx, sy, r = 146, by + 22, 22
    teeth = []
    for i in range(32):
        a = i * math.tau / 32
        rr = r + (3.5 if i % 2 == 0 else 0)
        teeth.append((sx + math.cos(a) * rr, sy + math.sin(a) * rr))
    c.poly(teeth, hexc('c9ccd1'), stroke=EDGE, sw=1.0)
    c.circle(sx, sy, r - 4, hexc('dde1e6'))
    c.pieslice(sx, sy, r - 4, r - 4, 200, 340, hexc('aab0b8'))
    c.circle(sx, sy, 5, hexc('7b8189'), stroke=EDGE, sw=1.0)
    c.line([(sx - 12, sy + 8), (sx - 4, sy + 15)], hexc('ffffff', 200), 2)
    c.rect(sx - 26, by + 6, sx + 26, by + 9, hexc('8a8f96'))
    # sawdust
    for (dx, dy) in ((-30, -2), (-20, 2), (10, -3), (24, 0)):
        c.ellipse(sx + dx, by + 10 + dy, 5, 2, hexc('f0d6a0'))
    # roof (plank hip roof)
    hip_roof(c, x0 - 18, x1 + 18, top - 4, 250, 92, 46, 'shingles', hexc('9b6a3c'), seed=31)
    rng = random.Random(32)
    for row in range(12):
        yy = top - 4 + row * 10
        for _ in range(3):
            xx = rng.uniform(x0 + 20 + row * 3, x1 - 20 - row * 3)
            c.line([(xx, yy), (xx, yy + 10)], hexc('6e4520'), 1.0, round_caps=False)
    # sign board with a saw on the roof edge
    c.rrect(W / 2 - 24, top + 4, W / 2 + 24, top + 22, 4, PAL['wood_l'], stroke=EDGE, sw=1.0)
    c.poly([(W / 2 - 16, top + 10), (W / 2 + 12, top + 10), (W / 2 + 12, top + 16), (W / 2 - 16, top + 18)],
           hexc('c9ccd1'), stroke=EDGE, sw=0.8)
    c.rrect(W / 2 + 11, top + 9, W / 2 + 20, top + 17, 2, PAL['red'], stroke=EDGE, sw=0.8)
    # log pile left & planks right (in front)
    log_pile(c, 2, 6, 9, rows=(3, 2, 1), length=24)
    # plank stack
    px, py = 196, 6
    for i in range(5):
        yy = py + i * 6
        c.poly([(px, yy), (px + 52, yy), (px + 58, yy + 6), (px + 6, yy + 6)], shade(PAL['wood_l'], 1.05 - i * 0.02),
               stroke=EDGE, sw=0.9)
        c.rect(px, yy - 3, px + 52, yy, PAL['wood'], stroke=EDGE, sw=0.9)
    return finish(c, 3, shadow=bshadow(W))


# ------------------------------------------------------------ coop
@sprite('bld_coop', 256, 260)
def bld_coop():
    W, H = 256, 260
    c = Canvas(W, H)
    cx = W / 2
    x0, x1, y0, y1 = 58, 198, 30, 104
    # stilts
    for px in (x0 + 6, x1 - 14):
        c.rect(px, 10, px + 9, y0 + 4, PAL['wood_d'], stroke=EDGE, sw=1.0)
    # straw on ground
    rng = random.Random(4)
    c.ellipse(128, 12, 62, 9, hexc('d9b04a', 110))
    for _ in range(40):
        x = rng.uniform(64, 192)
        y = rng.uniform(6, 20)
        a = rng.uniform(0.2, math.pi - 0.2)
        c.line([(x, y), (x + math.cos(a) * 5, y + math.sin(a) * 2.5)], rng.choice([PAL['thatch_d'], hexc('c9952a')]), 0.9)
    plank_wall(c, x0, y0, x1, y1, hexc('c98a4e'), spacing=10, vertical=True, seed=9)
    c.rect(x0, y0, x1, y1, None, stroke=EDGE, sw=EW)
    wall_shading(c, x0, y0, x1, y1, 10, 5)
    c.rect(x0, y0, x1, y0 + 6, PAL['wood_d'], stroke=EDGE, sw=1.0)
    rise, half = 50, 92
    gh = rise * ((x1 - x0) / 2 / half)
    c.poly([(x0, y1), (x1, y1), (cx, y1 + gh)], hexc('c98a4e'), stroke=EDGE, sw=EW)
    c.poly([(cx + 3, y1), (x1, y1), (cx + 3, y1 + gh - 3)], hexc('3a2010', 30))
    # gable round nest window
    c.circle(cx, y1 + 18, 9, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.circle(cx, y1 + 18, 6, hexc('3a2010'))
    gable_roof(c, cx, half, y1 - 5, rise, 94, 'thatch', PAL['thatch'], PAL['thatch_d'], seed=41)
    # hen door (arched dark opening) + ramp
    c.rect(cx - 15, y0 + 6, cx + 15, y0 + 30, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.ellipse(cx, y0 + 30, 15, 13, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.rect(cx - 13, y0 + 26, cx + 13, y0 + 31, PAL['wood_d'])
    c.rect(cx - 11, y0 + 6, cx + 11, y0 + 30, hexc('2b1a0e'))
    c.ellipse(cx, y0 + 30, 11, 10, hexc('2b1a0e'))
    ramp = [(cx - 13, y0 + 6), (cx + 13, y0 + 6), (cx + 17, 2), (cx - 17, 2)]
    c.poly(ramp, PAL['wood_l'], stroke=EDGE, sw=1.0)
    for i in range(1, 5):
        yy = 2 + i * (y0 + 4) / 5
        c.line([(cx - 15, yy), (cx + 15, yy)], PAL['wood_d'], 1.6, round_caps=False)
    # side windows (small, with mesh)
    for wx in (x0 + 26, x1 - 26):
        c.rect(wx - 13, 58, wx + 13, 84, PAL['wood_d'], stroke=EDGE, sw=1.0)
        c.rect(wx - 10, 61, wx + 10, 81, hexc('3a2617'))
        for k in range(1, 4):
            c.line([(wx - 10 + k * 5, 61), (wx - 10 + k * 5, 81)], hexc('b8b2a7', 200), 0.8, round_caps=False)
            c.line([(wx - 10, 61 + k * 5), (wx + 10, 61 + k * 5)], hexc('b8b2a7', 200), 0.8, round_caps=False)
    # feed trough
    c.poly([(196, 8), (238, 8), (242, 22), (192, 22)], PAL['wood'], stroke=EDGE, sw=1.0)
    c.rect(194, 18, 240, 22, hexc('f2d06b'))
    # eggs basket left
    c.ellipse(28, 16, 18, 10, PAL['wood_l'], stroke=EDGE, sw=1.0)
    for (ex, ey) in ((20, 20), (28, 22), (36, 20)):
        c.ellipse(ex, ey, 4.5, 5.5, hexc('fff6e6'), stroke=EDGE, sw=0.8)
    c.poly([(10, 16), (46, 16), (42, 8), (14, 8)], PAL['wood'], stroke=EDGE, sw=1.0)
    return finish(c, 3, shadow=bshadow(W, 0.44, 20))


# ------------------------------------------------------------ bakery
@sprite('bld_bakery', 256, 320)
def bld_bakery():
    W, H = 256, 320
    c = Canvas(W, H)
    cx = W / 2
    x0, x1, y0, y1 = 40, 216, 16, 128
    stone_wall(c, x0, y0, x1, y0 + 44, seed=7)
    c.rect(x0, y0 + 44, x1, y1, PAL['plaster'])
    c.rect(x0, y0, x1, y1, None, stroke=EDGE, sw=EW)
    wall_shading(c, x0, y0, x1, y1, 12, 6)
    timber_frame(c, x0, y0 + 44, x1, y1, PAL['wood_d'], 6)
    c.rect(x0, y0 + 42, x1, y0 + 48, PAL['wood_d'], stroke=EDGE, sw=1.0)
    rise, half = 64, 108
    gh = rise * ((x1 - x0) / 2 / half)
    c.poly([(x0, y1), (x1, y1), (cx, y1 + gh)], shade(PAL['plaster'], 0.97), stroke=EDGE, sw=EW)
    c.poly([(cx + 4, y1), (x1, y1), (cx + 4, y1 + gh - 4)], hexc('3a2010', 22))
    # round bread sign in the gable
    c.circle(cx, y1 + 26, 17, PAL['wood_d'], stroke=EDGE, sw=1.2)
    c.circle(cx, y1 + 26, 14, PAL['wood_l'])
    c.ellipse(cx, y1 + 25, 10, 6.5, hexc('d18a3c'), stroke=EDGE, sw=0.8)
    c.ellipse(cx - 2, y1 + 27, 5, 2.5, hexc('eab06a'))
    for k in (-4, 0, 4):
        c.line([(cx + k - 2, y1 + 22), (cx + k + 2, y1 + 28)], hexc('8a4f22'), 1.2)
    c.rect(x0, y1 - 1, x1, y1 + 4, PAL['wood_d'])
    # chimney first (behind roof front? it's on the left slope at the back)
    gable_roof(c, cx, half, y1 - 6, rise, 112, 'tiles', PAL['roof'], PAL['roof_d'], seed=51)
    chimney(c, 72, 214, 22, 74, hexc('c0614a'), brick=True)
    # big shop window with loaves
    wx0, wx1, wy0, wy1 = 112, 202, 40, 92
    c.rect(wx0 - 4, wy0 - 4, wx1 + 4, wy1 + 4, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.rect(wx0, wy0, wx1, wy1, hexc('ffe9b8'))
    c.rect(wx0, wy1 - 12, wx1, wy1, hexc('e8c48a'))
    c.rect(wx0, wy0 + 10, wx1, wy0 + 14, PAL['wood'])
    for i in range(4):
        bx = wx0 + 12 + i * 22
        c.ellipse(bx, wy0 + 21, 9, 6, hexc('d18a3c'), stroke=EDGE, sw=0.8)
        c.ellipse(bx - 2, wy0 + 23, 5, 2.5, hexc('eab06a'))
    c.rect(wx0, wy0 + 32, wx1, wy0 + 35, PAL['wood'])
    for i in range(3):
        bx = wx0 + 20 + i * 26
        c.ellipse(bx, wy0 + 41, 8, 6, hexc('c87a30'), stroke=EDGE, sw=0.8)
    c.poly([(wx0, wy0), (wx0 + 22, wy0), (wx0 + 52, wy1), (wx0 + 30, wy1)], hexc('ffffff', 70))
    c.rect(wx0 + (wx1 - wx0) / 2 - 1.5, wy0, wx0 + (wx1 - wx0) / 2 + 1.5, wy1, PAL['wood_d'])
    c.rect(wx0 - 7, wy0 - 9, wx1 + 7, wy0 - 3, PAL['wood_l'], stroke=EDGE, sw=1.0)
    # door
    door(c, 74, y0, 34, 64, hexc('b85a33'), arch=True)
    # flour sacks
    sack(c, 2, 6, 24, 30, hexc('f4efe4'))
    sack(c, 18, 4, 20, 24, hexc('ebe3d2'))
    barrel(c, 222, 14, 22, 28)
    return finish(c, 3, shadow=bshadow(W))


# ------------------------------------------------------------ barn
@sprite('bld_barn', 384, 320)
def bld_barn():
    W, H = 384, 320
    c = Canvas(W, H)
    cx = W / 2
    x0, x1, y0, y1 = 40, 344, 16, 140
    red = PAL['red']
    foundation(c, x0, x1, y0 - 2, 10)
    plank_wall(c, x0, y0 + 8, x1, y1, red, spacing=12, vertical=True, seed=12)
    c.rect(x0, y0 + 8, x1, y1, None, stroke=EDGE, sw=EW)
    wall_shading(c, x0, y0 + 8, x1, y1, 14, 6)
    # gambrel gable wall
    half_w = (x1 - x0) / 2
    k1 = (x0 + 52, y1 + 58)
    k2 = (x1 - 52, y1 + 58)
    apex = (cx, y1 + 96)
    gable = [(x0, y1), (x1, y1), k2, apex, k1]
    clipped(c, gable, lambda t: plank_wall(t, x0, y1 - 2, x1, apex[1] + 2, shade(red, 0.97), spacing=12,
                                          vertical=True, seed=13))
    c.poly(gable, None, stroke=EDGE, sw=EW)
    c.poly([(cx + 3, y1), (x1, y1), k2, (cx + 3, apex[1] - 3)], hexc('3a1010', 30))
    # hay loft door
    hx0, hx1, hy0, hy1 = cx - 24, cx + 24, y1 + 18, y1 + 62
    c.rect(hx0 - 4, hy0 - 4, hx1 + 4, hy1 + 4, hexc('ffffff'), stroke=EDGE, sw=1.0)
    c.rect(hx0, hy0, hx1, hy1, hexc('3a1a10'))
    hay = []
    rng = random.Random(3)
    for i in range(14):
        x = hx0 + 2 + i * (hx1 - hx0 - 4) / 13
        hay.append((x, hy0 + rng.uniform(16, 26)))
    c.poly([(hx0, hy0)] + hay + [(hx1, hy0)], PAL['thatch'])
    for i in range(10):
        x = hx0 + 4 + i * 4.5
        c.line([(x, hy0 + 2), (x + rng.uniform(-3, 3), hy0 + rng.uniform(12, 20))], PAL['thatch_d'], 1.0)
    # roof: gambrel with 4 visible faces receding back
    depth = 66
    slate = hexc('6b7680')
    L = (x0 - 16, y1 - 6)
    R = (x1 + 16, y1 - 6)
    K1 = (k1[0] - 12, k1[1] + 4)
    K2 = (k2[0] + 12, k2[1] + 4)
    A = (apex[0], apex[1] + 6)
    up = (0, depth)

    def sh(p):
        return (p[0], p[1] + depth)
    faces = [
        ([L, K1, sh(K1), sh(L)], shade(slate, 1.18), 1),
        ([K1, A, sh(A), sh(K1)], shade(slate, 1.05), 2),
        ([A, K2, sh(K2), sh(A)], warm_dark(slate, 0.8), 3),
        ([K2, R, sh(R), sh(K2)], warm_dark(slate, 0.66), 4),
    ]
    for face, col, sd in faces:
        c.poly(face, col)
        d = (face[1][0] - face[0][0], face[1][1] - face[0][1])
        clipped(c, face, lambda t, face=face, d=d, col=col, sd=sd: (
            courses(t, face, d, (0, 1), 9, warm_dark(col, 0.75), 1.3, amp=2.5, period=10, seed=sd),
            courses(t, face, d, (0, 1), 9, shade(col, 1.12), 0.8, amp=2.5, period=10, seed=sd, start=-1.8)))
        c.poly(face, None, stroke=EDGE, sw=EW)
    # white trim along front edge
    trim = [L, K1, A, K2, R]
    c.line([(p[0], p[1] - 3) for p in trim], hexc('ffffff'), 7)
    c.line([(p[0], p[1] - 3) for p in trim], hexc('3a2618', 0), 1)
    c.line([(p[0], p[1] - 7) for p in trim], hexc('d6d6d6'), 1.5)
    # roof vent cupola at the ridge
    vx, vy = cx, A[1] + depth - 22
    c.rect(vx - 12, vy, vx + 12, vy + 20, hexc('ffffff'), stroke=EDGE, sw=1.0)
    for i in range(3):
        c.rect(vx - 8, vy + 4 + i * 5, vx + 8, vy + 6 + i * 5, hexc('8c8c8c'))
    c.poly([(vx - 17, vy + 20), (vx + 17, vy + 20), (vx, vy + 34)], warm_dark(slate, 0.8), stroke=EDGE, sw=1.0)
    c.poly([(vx - 17, vy + 20), (vx, vy + 20), (vx, vy + 34)], shade(slate, 1.1))
    # corner trims
    for px in (x0, x1 - 8):
        c.rect(px, y0 + 8, px + 8, y1, hexc('ffffff'), stroke=EDGE, sw=1.0)
        c.rect(px + 5, y0 + 8, px + 8, y1, hexc('d9d9d9'))
    # big barn doors
    dx0, dx1, dy0, dy1 = cx - 52, cx + 52, y0 + 8, y0 + 104
    c.rect(dx0 - 6, dy0, dx1 + 6, dy1 + 6, hexc('ffffff'), stroke=EDGE, sw=1.0)
    for (a, b) in ((dx0, cx - 1), (cx + 1, dx1)):
        c.rect(a, dy0, b, dy1, shade(red, 0.92), stroke=EDGE, sw=1.0)
        for i in range(1, 5):
            xx = a + (b - a) * i / 5
            c.line([(xx, dy0), (xx, dy1)], warm_dark(red, 0.72), 1.0, round_caps=False)
        c.rect(a + 3, dy0 + 3, b - 3, dy1 - 3, None, stroke=hexc('ffffff'), sw=4.5)
        c.line([(a + 4, dy0 + 4), (b - 4, dy1 - 4)], hexc('ffffff'), 5)
        c.line([(a + 4, dy1 - 4), (b - 4, dy0 + 4)], hexc('ffffff'), 5)
    c.rect(dx0, dy1 - 10, dx1, dy1, hexc('2a0808', 50))
    # side windows
    for wx in (x0 + 48, x1 - 48):
        c.rect(wx - 18, 82, wx + 18, 112, hexc('ffffff'), stroke=EDGE, sw=1.0)
        c.rect(wx - 14, 86, wx + 14, 108, PAL['glass'])
        c.rect(wx - 14, 100, wx + 14, 108, PAL['glass_d'])
        c.line([(wx - 14, 86), (wx + 14, 108)], hexc('ffffff'), 2.2)
        c.line([(wx - 14, 108), (wx + 14, 86)], hexc('ffffff'), 2.2)
    # hay bales
    hay_bale(c, 2, 6, 38, 26)
    hay_bale(c, 10, 34, 30, 20)
    hay_bale(c, 336, 6, 34, 24)
    return finish(c, 3, shadow=bshadow(W, 0.47, 24))


# ------------------------------------------------------------ dairy
@sprite('bld_dairy', 256, 300)
def bld_dairy():
    W, H = 256, 300
    c = Canvas(W, H)
    cx = W / 2
    x0, x1, y0, y1 = 46, 210, 16, 112
    white = hexc('fbf7ee')
    blue = hexc('4d8fd6')
    c.rect(x0, y0, x1, y1, white)
    plank_wall(c, x0, y0, x1, y0 + 34, blue, spacing=9, vertical=True, seed=14)
    c.rect(x0, y0 + 32, x1, y0 + 37, hexc('2f6fb4'))
    c.rect(x0, y0, x1, y1, None, stroke=EDGE, sw=EW)
    wall_shading(c, x0, y0, x1, y1, 12, 5)
    rise, half = 58, 100
    gh = rise * ((x1 - x0) / 2 / half)
    c.poly([(x0, y1), (x1, y1), (cx, y1 + gh)], shade(white, 0.96), stroke=EDGE, sw=EW)
    c.poly([(cx + 4, y1), (x1, y1), (cx + 4, y1 + gh - 4)], hexc('3a2010', 18))
    c.rect(x0, y1 - 1, x1, y1 + 4, blue)
    # cow-spot sign in gable
    c.rrect(cx - 22, y1 + 10, cx + 22, y1 + 32, 6, white, stroke=EDGE, sw=1.0)
    c.ellipse(cx - 10, y1 + 22, 6, 5, hexc('333333'))
    c.ellipse(cx + 9, y1 + 18, 5, 3.5, hexc('333333'))
    c.ellipse(cx + 12, y1 + 27, 3, 2.5, hexc('333333'))
    gable_roof(c, cx, half, y1 - 6, rise, 108, 'thatch', PAL['thatch'], PAL['thatch_d'], seed=61)
    door(c, cx - 26, y0, 34, 62, blue, arch=False)
    window(c, cx + 42, 70, 30, 26, frame=hexc('2f6fb4'), shutters=None, box=False)
    # milk cans
    for (mx, my, s) in ((206, 6, 1.0), (228, 10, 0.85)):
        w, h = 18 * s, 30 * s
        c.rrect(mx, my, mx + w, my + h, 4, hexc('d4dbe2'), stroke=EDGE, sw=1.0)
        c.rrect(mx + w * 0.55, my + 1, mx + w - 1, my + h - 1, 3, hexc('aab4bf'))
        c.rect(mx + 2, my + h, mx + w - 2, my + h + 6 * s, hexc('c4ccd4'), stroke=EDGE, sw=1.0)
        c.ellipse(mx + w / 2, my + h + 7 * s, w / 2 - 1, 2.5, hexc('e6ebf0'), stroke=EDGE, sw=1.0)
        c.rect(mx, my + h * 0.55, mx + w, my + h * 0.55 + 2.5, hexc('8995a2'))
    # cheese wheel on barrel
    barrel(c, 10, 8, 26, 30)
    c.ellipse(23, 46, 14, 6, hexc('f2c94c'), stroke=EDGE, sw=1.0)
    c.rect(9, 38, 37, 46, hexc('e5b43a'))
    c.ellipse(23, 46, 14, 5, hexc('ffdf6e'), stroke=EDGE, sw=1.0)
    c.pieslice(23, 46, 14, 5, 300, 350, hexc('f8e9a0'))
    return finish(c, 3, shadow=bshadow(W))


# ------------------------------------------------------------ kitchen (pie shop)
@sprite('bld_kitchen', 256, 300)
def bld_kitchen():
    W, H = 256, 300
    c = Canvas(W, H)
    cx = W / 2
    x0, x1, y0, y1 = 36, 220, 16, 120
    wall = hexc('f6dcc4')
    foundation(c, x0, x1, y0 - 2, 9)
    c.rect(x0, y0 + 7, x1, y1, wall, stroke=EDGE, sw=EW)
    wall_shading(c, x0, y0 + 7, x1, y1, 12, 6)
    timber_frame(c, x0, y0 + 7, x1, y1, PAL['wood_d'], 6)
    c.rect(cx + 18, y0 + 7, cx + 24, y1, PAL['wood_d'])
    hip_roof(c, x0 - 16, x1 + 16, y1 - 4, 262, 100, 50, 'thatch', PAL['thatch'], seed=71)
    chimney(c, 162, 212, 18, 40, PAL['stone'])
    # counter window with awning
    wx0, wx1, wy0, wy1 = x0 + 14, cx + 10, 44, 92
    c.rect(wx0 - 3, wy0 - 3, wx1 + 3, wy1 + 3, PAL['wood_d'], stroke=EDGE, sw=1.0)
    c.rect(wx0, wy0, wx1, wy1, hexc('5a3a22'))
    c.rect(wx0, wy1 - 14, wx1, wy1, hexc('3a2414'))
    # pies on counter
    c.rect(wx0 - 8, wy0 - 6, wx1 + 8, wy0 + 2, PAL['wood_l'], stroke=EDGE, sw=1.0)
    for px in (wx0 + 16, wx0 + 44, wx0 + 72):
        c.ellipse(px, wy0 + 6, 12, 5, hexc('d99a4e'), stroke=EDGE, sw=0.9)
        c.ellipse(px, wy0 + 7, 9, 3.3, hexc('e5782a'))
    # awning stripes
    ax0, ax1, ay0, ay1 = wx0 - 12, wx1 + 12, wy1 + 2, wy1 + 24
    stripes = 8
    for i in range(stripes):
        a = ax0 + (ax1 - ax0) * i / stripes
        b = ax0 + (ax1 - ax0) * (i + 1) / stripes
        col = hexc('e2483d') if i % 2 == 0 else hexc('fff6ea')
        c.poly([(a + 3, ay1), (b + 3, ay1), (b, ay0), (a, ay0)], col)
        c.pieslice((a + b) / 2, ay0, (b - a) / 2, 6, 180, 360, col)
    c.poly([(ax0 + 3, ay1), (ax1 + 3, ay1), (ax1, ay0), (ax0, ay0)], None, stroke=EDGE, sw=1.0)
    c.rect(ax0 + 3, ay1 - 3, ax1 + 3, ay1, hexc('3a2010', 50))
    # door
    door(c, cx + 52, y0 + 7, 30, 58, hexc('7a4a22'), arch=True)
    # pie sign on wall
    c.rrect(cx + 30, 82, cx + 74, 108, 5, PAL['wood_l'], stroke=EDGE, sw=1.0)
    c.ellipse(cx + 52, 95, 14, 8, hexc('d99a4e'), stroke=EDGE, sw=0.9)
    c.ellipse(cx + 52, 96, 10, 5, hexc('e5782a'))
    # props
    barrel(c, 4, 8, 22, 28)
    c.ellipse(15, 40, 9, 5, hexc('e8813a'), stroke=EDGE, sw=0.9)  # pumpkin on barrel
    c.ellipse(15, 40, 4, 4.5, hexc('f6a25f'))
    c.rect(14, 44, 16, 48, PAL['leaf_d'])
    sack(c, 226, 6, 22, 26)
    return finish(c, 3, shadow=bshadow(W))
