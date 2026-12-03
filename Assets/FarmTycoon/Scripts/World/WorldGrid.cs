using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Tile occupancy + plot ownership cache and coordinate helpers.
    /// Occupancy cell: 0 = empty, &gt;0 = building uid, &lt;0 = -obstacle uid.
    /// </summary>
    public class WorldGrid
    {
        public const int W = Database.GridW, H = Database.GridH;
        public const int PlotCount = Database.PlotsX * Database.PlotsY;

        readonly int[,] occ = new int[W, H];
        readonly bool[] owned = new bool[PlotCount];

        public void Rebuild(GameState s)
        {
            System.Array.Clear(occ, 0, occ.Length);
            for (int i = 0; i < PlotCount; i++) owned[i] = false;
            foreach (int p in s.ownedPlots)
                if (p >= 0 && p < PlotCount) owned[p] = true;

            foreach (var b in s.buildings)
            {
                var def = Database.GetBuilding(b.defId);
                if (def == null) continue;
                for (int x = b.x; x < b.x + def.width; x++)
                    for (int y = b.y; y < b.y + def.height; y++)
                        if (InBounds(x, y)) occ[x, y] = b.uid;
            }
            foreach (var o in s.obstacles)
                if (InBounds(o.x, o.y)) occ[o.x, o.y] = -o.uid;
        }

        // ---- static helpers ----

        public static bool InBounds(int x, int y) { return x >= 0 && y >= 0 && x < W && y < H; }

        public static int PlotIndexOfTile(int x, int y)
        {
            if (!InBounds(x, y)) return -1;
            return (y / Database.PlotSize) * Database.PlotsX + (x / Database.PlotSize);
        }

        public static int PlotX(int index) { return index % Database.PlotsX; }
        public static int PlotY(int index) { return index / Database.PlotsX; }

        public static RectInt PlotRect(int index)
        {
            return new RectInt(PlotX(index) * Database.PlotSize, PlotY(index) * Database.PlotSize, Database.PlotSize, Database.PlotSize);
        }

        /// <summary>Plot center in GRID coordinates.</summary>
        public static Vector2 PlotCenter(int index)
        {
            return new Vector2(PlotX(index) * Database.PlotSize + Database.PlotSize * 0.5f,
                               PlotY(index) * Database.PlotSize + Database.PlotSize * 0.5f);
        }

        /// <summary>Tile under a world point (isometric).</summary>
        public static Vector2Int WorldToTile(Vector2 p) { return Iso.WorldToTile(p); }

        /// <summary>World position of a footprint's front vertex (building pivot).</summary>
        public static Vector3 FootprintBase(int x, int y) { return Iso.FootprintBase(x, y); }

        /// <summary>Sorting order for standing world objects (sort point world y).</summary>
        public static int SortOrder(float worldY) { return Iso.SortOrder(worldY); }

        /// <summary>Flat objects (fields) are drawn under all standing objects but above ground/tint.</summary>
        public static int FlatSortOrder(float worldY) { return -20000 - (int)(worldY * 10f); }

        public static bool AreAdjacent(int a, int b)
        {
            int ax = PlotX(a), ay = PlotY(a), bx = PlotX(b), by = PlotY(b);
            return Mathf.Abs(ax - bx) + Mathf.Abs(ay - by) == 1;
        }

        // ---- queries ----

        public int Get(int x, int y) { return InBounds(x, y) ? occ[x, y] : 0; }
        public bool IsFree(int x, int y) { return InBounds(x, y) && occ[x, y] == 0; }

        public bool IsPlotOwned(int index) { return index >= 0 && index < PlotCount && owned[index]; }

        public bool IsTileOwned(int x, int y)
        {
            int p = PlotIndexOfTile(x, y);
            return p >= 0 && owned[p];
        }

        public bool IsPlotAdjacentToOwned(int index)
        {
            if (index < 0 || index >= PlotCount) return false;
            for (int i = 0; i < PlotCount; i++)
                if (owned[i] && AreAdjacent(i, index)) return true;
            return false;
        }

        public int OwnedCount
        {
            get { int n = 0; for (int i = 0; i < PlotCount; i++) if (owned[i]) n++; return n; }
        }

        /// <summary>Valid placement: inside grid, fully on owned plots, no buildings/obstacles.</summary>
        public bool CanPlace(int x, int y, int w, int h) { return CanPlace(x, y, w, h, 0); }

        /// <summary>As CanPlace, but tiles occupied by building ignoreUid count as free (moving that building).</summary>
        public bool CanPlace(int x, int y, int w, int h, int ignoreUid)
        {
            for (int ix = x; ix < x + w; ix++)
                for (int iy = y; iy < y + h; iy++)
                {
                    if (!InBounds(ix, iy)) return false;
                    int o = occ[ix, iy];
                    if (o != 0 && (ignoreUid <= 0 || o != ignoreUid)) return false;
                    if (!IsTileOwned(ix, iy)) return false;
                }
            return true;
        }
    }
}
