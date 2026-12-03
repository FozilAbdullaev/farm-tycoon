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

        // ---- v2 (SPEC_V2) ----
        public const int DockX = 14, DockY = -3;           // pre-placed 3×3 dock on the lake edge (outside the grid)
        public const int DockUnlockLevel = 5;
        public const double ShipDockedSeconds = 600;       // ship stays 10 min
        public const double ShipAwaySeconds = 180;         // next ship 3 min after it left
        public const double ShipFirstArrivalSeconds = 20;  // first ship after the dock unlocks / on a fresh v2 save
        public const float ShipFullBonus = 0.5f;           // +50% of all crate rewards when all 3 crates are filled
        public const double BoostSeconds = 180;            // ×2 speed for 3 min
        public const float BoostFactor = 2f;
        public const float DemolishRefund = 0.5f;
        public static readonly int[] DailyCoins = { 100, 150, 200, 300, 400, 500, 1000 };
        public const int DailyDay7Wood = 10;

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
            Bld("path", "Дорожка", "Каменная дорожка для красоты.", BuildingKind.Decoration, 1, 1, 10, 0, 1, 200, 1, null, "deco_path_1", 0, true);
            buildingMap["path"].flat = true;
            buildingMap["path"].variantPrefix = "deco_path_";
            buildingMap["path"].variants = 3;
            Bld("dock", "Причал", "Сюда приплывает корабль за товарами.", BuildingKind.Dock, 3, 3, 0, 0, DockUnlockLevel, 1, 1, null, "bld_dock", 0, false);
            buildingMap["dock"].movable = false;
            buildingMap["dock"].demolishable = false;
            buildingMap["warehouse"].demolishable = false;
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

        /// <summary>Sprite for a building: dock locked look, position-hash variant (paths), else def.sprite.</summary>
        public static string SpriteFor(BuildingDef def, int x, int y, int playerLevel)
        {
            if (def == null) return null;
            if (def.kind == BuildingKind.Dock && playerLevel < DockUnlockLevel) return "bld_dock_broken";
            if (def.variantPrefix != null && def.variants > 0)
            {
                unchecked
                {
                    uint h = (uint)(x * 73856093) ^ (uint)(y * 19349663);
                    h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15;
                    return def.variantPrefix + (1 + (int)(h % (uint)def.variants));
                }
            }
            return def.sprite;
        }

        /// <summary>UTC day number (days since the Unix epoch) for the daily reward.</summary>
        public static long DayNumber(double unixSeconds) { return (long)Math.Floor(unixSeconds / 86400.0); }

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
