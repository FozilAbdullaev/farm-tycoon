# SPEC v2 — next feature wave (adds to SPEC.md + SPEC_ISO.md; same conventions, Russian UI text)

Base branch: `claude/farm-v1` (merged art-3d + gameplay-qa + ui-style). Each agent rebases its branch onto it
(`git fetch origin claude/farm-v1 && git reset --hard origin/claude/farm-v1` at start, before any work) and pushes to its own branch.
Keep `qa/check.sh --all` at 0 errors / 0 warnings / 0 obsolete (restore DLLs with `qa/fetch_libs.sh`; dotnet via `apt-get install -y dotnet-sdk-8.0`).

## Features
1. **Ship & dock (Причал)** — like the reference's ship: a pre-placed dock (`bld_dock`, 3×3, not in shop, not movable) sits on the
   lake edge just outside the start area at grid (14,-3) (its footprint is over water/shore; it is NOT on owned land, placement rules don't apply).
   Unlocks at level 5 (before that the dock shows a broken/locked look via `bld_dock_broken` and tap toasts "Причал откроется на 5 уровне").
   A ship (`obj_ship`, cosmetic, animates sailing in from off-map along the water, docks, sails away) brings a **shipment**: 3 crates, each crate = one item
   line (items from what the player can produce, larger amounts than orders). Filling a crate gives coins+xp immediately; filling all 3 gives a bonus
   (+50% of crate rewards). Ship stays 10 min real time, then leaves; next ship arrives 3 min later. Player may send it off early ("Отправить").
2. **Move & demolish** — BuildingPanel gets "Переместить" (enters placement with the existing building as the ghost; confirm moves it, cancel restores) and
   "Снести" (confirm dialog; refunds 50% of build cost; not allowed for warehouse, dock, or the last house when workers > capacity after removal).
3. **Speed boost (Ускорение ×2)** — like the reference's "X1.5 00:00" card: costs coins (`200 * level`), lasts 3 min; crops grow and producers cycle 2× faster while active.
   Implement as a game-time multiplier: keep absolute UTC timestamps but on activation/expiry re-base remaining times (simplest: when boost starts, for every
   growing field/producing building set end = now + remaining/2; when it ends nothing to do because ends were already shortened… — choose a correct, simple scheme and document it).
4. **Daily reward (Ежедневная награда)** — 7-day streak calendar: 100,150,200,300,400,500 coins, day 7 = 1000 coins + 10 wood. Missing a day resets the streak.
   Popup auto-shows once per day on start (after UI build).
5. **Stone path (Дорожка)** — decoration 1×1, cost 10, unlock 1, maxCount 200, flat (drawn like fields, below standing objects). Sprites `deco_path` (variants _1.._3 picked by position hash).
6. **Juice / FX** — harvest/collect: sparkle burst (`fx_sparkle`) at the building + item/coin icons fly from the world position to the matching HUD pill;
   building placed: dust puff (`fx_dust`); level-up already exists. Soft drifting cloud sprites (`fx_cloud_1..3`, semi-transparent) over the forest at map edges.
7. **Audio** — SFX + one calm looping music track; volume/mute toggles in Settings (persist in PlayerPrefs).

## API additions (GameManager) — CORE implements exactly, UI uses
```csharp
// Ship
public ShipState Ship { get; }                         // null if dock locked
public event Action OnShipChanged;
public bool FillShipCrate(int crateIndex);
public void SendShipAway();
public float ShipSecondsLeft { get; }                  // while docked; 0 otherwise
public float ShipArrivalSecondsLeft { get; }           // while away
// Move / demolish
public bool CanDemolish(BuildingState b, out string reason);
public bool Demolish(BuildingState b);
public void BeginMove(BuildingState b);                // reuses placement mode; IsPlacing true; PlacingDefId = b.defId
public bool IsMoving { get; }
// Boost
public bool BoostActive { get; } public float BoostSecondsLeft { get; } public int BoostCost { get; }
public bool ActivateBoost();
public event Action OnBoostChanged;
// Daily
public DailyRewardInfo Daily { get; }                  // { int streakDay /*1..7*/; bool claimableToday; int[] coins; }
public bool ClaimDaily();
public event Action OnDailyChanged;
// FX hooks (UI listens; CORE raises)
public event Action<Vector3, string, int> OnItemsGained;   // worldPos, itemId or "coins", amount
// Audio hooks: AudioManager subscribes to existing + new events; no CORE dependency on audio.
```
`ShipState`/`ShipCrate` are serializable in GameState: `{ bool docked; double arriveTime, leaveTime; List<ShipCrate> crates }`,
`ShipCrate { string itemId; int amount; int rewardCoins; int rewardXp; bool filled; }`. Daily: `int dailyStreak; long lastDailyClaimDay` (UTC day number).

## Ownership (avoid merge conflicts)
- **CORE (gameplay session)**: Scripts/Core, Data, Systems, World, Input; GameState changes; new events. Also world-side FX (sparkle/dust sprites in world) and clouds.
- **UI (ui session)**: Scripts/UI/** only — ship panel (3 crate cards with have/need, fill buttons, timer, "Отправить"), Move/Снести buttons in BuildingPanel,
  boost card on the right (white rounded "×2  02:41" card like the reference), daily reward popup (7-day calendar), flying icons to HUD pills,
  audio sliders/toggles in Settings that ONLY write PlayerPrefs keys `ft_music_vol` (float 0..1, default 0.6), `ft_sfx_vol` (float, default 0.8), `ft_muted` (int 0/1) and call `PlayerPrefs.Save()` — no reference to AudioManager.
- **ART (art session)**: new sprites `bld_dock` (3×3, wooden pier/dock on water posts), `bld_dock_broken`, `obj_ship` (wooden sailing ship, ~3×5 tiles long,
  facing down-left along the iso axis, plus `obj_ship_r` facing up-right), `deco_path_1..3` (flat stone path 1×1, like the reference's paving),
  `fx_cloud_1..3` (soft white low-poly clouds, 512–768 px wide), `icon_ship`, `icon_boost`, `icon_daily`, `icon_move`, `icon_demolish`, `icon_music`, `icon_sound`;
  update pivots.json; fix the weakest sprites from your previous report. Add `deco_path` to the shop sprites list in docs.
- **AUDIO (new session)**: `Scripts/Audio/AudioManager.cs` (static API: `Init()`, `Play(string sfxName)`, `SetMusicVolume(float)`, `SetSfxVolume(float)`,
  `bool Muted {get;set;}`, persisted in the PlayerPrefs keys `ft_music_vol`, `ft_sfx_vol`, `ft_muted` — and re-reads those keys every 0.5 s so the UI settings take effect without a code dependency; auto-created by a `[RuntimeInitializeOnLoadMethod(AfterSceneLoad)]` of its own that waits for `GameManager.I` then
  subscribes to its events: harvest/collect/coins/level-up/build/order/toast-error/ship/boost/daily/button?), plus `Resources/FarmTycoon/Audio/*.wav`
  generated procedurally with Python (numpy synthesis: soft plucks, pops, coin chimes, whoosh, level-up fanfare, a cozy 60–90 s looping music track
  with gentle chords + melody). UI click sound: AudioManager plays "click" when EventSystem reports a pointer-up over a GameObject with a `UnityEngine.UI.Button` (poll
  in its Update via `EventSystem.current` + InputHelper.PointerUp + raycast) — so UI needs no reference to AudioManager.
