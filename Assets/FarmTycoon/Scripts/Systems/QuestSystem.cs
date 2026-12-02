namespace FarmTycoon
{
    public class QuestInfo
    {
        public string title;
        public int progress;
        public int target;
        public int rewardCoins;
        public bool IsComplete => progress >= target;
    }

    public enum QuestType
    {
        PlantCrop,      // counter: crops of param planted
        HarvestItem,    // counter: items of param harvested
        SellAny,        // counter: items sold
        FulfillOrder,   // counter
        BuyPlot,        // counter
        ClearObstacle,  // counter
        OwnBuildings,   // state: CountBuildings(param) >= target
        ReachLevel,     // state: level >= target
        OwnWorkers      // state: workers >= target
    }

    public class QuestDef
    {
        public string title;
        public QuestType type;
        public string param;
        public int target;
        public int rewardCoins;

        public QuestDef(string title, QuestType type, string param, int target, int reward)
        {
            this.title = title; this.type = type; this.param = param; this.target = target; rewardCoins = reward;
        }

        public bool IsCounter
        {
            get { return type != QuestType.OwnBuildings && type != QuestType.ReachLevel && type != QuestType.OwnWorkers; }
        }
    }

    /// <summary>Sequential guided quests (SPEC §1 Quests).</summary>
    public static class QuestSystem
    {
        public const string AllDoneText = "Все задания выполнены!";

        public static readonly QuestDef[] Quests =
        {
            new QuestDef("Посади пшеницу", QuestType.PlantCrop, "wheat", 1, 30),
            new QuestDef("Собери 10 пшеницы", QuestType.HarvestItem, "wheat", 10, 50),
            new QuestDef("Продай любые товары", QuestType.SellAny, null, 1, 50),
            new QuestDef("Построй ещё одну грядку", QuestType.OwnBuildings, "field", 3, 80),
            new QuestDef("Достигни 2 уровня", QuestType.ReachLevel, null, 2, 100),
            new QuestDef("Найми работника", QuestType.OwnWorkers, null, 1, 120),
            new QuestDef("Построй курятник", QuestType.OwnBuildings, "coop", 1, 150),
            new QuestDef("Выполни заказ", QuestType.FulfillOrder, null, 1, 150),
            new QuestDef("Купи участок земли", QuestType.BuyPlot, null, 1, 300),
            new QuestDef("Расчисти 3 препятствия", QuestType.ClearObstacle, null, 3, 200),
            new QuestDef("Построй пекарню", QuestType.OwnBuildings, "bakery", 1, 400),
            new QuestDef("Достигни 8 уровня", QuestType.ReachLevel, null, 8, 1000),
        };

        public static QuestDef Current(GameState s)
        {
            if (s.questIndex < 0 || s.questIndex >= Quests.Length) return null;
            return Quests[s.questIndex];
        }

        public static int Progress(GameState s, QuestDef q)
        {
            int p;
            switch (q.type)
            {
                case QuestType.OwnBuildings: p = Economy.CountBuildings(s, q.param); break;
                case QuestType.ReachLevel: p = s.level; break;
                case QuestType.OwnWorkers: p = s.workers; break;
                default: p = s.questProgress; break;
            }
            return p > q.target ? q.target : p;
        }

        /// <summary>Fills info from state; returns false when all quests are done.</summary>
        public static bool Fill(GameState s, QuestInfo info)
        {
            var q = Current(s);
            if (q == null) return false;
            info.title = q.title;
            info.target = q.target;
            info.rewardCoins = q.rewardCoins;
            info.progress = Progress(s, q);
            return true;
        }

        /// <summary>Advances a counter quest. param null = any. Returns true if progress changed.</summary>
        public static bool Notify(GameState s, QuestType type, string param, int amount)
        {
            var q = Current(s);
            if (q == null || !q.IsCounter || q.type != type || amount <= 0) return false;
            if (q.param != null && q.param != param) return false;
            if (s.questProgress >= q.target) return false;
            s.questProgress += amount;
            if (s.questProgress > q.target) s.questProgress = q.target;
            return true;
        }
    }
}
