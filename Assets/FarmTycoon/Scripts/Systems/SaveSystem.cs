using System;
using System.Collections.Generic;
using UnityEngine;

namespace FarmTycoon
{
    /// <summary>PlayerPrefs JSON save/load + sanitizing + offline simulation.</summary>
    public static class SaveSystem
    {
        public const string Key = "FarmTycoon_Save_v1";
        public const float AutosaveInterval = 15f;

        public static bool HasSave() { return PlayerPrefs.HasKey(Key); }

        public static void Save(GameState s)
        {
            if (s == null) return;
            try
            {
                s.lastSaveTime = GameManager.Now;
                PlayerPrefs.SetString(Key, JsonUtility.ToJson(s));
                PlayerPrefs.Save();
            }
            catch (Exception e)
            {
                Debug.LogWarning("[FarmTycoon] Save failed: " + e.Message);
            }
        }

        /// <summary>Returns the saved state (sanitized) or null when there is no valid save.</summary>
        public static GameState Load()
        {
            if (!HasSave()) return null;
            try
            {
                string json = PlayerPrefs.GetString(Key, "");
                if (string.IsNullOrEmpty(json)) return null;
                var s = JsonUtility.FromJson<GameState>(json);
                if (s == null) return null;
                if (s.version < GameState.CurrentVersion) Migrate(s);
                Sanitize(s);
                return s;
            }
            catch (Exception e)
            {
                Debug.LogWarning("[FarmTycoon] Save is corrupted, starting a new game: " + e.Message);
                return null;
            }
        }

        public static void Delete()
        {
            PlayerPrefs.DeleteKey(Key);
            PlayerPrefs.Save();
        }

        /// <summary>
        /// Upgrades an older save in place. v1 -> v2: adds the pre-placed dock, an empty ship timeline (it starts
        /// when the dock is unlocked), no boost, no daily streak. JsonUtility leaves fields that are missing from
        /// old JSON at their initializer values, so this mostly documents intent; Sanitize repairs the rest.
        /// </summary>
        public static void Migrate(GameState s)
        {
            int from = s.version;
            if (s.version < 2)
            {
                if (s.ship == null) s.ship = new ShipState();
                s.boostUntil = 0;
                s.dailyStreak = 0;
                s.lastDailyClaimDay = 0;
                s.version = 2;
            }
            Debug.Log("[FarmTycoon] Save migrated v" + from + " -> v" + s.version);
        }

        /// <summary>Ensures exactly one dock at its fixed position (v1 saves and corrupted saves).</summary>
        public static void EnsureDock(GameState s)
        {
            BuildingState dock = null;
            for (int i = s.buildings.Count - 1; i >= 0; i--)
            {
                if (s.buildings[i].defId != "dock") continue;
                if (dock == null) dock = s.buildings[i];
                else s.buildings.RemoveAt(i);
            }
            if (dock == null)
            {
                dock = new BuildingState { uid = Math.Max(1, s.nextUid), defId = "dock", level = 1 };
                s.nextUid = dock.uid + 1;
                s.buildings.Add(dock);
            }
            dock.x = Database.DockX;
            dock.y = Database.DockY;
        }

        /// <summary>Repairs nulls/unknown ids so the rest of the code can trust the state.</summary>
        public static void Sanitize(GameState s)
        {
            if (s.inventory == null) s.inventory = new List<ItemAmount>();
            if (s.ownedPlots == null) s.ownedPlots = new List<int>();
            if (s.buildings == null) s.buildings = new List<BuildingState>();
            if (s.obstacles == null) s.obstacles = new List<ObstacleState>();
            OrderSystem.EnsureSlots(s);

            s.inventory.RemoveAll(it => Database.GetItem(it.itemId) == null || it.amount <= 0);
            s.buildings.RemoveAll(b => b == null || Database.GetBuilding(b.defId) == null);
            s.obstacles.RemoveAll(o => o == null || Database.GetObstacle(o.kind) == null);
            s.ownedPlots.RemoveAll(p => p < 0 || p >= Database.PlotsX * Database.PlotsY);
            if (!s.ownedPlots.Contains(Database.StartPlot)) s.ownedPlots.Add(Database.StartPlot);

            if (s.level < 1) s.level = 1;
            if (s.level > Database.MaxLevel) s.level = Database.MaxLevel;
            if (s.xp < 0) s.xp = 0;
            if (s.coins < 0) s.coins = 0;
            if (s.workers < 0) s.workers = 0;
            if (s.questIndex < 0) s.questIndex = 0;
            if (s.ship == null) s.ship = new ShipState();
            if (s.ship.crates == null) s.ship.crates = new List<ShipCrate>();
            s.ship.crates.RemoveAll(c => c == null || Database.GetItem(c.itemId) == null || c.amount <= 0);
            if (s.ship.docked && s.ship.crates.Count == 0) ShipSystem.Depart(s.ship, s.ship.leaveTime);
            if (s.dailyStreak < 0 || s.dailyStreak > Database.DailyCoins.Length) s.dailyStreak = 0;
            foreach (var oo in s.orders)
                if (oo != null && oo.items != null) oo.items.RemoveAll(it => Database.GetItem(it.itemId) == null || it.amount <= 0);

            int maxUid = 0;
            foreach (var b in s.buildings)
            {
                var def = Database.GetBuilding(b.defId);
                if (b.cropId == null) b.cropId = "";
                if (b.lastCropId == null) b.lastCropId = "";
                if (b.cropId != "" && Database.GetCrop(b.cropId) == null) b.cropId = "";
                b.level = Mathf.Clamp(b.level, 1, def.maxLevel);
                if (b.storedOutput < 0) b.storedOutput = 0;
                b.reserved = false;
                maxUid = Math.Max(maxUid, b.uid);
            }
            foreach (var o in s.obstacles) maxUid = Math.Max(maxUid, o.uid);
            if (s.nextUid <= maxUid) s.nextUid = maxUid + 1;
            EnsureDock(s);
        }
    }
}
