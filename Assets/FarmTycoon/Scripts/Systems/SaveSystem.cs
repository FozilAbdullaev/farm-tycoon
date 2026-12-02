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
        }
    }
}
