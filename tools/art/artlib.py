"""Shared drawing helpers for the procedural Farm Tycoon sprite set.

All drawing happens on a supersampled canvas (SS x the final size) using a
BOTTOM-LEFT origin in *final pixel units* (y grows upwards), which matches the
SPEC's pivot convention (bottom-center for world objects). `finish()` adds the
dark warm outline, the baked ground shadow and downsamples with LANCZOS.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 4  # supersampling factor

# ---------------------------------------------------------------- palette
def hexc(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


OUTLINE = hexc('3a2618')
PAL = {
    'grass1': hexc('7cc84a'), 'grass2': hexc('6ab33e'), 'grass3': hexc('5a9e35'),
    'pine1': hexc('2f7d3b'), 'pine2': hexc('3f9a46'),
    'wood': hexc('a0662f'), 'wood_d': hexc('7a4a22'), 'wood_l': hexc('c48a4c'),
    'thatch': hexc('f2c94c'), 'thatch_d': hexc('d9a62e'), 'thatch_l': hexc('fbe08a'),
    'roof': hexc('e8813a'), 'roof_d': hexc('c4622a'), 'roof_l': hexc('f6a25f'),
    'stone': hexc('b8b2a7'), 'stone_d': hexc('8f897f'), 'stone_l': hexc('d6d1c8'),
    'water': hexc('3fa9e0'), 'water_d': hexc('2b8fd0'), 'sand': hexc('f3d58e'),
    'soil': hexc('8a5a32'), 'soil_d': hexc('6b4226'), 'soil_l': hexc('a57045'),
    'cream': hexc('fff4dc'), 'plaster': hexc('f4e6c8'), 'plaster_d': hexc('dcc9a4'),
    'red': hexc('d9473b'), 'red_d': hexc('ab3229'), 'red_l': hexc('ec6a5a'),
    'white': hexc('ffffff'), 'glass': hexc('8fd3f0'), 'glass_d': hexc('4f9fc8'),
    'skin': hexc('f5c39b'), 'skin_d': hexc('dc9f78'),
    'leaf': hexc('5cb83f'), 'leaf_d': hexc('3f8f2f'), 'leaf_l': hexc('8ad65a'),
}


def shade(c, f):
    """f<1 darkens (multiply), f>1 lightens toward white."""
    r, g, b = c[:3]
    a = c[3] if len(c) > 3 else 255
    if f <= 1:
        return (int(r * f), int(g * f), int(b * f), a)
    t = min(1.0, f - 1)
    return (int(r + (255 - r) * t), int(g + (255 - g) * t), int(b + (255 - b) * t), a)


def warm_dark(c, f=0.72):
    """Darken with a slight warm/hue shift (nicer than plain multiply)."""
    r, g, b = c[:3]
    a = c[3] if len(c) > 3 else 255
    return (int(r * f + 10 * (1 - f)), int(g * f * 0.97), int(b * f * 0.9), a)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(4))


def alpha(c, a):
    return (c[0], c[1], c[2], int(a))


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, ss=SS):
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new('RGBA', (int(w * ss), int(h * ss)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    # coordinate transform: final px, bottom-left origin -> supersampled image px
    def P(self, x, y):
        return (x * self.ss, (self.h - y) * self.ss)

    def PP(self, pts):
        return [self.P(x, y) for x, y in pts]

    def _target(self, fill):
        """Return a draw object; translucent fills are drawn on a temp layer."""
        if fill is not None and len(fill) == 4 and fill[3] < 255:
            layer = Image.new('RGBA', self.img.size, (0, 0, 0, 0))
            return layer, ImageDraw.Draw(layer)
        return None, self.d

    def _commit(self, layer):
        if layer is not None:
            self.img.alpha_composite(layer)

    def poly(self, pts, fill, stroke=None, sw=1.0):
        layer, d = self._target(fill)
        q = self.PP(pts)
        if fill is not None:
            d.polygon(q, fill=fill)
        self._commit(layer)
        if stroke is not None:
            self.line(list(pts) + [pts[0]], stroke, sw)

    def line(self, pts, fill, w=1.0, round_caps=True):
        layer, d = self._target(fill)
        q = self.PP(pts)
        ww = max(1, int(round(w * self.ss)))
        d.line(q, fill=fill, width=ww, joint='curve')
        if round_caps and ww > 2:
            r = ww / 2.0
            for (x, y) in (q[0], q[-1]):
                d.ellipse([x - r, y - r, x + r, y + r], fill=fill)
        self._commit(layer)

    def ellipse(self, cx, cy, rx, ry, fill, stroke=None, sw=1.0):
        layer, d = self._target(fill if fill is not None else stroke)
        x0, y0 = self.P(cx - rx, cy + ry)
        x1, y1 = self.P(cx + rx, cy - ry)
        d.ellipse([x0, y0, x1, y1], fill=fill,
                  outline=stroke, width=0 if stroke is None else max(1, int(sw * self.ss)))
        self._commit(layer)

    def circle(self, cx, cy, r, fill, stroke=None, sw=1.0):
        self.ellipse(cx, cy, r, r, fill, stroke, sw)

    def rect(self, x0, y0, x1, y1, fill, stroke=None, sw=1.0):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, stroke, sw)

    def rrect(self, x0, y0, x1, y1, r, fill, stroke=None, sw=1.0):
        layer, d = self._target(fill if fill is not None else stroke)
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        a = self.P(x0, y1)
        b = self.P(x1, y0)
        if b[0] - 1 <= a[0] or b[1] - 1 <= a[1]:
            self._commit(layer)
            return
        r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
        d.rounded_rectangle([a[0], a[1], b[0] - 1, b[1] - 1], radius=r * self.ss, fill=fill,
                            outline=stroke, width=0 if stroke is None else max(1, int(sw * self.ss)))
        self._commit(layer)

    def pieslice(self, cx, cy, rx, ry, a0, a1, fill):
        """Angles in degrees, math convention (counter-clockwise, 0 = +x)."""
        layer, d = self._target(fill)
        x0, y0 = self.P(cx - rx, cy + ry)
        x1, y1 = self.P(cx + rx, cy - ry)
        d.pieslice([x0, y0, x1, y1], -a1, -a0, fill=fill)
        self._commit(layer)

    def arc(self, cx, cy, rx, ry, a0, a1, fill, w=1.0):
        layer, d = self._target(fill)
        x0, y0 = self.P(cx - rx, cy + ry)
        x1, y1 = self.P(cx + rx, cy - ry)
        d.arc([x0, y0, x1, y1], -a1, -a0, fill=fill, width=max(1, int(w * self.ss)))
        self._commit(layer)

    def paste(self, other, dx=0, dy=0):
        """Alpha-composite another Canvas (same ss) offset by (dx, dy) final px (y up)."""
        self.img.alpha_composite(other.img, (int(dx * self.ss), int(-dy * self.ss)))

    def sub(self):
        return Canvas(self.w, self.h, self.ss)

    def outlined(self, other, width=3.0, color=OUTLINE):
        """Composite `other` canvas with its own outline onto this one (for per-part outlines)."""
        ol = outline_layer(other.img, width * self.ss, color)
        self.img.alpha_composite(ol)
        self.img.alpha_composite(other.img)

    def mask_to(self, mask_canvas):
        """Clip this canvas to the alpha of another canvas."""
        a = np.minimum(np.asarray(self.img.getchannel('A'), dtype=np.uint16),
                       np.asarray(mask_canvas.img.getchannel('A'), dtype=np.uint16))
        self.img.putalpha(Image.fromarray(a.astype(np.uint8)))


# ---------------------------------------------------------------- morphology
def _shift_max(a, dx, dy):
    out = a
    h, w = a.shape
    s = np.zeros_like(a)
    xs0, xs1 = max(0, dx), w + min(0, dx)
    ys0, ys1 = max(0, dy), h + min(0, dy)
    s[ys0:ys1, xs0:xs1] = a[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return np.maximum(out, s)


def dilate(a, r):
    """Grayscale dilation by an (approximate) disk of radius r pixels (octagon decomposition)."""
    r = int(round(r))
    if r <= 0:
        return a
    n_sq = int(round(r * 0.414))
    seq = []
    # interleave square and cross steps evenly
    for i in range(r):
        seq.append('s' if (i * n_sq) // r != ((i + 1) * n_sq) // r else 'c')
    a = a.copy()
    for step in seq:
        b = a
        b = _shift_max(b, 1, 0)
        b = _shift_max(b, -1, 0)
        if step == 's':
            c = _shift_max(b, 0, 1)
            c = _shift_max(c, 0, -1)
            a = c
        else:
            c = _shift_max(a, 0, 1)
            c = _shift_max(c, 0, -1)
            a = np.maximum(b, c)
    return a


def outline_layer(img, r, color=OUTLINE):
    a = np.asarray(img.getchannel('A'))
    d = dilate(a, r)
    lay = Image.new('RGBA', img.size, color[:3] + (0,))
    lay.putalpha(Image.fromarray((d.astype(np.float32) * (color[3] / 255.0)).astype(np.uint8)))
    return lay


# ---------------------------------------------------------------- shadows / finishing
def shadow_layer(w, h, cx, cy, rx, ry, opacity=0.30, blur=None, color=(30, 22, 10)):
    """Soft ellipse in final px, bottom-left origin."""
    if blur is None:
        blur = max(2.0, ry * 0.45)
    sc = 2
    im = Image.new('L', (w * sc, h * sc), 0)
    d = ImageDraw.Draw(im)
    d.ellipse([(cx - rx) * sc, (h - cy - ry) * sc, (cx + rx) * sc, (h - cy + ry) * sc], fill=255)
    im = im.filter(ImageFilter.GaussianBlur(blur * sc))
    im = im.resize((w, h), Image.LANCZOS)
    a = (np.asarray(im, dtype=np.float32) * opacity).astype(np.uint8)
    lay = Image.new('RGBA', (w, h), color + (0,))
    lay.putalpha(Image.fromarray(a))
    return lay


def finish(c, outline=3.0, shadow=None, out_color=OUTLINE, extra_under=None, extra_over=None):
    """Outline + shadow + downsample.

    shadow: (cx, cy, rx, ry[, opacity]) in final px, bottom-left origin.
    extra_over: Canvas drawn on top without outline.
    """
    body = c.img
    full = Image.new('RGBA', body.size, (0, 0, 0, 0))
    if extra_under is not None:
        full.alpha_composite(extra_under.img)
    if outline:
        full.alpha_composite(outline_layer(body, outline * c.ss, out_color))
    full.alpha_composite(body)
    if extra_over is not None:
        full.alpha_composite(extra_over.img)
    small = full.resize((c.w, c.h), Image.LANCZOS)
    if shadow is not None:
        cx, cy, rx, ry = shadow[:4]
        op = shadow[4] if len(shadow) > 4 else 0.30
        base = shadow_layer(c.w, c.h, cx, cy, rx, ry, op)
        base.alpha_composite(small)
        small = base
    return small


def downsample(c):
    return c.img.resize((c.w, c.h), Image.LANCZOS)


# ---------------------------------------------------------------- low-poly facet helpers
LIGHT = np.array([-0.55, 0.62, 0.56])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def facet_tone(base, nx, ny, nz=None, contrast=0.55, lift=0.0):
    """Flat facet colour from a pseudo-normal (nx right, ny up, nz towards viewer)."""
    if nz is None:
        nz = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
    n = np.array([nx, ny, nz])
    n = n / (np.linalg.norm(n) + 1e-6)
    l = float(np.dot(n, LIGHT))  # -1..1, ~0.56 facing viewer
    f = 1.0 + (l - 0.5) * contrast + lift
    if f > 1:
        return shade(base, 1 + (f - 1) * 0.9)
    return warm_dark(base, max(0.35, f))


def facet_blob(c, cx, cy, rx, ry, base, n=9, seed=0, jitter=0.10, rings=2, contrast=0.6,
               lift=0.0, peak=(-0.18, 0.22), squash_bottom=1.0, rot=None):
    """Low-poly ellipsoid blob: fan of flat-shaded facets."""
    rng = random.Random(seed)
    if rot is None:
        rot = rng.random() * math.tau
    outer = []
    for i in range(n):
        a = rot + i * math.tau / n + rng.uniform(-0.25, 0.25) * math.tau / n
        rr = 1 + rng.uniform(-jitter, jitter)
        yy = math.sin(a)
        sy = squash_bottom if yy < 0 else 1.0
        outer.append((math.cos(a) * rr, yy * rr * sy))
    pk = (peak[0], peak[1])
    tris = []
    if rings >= 2:
        inner = []
        for i in range(n):
            a0 = math.atan2(outer[i][1], outer[i][0])
            a1 = math.atan2(outer[(i + 1) % n][1], outer[(i + 1) % n][0])
            if a1 < a0:
                a1 += math.tau
            a = (a0 + a1) / 2
            rr = 0.58 + rng.uniform(-0.06, 0.06)
            inner.append((pk[0] * 0.5 + math.cos(a) * rr, pk[1] * 0.5 + math.sin(a) * rr))
        for i in range(n):
            j = (i + 1) % n
            tris.append([outer[i], outer[j], inner[i]])
            tris.append([inner[i], outer[j], inner[j]])
            tris.append([inner[i], inner[j], pk])
    else:
        for i in range(n):
            tris.append([outer[i], outer[(i + 1) % n], pk])
    for t in tris:
        mx = sum(p[0] for p in t) / 3
        my = sum(p[1] for p in t) / 3
        # normals: inner facets face viewer more
        rr = math.hypot(mx, my)
        k = min(0.95, rr * 1.05)
        nx = mx / (rr + 1e-6) * k
        ny = my / (rr + 1e-6) * k
        col = facet_tone(base, nx, ny, contrast=contrast, lift=lift)
        pts = [(cx + p[0] * rx, cy + p[1] * ry) for p in t]
        c.poly(pts, col, stroke=col, sw=0.35)
    return [(cx + p[0] * rx, cy + p[1] * ry) for p in outer]


def facet_cone(c, apex, base_y, half_w, base, n=6, seed=0, jag=8, contrast=0.7, droop=6):
    """Pine tier: fan from apex to a jagged bottom edge, shaded left-light/right-dark."""
    rng = random.Random(seed)
    ax, ay = apex
    pts = []
    for i in range(n + 1):
        t = i / n
        x = ax - half_w + 2 * half_w * t
        # bottom edge sags in the middle (front of cone closer to viewer)
        y = base_y - droop * math.sin(math.pi * t)
        if 0 < i < n:
            y += rng.uniform(-1, 1) * jag * 0.35
        pts.append((x, y))
    # add tips between to make jagged needles
    edge = []
    for i in range(n):
        edge.append(pts[i])
        mx = (pts[i][0] + pts[i + 1][0]) / 2
        my = (pts[i][1] + pts[i + 1][1]) / 2 - jag
        edge.append((mx, my))
    edge.append(pts[-1])
    for i in range(len(edge) - 1):
        p0, p1 = edge[i], edge[i + 1]
        mx = (p0[0] + p1[0]) / 2
        nx = (mx - ax) / half_w * 0.9
        col = facet_tone(base, nx, 0.15, contrast=contrast)
        c.poly([apex, p0, p1], col, stroke=col, sw=0.35)
    return edge


# ---------------------------------------------------------------- noise / tiles
def periodic_noise(size, scale, seed, octaves=3):
    """Seamless value noise in [0,1] (wrap-around)."""
    rng = np.random.RandomState(seed)
    acc = np.zeros((size, size), np.float32)
    amp, tot = 1.0, 0.0
    cells = max(1, size // scale)
    for _ in range(octaves):
        g = rng.rand(cells, cells).astype(np.float32)
        # bilinear wrap upsample
        ys = np.arange(size) * cells / size
        xs = np.arange(size) * cells / size
        y0 = np.floor(ys).astype(int)
        x0 = np.floor(xs).astype(int)
        fy = ys - y0
        fx = xs - x0
        fy = fy * fy * (3 - 2 * fy)
        fx = fx * fx * (3 - 2 * fx)
        y1 = (y0 + 1) % cells
        x1 = (x0 + 1) % cells
        a = g[np.ix_(y0, x0)]
        b = g[np.ix_(y0, x1)]
        cc = g[np.ix_(y1, x0)]
        d = g[np.ix_(y1, x1)]
        top = a + (b - a) * fx[None, :]
        bot = cc + (d - cc) * fx[None, :]
        acc += amp * (top + (bot - top) * fy[:, None])
        tot += amp
        amp *= 0.5
        cells *= 2
        if cells > size:
            break
    return acc / tot


def wrap_draw(c, fn, size):
    """Call fn(dx, dy) for the 9 wrap offsets so features crossing the edge tile seamlessly."""
    for dx in (-size, 0, size):
        for dy in (-size, 0, size):
            fn(dx, dy)


# ---------------------------------------------------------------- registry
REGISTRY = {}


def sprite(name, w, h):
    def deco(fn):
        REGISTRY[name] = (w, h, fn)
        return fn
    return deco


def lerp(a, b, t):
    return a + (b - a) * t


def rng_for(name):
    return random.Random(hash_name(name))


def hash_name(s):
    h = 2166136261
    for ch in s.encode():
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h
