#!/usr/bin/env python3
"""Turn Gemini (or any) generated images into game-ready sprites.

Input: a folder of images named <spritename>.png|.jpg|.jpeg|.webp (names from SPEC section 4 /
tools/art/manifest.py), generated on a flat magenta (#FF00FF) background.

For each image:
  * tiles (tile_*): center-crop to square, downscale to 128x128, make seamless (tile_shore: horizontally only)
  * everything else: chroma-key the background (the colour is sampled from the image border, so a slightly
    off-magenta or even white flat background works), soft edge + colour un-mixing (de-spill), remove specks,
    trim, then scale & place on the exact canvas:
      - bld_/deco_/obj_/char_/animal_ : bottom-center pivot, base 4 px above the bottom, plus a baked soft
        ground shadow ellipse (~30% alpha) like the procedural set
      - crop_                       : fitted into the field soil area (x 20..236, base at y=20 from the bottom)
      - icon_ / fx_                 : centered with a small margin
      - ui_                         : only with --include-ui (stretched to the canvas; 9-slice borders not guaranteed)
Output: Assets/FarmTycoon/Resources/FarmTycoon/Sprites/<name>.png (or --out DIR).

Usage (from the project root):
    pip install pillow numpy
    python3 tools/art/postprocess_gemini.py ~/gemini_out
    python3 tools/art/postprocess_gemini.py ~/gemini_out --dry-run          # writes to docs/gemini_preview/ only
    python3 tools/art/postprocess_gemini.py ~/gemini_out --only bld_house icon_coin
Options: --out DIR, --no-shadow, --include-ui, --key-lo 0.10 --key-hi 0.30 (chroma-key softness), --no-sheet
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from manifest import MANIFEST  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SPRITES = os.path.join(ROOT, 'Assets', 'FarmTycoon', 'Resources', 'FarmTycoon', 'Sprites')
SIZES = {m[0]: (m[1], m[2]) for m in MANIFEST}
EXTS = ('.png', '.jpg', '.jpeg', '.webp')


# ------------------------------------------------------------------ helpers
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def border_color(rgb):
    h, w, _ = rgb.shape
    b = max(2, min(h, w) // 50)
    edge = np.concatenate([rgb[:b].reshape(-1, 3), rgb[-b:].reshape(-1, 3),
                           rgb[:, :b].reshape(-1, 3), rgb[:, -b:].reshape(-1, 3)])
    return np.median(edge, axis=0)


def chroma_key(img, lo, hi):
    """Returns RGBA float array (0..1) with background removed and edge colours un-mixed."""
    rgb = np.asarray(img.convert('RGB'), np.float32) / 255.0
    bg = border_color(rgb)
    diff = rgb - bg[None, None, :]
    dist = np.sqrt((diff ** 2).sum(axis=2)) / math.sqrt(3)
    # extra magenta test: background-like pixels have min(R,B) >> G
    mag = np.clip(np.minimum(rgb[:, :, 0], rgb[:, :, 2]) - rgb[:, :, 1], 0, 1)
    bg_mag = max(1e-3, float(min(bg[0], bg[2]) - bg[1]))
    a = smoothstep(lo, hi, dist)
    if bg_mag > 0.3:
        # magenta background: a mix P = a*C + (1-a)*BG has magenta-dominance min(R,B)-G ~= (1-a)*bg_mag
        # (object colours have ~0 or negative dominance), which also works for dark outline pixels
        a_mag = np.clip(1 - (mag / bg_mag - 0.08) / 0.84, 0, 1)
        a = np.minimum(a, a_mag) if lo > 0 else a_mag
    a[a < 0.06] = 0.0
    # un-mix: P = a*C + (1-a)*BG  ->  C = (P - (1-a)*BG) / a
    aa = np.maximum(a, 1e-3)[:, :, None]
    col = (rgb - (1 - aa) * bg[None, None, :]) / aa
    col = np.clip(col, 0, 1)
    # residual de-spill (whole image; prompts forbid magenta/pink/purple in the objects): wherever both R and B
    # exceed G noticeably, pull them down; semi-transparent pixels get the full correction.
    if bg_mag > 0.3:
        m = np.minimum(col[:, :, 0], col[:, :, 2])
        thr = 0.12 + 0.2 * a  # opaque pixels may keep a little warm/purple tint
        excess = np.clip(m - col[:, :, 1] - thr, 0, 1)[:, :, None]
        col = col.copy()
        col[:, :, 0:1] -= excess
        col[:, :, 2:3] -= excess
    return np.dstack([np.clip(col, 0, 1), a])


def remove_specks(rgba, min_frac=0.002):
    """Drop small disconnected blobs (noise left by the key). Simple flood fill on a downscaled mask."""
    a = rgba[:, :, 3]
    h, w = a.shape
    sc = max(1, max(h, w) // 256)
    small = a[::sc, ::sc] > 0.3
    sh, sw = small.shape
    labels = np.zeros(small.shape, np.int32)
    sizes = [0]
    cur = 0
    for y in range(sh):
        for x in range(sw):
            if small[y, x] and labels[y, x] == 0:
                cur += 1
                stack = [(y, x)]
                labels[y, x] = cur
                n = 0
                while stack:
                    cy, cx = stack.pop()
                    n += 1
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < sh and 0 <= nx < sw and small[ny, nx] and labels[ny, nx] == 0:
                            labels[ny, nx] = cur
                            stack.append((ny, nx))
                sizes.append(n)
    if cur <= 1:
        return rgba
    total = sum(sizes)
    keep = np.array([s >= max(4, total * min_frac) for s in sizes])
    keep[0] = False
    mask_small = keep[labels]
    # grow the kept mask a little and upsample
    m = Image.fromarray((mask_small * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    m = np.asarray(m.resize((w, h), Image.NEAREST)) > 0
    out = rgba.copy()
    out[:, :, 3] = np.where(m, a, 0)
    return out


def to_image(rgba):
    return Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA')


def trim(img):
    bbox = img.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    return img.crop(bbox) if bbox else img


def shadow(w, h, cx, cy_img, rx, ry, opacity=0.30):
    sc = 2
    m = Image.new('L', (w * sc, h * sc), 0)
    ImageDraw.Draw(m).ellipse([(cx - rx) * sc, (cy_img - ry) * sc, (cx + rx) * sc, (cy_img + ry) * sc], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(max(2.0, ry * 0.45) * sc)).resize((w, h), Image.LANCZOS)
    a = (np.asarray(m, np.float32) * opacity).astype(np.uint8)
    lay = Image.new('RGBA', (w, h), (30, 22, 10, 0))
    lay.putalpha(Image.fromarray(a))
    return lay


def make_seamless(img, horizontal=True, vertical=True):
    arr = np.asarray(img.convert('RGB'), np.float32)
    h, w, _ = arr.shape
    rolled = np.roll(arr, (h // 2 if vertical else 0, w // 2 if horizontal else 0), axis=(0, 1))
    wx = np.ones(w, np.float32)
    wy = np.ones(h, np.float32)
    ramp = 0.30
    if horizontal:
        x = np.arange(w) / (w - 1)
        wx = np.clip(np.minimum(x, 1 - x) / ramp, 0, 1)
    if vertical:
        y = np.arange(h) / (h - 1)
        wy = np.clip(np.minimum(y, 1 - y) / ramp, 0, 1)
    wgt = np.minimum(wx[None, :], wy[:, None])
    wgt = (wgt * wgt * (3 - 2 * wgt))[:, :, None]
    out = arr * wgt + rolled * (1 - wgt)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


def fit_resize(img, max_w, max_h):
    s = min(max_w / img.width, max_h / img.height)
    nw, nh = max(1, int(round(img.width * s))), max(1, int(round(img.height * s)))
    return img.resize((nw, nh), Image.LANCZOS)


# ------------------------------------------------------------------ per-category processing
def process(name, src, args):
    W, H = SIZES[name]
    img = Image.open(src)
    img.load()
    if name.startswith('tile_'):
        s = min(img.width, img.height)
        l, t = (img.width - s) // 2, (img.height - s) // 2
        img = img.convert('RGB').crop((l, t, l + s, t + s)).resize((W, H), Image.LANCZOS)
        return make_seamless(img, horizontal=True, vertical=(name != 'tile_shore'))

    rgba = chroma_key(img, args.key_lo, args.key_hi)
    rgba = remove_specks(rgba)
    obj = trim(to_image(rgba))
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))

    if name.startswith('ui_'):
        return obj.resize((W, H), Image.LANCZOS)

    if name.startswith(('icon_', 'fx_')):
        margin = 6 if name.startswith('icon_') else 4
        o = fit_resize(obj, W - 2 * margin, H - 2 * margin)
        canvas.alpha_composite(o, ((W - o.width) // 2, (H - o.height) // 2))
        return canvas

    if name.startswith('crop_'):
        o = fit_resize(obj, 216, H - 20 - 4)
        base_y = H - 20
        canvas.alpha_composite(o, (20 + (216 - o.width) // 2, base_y - o.height))
        return canvas

    # bottom-center pivot: bld_ deco_ obj_ char_ animal_
    side = 2 if name.startswith(('bld_', 'deco_')) else 4
    bottom = 4
    top = 2
    o = fit_resize(obj, W - 2 * side, H - bottom - top)
    x = (W - o.width) // 2
    y = H - bottom - o.height
    if not args.no_shadow:
        ry = max(4.0, min(22.0, o.width * 0.08))
        canvas.alpha_composite(shadow(W, H, W / 2 + o.width * 0.03, H - bottom - ry * 0.25, o.width * 0.47, ry))
    canvas.alpha_composite(o, (x, y))
    return canvas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('input', help='folder with <spritename>.png images')
    ap.add_argument('--out', default=None, help='output folder (default: the game Sprites folder)')
    ap.add_argument('--only', nargs='*', default=None, help='process only these sprite names')
    ap.add_argument('--dry-run', action='store_true', help='write into docs/gemini_preview/ instead')
    ap.add_argument('--no-shadow', action='store_true')
    ap.add_argument('--include-ui', action='store_true')
    ap.add_argument('--key-lo', type=float, default=0.10)
    ap.add_argument('--key-hi', type=float, default=0.30)
    ap.add_argument('--no-sheet', action='store_true', help='skip regenerating docs/art_preview.png')
    args = ap.parse_args()

    out = args.out or (os.path.join(ROOT, 'docs', 'gemini_preview') if args.dry_run else SPRITES)
    os.makedirs(out, exist_ok=True)
    files = {}
    for fn in os.listdir(os.path.expanduser(args.input)):
        base, ext = os.path.splitext(fn)
        if ext.lower() in EXTS:
            files[base.strip().lower()] = os.path.join(os.path.expanduser(args.input), fn)
    done, skipped = [], []
    for name in SIZES:
        if args.only and name not in args.only:
            continue
        if name not in files:
            continue
        if name.startswith('ui_') and not args.include_ui:
            skipped.append(name + ' (ui: use --include-ui)')
            continue
        res = process(name, files[name], args)
        assert res.size == SIZES[name], (name, res.size)
        res.save(os.path.join(out, name + '.png'), optimize=True)
        done.append(name)
    unknown = sorted(set(files) - set(SIZES))
    print('processed %d sprite(s) -> %s' % (len(done), out))
    for n in done:
        print('  ok  ', n)
    for n in skipped:
        print('  skip', n)
    if unknown:
        print('  ignored (not in manifest):', ', '.join(unknown))
    if done and not args.no_sheet and out == SPRITES:
        try:
            import preview
            preview.contact_sheet(SPRITES, os.path.join(ROOT, 'docs', 'art_preview.png'))
            preview.scene_mockup(SPRITES, os.path.join(ROOT, 'docs', 'scene_mockup.png'))
            print('updated docs/art_preview.png and docs/scene_mockup.png')
        except Exception as e:  # preview is a convenience only
            print('preview skipped:', e)


if __name__ == '__main__':
    main()
