#!/usr/bin/env python3
"""
Generates the ui_* sprites (Assets/FarmTycoon/Resources/FarmTycoon/Sprites/ui_*.png) in the
clean "light mobile tycoon" style: soft rounded cards, flat chunky buttons with a darker bottom lip,
dark translucent pills, soft drop shadows instead of heavy outlines, white line icons for the toolbar.

Everything is drawn at 4x and downsampled with LANCZOS for anti-aliasing.

Size + 9-slice border contract (SPEC §3, borders are applied in SpriteLibrary by name):
  ui_panel, ui_panel_dark      128x128   border 40
  ui_button_*                  128x96    border 28
  ui_bar_bg, ui_bar_fill        64x32    border 14
  ui_slot                       96x96    border 24
  ui_tab                       128x64    border 24
  ui_badge 48x48, ui_bubble 96x110, ui_shadow 128x64   no border
New (no border, used by the UI code only):
  ui_circle 128x128  white disc + soft shadow (round buttons / FAB / level badge)
  ui_ring   128x128  white disc with a colored-tint-friendly ring (FAB rim)
  ui_ico_*  96x96    white line icons for the right toolbar (incl. ui_ico_daily gift)

Usage: python3 tools/ui/gen_ui.py [--out DIR] [--sheet PATH]
"""
import argparse
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageChops

SS = 4  # supersampling factor

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.normpath(os.path.join(HERE, "..", "..", "Assets", "FarmTycoon", "Resources", "FarmTycoon", "Sprites"))


# ----------------------------------------------------------------------------- helpers

def rgba(hex_or_tuple, a=255):
    if isinstance(hex_or_tuple, tuple):
        return hex_or_tuple if len(hex_or_tuple) == 4 else hex_or_tuple + (a,)
    h = hex_or_tuple.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def finish(img, w, h):
    return img.resize((w, h), Image.LANCZOS)


def rr_mask(w, h, box, r):
    """Rounded-rect mask at SS scale. box/r in 1x px."""
    m = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(m)
    x0, y0, x1, y1 = [v * SS for v in box]
    d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=r * SS, fill=255)
    return m


def ellipse_mask(w, h, box):
    m = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(m)
    x0, y0, x1, y1 = [v * SS for v in box]
    d.ellipse((x0, y0, x1 - 1, y1 - 1), fill=255)
    return m


def fill_mask(img, mask, color):
    layer = Image.new("RGBA", img.size, rgba(color))
    a = layer.getchannel("A")
    layer.putalpha(ImageChops.multiply(a, mask))
    img.alpha_composite(layer)


def shadow(img, mask, dx, dy, blur, alpha, color=(30, 24, 16)):
    m = mask.copy()
    if dx or dy:
        m = ImageChops.offset(m, int(dx * SS), int(dy * SS))
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(blur * SS))
    m = m.point(lambda v: int(v * alpha))
    layer = Image.new("RGBA", img.size, color + (255,))
    layer.putalpha(m)
    img.alpha_composite(layer)


def vgrad_mask_fill(img, mask, top, bottom, y0, y1):
    """Fill mask with a vertical gradient from top (at y0) to bottom (at y1) (1x coords)."""
    W, H = img.size
    grad = Image.new("RGBA", (W, H))
    t, b = rgba(top), rgba(bottom)
    px = []
    for y in range(H):
        f = min(1.0, max(0.0, (y / SS - y0) / max(1e-6, (y1 - y0))))
        px.append(tuple(int(t[i] + (b[i] - t[i]) * f) for i in range(4)))
    col = Image.new("RGBA", (1, H))
    col.putdata(px)
    grad = col.resize((W, H))
    a = grad.getchannel("A")
    grad.putalpha(ImageChops.multiply(a, mask))
    img.alpha_composite(grad)


def stroke_mask(w, h, box, r, width):
    """Ring of a rounded rect (inner edge), width in 1x px."""
    outer = rr_mask(w, h, box, r)
    x0, y0, x1, y1 = box
    inner = rr_mask(w, h, (x0 + width, y0 + width, x1 - width, y1 - width), max(0, r - width))
    return ImageChops.subtract(outer, inner)


# ----------------------------------------------------------------------------- sprites

CREAM = "#fffaf1"
CREAM_EDGE = "#eadfcb"


