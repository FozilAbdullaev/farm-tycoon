"""Sprite manifest (SPEC section 4): name, width, height, category, short visual description.

The description is reused for the Gemini prompts (tools/art/gen_prompts.py).
Pivot convention by prefix (SPEC section 2):
  tile_/icon_/fx_ -> center; bld_/deco_/obj_/crop_/char_/animal_ -> bottom-center; ui_ -> center (9-slice).
"""

MANIFEST = [
    # ---- tiles
    ('tile_grass_1', 128, 128, 'tile', 'bright cartoon lawn grass, mostly flat colour #7cc84a with subtle lighter/darker patches and a few tiny grass tufts'),
    ('tile_grass_2', 128, 128, 'tile', 'bright cartoon lawn grass #7cc84a with a few tiny grass tufts and 3-4 tiny white and yellow wildflowers'),
    ('tile_grass_3', 128, 128, 'tile', 'bright cartoon lawn grass #7cc84a with small clover patches, grass tufts and one tiny grey pebble'),
    ('tile_sand', 128, 128, 'tile', 'warm beach sand #f3d58e with fine speckles and one or two tiny seashells'),
    ('tile_water_1', 128, 128, 'tile', 'calm lake water, blue #3fa9e0 to #2b8fd0 with soft light ripple lines and small sparkles (animation frame 1)'),
    ('tile_water_2', 128, 128, 'tile', 'calm lake water, blue #3fa9e0 to #2b8fd0 with soft light ripple lines shifted slightly (animation frame 2 of the same water)'),
    ('tile_shore', 128, 128, 'tile', 'shoreline: top half warm beach sand, bottom half lake water, separated by a gently wavy white foam line running left to right, darker wet sand just above the foam'),
    ('tile_forest_floor', 128, 128, 'tile', 'shady forest floor: darker grass #4f8a3c with scattered pine needles and dark moss spots'),
    # ---- buildings
    ('bld_field', 256, 256, 'building', 'a 2x2 tile farm plot: dark tilled brown soil with 5 horizontal furrow rows, surrounded by a low rustic wooden fence of short posts and rails; empty (no plants)'),
    ('bld_warehouse', 256, 300, 'building', 'a big wooden storage barn/warehouse with warm wood plank walls, a large double door with X-bracing, orange tile hip roof, a few crates and sacks beside the door'),
    ('bld_house', 256, 300, 'building', 'a cozy farmer cottage with cream plaster walls and wooden beams, a thick yellow thatched roof (ridge running front-to-back, gable facing the viewer), green wooden door, two windows with flower boxes, a stone chimney'),
    ('bld_sawmill', 256, 280, 'building', 'a small open-sided wooden sawmill shed with a plank roof, a big round circular saw blade on a workbench, a pile of logs and a stack of planks'),
    ('bld_coop', 256, 260, 'building', 'a small wooden chicken coop with a yellow thatched roof, a little arched hen door with a wooden ramp, nest window, some straw on the ground'),
    ('bld_bakery', 256, 320, 'building', 'a charming village bakery with stone lower walls and cream plaster upper walls, orange tile roof, a tall brick chimney, a round bread sign and a big front window showing loaves'),
    ('bld_barn', 384, 320, 'building', 'a classic red cow barn (3 tiles wide) with white trim, dark red gambrel roof, big white-X barn doors, a hayloft door with hay sticking out'),
    ('bld_dairy', 256, 300, 'building', 'a small white-and-blue dairy / cheese house with a yellow thatched roof, a door, a window, metal milk cans and a cheese wheel by the entrance'),
    ('bld_kitchen', 256, 300, 'building', 'a cute pie shop kitchen with cream walls, orange tile roof, a red-and-white striped awning over a counter window, a small chimney, and a pie sign'),
    # ---- decorations
    ('deco_flowerbed', 128, 110, 'deco', 'a small rectangular flower bed with a low wooden border full of colourful flowers (red, yellow, orange, white) and green leaves'),
    ('deco_scarecrow', 128, 200, 'deco', 'a friendly scarecrow on a wooden post: straw hat, burlap sack head with a smile, patched plaid shirt, straw sticking out of the sleeves'),
    ('deco_well', 128, 180, 'deco', 'a round stone water well with a small wooden roof on two posts, a crank and a wooden bucket'),
    # ---- crops (overlays drawn on top of bld_field, same 256x256 canvas)
    ('crop_wheat_1', 256, 256, 'crop', 'tiny green wheat sprouts planted in 5 neat horizontal rows'),
    ('crop_wheat_2', 256, 256, 'crop', 'young green wheat stalks, knee-high, in 5 neat horizontal rows'),
    ('crop_wheat_3', 256, 256, 'crop', 'ripe golden wheat with full ears, dense, in 5 neat horizontal rows'),
    ('crop_carrot_1', 256, 256, 'crop', 'tiny carrot seedlings (two little leaves each) in 5 neat horizontal rows'),
    ('crop_carrot_2', 256, 256, 'crop', 'leafy green feathery carrot tops in 5 neat horizontal rows'),
    ('crop_carrot_3', 256, 256, 'crop', 'ripe carrots: bushy green tops with bright orange carrot shoulders poking out of the soil, 5 neat rows'),
    ('crop_corn_1', 256, 256, 'crop', 'small corn seedlings in 5 neat horizontal rows'),
    ('crop_corn_2', 256, 256, 'crop', 'tall green corn stalks with long leaves, no cobs yet, 5 neat rows'),
    ('crop_corn_3', 256, 256, 'crop', 'ripe tall corn stalks with yellow cobs peeking out of green husks and golden tassels, 5 neat rows'),
    ('crop_tomato_1', 256, 256, 'crop', 'small tomato seedlings in 5 neat horizontal rows'),
    ('crop_tomato_2', 256, 256, 'crop', 'bushy green tomato plants tied to small wooden stakes with tiny green tomatoes, 5 rows'),
    ('crop_tomato_3', 256, 256, 'crop', 'bushy tomato plants on wooden stakes covered in shiny ripe red tomatoes, 5 rows'),
    ('crop_pumpkin_1', 256, 256, 'crop', 'small pumpkin sprouts with round leaves in 3 rows'),
    ('crop_pumpkin_2', 256, 256, 'crop', 'spreading pumpkin vines with big green leaves, yellow flowers and small green pumpkins, 3 rows'),
    ('crop_pumpkin_3', 256, 256, 'crop', 'big ripe orange pumpkins among green vine leaves, 3 rows'),
    # ---- obstacles / nature
    ('obj_tree_1', 128, 200, 'object', 'a round leafy deciduous tree with a chunky brown trunk and a big fluffy green crown'),
    ('obj_tree_2', 128, 220, 'object', 'a tall cartoon pine / fir tree with 4 stacked dark-green tiers and a short brown trunk'),
    ('obj_rock', 128, 100, 'object', 'a chunky grey boulder with flat faceted faces and a little moss'),
    ('obj_bush', 128, 100, 'object', 'a round green shrub bush with a few red berries'),
    ('obj_sign_sale', 128, 140, 'object', 'a wooden signpost with a square board showing a big gold coin symbol (land for sale sign)'),
    ('obj_pine_big', 192, 300, 'object', 'a very large dark-green pine tree for the forest border, 5 stacked tiers, short trunk'),
    # ---- characters / animals
    ('char_worker_idle', 96, 128, 'char', 'a friendly chibi farmer worker standing, facing the viewer: big straw hat, blue denim overalls over a red shirt, brown boots'),
    ('char_worker_walk1', 96, 128, 'char', 'the same chibi farmer worker walking toward the viewer, left foot forward, right arm forward (walk frame 1)'),
    ('char_worker_walk2', 96, 128, 'char', 'the same chibi farmer worker walking toward the viewer, right foot forward, left arm forward (walk frame 2)'),
    ('animal_chicken', 64, 64, 'animal', 'a plump white cartoon hen with a red comb and yellow beak, side 3/4 view facing left'),
    ('animal_cow', 128, 110, 'animal', 'a cute cartoon dairy cow, white with black patches, pink snout, small horns, side 3/4 view facing left'),
    # ---- icons
    ('icon_coin', 96, 96, 'icon', 'a shiny gold coin with a raised rim and an embossed star'),
    ('icon_xp', 96, 96, 'icon', 'a chunky bright sky-blue five-pointed star (experience points)'),
    ('icon_wood', 96, 96, 'icon', 'three stacked brown wooden logs showing their round cut ends with rings'),
    ('icon_wheat', 96, 96, 'icon', 'a bundle of golden wheat ears tied with a string'),
    ('icon_carrot', 96, 96, 'icon', 'a bright orange carrot with green leafy top, diagonal'),
    ('icon_corn', 96, 96, 'icon', 'a yellow corn cob with green husk leaves peeled back, diagonal'),
    ('icon_tomato', 96, 96, 'icon', 'a shiny ripe red tomato with a green star-shaped stem'),
    ('icon_pumpkin', 96, 96, 'icon', 'a round orange pumpkin with ribs and a short green stem'),
    ('icon_egg', 96, 96, 'icon', 'a single cream-white chicken egg with a soft highlight'),
    ('icon_milk', 96, 96, 'icon', 'a glass bottle of milk with a blue cap'),
    ('icon_bread', 96, 96, 'icon', 'a golden-brown loaf of bread with diagonal scoring'),
    ('icon_cheese', 96, 96, 'icon', 'a yellow wedge of cheese with round holes'),
    ('icon_pie', 96, 96, 'icon', 'a whole pumpkin pie in a crimped golden crust, seen from slightly above'),
    ('icon_worker', 96, 96, 'icon', 'head and shoulders of a friendly farmer with a straw hat'),
    ('icon_build', 96, 96, 'icon', 'a wooden-handled hammer with a grey steel head, diagonal'),
    ('icon_warehouse', 96, 96, 'icon', 'a wooden storage crate with planks and darker frame, slight 3/4 view'),
    ('icon_orders', 96, 96, 'icon', 'a clipboard with a paper list and a metal clip'),
    ('icon_land', 96, 96, 'icon', 'a folded paper treasure-style map with green land and a red X'),
    ('icon_settings', 96, 96, 'icon', 'a grey metal gear cog'),
    ('icon_clock', 96, 96, 'icon', 'a round alarm-style clock with a white face and hands'),
    ('icon_check', 96, 96, 'icon', 'a bold green check mark'),
    ('icon_lock', 96, 96, 'icon', 'a golden padlock, closed'),
    ('icon_upgrade', 96, 96, 'icon', 'a bold green upward arrow'),
    ('icon_quest', 96, 96, 'icon', 'a rolled parchment scroll with a red wax seal'),
    ('icon_close', 96, 96, 'icon', 'a bold red X (close button symbol)'),
    ('icon_storage', 96, 96, 'icon', 'an open cardboard box'),
    # ---- UI
    ('ui_panel', 128, 128, 'ui', 'rounded rectangle panel, cream #fff4dc fill, 6px brown #8a5a2b rim, corner radius 32'),
    ('ui_panel_dark', 128, 128, 'ui', 'rounded rectangle panel, semi-transparent dark brown, corner radius 32'),
    ('ui_button_green', 128, 96, 'ui', 'rounded glossy green game button with a darker bottom lip'),
    ('ui_button_yellow', 128, 96, 'ui', 'rounded glossy yellow game button with a darker bottom lip'),
    ('ui_button_red', 128, 96, 'ui', 'rounded glossy red game button with a darker bottom lip'),
    ('ui_button_blue', 128, 96, 'ui', 'rounded glossy blue game button with a darker bottom lip'),
    ('ui_button_gray', 128, 96, 'ui', 'rounded glossy grey game button with a darker bottom lip'),
    ('ui_bar_bg', 64, 32, 'ui', 'rounded dark inset progress bar background'),
    ('ui_bar_fill', 64, 32, 'ui', 'rounded white progress bar fill with soft gloss (tinted in engine)'),
    ('ui_slot', 96, 96, 'ui', 'rounded inset square item slot, light beige with inner shadow'),
    ('ui_tab', 128, 64, 'ui', 'tab button with rounded top corners'),
    ('ui_bubble', 96, 110, 'ui', 'white rounded speech bubble with a small tail pointing down'),
    ('ui_badge', 48, 48, 'ui', 'small red notification circle with white rim'),
    ('ui_shadow', 128, 64, 'ui', 'soft black blurred ellipse shadow'),
    # ---- FX
    ('fx_sparkle', 64, 64, 'fx', 'a bright four-pointed white-yellow sparkle star with a soft glow'),
    ('fx_dust', 64, 64, 'fx', 'a small puff of light beige dust cloud'),
]

NAMES = [m[0] for m in MANIFEST]


def pivot_for(name):
    if name.startswith(('tile_', 'icon_', 'fx_', 'ui_')):
        return 'center'
    return 'bottom'
