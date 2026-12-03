using System;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace FarmTycoon
{
    /// <summary>
    /// Game facade: owns the GameState, runs the simulation and exposes the ONLY API the UI uses (SPEC §3).
    /// Every state mutation goes through here and raises the matching change events.
    /// </summary>
    public class GameManager : MonoBehaviour
    {
        public static GameManager I { get; private set; }
        static readonly DateTime Epoch = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc);

        /// <summary>UTC unix seconds.</summary>
        public static double Now { get { return (DateTime.UtcNow - Epoch).TotalSeconds; } }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { I = null; }

        // ---- events (UI subscribes) ----
        public event Action OnCoinsChanged, OnInventoryChanged, OnXpChanged, OnBuildingsChanged, OnPlotsChanged,
                            OnOrdersChanged, OnWorkersChanged, OnQuestChanged;
        public event Action<int> OnLevelUp;                          // new level
        public event Action<BuildingState> OnBuildingTapped;         // tap that did not auto-harvest/collect
        public event Action<int> OnLockedPlotTapped;                 // plot index
        public event Action<ObstacleState> OnObstacleTapped;
        public event Action<string> OnToast;                         // short message for the player
        public event Action<Vector3, string, string> OnFloatingText; // worldPos, text, icon sprite name (may be null)
        public event Action<bool> OnPlacementModeChanged;
        public event Action OnPlacementValidityChanged;

        // ---- extra events (world side; UI may ignore) ----
        public event Action OnObstaclesChanged;
        public event Action<int> OnBuildingPop;     // building uid: view plays a squash animation
        public event Action OnWorldRebuilt;         // after ResetProgress rebuilt everything

        // ---- v2 events (SPEC_V2) ----
        public event Action OnShipChanged;          // arrived / left / crate filled / dock unlocked
        public event Action OnBoostChanged;         // boost started or expired
        public event Action OnDailyChanged;         // claimed, or a new UTC day began
        /// <summary>FX hook: something was gained at a world position. id = itemId or "coins".</summary>
        public event Action<Vector3, string, int> OnItemsGained;

        // Camera start (WORLD coords): center of the start plot = Iso.GridToWorld(15,15) = (0,15), nudged down for the HUD.
        public const float StartCameraX = 0f, StartCameraY = 14f;

        GameState state;
        readonly WorldGrid grid = new WorldGrid();
        readonly QuestInfo questInfo = new QuestInfo();
        bool questValid;
        int lastQuestIndex = -1, lastQuestProgress = -1;
        bool lastQuestComplete;
        bool inputBlocked;
        float autosaveTimer;
        double offlineSeconds;
        double pauseTime;
        int floatFrame = -1, floatStack;
        bool lastBoostActive;
        long lastDay;
        readonly DailyRewardInfo dailyInfo = new DailyRewardInfo();

        public GameState State { get { return state; } }
        public WorldGrid Grid { get { return grid; } }
        public bool Initialized { get; private set; }
        public bool InputBlocked { get { return inputBlocked; } }

        public WorldRenderer WorldRenderer { get; private set; }
        public WorldObjects WorldObjects { get; private set; }
        public WorkerManager Workers { get; private set; }
        public AmbientAnimals Animals { get; private set; }
        public PlacementController Placement { get; private set; }
        public WorldInput WorldInput { get; private set; }
        public ShipView ShipView { get; private set; }
        public CameraController CameraController { get; private set; }

        // =============================================================================================
        // Lifecycle
        // =============================================================================================

        void Awake()
        {
            if (I != null && I != this)
            {
                Destroy(gameObject);
                return;
            }
            I = this;
        }

        /// <summary>Loads or creates the game and builds the world. Safe to call more than once.</summary>
        public void Initialize()
        {
            if (Initialized) return;
            if (I == null) I = this;

            var loaded = SaveSystem.Load();
            double now = Now;
            if (loaded != null)
            {
                state = loaded;
                if (state.lastSaveTime > 0 && now > state.lastSaveTime)
                {
                    offlineSeconds = now - state.lastSaveTime;
                    ProductionSystem.SimulateOffline(state, state.lastSaveTime, now);
                }
            }
            else
            {
                state = CreateNewGame();
            }
            OrderSystem.EnsureSlots(state);
            OrderSystem.Tick(state, now);
            ShipSystem.Tick(state, now);
            lastBoostActive = BoostSystem.IsActive(state, now);
            lastDay = Database.DayNumber(now);
            grid.Rebuild(state);

            BuildWorld();
            RefreshQuest(false);
            Initialized = true;
        }

        void Start()
        {
            if (!Initialized) Initialize();
            if (offlineSeconds > 60) Toast("С возвращением! Ферма работала, пока вас не было.");
            offlineSeconds = 0;
            // First-run diagnostics in the Editor console (missing/wrong-size sprites, setup, world summary).
            if (Application.isEditor)
            {
                try { SelfTest.Run(); }
                catch (Exception e) { Debug.LogException(e); }
            }
        }

        void OnDestroy()
        {
            if (I == this) I = null;
        }

        void OnApplicationPause(bool paused)
        {
            if (!Initialized) return;
            if (paused)
            {
                pauseTime = Now;
                SaveGame();
            }
            else if (pauseTime > 0)
            {
                // Catch up producer cycles that finished while the app was in background.
                ProductionSystem.SimulateOffline(state, pauseTime, Now);
                pauseTime = 0;
                Raise(OnBuildingsChanged);
                Raise(OnInventoryChanged);
            }
        }

        void OnApplicationQuit()
        {
            if (Initialized) SaveGame();
        }

        void Update()
        {
            if (!Initialized) return;
            double now = Now;

            bool invChanged = false, bldChanged = false;
            var list = state.buildings;
            for (int i = 0; i < list.Count; i++)
            {
                BuildingDef def;
                if (ProductionSystem.IsProducer(list[i], out def) &&
                    ProductionSystem.Tick(state, list[i], def, now, ref invChanged))
                    bldChanged = true;
            }
            if (invChanged) Raise(OnInventoryChanged);
            if (bldChanged) Raise(OnBuildingsChanged);

            if (OrderSystem.Tick(state, now)) Raise(OnOrdersChanged);
            if (ShipSystem.Tick(state, now)) Raise(OnShipChanged);

            bool boost = BoostSystem.IsActive(state, now);
            if (boost != lastBoostActive)
            {
                lastBoostActive = boost;
                if (!boost) Toast("Ускорение закончилось");
                Raise(OnBoostChanged);
            }
            long day = Database.DayNumber(now);
            if (day != lastDay)
            {
                lastDay = day;
                Raise(OnDailyChanged);
            }

            // F9: diagnostics summary (editor and development builds only).
            if ((Application.isEditor || Debug.isDebugBuild) && SelfTest.HotkeyPressed())
            {
                try { SelfTest.Run(); }
                catch (Exception e) { Debug.LogException(e); }
            }

            autosaveTimer += Time.unscaledDeltaTime;
            if (autosaveTimer >= SaveSystem.AutosaveInterval)
            {
                autosaveTimer = 0f;
                SaveGame();
            }
        }

        // =============================================================================================
        // World construction
        // =============================================================================================

        T CreateChild<T>(string childName) where T : Component
        {
            var go = new GameObject(childName);
            go.transform.SetParent(transform, false);
            return go.AddComponent<T>();
        }

        void BuildWorld()
        {
            WorldRenderer = CreateChild<WorldRenderer>("World");
            WorldRenderer.Init(this);
            WorldObjects = CreateChild<WorldObjects>("Objects");
            WorldObjects.Init(this);
            Workers = CreateChild<WorkerManager>("Workers");
            Workers.Init(this);
            Animals = CreateChild<AmbientAnimals>("Animals");
            Animals.Init(this);
            Placement = CreateChild<PlacementController>("Placement");
            Placement.Init(this);
            WorldInput = gameObject.AddComponent<WorldInput>();
            WorldInput.Init(this);
            ShipView = CreateChild<ShipView>("Ship");
            ShipView.Init(this);
            CreateChild<WorldClouds>("Clouds").Init(this);

            var cam = Camera.main;
            if (cam != null)
            {
                var cc = cam.GetComponent<CameraController>();
                if (cc == null) cc = cam.gameObject.AddComponent<CameraController>();
                CameraController = cc;
                cc.Init();
                cc.CenterOn(new Vector2(StartCameraX, StartCameraY), true);
            }
        }

        GameState CreateNewGame()
        {
            var s = new GameState();
            s.coins = Database.StartCoins;
            s.level = 1;
            s.ownedPlots.Add(Database.StartPlot);
            // NOTE: SPEC lists y=17 for warehouse/house, but a 2x2 there would stick out of the start plot (y 12..17).
            AddBuilding(s, "warehouse", 13, 16);
            AddBuilding(s, "house", 16, 16);
            AddBuilding(s, "field", 12, 13);
            AddBuilding(s, "field", 15, 13);
            SaveSystem.EnsureDock(s); // v2: pre-placed dock on the lake edge (outside the grid)
            grid.Rebuild(s);
            SpawnObstacles(s, Database.StartPlot, 3, false);
            OrderSystem.EnsureSlots(s);
            for (int i = 0; i < s.orders.Count; i++) OrderSystem.Generate(s, s.orders[i]);
            s.lastSaveTime = Now;
            return s;
        }

        static BuildingState AddBuilding(GameState s, string defId, int x, int y)
        {
            var b = new BuildingState { uid = s.nextUid++, defId = defId, x = x, y = y, level = 1 };
            s.buildings.Add(b);
            return b;
        }

        static readonly List<Vector2Int> tmpTiles = new List<Vector2Int>();

        /// <summary>Places random obstacles on free tiles of a plot (grid must be up to date for s).</summary>
        void SpawnObstacles(GameState s, int plotIndex, int count, bool allowBush)
        {
            var r = WorldGrid.PlotRect(plotIndex);
            tmpTiles.Clear();
            for (int x = r.xMin; x < r.xMax; x++)
                for (int y = r.yMin; y < r.yMax; y++)
                {
                    if (!grid.IsFree(x, y)) continue;
                    if (grid.Get(x, y + 1) > 0) continue; // keep building fronts clear
                    tmpTiles.Add(new Vector2Int(x, y));
                }
            for (int i = 0; i < count && tmpTiles.Count > 0; i++)
            {
                int idx = Random.Range(0, tmpTiles.Count);
                var t = tmpTiles[idx];
                tmpTiles.RemoveAt(idx);
                float roll = Random.value;
                string kind = allowBush ? (roll < 0.45f ? "tree" : roll < 0.7f ? "rock" : "bush") : (roll < 0.65f ? "tree" : "rock");
                var o = new ObstacleState { uid = s.nextUid++, kind = kind, x = t.x, y = t.y, variant = Random.Range(0, 2) };
                s.obstacles.Add(o);
            }
            grid.Rebuild(s);
        }

        // =============================================================================================
        // Queries
        // =============================================================================================

        public long Coins { get { return state.coins; } }
        public int Level { get { return state.level; } }
        public int Xp { get { return state.xp; } }
        /// <summary>XP needed for the current level bar (Xp is progress within the level).</summary>
        public int XpToNext { get { return Database.XpForLevel(state.level); } }
        public int GetItemCount(string itemId) { return Economy.GetItemCount(state, itemId); }
        public int StorageUsed { get { return Economy.StorageUsed(state); } }
        public int StorageCapacity { get { return Economy.StorageCapacity(state); } }
        public int StorageFree { get { return Economy.FreeSpace(state); } }
        public int WorkerCount { get { return state.workers; } }
        public int WorkerCapacity { get { return Economy.WorkerCapacity(state); } }
        public int NextWorkerCost { get { return Database.WorkerHireCost(state.workers); } }
        public int CountBuildings(string defId) { return Economy.CountBuildings(state, defId); }

        public int GetBuildCost(string defId)
        {
            var def = Database.GetBuilding(defId);
            if (def == null) return 0;
            if (def.kind == BuildingKind.Field) return def.cost + 20 * CountBuildings(def.id);
            return def.cost;
        }

        public bool IsUnlocked(BuildingDef def) { return def != null && state.level >= def.unlockLevel; }
        public bool IsUnlocked(CropDef crop) { return crop != null && state.level >= crop.unlockLevel; }

        public bool CanBuild(string defId, out string reason)
        {
            var def = Database.GetBuilding(defId);
            if (def == null || !def.inShop) { reason = "Нельзя построить"; return false; }
            if (!IsUnlocked(def)) { reason = "Нужен уровень " + def.unlockLevel; return false; }
            if (CountBuildings(def.id) >= def.maxCount) { reason = "Достигнут лимит: " + def.maxCount; return false; }
            if (state.coins < GetBuildCost(def.id)) { reason = "Недостаточно монет"; return false; }
            if (def.woodCost > 0 && GetItemCount("wood") < def.woodCost) { reason = "Недостаточно древесины"; return false; }
            reason = "";
            return true;
        }

        public bool IsPlotOwned(int plotIndex) { return grid.IsPlotOwned(plotIndex); }

        /// <summary>Plot is not owned and is orthogonally adjacent to an owned plot (coins are NOT checked).</summary>
        public bool CanBuyPlot(int plotIndex)
        {
            return plotIndex >= 0 && plotIndex < WorldGrid.PlotCount && !grid.IsPlotOwned(plotIndex) &&
                   grid.IsPlotAdjacentToOwned(plotIndex);
        }

        public int NextPlotPrice { get { return Database.PlotPrice(grid.OwnedCount); } }

        public float GetProgress(BuildingState b)
        {
            if (b == null) return 0f;
            var def = Database.GetBuilding(b.defId);
            if (def == null) return 0f;
            double start, end;
            if (def.kind == BuildingKind.Field)
            {
                if (string.IsNullOrEmpty(b.cropId)) return 0f;
                start = b.plantTime; end = b.readyTime;
            }
            else if (def.kind == BuildingKind.Producer && b.producing)
            {
                start = b.cycleStart; end = b.cycleEnd;
            }
            else return 0f;
            if (end <= start) return 1f;
            return Mathf.Clamp01((float)((Now - start) / (end - start)));
        }

        public float GetRemainingSeconds(BuildingState b)
        {
            if (b == null) return 0f;
            var def = Database.GetBuilding(b.defId);
            if (def == null) return 0f;
            double end;
            if (def.kind == BuildingKind.Field && !string.IsNullOrEmpty(b.cropId)) end = b.readyTime;
            else if (def.kind == BuildingKind.Producer && b.producing) end = b.cycleEnd;
            else return 0f;
            return Mathf.Max(0f, (float)(end - Now));
        }

        public bool IsFieldReady(BuildingState b)
        {
            return b != null && !string.IsNullOrEmpty(b.cropId) && Now >= b.readyTime;
        }

        public int GetOutputCap(BuildingState b) { return b == null ? 0 : Database.ProducerOutputCap(b.level); }

        public float GetCycleSeconds(BuildingState b)
        {
            return b == null ? 0f : Database.ProducerCycleSeconds(Database.GetBuilding(b.defId), b.level);
        }

        /// <summary>Yield of the field's current crop (or last crop / wheat when empty).</summary>
        public int GetFieldYield(BuildingState b)
        {
            if (b == null) return 0;
            string c = !string.IsNullOrEmpty(b.cropId) ? b.cropId : (!string.IsNullOrEmpty(b.lastCropId) ? b.lastCropId : "wheat");
            return GetFieldYield(b, c);
        }

        /// <summary>Yield if this field grew the given crop.</summary>
        public int GetFieldYield(BuildingState b, string cropId)
        {
            var crop = Database.GetCrop(cropId);
            if (b == null || crop == null) return 0;
            return crop.baseYield + (b.level - 1);
        }

        public int GetClearCost(ObstacleState o)
        {
            var d = o != null ? Database.GetObstacle(o.kind) : null;
            return d != null ? d.clearCost : 0;
        }

        public QuestInfo CurrentQuest { get { return questValid ? questInfo : null; } }
        public IReadOnlyList<OrderState> Orders { get { return state.orders; } }

        public bool IsPlacing { get { return Placement != null && Placement.IsPlacing; } }
        public bool PlacementValid { get { return Placement != null && Placement.IsPlacing && Placement.Valid; } }
        public string PlacingDefId { get { return Placement != null && Placement.IsPlacing ? Placement.DefId : null; } }

        public bool IsLive(BuildingState b) { return b != null && state.buildings.Contains(b); }
        public bool IsLive(ObstacleState o) { return o != null && state.obstacles.Contains(o); }

        public BuildingDef DefOf(BuildingState b) { return b != null ? Database.GetBuilding(b.defId) : null; }

        /// <summary>World point above a building's footprint center (for floating text / fx); heightFactor × H units up.</summary>
        public Vector3 BuildingAnchor(BuildingState b, float heightFactor)
        {
            var def = DefOf(b);
            int w = def != null ? def.width : 1, h = def != null ? def.height : 1;
            return Iso.FootprintCenter(b.x, b.y, w, h) + new Vector3(0f, h * heightFactor, 0f);
        }

        // =============================================================================================
        // Actions
        // =============================================================================================

        public bool Plant(BuildingState field, string cropId) { return PlantInternal(field, cropId, false); }

        public bool PlantInternal(BuildingState f, string cropId, bool silent)
        {
            if (!IsLive(f)) return false;
            var def = DefOf(f);
            if (def.kind != BuildingKind.Field) return Fail("Это не грядка", silent);
            if (!string.IsNullOrEmpty(f.cropId)) return Fail("Грядка уже засажена", silent);
            var crop = Database.GetCrop(cropId);
            if (crop == null) return Fail("Неизвестная культура", silent);
            if (!IsUnlocked(crop)) return Fail("Нужен уровень " + crop.unlockLevel, silent);
            if (state.coins < crop.seedCost) return Fail("Недостаточно монет", silent);

            state.coins -= crop.seedCost;
            double now = Now;
            f.cropId = crop.id;
            f.lastCropId = crop.id;
            f.plantTime = now;
            f.readyTime = now + BoostSystem.Duration(state, now, crop.growSeconds);

            QuestNotify(QuestType.PlantCrop, crop.id, 1);
            PopBuilding(f.uid);
            WorldFx.Spawn("fx_dust", BuildingAnchor(f, 0.4f), 0.45f, 0.6f, 1.4f, 0.2f);
            Raise(OnCoinsChanged);
            Raise(OnBuildingsChanged);
            RefreshQuest(false);
            return true;
        }

        public bool Harvest(BuildingState field) { return HarvestInternal(field, false); }

        public bool HarvestInternal(BuildingState f, bool silent)
        {
            if (!IsLive(f)) return false;
            var def = DefOf(f);
            if (def.kind != BuildingKind.Field) return Fail("Это не грядка", silent);
            if (string.IsNullOrEmpty(f.cropId)) return Fail("Грядка пуста", silent);
            if (!IsFieldReady(f)) return Fail("Ещё не созрело", silent);
            var crop = Database.GetCrop(f.cropId);
            int amount = GetFieldYield(f, f.cropId);
            if (Economy.FreeSpace(state) < amount) return Fail("Склад полон!", silent);

            Economy.AddItem(state, crop.itemId, amount);
            f.lastCropId = crop.id;
            f.cropId = "";
            f.plantTime = f.readyTime = 0;

            Vector3 pos = BuildingAnchor(f, 0.6f);
            Float(pos, "+" + amount, Database.GetItem(crop.itemId).icon);
            QuestNotify(QuestType.HarvestItem, crop.itemId, amount);
            PopBuilding(f.uid);
            WorldFx.Spawn("fx_sparkle", pos, 0.5f, 0.5f, 1.3f, 0.6f);
            WorldFx.Burst("fx_sparkle", pos, 4, 0.7f);
            Gained(pos, crop.itemId, amount);
            Raise(OnInventoryChanged);
            Raise(OnBuildingsChanged);
            AddXp(crop.xp, pos);
            RefreshQuest(false);
            return true;
        }

        public bool Collect(BuildingState producer) { return CollectInternal(producer, false); }

        public bool CollectInternal(BuildingState b, bool silent)
        {
            if (!IsLive(b)) return false;
            BuildingDef def;
            if (!ProductionSystem.IsProducer(b, out def)) return Fail("Нечего собирать", silent);
            if (b.storedOutput <= 0) return Fail("Нечего собирать", silent);
            int free = Economy.FreeSpace(state);
            if (free <= 0) return Fail("Склад полон!", silent);

            int n = Math.Min(b.storedOutput, free);
            b.storedOutput -= n;
            var outItem = def.recipe.output;
            Economy.AddItem(state, outItem.itemId, n);
            int xp = Math.Max(1, (int)Math.Round(def.recipe.xp * (double)n / Math.Max(1, outItem.amount), MidpointRounding.AwayFromZero));

            Vector3 pos = BuildingAnchor(b, 0.8f);
            Float(pos, "+" + n, Database.GetItem(outItem.itemId).icon);
            PopBuilding(b.uid);
            WorldFx.Spawn("fx_sparkle", pos, 0.5f, 0.5f, 1.3f, 0.6f);
            WorldFx.Burst("fx_sparkle", pos, 4, 0.7f);
            Gained(pos, outItem.itemId, n);
            if (b.storedOutput > 0 && !silent) Toast("Склад полон!");

            // Buffer has room again: start the next cycle right away.
            ProductionSystem.TryStartCycle(state, b, def, Now);

            Raise(OnInventoryChanged);
            Raise(OnBuildingsChanged);
            AddXp(xp, pos);
            return true;
        }

        public bool Upgrade(BuildingState b)
        {
            if (!IsLive(b)) return false;
            var def = DefOf(b);
            if (b.level >= def.maxLevel) return Fail("Максимальный уровень", false);
            int cost = Database.UpgradeCost(def, b.level);
            if (state.coins < cost) return Fail("Недостаточно монет", false);

            state.coins -= cost;
            b.level++;
            PopBuilding(b.uid);
            WorldFx.Spawn("fx_sparkle", BuildingAnchor(b, 0.8f), 0.7f, 0.6f, 1.8f, 0.8f);
            Toast(def.name + ": уровень " + b.level + "!");
            Raise(OnCoinsChanged);
            Raise(OnBuildingsChanged);
            if (def.kind == BuildingKind.Warehouse) Raise(OnInventoryChanged); // capacity changed
            if (def.kind == BuildingKind.House) Raise(OnWorkersChanged);       // slots changed
            return true;
        }

        public bool SellItem(string itemId, int amount)
        {
            var item = Database.GetItem(itemId);
            if (item == null || amount <= 0) return false;
            if (Economy.GetItemCount(state, itemId) < amount) return Fail("Недостаточно товара", false);
            Economy.RemoveItem(state, itemId, amount);
            state.coins += (long)item.sellPrice * amount;
            Gained(ScreenCenterWorld(), "coins", item.sellPrice * amount);
            QuestNotify(QuestType.SellAny, itemId, amount);
            Raise(OnInventoryChanged);
            Raise(OnCoinsChanged);
            RefreshQuest(false);
            return true;
        }

        public bool HireWorker()
        {
            if (state.workers >= WorkerCapacity) return Fail("Нет свободных мест. Постройте домик фермера", false);
            int cost = NextWorkerCost;
            if (state.coins < cost) return Fail("Недостаточно монет", false);
            state.coins -= cost;
            state.workers++;
            Toast("Работник нанят!");
            Raise(OnCoinsChanged);
            Raise(OnWorkersChanged);
            RefreshQuest(false);
            return true;
        }

        public bool BuyPlot(int plotIndex)
        {
            if (plotIndex < 0 || plotIndex >= WorldGrid.PlotCount) return false;
            if (grid.IsPlotOwned(plotIndex)) return Fail("Участок уже куплен", false);
            if (!grid.IsPlotAdjacentToOwned(plotIndex)) return Fail("Сначала купите соседний участок", false);
            int price = NextPlotPrice;
            if (state.coins < price) return Fail("Недостаточно монет", false);

            state.coins -= price;
            state.ownedPlots.Add(plotIndex);
            grid.Rebuild(state);
            SpawnObstacles(state, plotIndex, Random.Range(3, 7), true);

            Vector2 c = WorldGrid.PlotCenter(plotIndex);
            WorldFx.Spawn("fx_sparkle", Iso.GridToWorld(c.x, c.y), 0.8f, 1f, 3f, 0.8f);
            Toast("Участок куплен!");
            QuestNotify(QuestType.BuyPlot, null, 1);
            Raise(OnCoinsChanged);
            Raise(OnPlotsChanged);
            Raise(OnObstaclesChanged);
            RefreshQuest(false);
            return true;
        }

        public bool ClearObstacle(ObstacleState o)
        {
            if (!IsLive(o)) return false;
            var d = Database.GetObstacle(o.kind);
            if (state.coins < d.clearCost) return Fail("Недостаточно монет", false);
            if (d.wood > 0 && Economy.FreeSpace(state) < d.wood) return Fail("Склад полон!", false);

            state.coins -= d.clearCost;
            state.obstacles.Remove(o);
            grid.Rebuild(state);
            Vector3 pos = Iso.TileCenter(o.x, o.y) + new Vector3(0f, 0.6f, 0f);
            if (d.wood > 0)
            {
                Economy.AddItem(state, "wood", d.wood);
                Float(pos, "+" + d.wood, "icon_wood");
                Gained(pos, "wood", d.wood);
                Raise(OnInventoryChanged);
            }
            QuestNotify(QuestType.ClearObstacle, o.kind, 1);
            Raise(OnCoinsChanged);
            Raise(OnObstaclesChanged);
            AddXp(d.xp, pos);
            RefreshQuest(false);
            return true;
        }

        public bool CanFulfillOrder(int slot)
        {
            if (slot < 0 || slot >= state.orders.Count) return false;
            var o = state.orders[slot];
            return OrderSystem.IsActive(o) && Economy.HasItems(state, o.items);
        }

        public bool FulfillOrder(int slot)
        {
            if (slot < 0 || slot >= state.orders.Count) return false;
            var o = state.orders[slot];
            if (!OrderSystem.IsActive(o)) return false;
            if (!Economy.HasItems(state, o.items)) return Fail("Не хватает товаров для заказа", false);

            Economy.RemoveItems(state, o.items);
            int coins = o.rewardCoins, xp = o.rewardXp;
            state.coins += coins;
            OrderSystem.Clear(o, Now + OrderSystem.FulfillCooldown);
            Toast("Заказ выполнен! +" + coins + " монет");
            Gained(ScreenCenterWorld(), "coins", coins);
            QuestNotify(QuestType.FulfillOrder, null, 1);
            Raise(OnInventoryChanged);
            Raise(OnCoinsChanged);
            Raise(OnOrdersChanged);
            AddXp(xp, null);
            RefreshQuest(false);
            return true;
        }

        public void SkipOrder(int slot)
        {
            if (slot < 0 || slot >= state.orders.Count) return;
            var o = state.orders[slot];
            if (!OrderSystem.IsActive(o)) return;
            OrderSystem.Clear(o, Now + OrderSystem.SkipCooldown);
            Raise(OnOrdersChanged);
        }

        public bool ClaimQuest()
        {
            var q = QuestSystem.Current(state);
            if (q == null) return false;
            if (QuestSystem.Progress(state, q) < q.target) return Fail("Задание ещё не выполнено", false);

            state.coins += q.rewardCoins;
            Gained(ScreenCenterWorld(), "coins", q.rewardCoins);
            state.questIndex++;
            state.questProgress = 0;
            Toast(QuestSystem.Current(state) == null ? QuestSystem.AllDoneText : "Награда получена: +" + q.rewardCoins + " монет");
            Raise(OnCoinsChanged);
            RefreshQuest(true);
            return true;
        }

        public void BeginPlacement(string defId)
        {
            if (Placement == null) return;
            if (Placement.IsPlacing) Placement.Cancel();
            string reason;
            if (!CanBuild(defId, out reason))
            {
                Toast(reason);
                return;
            }
            Placement.Begin(Database.GetBuilding(defId));
        }

        public bool ConfirmPlacement() { return Placement != null && Placement.Confirm(); }
        public void CancelPlacement() { if (Placement != null) Placement.Cancel(); }

        /// <summary>Called by PlacementController.Confirm.</summary>
        public bool PlaceBuilding(string defId, int x, int y)
        {
            string reason;
            if (!CanBuild(defId, out reason)) return Fail(reason, false);
            var def = Database.GetBuilding(defId);
            if (!grid.CanPlace(x, y, def.width, def.height)) return Fail("Здесь нельзя строить", false);

            state.coins -= GetBuildCost(defId);
            if (def.woodCost > 0) Economy.RemoveItem(state, "wood", def.woodCost);
            var b = AddBuilding(state, defId, x, y);
            grid.Rebuild(state);
            if (def.kind == BuildingKind.Producer) ProductionSystem.TryStartCycle(state, b, def, Now);
            WorldFx.Spawn("fx_dust", BuildingAnchor(b, 0.2f), 0.6f, 0.8f, 2.2f, 0.3f); // + the view's dust burst

            Raise(OnCoinsChanged);
            Raise(OnInventoryChanged);
            Raise(OnBuildingsChanged);
            if (def.kind == BuildingKind.House) Raise(OnWorkersChanged);
            if (def.xpOnBuild > 0) AddXp(def.xpOnBuild, BuildingAnchor(b, 1f));
            RefreshQuest(false);
            return true;
        }

        public void SaveGame()
        {
            if (state != null) SaveSystem.Save(state);
        }

        public void ResetProgress()
        {
            if (Placement != null && Placement.IsPlacing) Placement.Cancel();
            SaveSystem.Delete();
            state = CreateNewGame();
            grid.Rebuild(state);
            lastQuestIndex = -1; lastQuestProgress = -1; lastQuestComplete = false;
            autosaveTimer = 0f;

            if (WorldRenderer != null) WorldRenderer.RebuildPlots();
            if (WorldObjects != null) WorldObjects.RebuildAll();
            if (Workers != null) Workers.RebuildAll();
            if (Animals != null) Animals.RebuildAll();
            if (CameraController != null) CameraController.CenterOn(new Vector2(StartCameraX, StartCameraY), true);

            Raise(OnCoinsChanged);
            Raise(OnInventoryChanged);
            Raise(OnXpChanged); // (OnLevelUp is NOT raised on reset to avoid a level-up celebration)
            Raise(OnBuildingsChanged);
            Raise(OnPlotsChanged);
            Raise(OnObstaclesChanged);
            Raise(OnOrdersChanged);
            Raise(OnWorkersChanged);
            lastBoostActive = false;
            Raise(OnShipChanged);
            Raise(OnBoostChanged);
            Raise(OnDailyChanged);
            RefreshQuest(true);
            Raise(OnWorldRebuilt);
            SaveGame();
            Toast("Прогресс сброшен");
        }

        public void DebugAddCoins(int amount)
        {
            state.coins = Math.Max(0, state.coins + amount);
            Raise(OnCoinsChanged);
        }

        public void SetInputBlocked(bool blocked)
        {
            inputBlocked = blocked;
        }

        // =============================================================================================
        // World input hooks (called by WorldInput / workers)
        // =============================================================================================

        /// <summary>Tap on a building in the world (SPEC §3 Tap behaviour).</summary>
        public void TapBuilding(BuildingState b)
        {
            if (!IsLive(b)) return;
            var def = DefOf(b);
            PopBuilding(b.uid);
            if (def.kind == BuildingKind.Dock && !ShipSystem.Unlocked(state))
            {
                Toast("Причал откроется на " + Database.DockUnlockLevel + " уровне");
                return;
            }
            if (def.kind == BuildingKind.Field && IsFieldReady(b)) { Harvest(b); return; }
            if (def.kind == BuildingKind.Producer && b.storedOutput > 0) { Collect(b); return; }
            Raise(OnBuildingTapped, b);
        }

        public void TapObstacle(ObstacleState o)
        {
            if (!IsLive(o)) return;
            Raise(OnObstacleTapped, o);
        }

        public void TapLockedPlot(int plotIndex)
        {
            Raise(OnLockedPlotTapped, plotIndex);
        }

        /// <summary>Worker job: harvest, then replant the last crop if affordable.</summary>
        public bool WorkerHarvest(BuildingState f)
        {
            if (!HarvestInternal(f, true)) return false;
            var crop = Database.GetCrop(f.lastCropId);
            if (crop != null && IsUnlocked(crop) && state.coins >= crop.seedCost) PlantInternal(f, crop.id, true);
            return true;
        }

        public bool WorkerCollect(BuildingState b) { return CollectInternal(b, true); }

        public void PopBuilding(int uid) { Raise(OnBuildingPop, uid); }

        public void NotifyPlacementMode(bool placing) { Raise(OnPlacementModeChanged, placing); }
        public void NotifyPlacementValidity() { Raise(OnPlacementValidityChanged); }

        // =============================================================================================
        // v2 API (SPEC_V2): ship & dock, move & demolish, speed boost, daily reward
        // =============================================================================================

        // ---- ship ----
        /// <summary>Ship state; null while the dock is locked (level &lt; 5).</summary>
        public ShipState Ship { get { return state != null && ShipSystem.Unlocked(state) ? state.ship : null; } }
        public float ShipSecondsLeft
        {
            get { var sh = Ship; return sh != null && sh.docked ? Mathf.Max(0f, (float)(sh.leaveTime - Now)) : 0f; }
        }
        public float ShipArrivalSecondsLeft
        {
            get { var sh = Ship; return sh != null && !sh.docked ? Mathf.Max(0f, (float)(sh.arriveTime - Now)) : 0f; }
        }

        public BuildingState DockBuilding
        {
            get { for (int i = 0; i < state.buildings.Count; i++) if (state.buildings[i].defId == "dock") return state.buildings[i]; return null; }
        }

        /// <summary>World point above the dock (crate rewards float / fly from here).</summary>
        Vector3 DockAnchor()
        {
            var d = DockBuilding;
            return d != null ? BuildingAnchor(d, 0.5f) : Iso.GridToWorld(Database.DockX + 1.5f, Database.DockY + 1.5f);
        }

        public bool FillShipCrate(int crateIndex)
        {
            var sh = Ship;
            if (sh == null) return Fail("Причал откроется на " + Database.DockUnlockLevel + " уровне", false);
            if (!sh.docked) return Fail("Корабль ещё не прибыл", false);
            if (crateIndex < 0 || crateIndex >= sh.crates.Count) return false;
            var c = sh.crates[crateIndex];
            if (c.filled) return Fail("Ящик уже заполнен", false);
            if (Economy.GetItemCount(state, c.itemId) < c.amount) return Fail("Не хватает товаров", false);

            Economy.RemoveItem(state, c.itemId, c.amount);
            c.filled = true;
            int coins = c.rewardCoins, xp = c.rewardXp;
            string msg = "Ящик отправлен! +" + coins + " монет";
            if (ShipSystem.AllFilled(sh))
            {
                // Bonus: +50% of all crate rewards; the ship then sails a few seconds later.
                int sumC = 0, sumX = 0;
                for (int i = 0; i < sh.crates.Count; i++) { sumC += sh.crates[i].rewardCoins; sumX += sh.crates[i].rewardXp; }
                int bonusC = Mathf.RoundToInt(sumC * Database.ShipFullBonus), bonusX = Mathf.RoundToInt(sumX * Database.ShipFullBonus);
                coins += bonusC; xp += bonusX;
                msg = "Корабль загружен! Бонус +" + bonusC + " монет";
                sh.leaveTime = Math.Min(sh.leaveTime, Now + ShipSystem.LeaveDelayWhenFull);
            }
            state.coins += coins;
            Vector3 pos = DockAnchor();
            Float(pos, "+" + coins, "icon_coin");
            Gained(pos, "coins", coins);
            WorldFx.Burst("fx_sparkle", pos, 5, 0.9f);
            Toast(msg);
            Raise(OnInventoryChanged);
            Raise(OnCoinsChanged);
            Raise(OnShipChanged);
            AddXp(xp, pos + new Vector3(0f, 0.45f, 0f));
            return true;
        }

        public void SendShipAway()
        {
            var sh = Ship;
            if (sh == null || !sh.docked) return;
            ShipSystem.Depart(sh, Now);
            Toast("Корабль отплыл. Следующий скоро прибудет");
            Raise(OnShipChanged);
        }

        // ---- move & demolish ----
        public bool IsMoving { get { return Placement != null && Placement.IsPlacing && Placement.Moving != null; } }

        public bool CanDemolish(BuildingState b, out string reason)
        {
            reason = "";
            if (!IsLive(b)) { reason = "Здание не найдено"; return false; }
            var def = DefOf(b);
            if (def == null || !def.demolishable) { reason = "Это здание нельзя снести"; return false; }
            if (def.kind == BuildingKind.House && state.workers > WorkerCapacity - Database.HouseWorkerSlots(b.level))
            {
                reason = "Работникам негде будет жить";
                return false;
            }
            return true;
        }

        /// <summary>Refund = 50% of the build cost the player paid for the last building of this type.</summary>
        public int DemolishRefund(BuildingState b)
        {
            var def = DefOf(b);
            if (def == null) return 0;
            int cost = def.kind == BuildingKind.Field ? def.cost + 20 * Math.Max(0, CountBuildings(def.id) - 1) : def.cost;
            return Mathf.RoundToInt(cost * Database.DemolishRefund);
        }

        public bool Demolish(BuildingState b)
        {
            string reason;
            if (!CanDemolish(b, out reason)) return Fail(reason, false);
            if (IsMoving && Placement.Moving == b) Placement.Cancel();
            var def = DefOf(b);
            int refund = DemolishRefund(b);
            Vector3 pos = BuildingAnchor(b, 0.3f);

            // Finished producer output is not lost: move what fits into the warehouse.
            bool inv = false;
            if (def.kind == BuildingKind.Producer && b.storedOutput > 0 && def.recipe != null)
            {
                int n = Math.Min(b.storedOutput, Economy.FreeSpace(state));
                if (n > 0) { Economy.AddItem(state, def.recipe.output.itemId, n); inv = true; }
            }
            b.reserved = false;
            state.buildings.Remove(b);
            grid.Rebuild(state);
            state.coins += refund;

            WorldFx.Burst("fx_dust", pos, 8, 1.0f);
            if (refund > 0) { Float(pos, "+" + refund, "icon_coin"); Gained(pos, "coins", refund); }
            Toast(def.name + " снесено");
            Raise(OnCoinsChanged);
            if (inv) Raise(OnInventoryChanged);
            Raise(OnBuildingsChanged);
            if (def.kind == BuildingKind.House) Raise(OnWorkersChanged);
            if (def.kind == BuildingKind.Warehouse) Raise(OnInventoryChanged);
            RefreshQuest(false);
            return true;
        }

        /// <summary>Placement mode with the existing building as the ghost; ConfirmPlacement moves it, Cancel keeps it.</summary>
        public void BeginMove(BuildingState b)
        {
            if (Placement == null || !IsLive(b)) return;
            var def = DefOf(b);
            if (def == null || !def.movable) { Toast("Это здание нельзя переместить"); return; }
            if (Placement.IsPlacing) Placement.Cancel();
            Placement.BeginMove(b, def);
        }

        /// <summary>Called by PlacementController.Confirm in move mode.</summary>
        public bool MoveBuilding(BuildingState b, int x, int y)
        {
            if (!IsLive(b)) return false;
            var def = DefOf(b);
            if (!grid.CanPlace(x, y, def.width, def.height, b.uid)) return Fail("Здесь нельзя строить", false);
            if (b.x == x && b.y == y) return true;
            b.x = x; b.y = y;
            // A worker walking to the old spot notices the new position (WorkerAgent.JobStillValid) and releases its
            // reservation itself; clearing b.reserved here could let a 2nd worker take it and then be un-reserved.
            grid.Rebuild(state);
            WorldFx.Burst("fx_dust", BuildingAnchor(b, 0.15f), 6, 0.9f);
            PopBuilding(b.uid);
            Raise(OnBuildingsChanged);
            return true;
        }

        // ---- speed boost ----
        public bool BoostActive { get { return state != null && BoostSystem.IsActive(state, Now); } }
        public float BoostSecondsLeft { get { return BoostActive ? (float)(state.boostUntil - Now) : 0f; } }
        public int BoostCost { get { return 200 * state.level; } }

        public bool ActivateBoost()
        {
            if (BoostActive) return Fail("Ускорение уже действует", false);
            int cost = BoostCost;
            if (state.coins < cost) return Fail("Недостаточно монет", false);
            state.coins -= cost;
            BoostSystem.Activate(state, Now);
            lastBoostActive = true;
            Toast("Ускорение ×2 на 3 минуты!");
            Raise(OnCoinsChanged);
            Raise(OnBoostChanged);
            Raise(OnBuildingsChanged); // timers were shortened
            return true;
        }

        // ---- daily reward ----
        public DailyRewardInfo Daily
        {
            get { DailySystem.Fill(state, Database.DayNumber(Now), dailyInfo); return dailyInfo; }
        }

        public bool ClaimDaily()
        {
            long today = Database.DayNumber(Now);
            if (DailySystem.ClaimedToday(state, today)) return Fail("Награда уже получена сегодня", false);
            int day = DailySystem.NextDay(state, today);
            int coins = Database.DailyCoins[day - 1];
            state.dailyStreak = day;
            state.lastDailyClaimDay = today;
            state.coins += coins;
            Vector3 pos = ScreenCenterWorld();
            Gained(pos, "coins", coins);
            bool inv = false;
            if (day == Database.DailyCoins.Length)
            {
                int wood = Math.Min(Database.DailyDay7Wood, Economy.FreeSpace(state));
                if (wood > 0) { Economy.AddItem(state, "wood", wood); Gained(pos, "wood", wood); inv = true; }
                if (wood < Database.DailyDay7Wood) Toast("Склад полон — часть древесины не поместилась");
            }
            Toast("Ежедневная награда: +" + coins + " монет");
            Raise(OnCoinsChanged);
            if (inv) Raise(OnInventoryChanged);
            Raise(OnDailyChanged);
            SaveGame();
            return true;
        }

        // ---- FX helpers ----
        void Gained(Vector3 pos, string id, int amount)
        {
            if (amount > 0) Raise(OnItemsGained, pos, id, amount);
        }

        /// <summary>World point at the screen center (gains that have no world source: orders, quests, daily).</summary>
        Vector3 ScreenCenterWorld()
        {
            var cc = CameraController;
            if (cc != null && cc.Cam != null) return cc.ScreenToWorld(new Vector2(Screen.width * 0.5f, Screen.height * 0.5f));
            return new Vector3(StartCameraX, StartCameraY, 0f);
        }

        // =============================================================================================
        // Internals
        // =============================================================================================

        void AddXp(int amount, Vector3? pos)
        {
            if (amount <= 0) return;
            if (pos.HasValue) Float(pos.Value, "+" + amount, "icon_xp");
            int prevLevel = state.level;
            state.xp += amount;
            bool leveled = false;
            while (state.level < Database.MaxLevel && state.xp >= Database.XpForLevel(state.level))
            {
                state.xp -= Database.XpForLevel(state.level);
                state.level++;
                state.coins += 50L * state.level;
                Gained(ScreenCenterWorld(), "coins", 50 * state.level);
                leveled = true;
                Toast("Новый уровень " + state.level + "!");
                Raise(OnLevelUp, state.level);
            }
            if (state.level >= Database.MaxLevel) state.xp = Math.Min(state.xp, Database.XpForLevel(state.level));
            Raise(OnXpChanged);
            if (leveled)
            {
                Raise(OnCoinsChanged);
                RefreshQuest(false);
                if (prevLevel < Database.DockUnlockLevel && state.level >= Database.DockUnlockLevel)
                {
                    // v2: the dock gets repaired (sprite swap via OnBuildingsChanged) and the first ship is scheduled.
                    ShipSystem.Tick(state, Now);
                    Toast("Причал открыт! Скоро приплывёт корабль");
                    Raise(OnBuildingsChanged);
                    Raise(OnShipChanged);
                }
            }
        }

        void QuestNotify(QuestType type, string param, int amount)
        {
            QuestSystem.Notify(state, type, param, amount);
        }

        /// <summary>Recomputes current quest info; raises OnQuestChanged when it changed.</summary>
        void RefreshQuest(bool force)
        {
            questValid = QuestSystem.Fill(state, questInfo);
            int idx = state.questIndex;
            int prog = questValid ? questInfo.progress : -1;
            bool complete = questValid && questInfo.IsComplete;
            bool changed = force || idx != lastQuestIndex || prog != lastQuestProgress;
            if (complete && !lastQuestComplete && idx == lastQuestIndex)
                Toast("Задание выполнено! Заберите награду");
            lastQuestIndex = idx;
            lastQuestProgress = prog;
            lastQuestComplete = complete;
            if (changed) Raise(OnQuestChanged);
        }

        bool Fail(string message, bool silent)
        {
            if (!silent) Toast(message);
            return false;
        }

        public void Toast(string message)
        {
            if (!string.IsNullOrEmpty(message)) Raise(OnToast, message);
        }

        /// <summary>Raises OnFloatingText; texts spawned in the same frame are stacked upwards.</summary>
        public void Float(Vector3 pos, string text, string icon)
        {
            if (floatFrame != Time.frameCount) { floatFrame = Time.frameCount; floatStack = 0; }
            pos.y += 0.45f * floatStack++;
            var h = OnFloatingText;
            if (h == null) return;
            try { h(pos, text, icon); }
            catch (Exception e) { Debug.LogException(e); }
        }

        // Event invocation that survives exceptions in individual subscribers.
        static void Raise(Action a)
        {
            if (a == null) return;
            var list = a.GetInvocationList();
            for (int i = 0; i < list.Length; i++)
            {
                try { ((Action)list[i])(); }
                catch (Exception e) { Debug.LogException(e); }
            }
        }

        static void Raise<T1, T2, T3>(Action<T1, T2, T3> a, T1 x, T2 y, T3 z)
        {
            if (a == null) return;
            var list = a.GetInvocationList();
            for (int i = 0; i < list.Length; i++)
            {
                try { ((Action<T1, T2, T3>)list[i])(x, y, z); }
                catch (Exception e) { Debug.LogException(e); }
            }
        }

        static void Raise<T>(Action<T> a, T arg)
        {
            if (a == null) return;
            var list = a.GetInvocationList();
            for (int i = 0; i < list.Length; i++)
            {
                try { ((Action<T>)list[i])(arg); }
                catch (Exception e) { Debug.LogException(e); }
            }
        }
    }
}