def panel():
    # 128x128, border 40: fill inset 4 (sides), 3 (top), 9 (bottom for the shadow), radius 30
    w = h = 128
    img = canvas(w, h)
    box = (4, 3, 124, 119)
    m = rr_mask(w, h, box, 30)
    shadow(img, m, 0, 5, 3.5, 0.30)
    fill_mask(img, m, CREAM)
    # hairline warm edge + faint top highlight
    fill_mask(img, stroke_mask(w, h, box, 30, 1.5), CREAM_EDGE)
    return finish(img, w, h)


def panel_dark():
    # translucent dark pill/card (HUD pills, toolbar, toasts). 128x128, border 40, radius 36
    w = h = 128
    img = canvas(w, h)
    box = (2, 2, 126, 126)
    m = rr_mask(w, h, box, 38)
    fill_mask(img, m, rgba("#1d2630", 158))
    fill_mask(img, stroke_mask(w, h, box, 38, 2), rgba("#ffffff", 26))
    return finish(img, w, h)


BUTTONS = {
    #          top        bottom     lip
    "green": ("#6fd85a", "#4fbd43", "#35923a"),
    "yellow": ("#ffd651", "#ffbe2e", "#d98f1a"),
    "red": ("#ff7563", "#f2554a", "#c03a35"),
    "blue": ("#5fbaff", "#3d9cf0", "#2a73c0"),
    "gray": ("#c9ccd1", "#b3b7bd", "#8d9198"),
}


def button(name):
    # 128x96, border 28: face radius 24, 7 px darker lip under it, soft shadow
    top, bottom, lip = BUTTONS[name]
    w, h = 128, 96
    img = canvas(w, h)
    body = (3, 3, 125, 91)
    m_body = rr_mask(w, h, body, 24)
    shadow(img, m_body, 0, 2.5, 2.0, 0.22)
    fill_mask(img, m_body, lip)
    face = (3, 3, 125, 84)
    m_face = rr_mask(w, h, face, 24)
    vgrad_mask_fill(img, m_face, top, bottom, 3, 84)
    # glossy band at the top (subtle)
    gloss = rr_mask(w, h, (12, 8, 116, 34), 14)
    fill_mask(img, gloss, rgba("#ffffff", 46))
    return finish(img, w, h)


def bar_bg():
    w, h = 64, 32
    img = canvas(w, h)
    m = rr_mask(w, h, (1, 1, 63, 31), 15)
    fill_mask(img, m, rgba("#2a2118", 70))
    # inner top shade
    inner = rr_mask(w, h, (1, 1, 63, 12), 10)
    fill_mask(img, ImageChops.multiply(inner, m), rgba("#000000", 25))
    return finish(img, w, h)


def bar_fill():
    # white (tinted in code), highlight on top half
    w, h = 64, 32
    img = canvas(w, h)
    m = rr_mask(w, h, (1, 1, 63, 31), 15)
    vgrad_mask_fill(img, m, "#ffffff", "#e4e4e4", 1, 31)
    hl = rr_mask(w, h, (6, 4, 58, 12), 4)
    fill_mask(img, hl, rgba("#ffffff", 120))
    return finish(img, w, h)


def slot():
    # white card for list items / slots. 96x96, border 24, radius 18
    w = h = 96
    img = canvas(w, h)
    box = (3, 2, 93, 90)
    m = rr_mask(w, h, box, 18)
    shadow(img, m, 0, 3, 2.0, 0.16)
    fill_mask(img, m, "#ffffff")
    fill_mask(img, stroke_mask(w, h, box, 18, 1.5), "#ece4d6")
    return finish(img, w, h)


def tab():
    # pill tab; tinted in code for the off state. 128x64, border 24, radius 22
    w, h = 128, 64
    img = canvas(w, h)
    box = (2, 2, 126, 60)
    m = rr_mask(w, h, box, 22)
    shadow(img, m, 0, 2, 1.5, 0.18)
    fill_mask(img, m, "#ffffff")
    return finish(img, w, h)


def badge():
    w = h = 48
    img = canvas(w, h)
    m = ellipse_mask(w, h, (2, 2, 46, 46))
    shadow(img, m, 0, 1.5, 1.2, 0.3)
    fill_mask(img, m, "#ffffff")
    fill_mask(img, ellipse_mask(w, h, (5, 5, 43, 43)), "#ff4b3e")
    return finish(img, w, h)


