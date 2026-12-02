#!/usr/bin/env python3
"""Writes docs/GEMINI_PROMPTS.md from manifest.py (one ready-to-paste prompt per sprite)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from manifest import MANIFEST, pivot_for  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'docs', 'GEMINI_PROMPTS.md')

STYLE = ("Cozy cartoon mobile farm-tycoon game asset. Stylized low-poly look: simple chunky shapes, flat-shaded facets "
         "with 2-3 tones per surface, light from the upper left (lit top/left faces, darker right/front faces), "
         "a clean dark warm-brown outline (#3a2618) around the silhouette, bright saturated cheerful colours "
         "(grass #7cc84a, pine #2f7d3b, warm wood #a0662f, yellow thatch #f2c94c, orange roof tiles #e8813a, "
         "grey stone #b8b2a7, lake blue #3fa9e0, sand #f3d58e). Crisp, clean vector-like rendering, no texture noise, "
         "no text, no letters, no watermark, no signature, no UI frame.")

STYLE_TILE = ("Cozy cartoon mobile farm-tycoon game ground texture. Stylized, clean, flat colours with soft subtle "
              "variation, bright saturated cheerful palette (grass #7cc84a / #6ab33e, forest floor #4f8a3c, sand "
              "#f3d58e, lake blue #3fa9e0 / #2b8fd0), tiny details only (small tufts, specks, ripples), no outlines, "
              "no text, no watermark.")

KEY = ("Isolated on a plain, flat, solid #FF00FF magenta background that fills the whole image edge to edge. "
       "No gradient in the background, no ground plane, no floor, no cast shadow on the background, no glow, "
       "no other objects. Do not use magenta, pink or purple anywhere in the object itself.")

VIEW_34 = ("Camera: top-down 3/4 view (looking down at about 45 degrees from the front), orthographic, no perspective "
           "distortion, the front faces the viewer squarely (not isometric, not rotated).")

FRAMING = {
    'tile': ("Seamless tileable square ground texture seen straight from above (orthographic top-down). The texture "
             "fills the entire square edge to edge, no border, no vignette, no lighting gradient, nothing large that "
             "would be cut by the edges, low contrast so it repeats nicely. Square 1:1 image."),
    'building': (VIEW_34 + " One single building, centered, the whole building visible with some empty margin around "
                 "it, its base resting on the bottom of the composition. We see the front wall with door and windows "
                 "and the roof slanting back. A few small props at its base are fine (they must touch the building)."),
    'deco': VIEW_34 + " One single decoration object, centered, whole object visible with some empty margin around it.",
    'object': VIEW_34 + " One single object, centered, whole object visible with some empty margin around it.",
    'crop': (VIEW_34 + " Only the plants: a rectangular patch of crop plants seen from 3/4 top-down, wider than tall, "
             "plants evenly spaced in neat parallel horizontal rows, the rows stacked from front (bottom of the image) "
             "to back (top). NO soil, NO dirt, NO fence, NO ground - just the plants floating on the background."),
    'char': ("One single full-body chibi character (big head, small body), standing, facing the viewer, seen slightly "
             "from above, centered, whole body visible with margin. Same character design in every frame."),
    'animal': VIEW_34 + " One single animal, full body, centered, whole animal visible with margin.",
    'icon': ("One single game inventory icon, centered, bold readable silhouette that still reads at 48x48 pixels, "
             "thick dark outline, slight 3/4 view where it helps, filling about 80% of a square 1:1 image."),
    'ui': ("A flat game UI element seen straight on (no perspective), centered, simple and clean, rounded corners, "
           "suitable for 9-slice scaling (plain flat middle, all decoration only near the edges)."),
    'fx': "A small game particle effect sprite, centered, simple shape, square 1:1 image.",
}

ASPECT_NOTE = {
    'tile': '1:1', 'icon': '1:1', 'fx': '1:1',
}


def aspect(w, h):
    from math import gcd
    g = gcd(w, h)
    return '%d:%d' % (w // g, h // g)


def prompt_for(name, w, h, cat, desc):
    parts = [STYLE_TILE if cat == 'tile' else STYLE, 'Subject: ' + desc + '.', FRAMING[cat]]
    if name.startswith('crop_'):
        parts.append('Growth stage: ' + {'1': 'tiny sprouts just emerging (very small plants).',
                                         '2': 'half-grown, all green, no ripe fruit yet.',
                                         '3': 'fully ripe, colourful and ready to harvest.'}[name[-1]])
    if name.startswith('char_worker'):
        parts.append('Character design (keep identical across the three frames): friendly young farmer, big round '
                     'face, rosy cheeks, brown hair, wide straw hat with a red band, red shirt, blue denim overalls '
                     'with yellow buttons, brown boots.')
    if name == 'deco_flowerbed':
        parts.append('Use red, yellow, orange and white flowers only (no pink or purple, because of the magenta key).')
    if cat != 'tile':
        parts.append(KEY)
    parts.append('Composition aspect ratio about %s (final sprite is %dx%d px).' % (aspect(w, h), w, h))
    return ' '.join(parts)


def main():
    lines = []
    lines.append('# Gemini image prompts - Farm Tycoon sprites\n')
    lines.append('Generated from `tools/art/manifest.py` by `python3 tools/art/gen_prompts.py`. One prompt per sprite '
                 'listed in SPEC section 4.\n')
    lines.append('## How to use\n')
    lines.append('1. In the Gemini app, paste a prompt below. Generate a few variants and pick the best. For a '
                 'consistent look, first generate `bld_house`, then for every later prompt attach that image and add '
                 '"Match the art style of the attached image exactly."')
    lines.append('2. Save each result as `<spritename>.png` (e.g. `bld_house.png`; jpg/webp also accepted) into one '
                 'folder, e.g. `~/gemini_out/`. Any size is fine (1024 px is ideal).')
    lines.append('3. From the project root run:\n')
    lines.append('   ```bash\n   pip install pillow numpy\n   python3 tools/art/postprocess_gemini.py ~/gemini_out\n   ```\n')
    lines.append('   It keys out the magenta background (soft edge + colour de-spill), trims, scales and places the '
                 'image on the exact canvas size with the SPEC pivot convention (bottom-center for `bld_/deco_/obj_/'
                 'crop_/char_/animal_`, centered for `icon_/fx_`), adds the baked soft ground shadow, makes `tile_*` '
                 'seamless, and writes into `Assets/FarmTycoon/Resources/FarmTycoon/Sprites/`. Sprites you do not '
                 'provide keep their procedural version. Use `--dry-run` to only preview into `docs/gemini_preview/`.')
    lines.append('4. Crop overlays (`crop_*`) are fitted into the field soil area (x 20..236, from y 20 up); '
                 'generated rows will not match the procedural furrows exactly - check them over `bld_field` in '
                 '`docs/art_preview.png` and keep the procedural ones if they look off.')
    lines.append('5. `ui_*` sprites are skipped unless you pass `--include-ui`: the procedural ones are built to the '
                 '9-slice borders in SPEC section 3, which generated images will not respect.\n')
    lines.append('Style preamble used in every prompt:\n')
    lines.append('> ' + STYLE + '\n')
    cur = None
    titles = {'tile': 'Tiles (128x128, seamless)', 'building': 'Buildings (bottom-center pivot)',
              'deco': 'Decorations', 'crop': 'Crop overlays (256x256, drawn over bld_field)',
              'object': 'Obstacles / nature', 'char': 'Worker character', 'animal': 'Animals',
              'icon': 'Icons (96x96, centered)', 'ui': 'UI (optional - procedural versions recommended)',
              'fx': 'FX'}
    for name, w, h, cat, desc in MANIFEST:
        if cat != cur:
            lines.append('\n## ' + titles[cat] + '\n')
            cur = cat
        lines.append('### `%s` - %dx%d, pivot %s\n' % (name, w, h, pivot_for(name)))
        lines.append('```\n' + prompt_for(name, w, h, cat, desc) + '\n```\n')
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print('wrote', OUT)


if __name__ == '__main__':
    main()
