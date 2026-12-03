# CORE notes

## v2 wave (SPEC_V2) — current
**Save format v2** (`GameState.version = 2`, `GameState.CurrentVersion`). New fields: `ship` (ShipState), `boostUntil`,
`dailyStreak`, `lastDailyClaimDay`. `SaveSystem.Load` runs `Migrate()` for `version < 2` (logs "Save migrated v1 -> v2"),
then `Sanitize()`, which also guarantees exactly one dock at (14,-3) via `EnsureDock()` (so v1 saves get the dock).
JsonUtility cannot store null: an untouched ship is `!docked && arriveTime == 0`.

**New GameManager API** (exactly SPEC_V2) + extras:
- Ship: `Ship` (null while level < 5), `OnShipChanged`, `FillShipCrate(i)`, `SendShipAway()`, `ShipSecondsLeft`, `ShipArrivalSecondsLeft`.
  Extra: `DockBuilding`, `ShipView`.
- Move/demolish: `CanDemolish(b, out reason)`, `Demolish(b)`, `BeginMove(b)`, `IsMoving`. Extra: `DemolishRefund(b)` (for the confirm dialog), `MoveBuilding` (called by placement).
- Boost: `BoostActive`, `BoostSecondsLeft`, `BoostCost` (= 200 × level), `ActivateBoost()`, `OnBoostChanged` (start and expiry).
- Daily: `Daily` (`DailyRewardInfo { streakDay, claimableToday, coins[7], day7Wood }`), `ClaimDaily()`, `OnDailyChanged` (claim, reset, new UTC day).
- FX: `OnItemsGained(worldPos, id, amount)` — id is an itemId, `"coins"`, `"wood"` (an item) or `"xp"` (every XP gain). Raised on harvest, collect, obstacle wood, sell, order,
  quest claim, level-up bonus, ship crate, demolish refund, daily. Sources without a world position (sell/order/quest/daily/level-up)
  use the world point at the screen center.

**Dock & ship.** `dock` is a `BuildingKind.Dock` building (3×3, not in shop, not movable/demolishable, maxLevel 1) at grid (14,-3):
outside the 30×30 grid, so `WorldGrid` ignores it (no occupancy, placement rules don't apply). Sprite `bld_dock_broken` below level 5,
`bld_dock` from level 5 (`Database.SpriteFor`, refreshed on `OnBuildingsChanged`, which is raised on the unlock level-up).
Tapping it always raises `OnBuildingTapped(dock)` (defId "dock"); the UI shows the lock toast when `Ship == null`, else the ship panel.
`Daily.streakDay` = the calendar day (1..7) claimed today: while claimable, days < streakDay are collected; after claiming, days <= streakDay. The ship timeline (`Systems/ShipSystem.cs`) is absolute UTC: first ship 20 s after unlock,
docked 10 min, away 3 min; long absences skip whole missed cycles. 3 crates from `OrderSystem.AvailableItems`, amount 5..10+level
(÷2 for price ≥ 30, ÷4 for price ≥ 50, ≤ 50% storage), reward coins = price×amount×U(1.5,1.9), xp = 1.5×amount + level/2.
Filling all 3 adds +50% of the crates' coins and xp, then the ship leaves 4 s later. `World/ShipView.cs`: sails in along the lane
y = -4.9 from far up-right (sprite `obj_ship`, faces down-left), bobs at the dock, sails back up-right (`obj_ship_r`); 10 s each way.
Tapping the ship = tapping the dock. The dock shows an `icon_ship` bubble while the ship is in and crates remain.

**Move.** `BeginMove` reuses placement mode (`PlacementController.Moving`); the building's view is hidden and the ghost starts at its spot.
Validity uses `WorldGrid.CanPlace(..., ignoreUid)`, so its own tiles count as free. Confirm → `MoveBuilding` (state x/y only; crops,
cycles and level are kept), Cancel → view shown again, nothing changed. Workers drop a job whose building moved.
**Demolish.** Refund 50% of the price paid for the last building of that type (fields: 40 + 20×(count−1)); finished producer output that
fits goes to the warehouse; not allowed for warehouse/dock, nor for a house if workers would exceed capacity.

**Speed boost — chosen scheme** (`Systems/BoostSystem.cs`). Times stay absolute; the boost window `[t, boostUntil)` is folded in when an end
time is computed: real duration for `d` game-seconds starting at `t` with `L = boostUntil − t` left is `d/2` if `d ≤ 2L`, else `d − L`.
Used for new crops (`PlantInternal`) and producer cycles (`TryStartCycle`, so offline catch-up is exact too). On activation every running
timer is re-based from now the same way, moving its start time so the progress fraction stays continuous. Nothing happens on expiry.
Re-activation while active is refused. Unit-tested outside Unity (durations, rebase continuity).

**Daily reward** (`Systems/DailySystem.cs`): UTC day numbers. Claimable once per day; consecutive days advance 1..7 then wrap to 1;
a missed day restarts at 1. Day 7 also gives 10 wood (as much as fits). The claim saves immediately.

**Stone path** `path`: Decoration 1×1, 10 coins, level 1, max 200, `flat = true` (sorted like fields, footprint-only hit test),
sprite `deco_path_1..3` by position hash (`variantPrefix`; ghost/shop use `deco_path_1`).

**FX / clouds.** Harvest/collect: sparkle + small sparkle burst. Build: dust puff + the view's dust burst. Move/demolish: dust burst.
`World/WorldClouds.cs`: 6 clouds drifting in world +x inside bands over the back forest and the front-left forest, fading at band ends,
sortingOrder 4500 (above the ghost's 4000). Uses `fx_cloud_1..3` if present, else soft circle puffs (never magenta placeholders).

**Self-test** (`Farm Tycoon/Run Self-Test`, F9) also reports save version, ship/boost/daily status and the v2 sprites.

---
## v1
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