def bubble():
    # speech bubble over buildings: white rounded square + tail, soft shadow (world sprite, keep 96x110)
    w, h = 96, 110
    img = canvas(w, h)
    m = rr_mask(w, h, (6, 4, 90, 86), 26)
    tail = Image.new("L", m.size, 0)
    d = ImageDraw.Draw(tail)
    d.polygon([(36 * SS, 80 * SS), (60 * SS, 80 * SS), (48 * SS, 100 * SS)], fill=255)
    tail = tail.filter(ImageFilter.GaussianBlur(0.6 * SS)).point(lambda v: 255 if v > 110 else 0)
    full = ImageChops.lighter(m, tail)
    shadow(img, full, 0, 4, 2.5, 0.28)
    fill_mask(img, full, "#ffffff")
    fill_mask(img, stroke_mask(w, h, (6, 4, 90, 86), 26, 1.5), "#e3e8ec")
    return finish(img, w, h)


def shadow_sprite():
    w, h = 128, 64
    img = canvas(w, h)
    m = ellipse_mask(w, h, (14, 14, 114, 50))
    shadow(img, m, 0, 0, 7, 0.45, (20, 30, 20))
    return finish(img, w, h)


def circle():
    w = h = 128
    img = canvas(w, h)
    m = ellipse_mask(w, h, (6, 4, 122, 120))
    shadow(img, m, 0, 4, 3, 0.28)
    fill_mask(img, m, "#ffffff")
    return finish(img, w, h)


def ring():
    # white disc with a thick ring that stays white too (tint the Image to color the rim);
    # the inner disc is drawn separately in code, so this is the ring only + soft shadow.
    w = h = 128
    img = canvas(w, h)
    outer = ellipse_mask(w, h, (6, 4, 122, 120))
    inner = ellipse_mask(w, h, (18, 16, 110, 108))
    shadow(img, outer, 0, 4, 3, 0.28)
    fill_mask(img, ImageChops.subtract(outer, inner), "#ffffff")
    return finish(img, w, h)


# ----------------------------------------------------------------------------- line icons (white, 96x96)

LW = 7  # line width at 1x


def _icon():
    w = h = 96
    img = Image.new("L", (w * SS, h * SS), 0)
    return img, ImageDraw.Draw(img)


def _s(*pts):
    return [(x * SS, y * SS) for x, y in pts]


def _line(d, pts, w=LW, closed=False):
    pts = _s(*pts)
    if closed:
        pts = pts + [pts[0]]
    d.line(pts, fill=255, width=int(w * SS), joint="curve")
    r = w * SS / 2
    for x, y in pts:
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)


def _rrect(d, box, r, w=LW):
    x0, y0, x1, y1 = [v * SS for v in box]
    d.rounded_rectangle((x0, y0, x1, y1), radius=r * SS, outline=255, width=int(w * SS))


def _icon_finish(mask):
    w = h = 96
    img = Image.new("RGBA", mask.size, (255, 255, 255, 0))
    img.putalpha(mask)
    return img.resize((w, h), Image.LANCZOS)


def ico_build():
    m, d = _icon()
    # hammer: head + handle
    _line(d, [(30, 66), (58, 38)], 9)
    head = _s((44, 22), (62, 14), (80, 32), (72, 40), (60, 30), (52, 38))
    d.polygon(head, fill=255)
    _line(d, [(44, 22), (62, 14), (80, 32), (72, 40)], 6)
    # base line (ground)
    _line(d, [(18, 80), (78, 80)], 6)
    return _icon_finish(m)


def ico_warehouse():
    m, d = _icon()
    _line(d, [(14, 42), (48, 18), (82, 42)])
    _line(d, [(22, 40), (22, 78), (74, 78), (74, 40)])
    _line(d, [(36, 78), (36, 54), (60, 54), (60, 78)], 6)
    _line(d, [(36, 64), (60, 64)], 5)
    return _icon_finish(m)


