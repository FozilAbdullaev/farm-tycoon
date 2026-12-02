# SPEC addendum v2 — Isometric 3D-rendered look (overrides SPEC.md where they conflict)

The user rejected the flat 2D cartoon art. Target look = the reference: **stylized low-poly 3D, pre-rendered**,
soft daylight, soft shadows, saturated greens, no outlines, **isometric camera** (diamond grid). Think cozy
mobile tycoon rendered in 3D (smooth flat-shaded low-poly facets, slightly rounded chunky shapes, bevels,
warm sunlight from upper-left, gentle ambient occlusion).

## Projection (2:1 dimetric "isometric")
- Grid stays 30×30 tiles, plots 6×6, all game logic in grid coords (x right-up, y left-up on screen).
- Grid → world (Unity units): `wx = (x - y) * 1.0`, `wy = (x + y) * 0.5`. A tile is a diamond 2 units wide, 1 unit tall.
  Grid point (x,y) = a tile CORNER; tile (x,y) occupies corners (x,y)…(x+1,y+1); its center is (x+0.5, y+0.5).
- World → grid (for taps): `x = wy + wx/2`, `y = wy - wx/2`, then floor.
- PPU stays **128**: a ground tile sprite is a **256×128** diamond (opaque inside the diamond, transparent corners).
- **All building/decoration footprints are square** (field 2×2, buildings 2×2, barn **3×3**, decorations 1×1, obstacles 1×1).
  Sprite canvas width = **N*256 px** for an N×N footprint; the footprint's lowest diamond vertex (grid corner (x,y) of the
  footprint origin) lies at the **bottom-center of the canvas** → pivot (0.5, 0); world position = GridToWorld(x, y).
  Height of canvas = whatever the model needs (multiple of 4 px), with the diamond's bottom vertex at canvas row 0
  (allow a few px of shadow below? NO — keep the bottom vertex exactly at the bottom edge; shadows fall up-right/inside).
- Characters/animals/trees/rocks (1×1): canvas 256 px wide (or narrower centered, e.g. 128 for workers), pivot bottom-center
  placed at the CENTER of their tile minus 0.5 unit in y?? — simpler rule: objects standing on a tile are placed at
  GridToWorld(x+0.5, y+0.5) with a pivot at the object's ground contact point = canvas bottom-center + `groundOffsetPx`
  defined per sprite in `Resources/FarmTycoon/Sprites/pivots.json` (`{"name": {"px": x, "py": y}}` in pixels from bottom-left).
  If a sprite is listed in pivots.json, SpriteLibrary uses that pivot instead of the prefix rule. ART writes this file for
  every non-tile sprite (buildings: px = width/2, py = 0).
- Sorting: `sortingOrder = -(int)(worldY_of_sort_point * 100)`; sort point for footprints = world position of the footprint's
  FRONT (lowest) vertex; for units = their feet. Ground tiles far below (-32000), fields flat as now.
- Camera: same orthographic camera, no rotation (the projection is baked into sprites). Clamp to the diamond map bounds.

## Render setup (ART) — Blender (headless) or equivalent
- Orthographic camera, rotation X = 60°, Z = 45° (looking down at 30° elevation; Blender default axes, camera looking toward +X+Y),
  so 1 Blender unit tile renders as a 256×128 px diamond → `ortho_scale = render_width_px / 181.0193` (256/√2 px per unit).
- Lighting: sun from upper-left of the screen (strength ~3–4, slightly warm), soft sky ambient (world color light blue ~0.6),
  soft shadows (sun angle ~8–12°). Film transparent; shadows via a shadow-catcher ground plane so they stay in the PNG with alpha.
- Materials: flat-shaded low-poly, mostly Principled BSDF with roughness ~0.8, saturated palette from SPEC.md, subtle vertex/face
  colour variation. Light AO. Filmic/AgX "Standard" view transform so colours stay saturated (use "Standard").
- Render 2× size then downscale to final (antialias), or use enough samples + denoise.

## Sprite set changes vs SPEC.md §4
- Tiles become 256×128 diamonds: `tile_grass_1..3`, `tile_sand`, `tile_water_1..2`, `tile_shore_*` variants optional,
  `tile_forest_floor`. (A slight side thickness under the diamond is NOT used — flat.)
- `bld_barn` footprint 3×3 → 768 px wide.
- Crop overlays: same canvas/pivot as `bld_field` (512 px wide for 2×2), plants on the field soil.
- Icons: render the 3D items (wheat sheaf, carrot, egg, coin…) at 3/4 angle, 96×96 → keep names.
- UI 9-slice sprites (`ui_*`) stay as they are (flat clean UI is fine and matches the reference's simple UI).
