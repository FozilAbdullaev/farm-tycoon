#!/usr/bin/env python3
"""Regenerate every Farm Tycoon sprite (SPEC section 4) + preview images.

Usage (from the project root):
    python3 tools/art/gen_sprites.py            # all sprites + docs/art_preview.png + docs/scene_mockup.png
                                                # + docs/GEMINI_PROMPTS.md
    python3 tools/art/gen_sprites.py tile_ bld_ # only sprites whose names start with these prefixes
    python3 tools/art/gen_sprites.py --no-preview

Requires: Pillow, numpy.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'Assets', 'FarmTycoon', 'Resources', 'FarmTycoon', 'Sprites')
DOCS = os.path.join(ROOT, 'docs')

import artlib  # noqa: E402
import draw_tiles  # noqa: E402,F401
import draw_buildings  # noqa: E402,F401
import draw_crops  # noqa: E402,F401
import draw_nature  # noqa: E402,F401
import draw_chars  # noqa: E402,F401
import draw_icons  # noqa: E402,F401
import draw_ui  # noqa: E402,F401
from manifest import MANIFEST  # noqa: E402


def main(argv):
    preview = '--no-preview' not in argv
    prefixes = [a for a in argv if not a.startswith('--')]
    os.makedirs(OUT, exist_ok=True)
    missing = [m[0] for m in MANIFEST if m[0] not in artlib.REGISTRY]
    if missing:
        print('WARNING: no generator for', missing)
    t0 = time.time()
    n = 0
    for name, w, h, _cat, _desc in MANIFEST:
        if prefixes and not any(name.startswith(p) for p in prefixes):
            continue
        if name not in artlib.REGISTRY:
            continue
        rw, rh, fn = artlib.REGISTRY[name]
        img = fn()
        assert img.size == (w, h) == (rw, rh), (name, img.size, (w, h))
        img = img.convert('RGBA')
        img.save(os.path.join(OUT, name + '.png'), optimize=True)
        n += 1
    print('wrote %d sprites to %s in %.1fs' % (n, OUT, time.time() - t0))
    if preview:
        import preview as pv
        pv.contact_sheet(OUT, os.path.join(DOCS, 'art_preview.png'))
        pv.scene_mockup(OUT, os.path.join(DOCS, 'scene_mockup.png'))
        print('wrote docs/art_preview.png and docs/scene_mockup.png')
    if not prefixes:
        import gen_prompts
        gen_prompts.main()


if __name__ == '__main__':
    main(sys.argv[1:])
