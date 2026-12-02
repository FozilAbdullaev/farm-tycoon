using System.Collections.Generic;

namespace FarmTycoon
{
    /// <summary>Pure helpers over GameState: inventory, storage, workers, building lookups. No events here.</summary>
    public static class Economy
    {
        public static int GetItemCount(GameState s, string itemId)
        {
            if (s == null || s.inventory == null) return 0;
            for (int i = 0; i < s.inventory.Count; i++)
                if (s.inventory[i].itemId == itemId) return s.inventory[i].amount;
            return 0;
        }

        /// <summary>Adds items without a capacity check (caller checks FreeSpace first).</summary>
        public static void AddItem(GameState s, string itemId, int amount)
        {
            if (amount == 0 || string.IsNullOrEmpty(itemId)) return;
            for (int i = 0; i < s.inventory.Count; i++)
            {
                if (s.inventory[i].itemId != itemId) continue;
                int n = s.inventory[i].amount + amount;
                if (n <= 0) s.inventory.RemoveAt(i);
                else s.inventory[i] = new ItemAmount(itemId, n);
                return;
            }
            if (amount > 0) s.inventory.Add(new ItemAmount(itemId, amount));
        }

        public static bool RemoveItem(GameState s, string itemId, int amount)
        {
            if (GetItemCount(s, itemId) < amount) return false;
            AddItem(s, itemId, -amount);
            return true;
        }

        public static bool HasItems(GameState s, IList<ItemAmount> list)
        {
            if (list == null) return true;
            for (int i = 0; i < list.Count; i++)
                if (GetItemCount(s, list[i].itemId) < list[i].amount) return false;
            return true;
        }

        public static void RemoveItems(GameState s, IList<ItemAmount> list)
        {
            if (list == null) return;
            for (int i = 0; i < list.Count; i++) AddItem(s, list[i].itemId, -list[i].amount);
        }

        public static int StorageUsed(GameState s)
        {
            int sum = 0;
            for (int i = 0; i < s.inventory.Count; i++) sum += s.inventory[i].amount;
            return sum;
        }

        public static int StorageCapacity(GameState s)
        {
            for (int i = 0; i < s.buildings.Count; i++)
            {
                var def = Database.GetBuilding(s.buildings[i].defId);
                if (def != null && def.kind == BuildingKind.Warehouse) return Database.WarehouseCapacity(s.buildings[i].level);
            }
            return Database.WarehouseCapacity(1);
        }

        public static int FreeSpace(GameState s)
        {
            int f = StorageCapacity(s) - StorageUsed(s);
            return f < 0 ? 0 : f;
        }

        public static int WorkerCapacity(GameState s)
        {
            int sum = 0;
            for (int i = 0; i < s.buildings.Count; i++)
            {
                var def = Database.GetBuilding(s.buildings[i].defId);
                if (def != null && def.kind == BuildingKind.House) sum += Database.HouseWorkerSlots(s.buildings[i].level);
            }
            return sum;
        }

        public static int CountBuildings(GameState s, string defId)
        {
            int n = 0;
            for (int i = 0; i < s.buildings.Count; i++)
                if (s.buildings[i].defId == defId) n++;
            return n;
        }

        public static BuildingState FindBuilding(GameState s, int uid)
        {
            for (int i = 0; i < s.buildings.Count; i++)
                if (s.buildings[i].uid == uid) return s.buildings[i];
            return null;
        }

        public static ObstacleState FindObstacle(GameState s, int uid)
        {
            for (int i = 0; i < s.obstacles.Count; i++)
                if (s.obstacles[i].uid == uid) return s.obstacles[i];
            return null;
        }
    }
}
