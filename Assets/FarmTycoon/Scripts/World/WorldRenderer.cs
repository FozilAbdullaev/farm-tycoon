using System.Collections.Generic;
using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Static isometric scenery: diamond grass ground, forest border, sand + shore + animated lake,
    /// and the locked-plot layer (dark tint, decorative trees, "for sale" signs) rebuilt on OnPlotsChanged.
    /// </summary>
    public class WorldRenderer : MonoBehaviour
    {
        const int GroundOrder = -32000;
        const int TintOrder = -31000;
        // Grid range covered by ground tiles (the camera center is clamped to the map diamond, see CameraController).
        const int MinX = -18, MaxX = 46, MinY = -22, MaxY = 46;
        const int MaxForestDepth = 8;

        GameManager gm;
        Transform groundRoot, forestRoot, lockedRoot;
        readonly List<SpriteRenderer> waterTiles = new List<SpriteRenderer>();
        readonly List<bool> waterEven = new List<bool>();
        readonly List<Transform> purchasableSigns = new List<Transform>();
        Sprite water1, water2;
        float waterTimer;
        bool waterPhase;

        public void Init(GameManager manager)
        {
            gm = manager;
            groundRoot = NewRoot("Ground");
            forestRoot = NewRoot("Forest");
            lockedRoot = NewRoot("LockedPlots");
            BuildGround();
            BuildForest();
            RebuildPlots();
            gm.OnPlotsChanged += RebuildPlots;
        }

        void OnDestroy()
        {
            if (gm != null) gm.OnPlotsChanged -= RebuildPlots;
        }

        Transform NewRoot(string n)
        {
            var go = new GameObject(n);
            go.transform.SetParent(transform, false);
            return go.transform;
        }

        static SpriteRenderer MakeSprite(Transform parent, Sprite sprite, Vector3 pos, int order)
        {
            return SpriteLibrary.CreateSprite(sprite != null ? sprite.name : "sprite", parent, sprite, pos, order);
        }

        /// <summary>Deterministic 0..1 hash for a tile (stable visuals between sessions).</summary>
        static float Hash01(int x, int y, int salt)
        {
            unchecked
            {
                uint h = (uint)(x * 73856093) ^ (uint)(y * 19349663) ^ (uint)(salt * 83492791);
                h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15;
                return (h & 0xFFFFFF) / (float)0x1000000;
            }
        }

        // -------------------------------------------------------------------------------------------
        // Layout (grid space): lake on the low-y side (y<0: sand row y=-1, shore y=-2, water below),
        // forest on x<0, x>=30 and y>=30 (y>=0). In screen space the lake ends up bottom-right.

        void BuildGround()
        {
            var grass1 = SpriteLibrary.Get("tile_grass_1");
            var grass2 = SpriteLibrary.Get("tile_grass_2");
            var grass3 = SpriteLibrary.Get("tile_grass_3");
            var forest = SpriteLibrary.Get("tile_forest_floor");
            var sand = SpriteLibrary.Get("tile_sand");
            var shore = SpriteLibrary.Get("tile_shore");
            water1 = SpriteLibrary.Get("tile_water_1");
            water2 = SpriteLibrary.Get("tile_water_2");
            var scale = new Vector3(1.006f, 1.006f, 1f); // hide hairline seams between diamonds

            for (int x = MinX; x <= MaxX; x++)
                for (int y = MinY; y <= MaxY; y++)
                {
                    Sprite s;
                    bool water = false;
                    if (y == -1) s = sand;
                    else if (y == -2) s = shore;
                    else if (y < -2) { s = ((x + y) & 1) == 0 ? water1 : water2; water = true; }
                    else if (x < 0 || x >= WorldGrid.W || y >= WorldGrid.H) s = forest;
                    else
                    {
                        float h = Hash01(x, y, 1);
                        s = h < 0.6f ? grass1 : h < 0.85f ? grass2 : grass3;
                    }
                    var sr = MakeSprite(groundRoot, s, Iso.TileCenter(x, y), GroundOrder);
                    sr.transform.localScale = scale;
                    if (water)
                    {
                        waterTiles.Add(sr);
                        waterEven.Add(((x + y) & 1) == 0);
                    }
                }
        }

        void BuildForest()
        {
            var pine = SpriteLibrary.Get("obj_pine_big");
            var tree2 = SpriteLibrary.Get("obj_tree_2");
            for (int x = MinX; x <= MaxX; x++)
                for (int y = 0; y <= MaxY; y++)
                {
                    bool outside = x < 0 || x >= WorldGrid.W || y >= WorldGrid.H;
                    if (!outside) continue;
                    int depth = 0;
                    if (x < 0) depth = Mathf.Max(depth, -x);
                    if (x >= WorldGrid.W) depth = Mathf.Max(depth, x - WorldGrid.W + 1);
                    if (y >= WorldGrid.H) depth = Mathf.Max(depth, y - WorldGrid.H + 1);
                    if (depth > MaxForestDepth) continue;

                    // x<0 is the screen's front-left edge: keep it sparse so trees don't hide the farm.
                    bool front = x < 0 && y < WorldGrid.H;
                    float density = front
                        ? (depth == 1 ? 0f : depth == 2 ? 0.15f : depth == 3 ? 0.35f : 0.7f)
                        : (depth == 1 ? 0.35f : depth == 2 ? 0.7f : 0.95f);
                    if (Hash01(x, y, 7) >= density) continue;

                    float gx = x + 0.5f + (Hash01(x, y, 11) - 0.5f) * 0.6f;
                    float gy = y + 0.5f + (Hash01(x, y, 13) - 0.5f) * 0.6f;
                    if (gy < 0.3f) gy = 0.3f; // keep trunks off the sand row
                    bool big = !front && (depth >= 2 ? Hash01(x, y, 17) < 0.7f : Hash01(x, y, 17) < 0.35f);
                    Vector3 wp = Iso.GridToWorld(gx, gy);
                    var sr = MakeSprite(forestRoot, big ? pine : tree2, wp, Iso.SortOrder(wp.y));
                    float sc = 0.85f + Hash01(x, y, 19) * 0.3f;
                    sr.transform.localScale = new Vector3(Hash01(x, y, 23) < 0.5f ? -sc : sc, sc, 1f);
                    float shade = 0.82f + Hash01(x, y, 29) * 0.18f;
                    sr.color = new Color(shade, shade, shade, 1f);
                }
        }

        /// <summary>Recreates the locked-plot overlay layer.</summary>
        public void RebuildPlots()
        {
            purchasableSigns.Clear();
            for (int i = lockedRoot.childCount - 1; i >= 0; i--) Destroy(lockedRoot.GetChild(i).gameObject);
            if (gm == null || gm.State == null) return;

            var sign = SpriteLibrary.Get("obj_sign_sale");
            Sprite[] decor = { SpriteLibrary.Get("obj_tree_1"), SpriteLibrary.Get("obj_tree_2"), SpriteLibrary.Get("obj_bush") };

            for (int p = 0; p < WorldGrid.PlotCount; p++)
            {
                if (gm.Grid.IsPlotOwned(p)) continue;
                var r = WorldGrid.PlotRect(p);
                bool buyable = gm.Grid.IsPlotAdjacentToOwned(p);

                var plotRoot = new GameObject("Plot" + p).transform;
                plotRoot.SetParent(lockedRoot, false);

                // Dark tint (multiplies grass to ~0.6): one diamond scaled to the plot.
                Vector2 c = WorldGrid.PlotCenter(p);
                var tint = MakeSprite(plotRoot, SpriteLibrary.Diamond, Iso.GridToWorld(c.x, c.y), TintOrder);
                tint.transform.localScale = new Vector3(r.width, r.height, 1f);
                tint.color = new Color(0.05f, 0.12f, 0.02f, buyable ? 0.36f : 0.48f);

                // Decorative trees (deterministic per plot), avoiding the center where the sign stands.
                var rng = new System.Random(p * 7919 + 13);
                int count = 3 + rng.Next(3);
                for (int i = 0; i < count; i++)
                {
                    int lx = rng.Next(r.width), ly = rng.Next(r.height);
                    if (lx >= 2 && lx <= 3 && ly >= 2 && ly <= 3) continue;
                    var spr = decor[rng.Next(decor.Length)];
                    Vector3 wp = Iso.TileCenter(r.xMin + lx, r.yMin + ly);
                    var t = MakeSprite(plotRoot, spr, wp, Iso.SortOrder(wp.y));
                    t.color = new Color(0.72f, 0.78f, 0.7f, 1f);
                    if (rng.Next(2) == 0) t.transform.localScale = new Vector3(-1f, 1f, 1f);
                }

                // "For sale" sign at the center.
                Vector3 sp = Iso.GridToWorld(c.x, c.y);
                var s = MakeSprite(plotRoot, sign, sp, Iso.SortOrder(sp.y));
                if (buyable) purchasableSigns.Add(s.transform);
                else s.color = new Color(0.75f, 0.75f, 0.75f, 1f);
            }
        }

        void Update()
        {
            // Lake shimmer: swap water variants.
            waterTimer += Time.deltaTime;
            if (waterTimer >= 0.8f)
            {
                waterTimer = 0f;
                waterPhase = !waterPhase;
                for (int i = 0; i < waterTiles.Count; i++)
                {
                    waterTiles[i].sprite = waterEven[i] ^ waterPhase ? water1 : water2;
                }
            }

            // Buyable plot signs gently bounce to invite a tap.
            float tt = Time.time;
            for (int i = 0; i < purchasableSigns.Count; i++)
            {
                var tr = purchasableSigns[i];
                if (tr == null) continue;
                float k = Mathf.Abs(Mathf.Sin(tt * 2.2f + i));
                tr.localScale = new Vector3(1f + 0.04f * k, 1f - 0.03f * k, 1f);
                tr.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(tt * 1.7f + i * 1.3f) * 3f);
            }
        }
    }
}
