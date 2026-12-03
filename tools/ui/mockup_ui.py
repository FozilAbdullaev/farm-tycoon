#!/usr/bin/env python3
"""
Renders docs/ui_mockup.png (1080x1920): the restyled HUD + an open shop panel, composited over the 3D iso
mockup (docs/proto3d/mockup_iso_v2.png). Uses the real ui_*/icon_* sprites and mirrors the layout numbers
of the C# UI (canvas 1080x1920, sprite PPU 128 vs canvas reference PPU 100 => 9-slice borders x0.78).

Usage: python3 tools/ui/mockup_ui.py   (run tools/ui/gen_ui.py first)
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SPR = os.path.join(ROOT, "Assets", "FarmTycoon", "Resources", "FarmTycoon", "Sprites")
BG = os.path.join(ROOT, "docs", "proto3d", "mockup_iso_v2.png")
OUT = os.path.join(ROOT, "docs", "ui_mockup.png")
W, H = 1080, 1920
K = 100.0 / 128.0  # sprite px -> canvas units

BORDERS = {"ui_panel": 40, "ui_panel_dark": 40, "ui_button_green": 28, "ui_button_yellow": 28, "ui_button_red": 28,
           "ui_button_blue": 28, "ui_button_gray": 28, "ui_bar_bg": 14, "ui_bar_fill": 14, "ui_slot": 24, "ui_tab": 24}

FONT_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

TEXT_DARK = (0x3f, 0x35, 0x2c)
TEXT_MUTED = (0x94, 0x86, 0x76)
HEAD_GREEN = (0x5c, 0xc2, 0x4c)
TAB_OFF = (237, 230, 217)
BAR_XP = (0x5c, 0xc0, 0xff)
BAR_GREEN = (0x6c, 0xd0, 0x4e)
FAB_RIM = (0xf2, 0x4f, 0x45)
BAD = (0xe0, 0x45, 0x3a)

_cache = {}


def spr(name, folder=SPR):
    key = (name, folder)
    if key not in _cache:
        _cache[key] = Image.open(os.path.join(folder, name + ".png")).convert("RGBA")
    return _cache[key]


def tint(im, color, alpha=1.0):
    r, g, b = color[:3]
    out = im.copy()
    px = out.load()
    for y in range(out.size[1]):
        for x in range(out.size[0]):
            pr, pg, pb, pa = px[x, y]
            px[x, y] = (pr * r // 255, pg * g // 255, pb * b // 255, int(pa * alpha))
    return out


def nine(dst, name, box, color=None, alpha=1.0):
    """Draw a 9-sliced sprite into box (x0,y0,x1,y1) in canvas units."""
    im = spr(name)
    if color is not None or alpha != 1.0:
        im = tint(im, color or (255, 255, 255), alpha)
    b = BORDERS.get(name, 0)
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = x1 - x0, y1 - y0
    if b == 0:
        dst.alpha_composite(im.resize((w, h), Image.LANCZOS), (x0, y0))
        return
    sw, sh = im.size
    db = int(round(b * K))
    db = min(db, w // 2, h // 2)
    xs_src = [0, b, sw - b, sw]
    ys_src = [0, b, sh - b, sh]
    xs_dst = [0, db, w - db, w]
    ys_dst = [0, db, h - db, h]
    for i in range(3):
        for j in range(3):
            sx0, sx1 = xs_src[i], xs_src[i + 1]
            sy0, sy1 = ys_src[j], ys_src[j + 1]
            dx0, dx1 = xs_dst[i], xs_dst[i + 1]
            dy0, dy1 = ys_dst[j], ys_dst[j + 1]
            if dx1 <= dx0 or dy1 <= dy0:
                continue
            piece = im.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS)
            dst.alpha_composite(piece, (x0 + dx0, y0 + dy0))


def icon(dst, im_or_name, cx, cy, size, color=None, folder=SPR):
    im = spr(im_or_name, folder) if isinstance(im_or_name, str) else im_or_name
    im = im.copy()
    im.thumbnail((int(size), int(size)), Image.LANCZOS)
    if color is not None:
        im = tint(im, color)
    dst.alpha_composite(im, (int(cx - im.size[0] / 2), int(cy - im.size[1] / 2)))


def font(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, int(size))


def text(dst, s, cx, cy, size, color=(255, 255, 255), style="dark", bold=True, anchor="mm"):
    """style: dark (plain), light (white + soft shadow + faint outline), title (stronger)."""
    f = font(size, bold)
    if style in ("light", "title"):
        layer = Image.new("RGBA", dst.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        sd = max(1.5, size * (0.07 if style == "title" else 0.06))
        d.text((cx, cy + sd), s, font=f, fill=(0, 0, 0, 80 if style == "light" else 90), anchor=anchor)
        od = max(1, round(size * (0.045 if style == "title" else 0.035)))
        oa = 128 if style == "title" else 97
        d.text((cx, cy), s, font=f, fill=(0, 0, 0, 0), anchor=anchor, stroke_width=od, stroke_fill=(30, 22, 16, oa))
        dst.alpha_composite(layer)
    d = ImageDraw.Draw(dst)
    d.text((cx, cy), s, font=f, fill=color, anchor=anchor)


def bar(dst, box, frac, color, label=None, lsize=22):
    x0, y0, x1, y1 = box
    nine(dst, "ui_bar_bg", box)
    inset = max(3, min(6, (y1 - y0) * 0.12))
    fw = max(min(28, (y1 - y0) * 0.9), (x1 - x0 - 2 * inset) * frac)
    nine(dst, "ui_bar_fill", (x0 + inset, y0 + inset, x0 + inset + fw, y1 - inset), color)
    if label:
        text(dst, label, (x0 + x1) / 2, (y0 + y1) / 2, lsize, style="light")


# ----------------------------------------------------------------------------- scene

def background():
    bg = Image.open(BG).convert("RGBA")
    s = H / bg.size[1]
    bg = bg.resize((int(bg.size[0] * s), H), Image.LANCZOS)
    x = (bg.size[0] - W) // 2
    return bg.crop((x, 0, x + W, H))


def hud(img):
    top, hgt = 16, 124 - 16 - 8  # HUD row: padding 16/16/16/8
    cy = top + hgt / 2
    # level: pill + star
    x = 16
    nine(img, "ui_panel_dark", (x + 48, cy - 32, x + 340, cy + 32))
    bar(img, (x + 48 + 64, cy - 16, x + 340 - 16, cy + 16), 0.62, BAR_XP, "124/200", 22)
    icon(img, "icon_xp", x - 4 + 54, cy, 108)
    text(img, "7", x - 4 + 54, cy + 3, 40, style="title")
    x += 340 + 16
    # resource pills
    for ic, val, w in (("icon_coin", "12 480", 270), ("icon_wood", "36", 180), ("icon_storage", "42/150", 230)):
        if x + w > W - 16:
            w = W - 16 - x
        nine(img, "ui_panel_dark", (x + 36, cy - 32, x + w, cy + 32))
        icon(img, ic, x + 40, cy, 80)
        text(img, val, (x + 36 + 48 + x + w - 16) / 2, cy + 1, 38, style="light")
        x += w + 16


def quest(img):
    x0, y0 = 16, 124 + 8
    w, h = 440, 72 + 16 + 20 + 16
    nine(img, "ui_slot", (x0, y0, x0 + w, y0 + h))
    icon(img, "icon_quest", x0 + 16 + 36, y0 + h / 2, 72)
    tx = x0 + 16 + 72 + 16
    text(img, "Соберите 10 моркови", tx, y0 + 36, 28, TEXT_DARK, anchor="lm")
    bar(img, (tx, y0 + 70, x0 + w - 24 - 80 - 10, y0 + 94), 0.6, BAR_GREEN)
    text(img, "6/10", x0 + w - 24, y0 + 82, 26, TEXT_MUTED, anchor="rm")


def toolbar(img):
    items = [("ui_ico_warehouse", "Склад"), ("ui_ico_orders", "Заказы"), ("ui_ico_worker", "Работники"),
             ("ui_ico_land", "Земля"), ("ui_ico_settings", "Настройки")]
    iw, ih = 120, 112
    tw, th = iw + 16, ih * len(items) + 32
    x1 = W - 16
    cy = H / 2 - 24
    x0, y0 = x1 - tw, cy - th / 2
    nine(img, "ui_panel_dark", (x0, y0, x1, y0 + th))
    for i, (ic, cap) in enumerate(items):
        ix, iy = x0 + 8, y0 + 16 + i * ih
        icon(img, ic, ix + iw / 2, iy + 10 + 30, 60)
        size = 22 if len(cap) <= 7 else 18
        text(img, cap, ix + iw / 2, iy + ih - 8 - 15, size, style="light")
        if ic == "ui_ico_orders":
            bx, by = ix + iw - 24, iy + 14
            nine(img, "ui_badge", (bx - 24, by - 24, bx + 24, by + 24))
            text(img, "2", bx, by + 1, 28, style="light")


def fab(img):
    size = 152
    x1, y1 = W - 16 - 8, H - 48
    cx = x1 - size / 2
    top = y1 - (size + 24)
    cy = top + size / 2
    nine(img, "ui_circle", (cx - size / 2, top, cx + size / 2, top + size))
    nine(img, "ui_ring", (cx - size / 2, top, cx + size / 2, top + size), FAB_RIM)
    icon(img, "icon_build", cx, top + size * 0.48, size * 0.52)
    cw, chh = 7 * 26 * 0.62 + 28, 26 + 16
    by = top + size - 4
    nine(img, "ui_panel_dark", (cx - cw / 2, by - chh / 2, cx + cw / 2, by + chh / 2))
    text(img, "Строить", cx, by, 26, style="light")


def shop(img):
    dim = Image.new("RGBA", img.size, (13, 18, 23, 115))
    img.alpha_composite(dim)
    ww, wh = W - 48, 1500
    x0 = (W - ww) / 2
    y0 = (H - wh) / 2 + 8
    x1, y1 = x0 + ww, y0 + wh
    nine(img, "ui_panel", (x0, y0, x1, y1))
    # header strip
    HH = 104
    nine(img, "ui_panel", (x0, y0, x1, y0 + HH + 8), HEAD_GREEN)
    d = ImageDraw.Draw(img)
    d.rectangle((x0 + 3, y0 + HH - 40, x1 - 3, y0 + HH), fill=HEAD_GREEN + (255,))
    text(img, "Строительство", (x0 + x1) / 2, y0 + HH / 2 - 3, 46, style="title")
    # close button
    ccx, ccy = x1 - 62, y0 + HH / 2 + 2
    nine(img, "ui_circle", (ccx - 38, ccy - 38, ccx + 38, ccy + 38))
    icon(img, "ui_ico_close", ccx, ccy, 38, tuple(int(c * 0.85) for c in HEAD_GREEN))
    # tabs
    cx0, cx1 = x0 + 40, x1 - 40
    ty = y0 + HH + 32
    names = ["Производство", "Фермы", "Декор"]
    tw = (cx1 - cx0 - 32) / 3
    tw = min(tw, 300)
    total = tw * 3 + 32
    tx = (x0 + x1) / 2 - total / 2
    for i, n in enumerate(names):
        sel = i == 0
        nine(img, "ui_tab", (tx, ty, tx + tw, ty + 80), HEAD_GREEN if sel else TAB_OFF)
        text(img, n, tx + tw / 2, ty + 38, 32, (255, 255, 255) if sel else TEXT_MUTED)
        tx += tw + 16
    # grid of cards
    gy = ty + 80 + 16 + 8
    inner = cx1 - cx0 - 16
    cols = 3
    cw = (inner - 16 * (cols - 1)) // cols
    ch = 480
    cards = [
        ("Курятник", "Куры несут яйца, если кормить их пшеницей.", "bld_coop", 500, 5, 1, 4, 0),
        ("Лесопилка", "Производит древесину.", "bld_sawmill", 700, 0, 0, 2, 0),
        ("Пекарня", "Печёт хлеб из пшеницы и яиц.", "bld_bakery", 1500, 15, 0, 3, 5),
        ("Коровник", "Коровы дают молоко, если кормить их кукурузой.", "bld_barn", 2500, 20, 0, 3, 6),
        ("Сыроварня", "Делает сыр из молока.", "bld_dairy", 4000, 25, 0, 2, 8),
        ("Пирожковая", "Печёт тыквенные пироги.", "bld_kitchen", 6500, 30, 0, 2, 10),
    ]
    p3d = os.path.join(ROOT, "docs", "proto3d")
    for i, (name, desc, sp, cost, wood, owned, mx, lock) in enumerate(cards):
        cx = cx0 + 8 + (i % cols) * (cw + 16)
        cy = gy + (i // cols) * (ch + 16)
        if cy + 120 > y1 - 40:
            break
        # clip cards that overflow the scroll viewport (bottom of window)
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        nine(layer, "ui_slot", (cx, cy, cx + cw, cy + ch))
        pv = (cx + 16, cy + 16, cx + cw - 16, cy + 16 + 192)
        folder = p3d if os.path.exists(os.path.join(p3d, sp + ".png")) else SPR
        try:
            icon(layer, sp, (pv[0] + pv[2]) / 2, (pv[1] + pv[3]) / 2 + 2, 188, folder=folder)
        except FileNotFoundError:
            pass
        if lock:
            nine(layer, "ui_slot", (pv[0] - 4, pv[1] - 4, pv[2] + 4, pv[3] + 4), (237, 232, 224), 0.92)
            icon(layer, "icon_lock", (pv[0] + pv[2]) / 2, pv[1] + 96 - 22, 96)
            text(layer, "Ур. %d" % lock, (pv[0] + pv[2]) / 2, pv[3] - 38, 36, TEXT_DARK)
        yy = pv[3] + 4
        text(layer, name, cx + cw / 2, yy + 22, 34 if len(name) < 11 else 28, TEXT_DARK)
        yy += 48
        f = font(23, False)
        dd = ImageDraw.Draw(layer)
        words, line, lines = desc.split(), "", []
        for wd in words:
            t = (line + " " + wd).strip()
            if dd.textlength(t, font=f) > cw - 32:
                lines.append(line)
                line = wd
            else:
                line = t
        lines.append(line)
        for k, ln in enumerate(lines[:2]):
            dd.text((cx + cw / 2, yy + 12 + k * 26), ln, font=f, fill=TEXT_MUTED, anchor="mm")
        yy += 68
        text(layer, "Построено: %d/%d" % (owned, mx), cx + cw / 2, yy + 16, 24, TEXT_MUTED)
        yy += 36
        nine(layer, "ui_tab", (cx + 16, yy, cx + cw - 16, yy + 56), (247, 240, 224))
        coin_s = "{:,}".format(cost).replace(",", " ") if cost >= 10000 else str(cost)
        poor = cost > 12480
        f32 = font(32)
        w1 = 44 + 4 + dd.textlength(coin_s, font=f32)
        w2 = (44 + 4 + dd.textlength(str(wood), font=f32)) if wood else 0
        tot = w1 + (16 + w2 if wood else 0)
        sx = cx + cw / 2 - tot / 2
        icon(layer, "icon_coin", sx + 22, yy + 27, 44)
        text(layer, coin_s, sx + 48, yy + 27, 32, BAD if poor else TEXT_DARK, anchor="lm")
        if wood:
            sx2 = sx + w1 + 16
            icon(layer, "icon_wood", sx2 + 22, yy + 27, 44)
            text(layer, str(wood), sx2 + 48, yy + 27, 32, BAD if wood > 36 else TEXT_DARK, anchor="lm")
        yy += 56
        if lock:
            text(layer, "Откроется на уровне %d" % lock, cx + cw / 2, yy + 18, 21, BAD)
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).rectangle((x0, gy - 8, x1, y1 - 40), fill=255)
        layer.putalpha(Image.composite(layer.getchannel("A"), Image.new("L", img.size, 0), mask))
        img.alpha_composite(layer)


def label(img, s, x, y):
    text(img, s, x, y, 22, (255, 255, 255), style="light", anchor="lm")


def main():
    img = background()
    hud(img)
    quest(img)
    toolbar(img)
    fab(img)
    # left: HUD-only state; right: shop open. One image -> show the shop over the full HUD.
    shop(img)
    img.convert("RGB").save(OUT, optimize=True)
    # also a HUD-only variant next to it for reference
    hud_only = background()
    hud(hud_only)
    quest(hud_only)
    toolbar(hud_only)
    fab(hud_only)
    hud_only.convert("RGB").save(OUT.replace(".png", "_hud.png"), optimize=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
