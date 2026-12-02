using System;
using System.Collections.Generic;

namespace FarmTycoon
{
    /// <summary>All static game data and balance formulas (SPEC §1).</summary>
    public static class Database
    {
        public const int GridW = 30, GridH = 30, PlotSize = 6, PlotsX = 5, PlotsY = 5, MaxLevel = 30;
        public const int StartPlot = 12;
        public const long StartCoins = 250;

        static readonly List<ItemDef> items = new List<ItemDef>();
        static readonly List<CropDef> crops = new List<CropDef>();
        static readonly List<BuildingDef> buildings = new List<BuildingDef>();
        static readonly List<ObstacleDef> obstacles = new List<ObstacleDef>();
        static readonly Dictionary<string, ItemDef> itemMap = new Dictionary<string, ItemDef>();
        static readonly Dictionary<string, CropDef> cropMap = new Dictionary<string, CropDef>();
        static readonly Dictionary<string, BuildingDef> buildingMap = new Dictionary<string, BuildingDef>();
        static readonly Dictionary<string, ObstacleDef> obstacleMap = new Dictionary<string, ObstacleDef>();

        public static IReadOnlyList<ItemDef> Items { get { return items; } }
        public static IReadOnlyList<CropDef> Crops { get { return crops; } }
        public static IReadOnlyList<BuildingDef> Buildings { get { return buildings; } }
        public static IReadOnlyList<ObstacleDef> Obstacles { get { return obstacles; } }

        static Database()
        {
            // ---- items ----
            Item("wheat", "Пшеница", 4);
            Item("carrot", "Морковь", 9);
            Item("corn", "Кукуруза", 12);
            Item("tomato", "Помидор", 18);
            Item("pumpkin", "Тыква", 40);
            Item("egg", "Яйцо", 15);
            Item("milk", "Молоко", 35);
            Item("wood", "Древесина", 8);
            Item("bread", "Хлеб", 50);
            Item("cheese", "Сыр", 110);
            Item("pie", "Тыквенный пирог", 160);

            // ---- crops ----
            Crop("wheat", 20, 5, 3, 2, 1);
            Crop("carrot", 40, 10, 3, 3, 2);
            Crop("corn", 60, 15, 3, 4, 4);
            Crop("tomato", 90, 25, 3, 6, 6);
            Crop("pumpkin", 150, 40, 2, 10, 9);

            // ---- buildings ----
            Bld("field", "Грядка", "Сажайте культуры и собирайте урожай.", BuildingKind.Field, 2, 2, 40, 0, 1, 24, 5, null, "bld_field", 0, true);
            Bld("warehouse", "Склад", "Хранит все ваши товары. Улучшение увеличивает вместимость.", BuildingKind.Warehouse, 2, 2, 0, 0, 1, 1, 5, null, "bld_warehouse", 0, false);
            Bld("house", "Домик фермера", "Даёт места для работников.", BuildingKind.House, 2, 2, 350, 5, 2, 6, 5, null, "bld_house", 0, true);
            Bld("sawmill", "Лесопилка", "Производит древесину.", BuildingKind.Producer, 2, 2, 700, 0, 3, 2, 5,
                Recipe(new ItemAmount[0], new ItemAmount("wood", 1), 40, 2), "bld_sawmill", 0, true);
            Bld("coop", "Курятник", "Куры несут яйца, если кормить их пшеницей.", BuildingKind.Producer, 2, 2, 500, 5, 3, 4, 5,
                Recipe(new[] { new ItemAmount("wheat", 1) }, new ItemAmount("egg", 2), 30, 3), "bld_coop", 0, true);
            Bld("bakery", "Пекарня", "Печёт хлеб из пшеницы и яиц.", BuildingKind.Producer, 2, 2, 1500, 15, 5, 3, 5,
                Recipe(new[] { new ItemAmount("wheat", 3), new ItemAmount("egg", 1) }, new ItemAmount("bread", 1), 60, 8), "bld_bakery", 0, true);
            Bld("barn", "Коровник", "Коровы дают молоко, если кормить их кукурузой.", BuildingKind.Producer, 3, 3, 2500, 20, 6, 3, 5,
                Recipe(new[] { new ItemAmount("corn", 2) }, new ItemAmount("milk", 1), 45, 6), "bld_barn", 0, true);
            Bld("dairy", "Сыроварня", "Делает сыр из молока.", BuildingKind.Producer, 2, 2, 4000, 25, 8, 2, 5,
                Recipe(new[] { new ItemAmount("milk", 2) }, new ItemAmount("cheese", 1), 90, 12), "bld_dairy", 0, true);
            Bld("kitchen", "Пирожковая", "Печёт тыквенные пироги.", BuildingKind.Producer, 2, 2, 6500, 30, 10, 2, 5,
                Recipe(new[] { new ItemAmount("pumpkin", 1), new ItemAmount("egg", 1), new ItemAmount("wheat", 2) }, new ItemAmount("pie", 1), 120, 18), "bld_kitchen", 0, true);
            Bld("flowerbed", "Клумба", "Украшение фермы. +5 опыта при постройке.", BuildingKind.Decoration, 1, 1, 60, 0, 2, 30, 1, null, "deco_flowerbed", 5, true);
            Bld("scarecrow", "Пугало", "Украшение фермы. +10 опыта при постройке.", BuildingKind.Decoration, 1, 1, 120, 2, 3, 10, 1, null, "deco_scarecrow", 10, true);
            Bld("well", "Колодец", "Украшение фермы. +20 опыта при постройке.", BuildingKind.Decoration, 1, 1, 300, 5, 4, 4, 1, null, "deco_well", 20, true);

            // ---- obstacles ----
            Obs("tree", "Дерево", 20, 2, 3, "obj_tree_1", "obj_tree_2");
            Obs("rock", "Камень", 40, 0, 5, "obj_rock");
            Obs("bush", "Куст", 10, 1, 2, "obj_bush");
        }

