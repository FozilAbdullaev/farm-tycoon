using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// 2:1 dimetric projection (SPEC_ISO). Game logic lives in grid space; everything visual goes through here.
    /// Grid point (x,y) is a tile CORNER; tile (x,y) has its center at (x+0.5, y+0.5). A tile is 2×1 world units.
    /// </summary>
    public static class Iso
    {
        public const float HalfW = 1f;    // world x per grid step
        public const float HalfH = 0.5f;  // world y per grid step

        public static Vector3 GridToWorld(float x, float y)
        {
            return new Vector3((x - y) * HalfW, (x + y) * HalfH, 0f);
        }

        public static Vector3 GridToWorld(Vector2 g) { return GridToWorld(g.x, g.y); }

        /// <summary>Continuous grid coordinates of a world point.</summary>
        public static Vector2 WorldToGrid(Vector2 w)
        {
            return new Vector2(w.y + w.x * 0.5f, w.y - w.x * 0.5f);
        }

        /// <summary>Tile containing a world point.</summary>
        public static Vector2Int WorldToTile(Vector2 w)
        {
            Vector2 g = WorldToGrid(w);
            return new Vector2Int(Mathf.FloorToInt(g.x), Mathf.FloorToInt(g.y));
        }

        /// <summary>World position of a tile center (where units/trees/rocks stand).</summary>
        public static Vector3 TileCenter(int x, int y) { return GridToWorld(x + 0.5f, y + 0.5f); }

        /// <summary>World position of a footprint's front (lowest) vertex = building sprite pivot.</summary>
        public static Vector3 FootprintBase(int x, int y) { return GridToWorld(x, y); }

        /// <summary>World position of a footprint's center (used as its sort point and fx anchor).</summary>
        public static Vector3 FootprintCenter(int x, int y, int w, int h) { return GridToWorld(x + w * 0.5f, y + h * 0.5f); }

        /// <summary>Sorting order for a standing object whose ground sort point has world y = worldY.</summary>
        public static int SortOrder(float worldY) { return -(int)(worldY * 100f); }

        /// <summary>Sorting order for a standing object at continuous grid position g (its feet).</summary>
        public static int SortOrderGrid(Vector2 g) { return SortOrder((g.x + g.y) * HalfH); }
    }
}
