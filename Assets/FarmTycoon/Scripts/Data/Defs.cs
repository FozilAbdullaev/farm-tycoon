using System;

namespace FarmTycoon
{
    public enum BuildingKind { Field, Producer, House, Warehouse, Decoration, Dock }

    [Serializable]
    public struct ItemAmount
    {
        public string itemId;
        public int amount;
        public ItemAmount(string id, int a) { itemId = id; amount = a; }
    }

    public class ItemDef
    {
        public string id;
        public string name;
        public int sellPrice;
        public string icon;
    }

    public class CropDef
    {
        public string id;
        public string itemId;
        public string name;
        public float growSeconds;
        public int seedCost;
        public int baseYield;
        public int xp;
        public int unlockLevel;

        string[] stageSprites;

        /// <summary>Overlay sprite name for growth stage 1..3 (cached, no allocations).</summary>
        public string StageSprite(int stage)
        {
            if (stageSprites == null)
                stageSprites = new[] { "crop_" + id + "_1", "crop_" + id + "_2", "crop_" + id + "_3" };
            if (stage < 1) stage = 1;
            if (stage > 3) stage = 3;
            return stageSprites[stage - 1];
        }
    }

    public class RecipeDef
    {
        public ItemAmount[] inputs;
        public ItemAmount output;
        public float seconds;
        public int xp;
    }

    public class BuildingDef
    {
        public string id;
        public string name;
        public string description;
        public BuildingKind kind;
        public int width;
        public int height;
        public int cost;
        public int woodCost;
        public int unlockLevel;
        public int maxCount;
        public int maxLevel;
        public RecipeDef recipe; // null if none
        public string sprite;
        public int xpOnBuild;
        public bool inShop;

        // ---- v2 ----
        public bool flat;              // drawn flat like fields (below standing objects); hit-tested by footprint only
        public string variantPrefix;   // non-null: sprite = variantPrefix + (1..variants) picked by position hash
        public int variants;
        public bool movable = true;    // BeginMove allowed (the dock is fixed)
        public bool demolishable = true;
    }

    /// <summary>Clearable obstacle kind (tree / rock / bush). Not part of the UI contract, but public for convenience.</summary>
    public class ObstacleDef
    {
        public string kind;
        public string name;
        public int clearCost;
        public int wood;
        public int xp;
        public string[] sprites;
    }
}