        static void Item(string id, string name, int price)
        {
            var d = new ItemDef { id = id, name = name, sellPrice = price, icon = "icon_" + id };
            items.Add(d); itemMap[id] = d;
        }

        static void Crop(string id, float grow, int seed, int yield, int xp, int unlock)
        {
            var item = itemMap[id];
            var d = new CropDef { id = id, itemId = id, name = item.name, growSeconds = grow, seedCost = seed, baseYield = yield, xp = xp, unlockLevel = unlock };
            crops.Add(d); cropMap[id] = d;
        }

        static RecipeDef Recipe(ItemAmount[] inputs, ItemAmount output, float seconds, int xp)
        {
            return new RecipeDef { inputs = inputs, output = output, seconds = seconds, xp = xp };
        }

        static void Bld(string id, string name, string desc, BuildingKind kind, int w, int h, int cost, int wood, int unlock,
                        int maxCount, int maxLevel, RecipeDef recipe, string sprite, int xpOnBuild, bool inShop)
        {
            var d = new BuildingDef
            {
                id = id, name = name, description = desc, kind = kind, width = w, height = h, cost = cost, woodCost = wood,
                unlockLevel = unlock, maxCount = maxCount, maxLevel = maxLevel, recipe = recipe, sprite = sprite,
                xpOnBuild = xpOnBuild, inShop = inShop
            };
            buildings.Add(d); buildingMap[id] = d;
        }

        static void Obs(string kind, string name, int cost, int wood, int xp, params string[] sprites)
        {
            var d = new ObstacleDef { kind = kind, name = name, clearCost = cost, wood = wood, xp = xp, sprites = sprites };
            obstacles.Add(d); obstacleMap[kind] = d;
        }

        public static ItemDef GetItem(string id)
        {
            ItemDef d; return id != null && itemMap.TryGetValue(id, out d) ? d : null;
        }

        public static CropDef GetCrop(string id)
        {
            CropDef d; return id != null && cropMap.TryGetValue(id, out d) ? d : null;
        }

        public static BuildingDef GetBuilding(string id)
        {
            BuildingDef d; return id != null && buildingMap.TryGetValue(id, out d) ? d : null;
        }

        public static ObstacleDef GetObstacle(string kind)
        {
            ObstacleDef d; return kind != null && obstacleMap.TryGetValue(kind, out d) ? d : null;
        }

        // ---- formulas ----

        static int Round(double v) { return (int)Math.Round(v, MidpointRounding.AwayFromZero); }
        static int Round10(double v) { return (int)Math.Round(v / 10.0, MidpointRounding.AwayFromZero) * 10; }

        /// <summary>XP needed to go from level L to L+1.</summary>
        public static int XpForLevel(int level)
        {
            if (level < 1) level = 1;
            return Round(25 + 18 * Math.Pow(level - 1, 1.45));
        }

        /// <summary>Price of the next plot when the player owns <paramref name="ownedCount"/> plots.</summary>
        public static int PlotPrice(int ownedCount)
        {
            if (ownedCount < 1) ownedCount = 1;
            return Round10(300 * Math.Pow(1.45, ownedCount - 1));
        }

        public static int WorkerHireCost(int currentWorkers)
        {
            if (currentWorkers < 0) currentWorkers = 0;
            return Round10(150 * Math.Pow(1.6, currentWorkers));
        }

        /// <summary>Cost to upgrade from currentLevel to currentLevel+1.</summary>
        public static int UpgradeCost(BuildingDef def, int currentLevel)
        {
            if (def == null) return 0;
            if (currentLevel < 1) currentLevel = 1;
            int baseCost = Math.Max(def.cost, 300);
            return Round(baseCost * 0.8 * Math.Pow(1.8, currentLevel - 1));
        }

        public static int WarehouseCapacity(int level) { return 60 + 40 * (Math.Max(1, level) - 1); }
        public static int HouseWorkerSlots(int level) { return 2 + (Math.Max(1, level) - 1); }
        public static int ProducerOutputCap(int level) { return 3 + Math.Max(1, level); }

        public static float ProducerCycleSeconds(BuildingDef def, int level)
        {
            if (def == null || def.recipe == null) return 1f;
            return def.recipe.seconds / (1f + 0.25f * (Math.Max(1, level) - 1));
        }
    }
}
