# Farm Tycoon 2D — Design & Technical Contract (v1)

Lead: Claude (director). All agents MUST follow this file exactly. If something is ambiguous, pick the simplest
option consistent with this doc and note it in your final report.

Project root (container): `/home/user/FarmGame`
Unity content root: `Assets/FarmTycoon/` (the user copies this folder into their Unity project's `Assets/`).
Unity version: unknown — code must compile on **Unity 2021.3 LTS … Unity 6**. No packages beyond built-ins
(uGUI `UnityEngine.UI` is allowed; Input System only behind `#if ENABLE_INPUT_SYSTEM`). No TextMeshPro, no DOTween.
Namespace: `FarmTycoon` (UI code: `FarmTycoon.UI`). No asmdef files. C# 9 max (no file-scoped namespaces,
no records, no `new()` target-typed if unsure — keep it conservative C# 8).

**Zero-setup rule:** the game must build itself at runtime. A `[RuntimeInitializeOnLoadMethod(AfterSceneLoad)]`
bootstrap creates everything (camera config, GameManager, world, UI, EventSystem) in ANY scene, including an empty one.
The user just presses Play. All sprites are loaded via `Resources` — no prefabs, no scenes, no ScriptableObjects.

UI language: **Russian**.

---------------------------------------------------------------------------------------------------
## 1. Game design

Original cozy farm-tycoon (top-down 3/4 view, cartoon look: bright greens, warm wood, thatched roofs, a lake to the south).
Core loop: plant crops → harvest → feed production buildings → sell / fulfill orders → coins → buy land plots,
build buildings, hire workers who automate the farm → upgrade.

### World
- Grid `30 x 30` tiles, 1 tile = 1 world unit. Tile (x,y) occupies world rect [x,x+1]×[y,y+1]. Origin bottom-left (0,0).
- Divided into land plots of `6 x 6` tiles → `5 x 5 = 25` plots. Plot index = `py * 5 + px`.
- Start: center plot (px=2, py=2, index 12) owned.
- Outside the grid: south (y from -7 to -1) = sand row at y=-1, water below; west/east/north: dense decorative forest
  2–6 tiles thick (non-interactive), so the map looks like a clearing in a forest by a lake.
- Locked plots: grass tinted darker (multiply color ~0.6), several decorative trees, a "for sale" sign (`obj_sign_sale`)
  in the plot center. Tap → purchase dialog. A plot can be bought only if it is orthogonally adjacent to an owned plot.
- On purchase, the plot gets 3–6 random obstacles (trees/rocks/bushes) that the player clears for coins (gives wood + XP).
- Starting plot contents: Warehouse at (13,17) [2x2], House at (16,17) [2x2], two Fields at (12,13) and (15,13),
  3 obstacles (trees/rocks) scattered on free tiles.

### Currency / items
| itemId | name (ru) | sellPrice | icon |
|---|---|---|---|
| wheat | Пшеница | 4 | icon_wheat |
| carrot | Морковь | 9 | icon_carrot |
| corn | Кукуруза | 12 | icon_corn |
| tomato | Помидор | 18 | icon_tomato |
| pumpkin | Тыква | 40 | icon_pumpkin |
| egg | Яйцо | 15 | icon_egg |
| milk | Молоко | 35 | icon_milk |
| wood | Древесина | 8 | icon_wood |
| bread | Хлеб | 50 | icon_bread |
| cheese | Сыр | 110 | icon_cheese |
| pie | Тыквенный пирог | 160 | icon_pie |

Coins are not an item (State.coins). Start coins: **250**. Items count toward storage capacity (sum of all counts).

### Crops (planted on a Field building)
| cropId | itemId | grow s | seedCost | baseYield | xp | unlockLevel | sprites |
|---|---|---|---|---|---|---|---|
| wheat | wheat | 20 | 5 | 3 | 2 | 1 | crop_wheat_1..3 |
| carrot | carrot | 40 | 10 | 3 | 3 | 2 | crop_carrot_1..3 |
| corn | corn | 60 | 15 | 3 | 4 | 4 | crop_corn_1..3 |
| tomato | tomato | 90 | 25 | 3 | 6 | 6 | crop_tomato_1..3 |
| pumpkin | pumpkin | 150 | 40 | 2 | 10 | 9 | crop_pumpkin_1..3 |
Stage sprite: progress <0.33 → _1, <1 → _2, ripe → _3. Yield = baseYield + (fieldLevel-1).

### Buildings
| id | name (ru) | kind | w×h | cost | wood | unlockLvl | maxCount | recipe (inputs → output, seconds, xp) | sprite |
|---|---|---|---|---|---|---|---|---|---|
| field | Грядка | Field | 2×2 | 40 (+20 per existing field) | 0 | 1 | 24 | — | bld_field |
| warehouse | Склад | Warehouse | 2×2 | 0 | 0 | 1 | 1 (pre-placed, not in shop) | capacity 60 + 40*(lvl-1) | bld_warehouse |
| house | Домик фермера | House | 2×2 | 350 | 5 | 2 | 6 | workerSlots 2 + (lvl-1) | bld_house |
| sawmill | Лесопилка | Producer | 2×2 | 700 | 0 | 3 | 2 | (none) → 1 wood, 40s, 2xp | bld_sawmill |
| coop | Курятник | Producer | 2×2 | 500 | 5 | 3 | 4 | 1 wheat → 2 egg, 30s, 3xp | bld_coop |
| bakery | Пекарня | Producer | 2×2 | 1500 | 15 | 5 | 3 | 3 wheat + 1 egg → 1 bread, 60s, 8xp | bld_bakery |
| barn | Коровник | Producer | 3×2 | 2500 | 20 | 6 | 3 | 2 corn → 1 milk, 45s, 6xp | bld_barn |
| dairy | Сыроварня | Producer | 2×2 | 4000 | 25 | 8 | 2 | 2 milk → 1 cheese, 90s, 12xp | bld_dairy |
| kitchen | Пирожковая | Producer | 2×2 | 6500 | 30 | 10 | 2 | 1 pumpkin + 1 egg + 2 wheat → 1 pie, 120s, 18xp | bld_kitchen |
| flowerbed | Клумба | Decoration | 1×1 | 60 | 0 | 2 | 30 | gives 5 xp once when built | deco_flowerbed |
| scarecrow | Пугало | Decoration | 1×1 | 120 | 2 | 3 | 10 | gives 10 xp once | deco_scarecrow |
| well | Колодец | Decoration | 1×1 | 300 | 5 | 4 | 4 | gives 20 xp once | deco_well |

Building max level 5. Upgrade cost = `round(baseCostForUpgrade * 0.8 * 1.8^(level-1))` where baseCostForUpgrade =
max(def.cost, 300). Upgrade effects: Field +1 yield/level; Producer cycle time / (1 + 0.25*(lvl-1)) and output buffer
cap = 3 + lvl; Warehouse capacity; House worker slots. Decorations not upgradable (maxLevel 1).

Producers: run automatically when inputs are in the warehouse and the output buffer is not full. Starting a cycle
consumes inputs immediately. Finished outputs accumulate in the building buffer (`storedOutput`) and must be collected
(tap or worker) into the warehouse. Collect fails if warehouse is full (toast "Склад полон!").

### Land price
`PlotPrice(ownedCount) = round(300 * 1.45^(ownedCount-1))` rounded to nearest 10.

### Workers
- Capacity = sum of House worker slots. Hire cost = `round(150 * 1.6^currentWorkers)` rounded to 10.
- Worker AI (no pathfinding; straight-line walking at 2.2 tiles/s; small bob animation alternating
  `char_worker_walk1/2`, `char_worker_idle` when standing):
  priority 1: ripe Field not reserved → walk → work 1.0s → Harvest → if player can afford seed, replant `lastCropId`.
  priority 2: Producer with storedOutput>0 not reserved → walk → work 1.0s → Collect.
  else wander randomly within owned plots, idle 1–3s.
- Fields that the player plants manually remember lastCropId.

### Levels / XP
`XpForLevel(L)` (xp needed to go from L to L+1) = `round(25 + 18*(L-1)^1.45)`. Max level 30.
On level-up: +50*L coins bonus, toast "Новый уровень L!", event.

### Orders (the "business")
- 3 order slots. Each order: 1–3 distinct item lines from items the player can currently produce (unlocked crops +
  outputs of buildings the player owns; always at least wheat), amounts scaled by level (2–6 + level/2).
- Reward coins = round(sum(sellPrice*amount) * Random(1.4, 1.8)), reward xp = round(sum(amount) * 1.5) + level.
- Fulfill: removes items, gives rewards, slot regenerates after 20s cooldown (slot shows timer). Skip: slot regenerates
  after 60s cooldown.

### Quests (guided progression, sequential)
1. Посади пшеницу (plant 1 wheat) → 30 coins
2. Собери 10 пшеницы (harvest 10 wheat total) → 50
3. Продай любые товары (sell 1 item) → 50
4. Построй ещё одну грядку (own 3 fields) → 80
5. Достигни 2 уровня → 100
6. Найми работника → 120
7. Построй курятник → 150
8. Выполни заказ → 150
9. Купи участок земли → 300
10. Расчисти 3 препятствия → 200
11. Построй пекарню → 400
12. Достигни 8 уровня → 1000
After the last quest: "Все задания выполнены!" (no more quests).
Quest progress counters are tracked from the moment the quest becomes active (except "own N"/"reach level" which check state).

### Obstacles
Kinds: `tree` (sprites obj_tree_1/obj_tree_2, clear cost 20, gives 2 wood, 3xp), `rock` (obj_rock, cost 40, gives 0 wood,
5xp), `bush` (obj_bush, cost 10, gives 1 wood, 2xp). 1×1 tiles, block building placement.

### Save
JSON (`JsonUtility`) in `PlayerPrefs["FarmTycoon_Save_v1"]`. Autosave every 15 s, OnApplicationPause(true),
OnApplicationQuit. Timers use absolute UTC seconds (`double`, seconds since Unix epoch) so crops/producers progress
while the game is closed (producer: simulate whole cycles offline, max 2 hours).

---------------------------------------------------------------------------------------------------
## 2. Rendering contract

- Orthographic camera, background color #4f8a3c (behind world), orthographicSize default 7, zoom range 3.5–13.
  Camera clamp: world bounds (-4,-8) to (34,34).
- Sprites loaded by `SpriteLibrary` (see §3) at **PPU = 128**. Ground tile = 128×128 px.
- Pivot convention (decided by name prefix):
  - `tile_*`, `icon_*`, `fx_*`: pivot center (0.5,0.5)
  - `bld_*`, `deco_*`, `obj_*`, `crop_*`, `char_*`, `animal_*`: pivot bottom-center (0.5, 0)
  - `ui_*`: pivot center, 9-sliced with borders from table in §3.
- A building of footprint W×H placed at grid origin (x,y) (bottom-left tile) is positioned at world
  `(x + W/2, y)` with its bottom-center pivot. Sprite width = W*128 px; the sprite's bottom 128*H*0.85 px roughly cover the
  footprint; roofs etc. may extend above. Crop overlays use the same position and size (256 px wide) as the field.
- Sorting: ground tiles `sortingOrder = -32000`, locked-plot tint overlays -31000; world objects
  `sortingOrder = -(int)(worldY * 100)` (+1 for crop overlay above field, +5 for bubbles; bubbles/progress bars use +3000
  above so they are never hidden).
- Shadows are baked into sprites.

## 3. Shared code contracts (exact signatures)

### `FarmTycoon.SpriteLibrary` (static) — file `Scripts/Art/SpriteLibrary.cs` (owned by CORE agent)
```csharp
public static class SpriteLibrary {
    public const float PPU = 128f;
    public static Sprite Get(string name);        // cached; Resources.Load<Texture2D>("FarmTycoon/Sprites/" + name)
                                                  // then Sprite.Create with pivot/border by prefix, FullRect mesh,
                                                  // FilterMode.Bilinear. If missing: generated magenta-ish placeholder
                                                  // texture (64x64 colored by name hash) + one Debug.LogWarning per name.
    public static Sprite White { get; }           // 4x4 white sprite, pivot left-center (0,0.5), PPU 4 (=1 unit wide)
    public static Sprite Circle { get; }          // generated 64x64 white anti-aliased circle, pivot center, PPU 64
}
```
9-slice borders (px, all four sides): `ui_panel` 40, `ui_panel_dark` 40, `ui_button_green|yellow|red|blue|gray` 28,
`ui_bar_bg` 14, `ui_bar_fill` 14, `ui_slot` 24, `ui_tab` 24. Other `ui_*` sprites: no border.

### `FarmTycoon.Fonts` (static) — `Scripts/Art/Fonts.cs` (owned by UI agent)
`public static Font Main { get; }` — tries `Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf")` in try/catch, then
"Arial.ttf", then `Font.CreateDynamicFontFromOSFont(new[]{"Arial","Segoe UI","Roboto"}, 32)`.

### Data — `Scripts/Data/Defs.cs` + `Scripts/Data/Database.cs` (CORE)
```csharp
public enum BuildingKind { Field, Producer, House, Warehouse, Decoration }
[Serializable] public struct ItemAmount { public string itemId; public int amount; public ItemAmount(string id, int a); }
public class ItemDef { public string id; public string name; public int sellPrice; public string icon; }
public class CropDef { public string id; public string itemId; public string name; public float growSeconds;
                       public int seedCost; public int baseYield; public int xp; public int unlockLevel; }
public class RecipeDef { public ItemAmount[] inputs; public ItemAmount output; public float seconds; public int xp; }
public class BuildingDef { public string id; public string name; public string description; public BuildingKind kind;
    public int width; public int height; public int cost; public int woodCost; public int unlockLevel; public int maxCount;
    public int maxLevel; public RecipeDef recipe /*null if none*/; public string sprite; public int xpOnBuild;
    public bool inShop; }
public static class Database {
    public const int GridW = 30, GridH = 30, PlotSize = 6, PlotsX = 5, PlotsY = 5, MaxLevel = 30;
    public static IReadOnlyList<ItemDef> Items { get; }
    public static IReadOnlyList<CropDef> Crops { get; }
    public static IReadOnlyList<BuildingDef> Buildings { get; }
    public static ItemDef GetItem(string id); public static CropDef GetCrop(string id); public static BuildingDef GetBuilding(string id);
    public static int XpForLevel(int level);
    public static int PlotPrice(int ownedCount);
    public static int WorkerHireCost(int currentWorkers);
    public static int UpgradeCost(BuildingDef def, int currentLevel);
}
```

### State — `Scripts/Core/GameState.cs` (CORE). All `[Serializable]`, public fields, JsonUtility-friendly (Lists, no dictionaries).
```csharp
[Serializable] public class BuildingState {
    public int uid; public string defId; public int x, y; public int level = 1;
    // Field:
    public string cropId = "";        // "" = empty
    public double plantTime, readyTime;   // UTC unix seconds
    public string lastCropId = "";
    // Producer:
    public bool producing; public double cycleStart, cycleEnd; public int storedOutput;
    [NonSerialized] public bool reserved;   // worker reservation
}
[Serializable] public class ObstacleState { public int uid; public string kind; public int x, y; public int variant; }
[Serializable] public class OrderState { public List<ItemAmount> items = new List<ItemAmount>(); public int rewardCoins;
    public int rewardXp; public double cooldownUntil; /* >now => slot empty, waiting */ }
[Serializable] public class GameState {
    public int version = 1; public long coins; public int level = 1; public int xp;
    public List<ItemAmount> inventory; public List<int> ownedPlots; public List<BuildingState> buildings;
    public List<ObstacleState> obstacles; public int workers; public List<OrderState> orders;
    public int questIndex; public int questProgress; public int nextUid = 1; public double lastSaveTime;
}
```

### `FarmTycoon.GameManager : MonoBehaviour` — `Scripts/Core/GameManager.cs` (CORE). The ONLY API the UI uses.
```csharp
public static GameManager I { get; private set; }
public GameState State { get; }
public static double Now { get; }                 // UTC unix seconds

// ---- events (UI subscribes) ----
public event Action OnCoinsChanged, OnInventoryChanged, OnXpChanged, OnBuildingsChanged, OnPlotsChanged,
                    OnOrdersChanged, OnWorkersChanged, OnQuestChanged;
public event Action<int> OnLevelUp;                        // new level
public event Action<BuildingState> OnBuildingTapped;       // tap that did not auto-harvest/collect
public event Action<int> OnLockedPlotTapped;               // plot index
public event Action<ObstacleState> OnObstacleTapped;
public event Action<string> OnToast;                       // short message for the player
public event Action<Vector3, string, string> OnFloatingText; // worldPos, text, iconSpriteName (may be null) e.g. ("+3", "icon_wheat")
public event Action<bool> OnPlacementModeChanged;          // true when placement starts, false when ends
public event Action OnPlacementValidityChanged;

// ---- queries ----
public long Coins { get; } public int Level { get; } public int Xp { get; } public int XpToNext { get; }
public int GetItemCount(string itemId);
public int StorageUsed { get; } public int StorageCapacity { get; }
public int WorkerCount { get; } public int WorkerCapacity { get; } public int NextWorkerCost { get; }
public int CountBuildings(string defId);
public int GetBuildCost(string defId);                     // includes field price scaling
public bool IsUnlocked(BuildingDef def); public bool IsUnlocked(CropDef crop);
public bool CanBuild(string defId, out string reason);     // level, maxCount, coins, wood — reason in Russian
public bool IsPlotOwned(int plotIndex); public bool CanBuyPlot(int plotIndex); public int NextPlotPrice { get; }
public float GetProgress(BuildingState b);                 // 0..1 field growth or current producer cycle
public float GetRemainingSeconds(BuildingState b);
public bool IsFieldReady(BuildingState b);
public int GetOutputCap(BuildingState b);                  // producer buffer cap
public float GetCycleSeconds(BuildingState b);             // with level speed bonus
public int GetFieldYield(BuildingState b);
public int GetClearCost(ObstacleState o);
public QuestInfo CurrentQuest { get; }                     // null when all done
public IReadOnlyList<OrderState> Orders { get; }
public bool IsPlacing { get; } public bool PlacementValid { get; } public string PlacingDefId { get; }

// ---- actions (return false + raise OnToast with reason on failure) ----
public bool Plant(BuildingState field, string cropId);
public bool Harvest(BuildingState field);
public bool Collect(BuildingState producer);
public bool Upgrade(BuildingState b);
public bool SellItem(string itemId, int amount);
public bool HireWorker();
public bool BuyPlot(int plotIndex);
public bool ClearObstacle(ObstacleState o);
public bool FulfillOrder(int slot); public void SkipOrder(int slot);
public bool CanFulfillOrder(int slot);
public bool ClaimQuest();                                   // when CurrentQuest.IsComplete
public void BeginPlacement(string defId);                   // ghost appears at screen center, snaps to grid; drag moves it
public bool ConfirmPlacement(); public void CancelPlacement();
public void SaveGame(); public void ResetProgress();        // reset wipes save and rebuilds world
public void DebugAddCoins(int amount);
public void SetInputBlocked(bool blocked);                  // UI calls true while a modal panel is open (no world taps/pans)
```
```csharp
public class QuestInfo { public string title; public int progress; public int target; public int rewardCoins;
                         public bool IsComplete => progress >= target; }
```
Tap behaviour (CORE, in world input): ripe field → Harvest; empty field → OnBuildingTapped; growing field → OnBuildingTapped;
producer with storedOutput>0 → Collect; else OnBuildingTapped. Locked plot tile → OnLockedPlotTapped. Obstacle → OnObstacleTapped.
World taps are ignored when the pointer is over UI (`EventSystem.current.IsPointerOverGameObject` incl. touch id) or input blocked.

### UI entry point — `Scripts/UI/UIRoot.cs` (UI agent)
```csharp
namespace FarmTycoon.UI { public static class UIRoot { public static void Build(GameManager gm); } }
```
CORE bootstrap calls `FarmTycoon.UI.UIRoot.Build(GameManager.I)` after the GameManager initialised its state & world.
UI creates its own Canvas (ScreenSpaceOverlay, CanvasScaler ScaleWithScreenSize 1080×1920, match 0.5) and the
EventSystem (with `InputSystemUIInputModule` under `#if ENABLE_INPUT_SYSTEM`, otherwise `StandaloneInputModule`) if none exists.

### Input — `Scripts/Input/InputHelper.cs` (CORE; UI may use it too)
```csharp
public static class InputHelper {
    public static bool PointerDown { get; }   // this frame (mouse left or first touch began)
    public static bool PointerHeld { get; }
    public static bool PointerUp { get; }
    public static Vector2 PointerPosition { get; }
    public static float ScrollDelta { get; }  // mouse wheel, normalized so one notch ~= 1
    public static int TouchCount { get; }
    public static Vector2 GetTouchPosition(int i);
    public static bool IsPointerOverUI();
}
```
Must work with legacy Input Manager (`ENABLE_LEGACY_INPUT_MANAGER`) AND new Input System (`ENABLE_INPUT_SYSTEM`)
— prefer the new system when both defined.

## 4. Sprite manifest (ART agent) — PNG, RGBA, transparent background, path `Assets/FarmTycoon/Resources/FarmTycoon/Sprites/<name>.png`
Style: bright cartoon "low-poly-ish" flat shading like a cozy mobile farm game. Light from upper-left, 2–3 tone shading
per surface, dark warm outline (#3a2618, ~3 px at final size), soft semi-transparent ground shadow ellipse baked in.
Palette: grass #7cc84a/#6ab33e/#5a9e35, dark pine #2f7d3b/#3f9a46, wood #a0662f/#7a4a22, thatch #f2c94c/#d9a62e,
orange roof #e8813a, stone #b8b2a7, water #3fa9e0/#2b8fd0, sand #f3d58e.

Tiles 128×128 (seamless edges): `tile_grass_1`, `tile_grass_2`, `tile_grass_3`, `tile_sand`, `tile_water_1`, `tile_water_2`,
`tile_shore` (top half sand → bottom half water with foam line), `tile_forest_floor` (darker grass).
Buildings (width = W*128, height may exceed): `bld_field` 256×256 (tilled brown soil rows inside a low wooden fence,
soil area roughly x 20..236, y 18..210 from bottom), `bld_warehouse` 256×300, `bld_house` 256×300 (thatched roof),
`bld_sawmill` 256×280, `bld_coop` 256×260, `bld_bakery` 256×320 (chimney), `bld_barn` 384×320 (red barn),
`bld_dairy` 256×300, `bld_kitchen` 256×300.
Decorations: `deco_flowerbed` 128×110, `deco_scarecrow` 128×200, `deco_well` 128×180.
Crop overlays 256×256, transparent, plants placed in rows inside the field soil area: `crop_{wheat,carrot,corn,tomato,pumpkin}_{1,2,3}`
(1 = sprouts, 2 = growing green, 3 = ripe & colorful).
Obstacles/decor: `obj_tree_1` (round leafy tree) 128×200, `obj_tree_2` (pine) 128×220, `obj_rock` 128×100, `obj_bush` 128×100,
`obj_sign_sale` 128×140 (wooden sign with a coin symbol), `obj_pine_big` 192×300 (forest border).
Characters: `char_worker_idle`, `char_worker_walk1`, `char_worker_walk2` 96×128 (friendly farmer, straw hat, overalls).
Animals (ambient): `animal_chicken` 64×64, `animal_cow` 128×110.
Icons 96×96 (centered, with outline): `icon_coin`, `icon_xp` (star), `icon_wood`, `icon_wheat`, `icon_carrot`, `icon_corn`,
`icon_tomato`, `icon_pumpkin`, `icon_egg`, `icon_milk`, `icon_bread`, `icon_cheese`, `icon_pie`, `icon_worker`, `icon_build`
(hammer), `icon_warehouse` (crate), `icon_orders` (clipboard), `icon_land` (map), `icon_settings` (gear), `icon_clock`,
`icon_check`, `icon_lock`, `icon_upgrade` (up arrow), `icon_quest` (scroll), `icon_close` (x), `icon_storage` (box).
UI (9-slice friendly; corners must stay inside the border): `ui_panel` 128×128 (cream #fff4dc fill, brown #8a5a2b 6px rim,
radius ~32), `ui_panel_dark` 128×128 (semi-transparent dark brown), `ui_button_green|yellow|red|blue|gray` 128×96
(rounded, glossy top, darker bottom lip 8px), `ui_bar_bg` 64×32, `ui_bar_fill` 64×32 (white so it can be tinted),
`ui_slot` 96×96 (rounded inset square), `ui_tab` 128×64, `ui_bubble` 96×110 (white speech bubble pointing down; icon goes inside),
`ui_badge` 48×48 (red circle), `ui_shadow` 128×64 (soft ellipse).
FX: `fx_sparkle` 64×64, `fx_dust` 64×64.

**v2 additions (SPEC_V2, 3D-rendered, pivots in pivots.json):** `bld_dock` / `bld_dock_broken` 768×448 (3×3 pier; local +y edge
= land, runs out over the water; pivot = front vertex (384,0)), `obj_ship` (bow toward screen down-left, −X) / `obj_ship_r`
(bow up-right, +X) 1024×800, pivot (512,240) = hull centre at the waterline, `deco_path_1..3` 256×144 (shop sprite for the
`path` decoration; flat, pivot (128,0), pick the variant by position hash), `fx_cloud_1..3` 512/768/640 wide (alpha 0.9,
pivot centre), icons `icon_ship`, `icon_boost`, `icon_daily`, `icon_move`, `icon_demolish`, `icon_music`, `icon_sound` 96×96.