def ico_orders():
    m, d = _icon()
    _rrect(d, (20, 18, 76, 84), 10)
    d.rounded_rectangle(_s((36, 10))[0] + _s((60, 26))[0], radius=5 * SS, fill=255)
    _line(d, [(33, 44), (63, 44)], 6)
    _line(d, [(33, 58), (63, 58)], 6)
    _line(d, [(33, 72), (52, 72)], 6)
    return _icon_finish(m)


def ico_worker():
    m, d = _icon()
    c = (48 * SS, 34 * SS)
    r = 14 * SS
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=255, width=int(LW * SS))
    # shoulders
    d.arc(_s((18, 54))[0] + _s((78, 112))[0], 180, 360, fill=255, width=int(LW * SS))
    _line(d, [(18.5, 83), (77.5, 83)], 0.1)
    return _icon_finish(m)


def ico_land():
    m, d = _icon()
    # flag on a pole + ground mound
    _line(d, [(32, 82), (32, 16)])
    d.polygon(_s((32, 16), (72, 28), (32, 42)), fill=255)
    d.arc(_s((14, 70))[0] + _s((82, 104))[0], 200, 340, fill=255, width=int(6 * SS))
    return _icon_finish(m)


def ico_settings():
    m, d = _icon()
    cx, cy = 48 * SS, 48 * SS
    teeth = 8
    pts = []
    for i in range(teeth * 4):
        a = (i / (teeth * 4)) * 2 * math.pi
        rr = 34 if (i % 4) in (0, 1) else 26
        pts.append((cx + math.cos(a) * rr * SS, cy + math.sin(a) * rr * SS))
    d.polygon(pts, fill=255)
    r = 11 * SS
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=0)
    return _icon_finish(m)


def ico_daily():
    m, d = _icon()
    # gift box: lid, box, ribbon, bow
    _rrect(d, (16, 32, 80, 46), 4)
    _rrect(d, (22, 46, 74, 82), 5)
    _line(d, [(48, 32), (48, 82)], 6)
    d.ellipse(_s((30, 14))[0] + _s((48, 34))[0], outline=255, width=int(6 * SS))
    d.ellipse(_s((48, 14))[0] + _s((66, 34))[0], outline=255, width=int(6 * SS))
    return _icon_finish(m)


def ico_close():
    m, d = _icon()
    _line(d, [(28, 28), (68, 68)], 10)
    _line(d, [(68, 28), (28, 68)], 10)
    return _icon_finish(m)


# ----------------------------------------------------------------------------- main

SPRITES = {
    "ui_panel": panel,
    "ui_panel_dark": panel_dark,
    "ui_button_green": lambda: button("green"),
    "ui_button_yellow": lambda: button("yellow"),
    "ui_button_red": lambda: button("red"),
    "ui_button_blue": lambda: button("blue"),
    "ui_button_gray": lambda: button("gray"),
    "ui_bar_bg": bar_bg,
    "ui_bar_fill": bar_fill,
    "ui_slot": slot,
    "ui_tab": tab,
    "ui_badge": badge,
    "ui_bubble": bubble,
    "ui_shadow": shadow_sprite,
    "ui_circle": circle,
    "ui_ring": ring,
    "ui_ico_build": ico_build,
    "ui_ico_warehouse": ico_warehouse,
    "ui_ico_orders": ico_orders,
    "ui_ico_worker": ico_worker,
    "ui_ico_land": ico_land,
    "ui_ico_settings": ico_settings,
    "ui_ico_daily": ico_daily,
    "ui_ico_close": ico_close,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--sheet", default=None, help="also write a contact sheet PNG here")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    made = []
    for name, fn in SPRITES.items():
        im = fn()
        p = os.path.join(args.out, name + ".png")
        im.save(p, optimize=True)
        made.append((name, im))
        print(f"{name:20s} {im.size[0]}x{im.size[1]}")
    if args.sheet:
        cols, cell = 8, 150
        rows = (len(made) + cols - 1) // cols
        sheet = Image.new("RGBA", (cols * cell, rows * cell), rgba("#7fb069"))
        for i, (_, im) in enumerate(made):
            x, y = (i % cols) * cell, (i // cols) * cell
            sheet.alpha_composite(im, (x + (cell - im.size[0]) // 2, y + (cell - im.size[1]) // 2))
        sheet.save(args.sheet)


if __name__ == "__main__":
    main()
