# CORE notes

## Isometric (SPEC_ISO) — current
- **Projection:** `World/Iso.cs` handles it, everywhere. `GridToWorld(x,y) = ((x-y), (x+y)/2)`. `WorldToGrid(w) = (wy + wx/2, wy - wx/2)`. The other helpers are `WorldToTile`, `TileCenter`, `FootprintBase`, `FootprintCenter`, `SortOrder`, `SortOrderGrid`. All game logic stays in grid coordinates.
- **Ground:** 256×128 diamond tiles at `TileCenter(x,y)`. The lake is on the y<0 side (bottom-right of the screen) and the forest on x<0 (sparse, front-left), x≥30 and y≥30.
- **Locked plots:** tinted with `SpriteLibrary.Diamond`, a generated 2×1-unit diamond scaled by 6. The placement footprint highlight uses the same diamond, scaled N.
- **Buildings:** placed at `GridToWorld(x,y)`, the footprint's front vertex, with a bottom-center pivot. 1×1 objects, workers and animals stand at tile centers or move in grid space. The barn is now **3×3**.
- **`pivots.json`:** optional file at `Resources/FarmTycoon/Sprites/pivots.json`, format `{"items":[{"name":"obj_tree_1","px":128,"py":20}]}`, pixels from the bottom-left. It overrides the prefix pivot. JsonUtility cannot read a `{"name":{...}}` dictionary, so the file must use this wrapper.
- **Sorting:** `-(int)(worldY*100)` of the sort point. **Deviation:** the sort point for buildings is the *footprint center*, not the front vertex. With the front vertex, a worker standing beside a building's front face would draw behind it. For equal-size buildings the order is the same either way. Units sort by their feet; fields stay flat.
- **Hit testing:** the footprint diamond is tested in grid space, then the inset sprite rect above it, then the bubble. The frontmost hit (lowest sort y) wins.
- **Camera:** starts at world (0,14), which is the start-plot center (0,15) nudged down. Its *center* is clamped in grid space to [-1..31]×[-4..31], which is the map diamond. On landscape screens, max zoom-out is limited to about 36 units of view width.
- **Placeholders:** when a sprite is missing, the placeholder matches its iso size (tiles become diamond placeholders, `bld_` sprites are 2N units wide). Old flat sprites still load; they just look off until they are re-rendered.

---
(Below: original notes; positions/sorting statements are superseded by the section above.)

## Files (`Assets/FarmTycoon/Scripts/`)
- `Core/GameBootstrap.cs`: AfterSceneLoad entry point. Reuses `Camera.main` or creates one, makes it orthographic, size 7, at (15,12,-10), background #4f8a3c, near/far 0.1/100. It turns off URP post-processing through reflection (`UniversalAdditionalCameraData.renderPostProcessing`) and disables every `Volume`. It then creates "FarmTycoon" + GameManager, calls `Initialize()` and `UIRoot.Build(GameManager.I)` (once, inside try/catch), and sets targetFrameRate to 60.
- `Core/GameManager.cs`: the facade (SPEC §3 API, exact). `Core/GameState.cs`: save data.
- `Data/Defs.cs`, `Data/Database.cs`: all SPEC §1 tables and formulas, plus `ObstacleDef` / `Database.GetObstacle`.
- `Systems/`: `Economy` (inventory and storage helpers), `ProductionSystem` (producer cycles and the offline simulation), `OrderSystem`, `QuestSystem` (+ `QuestInfo`), `SaveSystem`.
- `World/`:
  - `WorldGrid`: occupancy, plots and coordinates.
  - `WorldRenderer`: ground, forest, lake and the locked-plot layer.
  - `WorldObjects`: syncs the views and does hit testing.
  - `BuildingView`, `ObstacleView`.
  - `WorkerAgent` (+ `WorkerManager`).
  - `AmbientAnimals`.
  - `PlacementController`.
  - `CameraController`.
  - `WorldInput`: gestures and tap dispatch.
  - `WorldFx`: sparkle/dust puffs.
