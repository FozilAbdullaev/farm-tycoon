using System;
using System.Collections.Generic;
using Random = UnityEngine.Random;

namespace FarmTycoon
{
    /// <summary>The 3 order slots ("business"): generation, cooldowns, regeneration.</summary>
    public static class OrderSystem
    {
        public const int Slots = 3;
        public const double FulfillCooldown = 20;
        public const double SkipCooldown = 60;

        static readonly List<string> tmpItems = new List<string>();

        public static void EnsureSlots(GameState s)
        {
            if (s.orders == null) s.orders = new List<OrderState>();
            while (s.orders.Count > Slots) s.orders.RemoveAt(s.orders.Count - 1);
            while (s.orders.Count < Slots) s.orders.Add(new OrderState());
            for (int i = 0; i < s.orders.Count; i++)
            {
                if (s.orders[i] == null) s.orders[i] = new OrderState();
                if (s.orders[i].items == null) s.orders[i].items = new List<ItemAmount>();
            }
        }

        /// <summary>Items the player can currently produce: unlocked crops + outputs of owned producers (always wheat).</summary>
        public static void AvailableItems(GameState s, List<string> result)
        {
            result.Clear();
            result.Add("wheat");
            for (int i = 0; i < Database.Crops.Count; i++)
            {
                var c = Database.Crops[i];
                if (c.unlockLevel <= s.level && !result.Contains(c.itemId)) result.Add(c.itemId);
            }
            for (int i = 0; i < s.buildings.Count; i++)
            {
                var def = Database.GetBuilding(s.buildings[i].defId);
                if (def == null || def.recipe == null) continue;
                string id = def.recipe.output.itemId;
                if (!result.Contains(id)) result.Add(id);
            }
        }

        public static void Generate(GameState s, OrderState o)
        {
            AvailableItems(s, tmpItems);
            o.items.Clear();
            o.cooldownUntil = 0;
            int lines = Random.Range(1, Math.Min(3, tmpItems.Count) + 1);
            int maxAmount = 6 + s.level / 2;
            int totalCap = Math.Max(4, (int)(Economy.StorageCapacity(s) * 0.7f));
            int total = 0, value = 0;
            for (int l = 0; l < lines; l++)
            {
                int idx = Random.Range(0, tmpItems.Count);
                string id = tmpItems[idx];
                tmpItems.RemoveAt(idx);
                var item = Database.GetItem(id);
                int amount = Random.Range(2, maxAmount + 1);
                // Expensive processed goods come in smaller batches (keeps orders achievable).
                if (item != null && item.sellPrice >= 50) amount = Math.Max(1, amount / 3);
                if (total + amount > totalCap) amount = Math.Max(1, totalCap - total);
                o.items.Add(new ItemAmount(id, amount));
                total += amount;
                value += (item != null ? item.sellPrice : 1) * amount;
                if (tmpItems.Count == 0 || total >= totalCap) break;
            }
            o.rewardCoins = (int)Math.Round(value * Random.Range(1.4f, 1.8f), MidpointRounding.AwayFromZero);
            o.rewardXp = (int)Math.Round(total * 1.5, MidpointRounding.AwayFromZero) + s.level;
        }

        public static bool IsActive(OrderState o)
        {
            return o != null && o.items != null && o.items.Count > 0;
        }

        /// <summary>Regenerates slots whose cooldown has elapsed. Returns true when anything changed.</summary>
        public static bool Tick(GameState s, double now)
        {
            bool changed = false;
            for (int i = 0; i < s.orders.Count; i++)
            {
                var o = s.orders[i];
                if (!IsActive(o) && now >= o.cooldownUntil)
                {
                    Generate(s, o);
                    changed = true;
                }
            }
            return changed;
        }

        public static void Clear(OrderState o, double cooldownUntil)
        {
            o.items.Clear();
            o.rewardCoins = 0;
            o.rewardXp = 0;
            o.cooldownUntil = cooldownUntil;
        }
    }
}
