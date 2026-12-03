using System;
using System.Collections.Generic;
using Random = UnityEngine.Random;

namespace FarmTycoon
{
    /// <summary>
    /// Ship &amp; dock (SPEC_V2 §1). Pure state logic over GameState.ship with absolute UTC times, so it catches up
    /// correctly after the game was closed. Cycle: away --(arriveTime)--> docked (3 crates) --(leaveTime / all crates
    /// filled / sent away)--> away, next arrival = departure + ShipAwaySeconds.
    /// </summary>
    public static class ShipSystem
    {
        public const int Crates = 3;
        /// <summary>When all crates are filled the ship lingers this long (so the player sees it), then sails.</summary>
        public const double LeaveDelayWhenFull = 4;

        static readonly List<string> tmpItems = new List<string>();

        public static bool Unlocked(GameState s) { return s != null && s.level >= Database.DockUnlockLevel; }

        static bool NotStarted(ShipState sh) { return !sh.docked && sh.arriveTime <= 0; }

        /// <summary>Advances the ship timeline to 'now'. Returns true when its visible state changed.</summary>
        public static bool Tick(GameState s, double now)
        {
            if (s.ship == null) s.ship = new ShipState();
            var sh = s.ship;
            if (sh.crates == null) sh.crates = new List<ShipCrate>();
            if (!Unlocked(s)) return false;
            if (NotStarted(sh))
            {
                sh.arriveTime = now + Database.ShipFirstArrivalSeconds;
                return true;
            }
            bool changed = false;
            for (int guard = 0; guard < 8; guard++)
            {
                if (!sh.docked && now >= sh.arriveTime)
                {
                    // Arrive. If we were away for a very long time, skip whole missed cycles in one step.
                    double cycle = Database.ShipDockedSeconds + Database.ShipAwaySeconds;
                    double t = sh.arriveTime;
                    if (now - t > cycle) t += Math.Floor((now - t) / cycle) * cycle;
                    Dock(s, t);
                    changed = true;
                }
                else if (sh.docked && now >= sh.leaveTime)
                {
                    Depart(sh, sh.leaveTime);
                    changed = true;
                }
                else break;
            }
            return changed;
        }

        static void Dock(GameState s, double t)
        {
            var sh = s.ship;
            sh.docked = true;
            sh.arriveTime = t;
            sh.leaveTime = t + Database.ShipDockedSeconds;
            Generate(s);
        }

        /// <summary>Sails away at time t; the next ship arrives ShipAwaySeconds later.</summary>
        public static void Depart(ShipState sh, double t)
        {
            sh.docked = false;
            sh.leaveTime = t;
            sh.arriveTime = t + Database.ShipAwaySeconds;
            sh.crates.Clear();
        }

        /// <summary>3 crates, one item line each, from what the player can produce; larger than orders.</summary>
        public static void Generate(GameState s)
        {
            var sh = s.ship;
            sh.crates.Clear();
            OrderSystem.AvailableItems(s, tmpItems);
            int cap = Math.Max(6, (int)(Economy.StorageCapacity(s) * 0.5f));
            for (int i = 0; i < Crates; i++)
            {
                if (tmpItems.Count == 0) OrderSystem.AvailableItems(s, tmpItems); // fewer items than crates: allow repeats
                int idx = Random.Range(0, tmpItems.Count);
                string id = tmpItems[idx];
                tmpItems.RemoveAt(idx);
                var item = Database.GetItem(id);
                int price = item != null ? item.sellPrice : 1;
                int amount = Random.Range(5, 11 + s.level);
                if (price >= 50) amount = Math.Max(1, amount / 4);
                else if (price >= 30) amount = Math.Max(2, amount / 2);
                amount = Math.Min(amount, cap);
                sh.crates.Add(new ShipCrate
                {
                    itemId = id,
                    amount = amount,
                    rewardCoins = (int)Math.Round(price * amount * Random.Range(1.5f, 1.9f), MidpointRounding.AwayFromZero),
                    rewardXp = (int)Math.Round(amount * 1.5, MidpointRounding.AwayFromZero) + s.level / 2,
                    filled = false,
                });
            }
        }

        public static bool AllFilled(ShipState sh)
        {
            if (sh == null || sh.crates == null || sh.crates.Count == 0) return false;
            for (int i = 0; i < sh.crates.Count; i++) if (!sh.crates[i].filled) return false;
            return true;
        }
    }
}
