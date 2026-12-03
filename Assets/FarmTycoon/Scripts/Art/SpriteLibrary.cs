using System.Collections.Generic;
using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Loads every game sprite from Resources/FarmTycoon/Sprites as a Texture2D and builds a Sprite with the
    /// pivot / 9-slice border decided by the name prefix (SPEC §2/§3). Missing textures get a colored placeholder.
    /// </summary>
    public static class SpriteLibrary
    {
        public const float PPU = 128f;
        const string Folder = "FarmTycoon/Sprites/";

        static readonly Dictionary<string, Sprite> cache = new Dictionary<string, Sprite>();
        static readonly HashSet<string> warned = new HashSet<string>();
        static Sprite white, circle, diamond;
        static Dictionary<string, Vector2> pivotOverrides; // pixels from bottom-left, from pivots.json

        [System.Serializable] class PivotEntry { public string name; public float px; public float py; }
        [System.Serializable] class PivotFile { public PivotEntry[] items; }
        static Material spriteMaterial;
        static bool materialResolved;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics()
        {
            cache.Clear();
            warned.Clear();
            white = null;
            circle = null;
            diamond = null;
            pivotOverrides = null;
            spriteMaterial = null;
            materialResolved = false;
        }

        /// <summary>
        /// Shared unlit sprite material (URP 2D Sprite-Unlit-Default, else Sprites/Default). Null = keep the
        /// pipeline default. Unlit avoids dark/odd sprites under the URP 3D Universal Renderer.
        /// </summary>
        public static Material SpriteMaterial
        {
            get
            {
                if (!materialResolved)
                {
                    materialResolved = true;
                    Shader sh = Shader.Find("Universal Render Pipeline/2D/Sprite-Unlit-Default");
                    if (sh == null) sh = Shader.Find("Sprites/Default");
                    if (sh != null)
                    {
                        spriteMaterial = new Material(sh);
                        spriteMaterial.name = "FarmTycoon_SpriteUnlit";
                    }
                }
                return spriteMaterial;
            }
        }

        /// <summary>Adds a SpriteRenderer using the shared sprite material. Use for every world sprite.</summary>
        public static SpriteRenderer AddRenderer(GameObject go, Sprite sprite, int sortingOrder)
        {
            var sr = go.AddComponent<SpriteRenderer>();
            var m = SpriteMaterial;
            if (m != null) sr.sharedMaterial = m;
            sr.sprite = sprite;
            sr.sortingOrder = sortingOrder;
            return sr;
        }

        /// <summary>Creates a child GameObject with a SpriteRenderer at a world position.</summary>
        public static SpriteRenderer CreateSprite(string goName, Transform parent, Sprite sprite, Vector3 worldPos, int sortingOrder)
        {
            var go = new GameObject(goName);
            if (parent != null) go.transform.SetParent(parent, false);
            go.transform.position = worldPos;
            return AddRenderer(go, sprite, sortingOrder);
        }

        public static Sprite Get(string name)
        {
            if (string.IsNullOrEmpty(name)) name = "missing";
            Sprite s;
            if (cache.TryGetValue(name, out s) && s != null) return s;

            Vector2 pivot = PivotFor(name);
            float border = BorderFor(name);
            Texture2D tex = null;
            try { tex = Resources.Load<Texture2D>(Folder + name); }
            catch (System.Exception) { tex = null; }

            if (tex != null)
            {
                tex.filterMode = FilterMode.Bilinear;
                tex.wrapMode = TextureWrapMode.Clamp;
                float b = Mathf.Min(border, Mathf.Floor(Mathf.Min(tex.width, tex.height) * 0.5f) - 1f);
                if (b < 0f) b = 0f;
                Vector2 px;
                if (TryGetPivotOverride(name, out px) && tex.width > 0 && tex.height > 0)
                    pivot = new Vector2(px.x / tex.width, px.y / tex.height);
                s = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), pivot, PPU, 0, SpriteMeshType.FullRect,
                                  new Vector4(b, b, b, b));
            }
            else
            {
                if (warned.Add(name))
                    Debug.LogWarning("[FarmTycoon] Sprite '" + name + "' not found in Resources/" + Folder + " — using placeholder.");
                tex = MakePlaceholder(name);
                float b = border > 0f ? 12f : 0f;
                // Scale placeholder so it roughly matches the intended world size of the real art.
                float ppu = tex.width / ExpectedWidthUnits(name);
                s = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), pivot, ppu, 0, SpriteMeshType.FullRect,
                                  new Vector4(b, b, b, b));
            }
            s.name = name;
            cache[name] = s;
            return s;
        }

        /// <summary>4x4 white sprite, pivot left-center, 1 unit wide/tall. Handy for bars and overlays.</summary>
        public static Sprite White
        {
            get
            {
                if (white == null)
                {
                    var t = new Texture2D(4, 4, TextureFormat.RGBA32, false);
                    var px = new Color32[16];
                    for (int i = 0; i < px.Length; i++) px[i] = new Color32(255, 255, 255, 255);
                    t.SetPixels32(px);
                    t.filterMode = FilterMode.Bilinear;
                    t.wrapMode = TextureWrapMode.Clamp;
                    t.Apply();
                    white = Sprite.Create(t, new Rect(0, 0, 4, 4), new Vector2(0f, 0.5f), 4f, 0, SpriteMeshType.FullRect);
                    white.name = "white";
                }
                return white;
            }
        }

        /// <summary>64x64 anti-aliased white circle, pivot center, 1 unit diameter.</summary>
        public static Sprite Circle
        {
            get
            {
                if (circle == null)
                {
                    const int n = 64;
                    var t = new Texture2D(n, n, TextureFormat.RGBA32, false);
                    var px = new Color32[n * n];
                    float r = n * 0.5f;
                    for (int y = 0; y < n; y++)
                        for (int x = 0; x < n; x++)
                        {
                            float dx = x + 0.5f - r, dy = y + 0.5f - r;
                            float d = Mathf.Sqrt(dx * dx + dy * dy);
                            float a = Mathf.Clamp01(r - d);
                            px[y * n + x] = new Color32(255, 255, 255, (byte)(a * 255));
                        }
                    t.SetPixels32(px);
                    t.filterMode = FilterMode.Bilinear;
                    t.wrapMode = TextureWrapMode.Clamp;
                    t.Apply();
                    circle = Sprite.Create(t, new Rect(0, 0, n, n), new Vector2(0.5f, 0.5f), 64f, 0, SpriteMeshType.FullRect);
                    circle.name = "circle";
                }
                return circle;
            }
        }

        /// <summary>
        /// 256×128 white diamond (one isometric tile: 2×1 units), pivot center. Scale it by N for an N×N footprint.
        /// </summary>
        public static Sprite Diamond
        {
            get
            {
                if (diamond == null)
                {
                    const int w = 128, h = 64; // half resolution is plenty for a flat tint
                    var t = new Texture2D(w, h, TextureFormat.RGBA32, false);
                    var px = new Color32[w * h];
                    for (int y = 0; y < h; y++)
                        for (int x = 0; x < w; x++)
                        {
                            float nx = Mathf.Abs((x + 0.5f) / w * 2f - 1f), ny = Mathf.Abs((y + 0.5f) / h * 2f - 1f);
                            float d = 1f - (nx + ny);               // >0 inside the diamond
                            float a = Mathf.Clamp01(d * h * 0.5f + 0.5f); // ~1px soft edge
                            px[y * w + x] = new Color32(255, 255, 255, (byte)(a * 255));
                        }
                    t.SetPixels32(px);
                    t.filterMode = FilterMode.Bilinear;
                    t.wrapMode = TextureWrapMode.Clamp;
                    t.Apply();
                    diamond = Sprite.Create(t, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f), w / 2f, 0, SpriteMeshType.FullRect);
                    diamond.name = "diamond";
                }
                return diamond;
            }
        }

        // ---------------------------------------------------------------------------------------------

        /// <summary>Optional per-sprite pivot from Resources/FarmTycoon/Sprites/pivots.json
        /// ({"items":[{"name":"obj_tree_1","px":128,"py":20}]}, pixels from bottom-left).</summary>
        static bool TryGetPivotOverride(string name, out Vector2 px)
        {
            if (pivotOverrides == null)
            {
                pivotOverrides = new Dictionary<string, Vector2>();
                try
                {
                    var ta = Resources.Load<TextAsset>(Folder + "pivots");
                    if (ta != null && !string.IsNullOrEmpty(ta.text))
                    {
                        var f = JsonUtility.FromJson<PivotFile>(ta.text);
                        if (f != null && f.items != null)
                            foreach (var e in f.items)
                                if (e != null && !string.IsNullOrEmpty(e.name)) pivotOverrides[e.name] = new Vector2(e.px, e.py);
                    }
                }
                catch (System.Exception e)
                {
                    Debug.LogWarning("[FarmTycoon] pivots.json could not be parsed: " + e.Message);
                }
            }
            return pivotOverrides.TryGetValue(name, out px);
        }


        static Vector2 PivotFor(string name)
        {
            if (name.StartsWith("bld_") || name.StartsWith("deco_") || name.StartsWith("obj_") ||
                name.StartsWith("crop_") || name.StartsWith("char_") || name.StartsWith("animal_"))
                return new Vector2(0.5f, 0f);
            return new Vector2(0.5f, 0.5f);
        }

        static float BorderFor(string name)
        {
            if (!name.StartsWith("ui_")) return 0f;
            switch (name)
            {
                case "ui_panel":
                case "ui_panel_dark":
                    return 40f;
                case "ui_button_green":
                case "ui_button_yellow":
                case "ui_button_red":
                case "ui_button_blue":
                case "ui_button_gray":
                    return 28f;
                case "ui_bar_bg":
                case "ui_bar_fill":
                    return 14f;
                case "ui_slot":
                case "ui_tab":
                    return 24f;
            }
            return 0f;
        }

        /// <summary>Approximate world width (units) of the real sprite, used only to size placeholders.</summary>
        static float ExpectedWidthUnits(string name)
        {
            if (name.StartsWith("tile_")) return 2f;
            if (name.StartsWith("bld_"))
            {
                for (int i = 0; i < Database.Buildings.Count; i++)
                    if (Database.Buildings[i].sprite == name) return 2f * Database.Buildings[i].width;
                return 4f;
            }
            if (name.StartsWith("crop_")) return 4f;
            if (name == "obj_pine_big") return 2.4f;
            if (name.StartsWith("obj_ship") || name.StartsWith("bld_dock")) return 6f;      // v2 ship (~3×5 tiles)
            if (name.StartsWith("fx_cloud")) return 5f;
            if (name.StartsWith("deco_") || name.StartsWith("obj_")) return 1.6f;
            if (name.StartsWith("char_")) return 0.9f;
            if (name == "animal_cow") return 1.2f;
            if (name.StartsWith("animal_")) return 0.6f;
            if (name.StartsWith("icon_")) return 0.75f;
            return 0.5f; // ui_, fx_, other: 64 px at PPU 128
        }

        static Texture2D MakePlaceholder(string name)
        {
            const int n = 64;
            int h = name.GetHashCode();
            float hue = ((h & 0xFFFF) / 65535f) * 0.25f + 0.8f; // magenta-ish band
            if (hue > 1f) hue -= 1f;
            Color fill = Color.HSVToRGB(hue, 0.55f, 0.95f);
            Color edge = Color.HSVToRGB(hue, 0.8f, 0.45f);
            bool tile = name.StartsWith("tile_");
            int hgt = tile ? n / 2 : n;
            var t = new Texture2D(n, hgt, TextureFormat.RGBA32, false);
            var px = new Color[n * hgt];
            for (int y = 0; y < hgt; y++)
                for (int x = 0; x < n; x++)
                {
                    Color c;
                    if (tile)
                    {
                        // Diamond tile placeholder.
                        float nx = Mathf.Abs((x + 0.5f) / n * 2f - 1f), ny = Mathf.Abs((y + 0.5f) / hgt * 2f - 1f);
                        float d = nx + ny;
                        c = d > 1f ? new Color(0, 0, 0, 0) : d > 0.9f ? edge : fill;
                    }
                    else
                    {
                        bool border = x < 3 || y < 3 || x >= n - 3 || y >= hgt - 3;
                        bool diag = x == y || x == n - 1 - y;
                        c = border || diag ? edge : fill;
                        c.a = 0.9f;
                    }
                    px[y * n + x] = c;
                }
            t.SetPixels(px);
            t.filterMode = FilterMode.Bilinear;
            t.wrapMode = TextureWrapMode.Clamp;
            t.Apply();
            t.name = "placeholder_" + name;
            return t;
        }
    }
}
