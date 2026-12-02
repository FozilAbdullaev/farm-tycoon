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

    [Serializable]
    public class GameState
    {
        public int version = 1;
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
    }
}
