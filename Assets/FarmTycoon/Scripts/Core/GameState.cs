using System;
using System.Collections.Generic;

namespace FarmTycoon
{
    [Serializable]
    public class BuildingState
    {
        public int uid;
        public string defId;
        public int x, y;
        public int level = 1;

        // Field:
        public string cropId = "";          // "" = empty
        public double plantTime, readyTime; // UTC unix seconds
        public string lastCropId = "";

        // Producer:
        public bool producing;
        public double cycleStart, cycleEnd;
        public int storedOutput;            // finished output items waiting to be collected

        [NonSerialized] public bool reserved; // worker reservation
    }

    [Serializable]
    public class ObstacleState
    {
        public int uid;
        public string kind;
        public int x, y;
        public int variant;
    }

    [Serializable]
    public class OrderState
    {
        public List<ItemAmount> items = new List<ItemAmount>();
        public int rewardCoins;
        public int rewardXp;
        public double cooldownUntil; // > now => slot empty, waiting
    }

    // ---- v2: ship & dock ----
    [Serializable]
    public class ShipCrate
    {
        public string itemId;
        public int amount;
        public int rewardCoins;
        public int rewardXp;
        public bool filled;
    }

    /// <summary>
    /// Ship timeline in absolute UTC seconds. Away: arrives at arriveTime. Docked: leaves at leaveTime.
    /// After it leaves, leaveTime keeps the actual departure moment (used by the sailing-away animation).
    /// JsonUtility cannot store null, so "not started yet" is arriveTime == 0 && !docked.
    /// </summary>
    [Serializable]
    public class ShipState
    {
        public bool docked;
        public double arriveTime, leaveTime;
        public List<ShipCrate> crates = new List<ShipCrate>();
    }

    /// <summary>Daily reward view model (computed, not saved).</summary>
    public class DailyRewardInfo
    {
        public int streakDay;          // 1..7: the day that is claimable now, or the day already claimed today
        public bool claimableToday;
        public int[] coins;            // 7 entries (Database.DailyCoins)
        public int day7Wood;           // extra wood on day 7
    }

    [Serializable]
    public class GameState
    {
        public const int CurrentVersion = 2;
        public int version = CurrentVersion;
        public long coins;
        public int level = 1;
        public int xp;
        public List<ItemAmount> inventory = new List<ItemAmount>();
        public List<int> ownedPlots = new List<int>();
        public List<BuildingState> buildings = new List<BuildingState>();
        public List<ObstacleState> obstacles = new List<ObstacleState>();
        public int workers;
        public List<OrderState> orders = new List<OrderState>();
        public int questIndex;
        public int questProgress;
        public int nextUid = 1;
        public double lastSaveTime;

        // ---- v2 ----
        public ShipState ship = new ShipState();
        public double boostUntil;        // UTC seconds; boost active while Now < boostUntil
        public int dailyStreak;          // last claimed streak day (1..7), 0 = never
        public long lastDailyClaimDay;   // Database.DayNumber of the last claim, 0 = never
    }
}