- `Input/InputHelper.cs`: uses the new Input System when `ENABLE_INPUT_SYSTEM` is defined. Otherwise it uses legacy input, which is never touched when the new system is on.
- `Art/SpriteLibrary.cs`: implements the SPEC API. It also adds `SpriteMaterial` (shared unlit material: URP `2D/Sprite-Unlit-Default`, falling back to `Sprites/Default`), `AddRenderer(go, sprite, order)` and `CreateSprite(...)`. Every world SpriteRenderer goes through these.

## Deviations from SPEC
1. **Start layout:** the Warehouse is at **(13,16)** and the House at **(16,16)**, not y=17. A 2×2 at y=17 would stick out of the start plot (y 12..17) into a locked plot. The fields are at (12,13) and (15,13) as specified.
2. **Field sorting:** fields and their crop overlays are *flat*: `sortingOrder = -20000 - y*10`, above ground and tint but below every standing object. Workers, animals and buildings in front of or on a field are therefore never hidden. Everything else follows §2. The placement footprint highlight is drawn at -15000.
3. **Orders:** items with `sellPrice >= 50` (bread, cheese, pie) get their amount divided by 3, with a minimum of 1. The total of an order is capped at 70% of storage capacity so it stays achievable.
4. **Producer storage:** `storedOutput` counts **items**, not cycles. A cycle starts only if `storedOutput + output.amount <= 3+lvl`. Recipe XP is granted **on collect**: `recipe.xp × items/output.amount`, minimum 1.
5. **Collect when storage is nearly full:** Collect takes as many items as fit, then toasts "Склад полон!". It fails only when storage is completely full.
6. **Quest checks:** "Найми работника" checks state (workers ≥ 1). "Построй курятник/пекарню" check state (count ≥ 1). Plant, harvest, sell, fulfill, buy plot and clear are counters that start when the quest becomes active.
7. **Offline catch-up:** producers are simulated one building at a time, in list order, when inputs are shared. The same catch-up also runs after `OnApplicationPause(false)`.
8. **Camera start:** the camera starts at (15,12) as the lead asked, slightly south of the start-plot center, which leaves room for the HUD.

## For UI
- **`XpToNext`:** the XP needed for the whole current level, i.e. `XpForLevel(Level)`. `Xp` is the progress inside that level, so the bar is `Xp / XpToNext`.
- **`CanBuyPlot`:** checks only that the plot is not owned and is adjacent to an owned plot. It does **not** check coins. `BuyPlot` toasts "Недостаточно монет" itself.
- **`CurrentQuest`:** returns a cached `QuestInfo` that is refreshed before `OnQuestChanged` fires. It is `null` when all quests are done (show "Все задания выполнены!").
- **Orders:** a slot is empty when `items.Count == 0`; show a timer to `cooldownUntil`. Slots regenerate automatically and fire `OnOrdersChanged`.
- **Reset:** `ResetProgress()` fires every change event plus `OnObstaclesChanged` and `OnWorldRebuilt`, but **not** `OnLevelUp`, so no celebration plays. The level display should therefore also refresh on `OnXpChanged`.
- **Floating texts:** `OnFloatingText` texts raised in the same frame are already stacked upward by 0.45 units. The icon can be `icon_xp`, `icon_coin`, `icon_wood` or an item icon.
- **Tap detection:** world taps are ignored when an EventSystem raycast hits any UI graphic. Keep `raycastTarget = false` on full-screen or decorative graphics such as floating texts and toasts, or world taps will die.
- **Extra public members** (optional for UI): `StorageFree`, `GetFieldYield(b, cropId)`, `IsLive`, `DefOf`, `Toast(string)`, the events `OnObstaclesChanged`/`OnBuildingPop`/`OnWorldRebuilt`, and `Initialized`/`InputBlocked`.

## For ART
Characters (`char_worker_*`) and animals are assumed to face **right**; the code sets `flipX` when they walk left.
