using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;

namespace FarmTycoon
{
    /// <summary>
    /// Lightweight diagnostics for the first run in a real editor. Logs ONE console entry with:
    /// sprites missing from Resources/FarmTycoon/Sprites, sprites whose size does not match the isometric
    /// contract (SPEC_ISO: 256×128 tiles, N*256 px wide buildings), render/input setup, world size, building
    /// counts and state consistency (overlaps, out-of-plot buildings), plus formula spot checks vs SPEC.
    /// Run: menu "Farm Tycoon/Run Self-Test", key F9 in Play mode (editor / development builds), and automatically
    /// once when Play starts in the Editor. Read-only: never changes game state.
    /// </summary>
    public static class SelfTest
    {
        const string Folder = "FarmTycoon/Sprites/";

        static readonly string[] FixedSprites =
        {
            "tile_grass_1", "tile_grass_2", "tile_grass_3", "tile_sand", "tile_shore", "tile_water_1", "tile_water_2",
            "tile_forest_floor",
            "obj_tree_1", "obj_tree_2", "obj_rock", "obj_bush", "obj_sign_sale", "obj_pine_big",
            "char_worker_idle", "char_worker_walk1", "char_worker_walk2", "animal_chicken", "animal_cow",
            "icon_coin", "icon_xp", "icon_wood", "icon_worker", "icon_build", "icon_warehouse", "icon_orders", "icon_land",
            "icon_settings", "icon_clock", "icon_check", "icon_lock", "icon_upgrade", "icon_quest", "icon_close",
            "icon_storage",
            "ui_panel", "ui_panel_dark", "ui_button_green", "ui_button_yellow", "ui_button_red", "ui_button_blue",
            "ui_button_gray", "ui_bar_bg", "ui_bar_fill", "ui_slot", "ui_tab", "ui_bubble", "ui_badge", "ui_shadow",
            "fx_sparkle", "fx_dust",
            // v2 (SPEC_V2)
            "bld_dock_broken", "obj_ship", "obj_ship_r", "fx_cloud_1", "fx_cloud_2", "fx_cloud_3",
            "icon_ship", "icon_boost", "icon_daily", "icon_move", "icon_demolish", "icon_music", "icon_sound",
        };

        /// <summary>Every sprite name the game asks SpriteLibrary for (fixed list + names derived from Database).</summary>
        public static List<string> ExpectedSprites()
        {
            var list = new List<string>(FixedSprites);
            for (int i = 0; i < Database.Buildings.Count; i++)
            {
                var d = Database.Buildings[i];
                AddUnique(list, d.sprite);
                if (d.variantPrefix != null)
                    for (int v = 1; v <= d.variants; v++) AddUnique(list, d.variantPrefix + v);
            }
            for (int i = 0; i < Database.Crops.Count; i++)
                for (int st = 1; st <= 3; st++) AddUnique(list, Database.Crops[i].StageSprite(st));
            for (int i = 0; i < Database.Items.Count; i++) AddUnique(list, Database.Items[i].icon);
            for (int i = 0; i < Database.Obstacles.Count; i++)
                foreach (var s in Database.Obstacles[i].sprites) AddUnique(list, s);
            return list;
        }

        static void AddUnique(List<string> l, string s) { if (!string.IsNullOrEmpty(s) && !l.Contains(s)) l.Add(s); }

        /// <summary>Expected iso pixel width for a sprite (0 = no rule). Height is free except tiles (width/2).</summary>
        public static int ExpectedIsoWidth(string name)
        {
            if (name.StartsWith("tile_")) return 256;
            if (name.StartsWith("crop_")) return 512; // same canvas as the 2×2 field
            if (name == "bld_dock_broken") return 256 * 3;
            if (name.StartsWith("bld_") || name.StartsWith("deco_"))
                for (int i = 0; i < Database.Buildings.Count; i++)
                {
                    var d = Database.Buildings[i];
                    if (d.sprite == name || (d.variantPrefix != null && name.StartsWith(d.variantPrefix))) return 256 * d.width;
                }
            return 0;
        }

        /// <summary>Runs every check and logs one summary. Returns the number of problems found.</summary>
        public static int Run()
        {
            var sb = new StringBuilder(4096);
            int problems = 0;
            sb.AppendLine("[FarmTycoon] SELF-TEST  (Unity " + Application.unityVersion + ", " +
                          (Application.isPlaying ? "Play mode" : "Edit mode") + ")");

            problems += CheckSprites(sb);
            problems += CheckFormulas(sb);
            CheckRendering(sb);
            problems += CheckInput(sb);
            problems += CheckWorld(sb);

            sb.AppendLine(problems == 0 ? "RESULT: OK (no problems found)" : "RESULT: " + problems + " problem(s) — see lines marked !!");
            if (problems == 0) Debug.Log(sb.ToString());
            else Debug.LogWarning(sb.ToString());
            return problems;
        }

        // ---------------------------------------------------------------------------------------------

        static int CheckSprites(StringBuilder sb)
        {
            var names = ExpectedSprites();
            var missing = new List<string>();
            var wrongSize = new List<string>();
            int found = 0;
            for (int i = 0; i < names.Count; i++)
            {
                Texture2D tex = null;
                try { tex = Resources.Load<Texture2D>(Folder + names[i]); } catch (System.Exception) { }
                if (tex == null) { missing.Add(names[i]); continue; }
                found++;
                int ew = ExpectedIsoWidth(names[i]);
                bool bad = ew > 0 && tex.width != ew;
                if (names[i].StartsWith("tile_") && tex.width != tex.height * 2) bad = true;
                if (bad) wrongSize.Add(names[i] + " " + tex.width + "x" + tex.height + (ew > 0 ? " (want w=" + ew + ")" : ""));
            }
            sb.AppendLine("Sprites: " + found + "/" + names.Count + " found in Resources/" + Folder);
            if (missing.Count > 0) sb.AppendLine("  !! missing (magenta placeholders): " + string.Join(", ", missing.ToArray()));
            if (wrongSize.Count > 0)
                sb.AppendLine("  !! not isometric-sized (old flat art? re-render per SPEC_ISO): " + wrongSize.Count + " — " +
                              string.Join(", ", wrongSize.ToArray()));
            var pivots = Resources.Load<TextAsset>(Folder + "pivots");
            sb.AppendLine("  pivots.json: " + (pivots != null ? "present" : "absent (prefix pivots are used)"));
            // Missing sprites are a real problem; wrong sizes are reported once as a single problem (art task).
            return missing.Count + (wrongSize.Count > 0 ? 1 : 0);
        }

        static int CheckFormulas(StringBuilder sb)
        {
            int bad = 0;
            void Eq(string what, long got, long want)
            {
                if (got == want) return;
                bad++;
                sb.AppendLine("  !! formula " + what + " = " + got + ", SPEC says " + want);
            }
            Eq("XpForLevel(1)", Database.XpForLevel(1), 25);
            Eq("XpForLevel(2)", Database.XpForLevel(2), 43);
            Eq("PlotPrice(1)", Database.PlotPrice(1), 300);
            Eq("PlotPrice(2)", Database.PlotPrice(2), 440);
            Eq("WorkerHireCost(0)", Database.WorkerHireCost(0), 150);
            Eq("WorkerHireCost(1)", Database.WorkerHireCost(1), 240);
            Eq("UpgradeCost(field,1)", Database.UpgradeCost(Database.GetBuilding("field"), 1), 240);
            Eq("WarehouseCapacity(2)", Database.WarehouseCapacity(2), 100);
            Eq("ProducerOutputCap(1)", Database.ProducerOutputCap(1), 4);
            // Iso projection round trip (tap -> tile).
            var t = Iso.WorldToTile(Iso.TileCenter(7, 21));
            if (t.x != 7 || t.y != 21) { bad++; sb.AppendLine("  !! Iso round trip TileCenter(7,21) -> " + t); }
            sb.AppendLine("Formulas/projection: " + (bad == 0 ? "OK" : bad + " mismatch(es)"));
            return bad;
        }

        static void CheckRendering(StringBuilder sb)
        {
            var rp = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
            var m = SpriteLibrary.SpriteMaterial;
            sb.AppendLine("Rendering: pipeline=" + (rp != null ? rp.GetType().Name + " '" + rp.name + "'" : "Built-in") +
                          ", sprite shader=" + (m != null && m.shader != null ? m.shader.name : "<pipeline default>"));
            var cam = Camera.main;
            if (cam != null)
                sb.AppendLine("  camera '" + cam.name + "': ortho=" + cam.orthographic + " size=" + cam.orthographicSize.ToString("0.0") +
                              " pos=" + cam.transform.position + " aspect=" + cam.aspect.ToString("0.00"));
            else sb.AppendLine("  camera: none tagged MainCamera" + (Application.isPlaying ? " (!)" : " (created on Play)"));
            var f = Fonts.Main;
            sb.AppendLine("  UI font: " + (f != null ? f.name : "NONE (UI text invisible!)") +
                          ", screen " + Screen.width + "x" + Screen.height + " dpi=" + Screen.dpi.ToString("0"));
        }

        static int CheckInput(StringBuilder sb)
        {
            string defs = "";
#if ENABLE_INPUT_SYSTEM
            defs += "ENABLE_INPUT_SYSTEM ";
#endif
#if ENABLE_LEGACY_INPUT_MANAGER
            defs += "ENABLE_LEGACY_INPUT_MANAGER ";
#endif
            var es = EventSystem.current;
            string module = "-";
            int bad = 0;
            if (es != null)
            {
                var mods = es.GetComponents<BaseInputModule>();
                var names = new List<string>();
                foreach (var mo in mods) if (mo != null && mo.enabled) names.Add(mo.GetType().Name);
                module = names.Count > 0 ? string.Join("+", names.ToArray()) : "NONE";
                if (Application.isPlaying && names.Count == 0) { bad++; module += " (!! UI clicks will not work)"; }
            }
            else if (Application.isPlaying) { bad++; module = "!! no EventSystem"; }
            sb.AppendLine("Input: " + (defs.Length > 0 ? defs.Trim() : "no input defines?!") + ", EventSystem module: " + module);
            return bad;
        }

        static int CheckWorld(StringBuilder sb)
        {
            var gm = GameManager.I;
            if (gm == null || !gm.Initialized || gm.State == null)
            {
                sb.AppendLine("World: not running (press Play for world/state checks)");
                return 0;
            }
            int bad = 0;
            var s = gm.State;
            sb.AppendLine("World: grid " + WorldGrid.W + "x" + WorldGrid.H + ", plots owned " + gm.Grid.OwnedCount + "/" + WorldGrid.PlotCount +
                          ", obstacles " + s.obstacles.Count + ", workers " + s.workers + "/" + gm.WorkerCapacity +
                          (gm.Workers != null ? " (agents " + gm.Workers.Agents.Count + ")" : ""));
            sb.AppendLine("  player: level " + s.level + " xp " + s.xp + "/" + gm.XpToNext + ", coins " + s.coins +
                          ", storage " + gm.StorageUsed + "/" + gm.StorageCapacity + ", quest #" + (s.questIndex + 1));
            var sh = gm.Ship;
            sb.AppendLine("  v2: save v" + s.version + ", ship " + (sh == null ? "locked (dock at level " + Database.DockUnlockLevel + ")" :
                              sh.docked ? "docked, leaves in " + gm.ShipSecondsLeft.ToString("0") + "s" : "away, arrives in " + gm.ShipArrivalSecondsLeft.ToString("0") + "s") +
                          ", boost " + (gm.BoostActive ? gm.BoostSecondsLeft.ToString("0") + "s left" : "off") +
                          ", daily day " + gm.Daily.streakDay + (gm.Daily.claimableToday ? " (claimable)" : " (claimed)"));

            // Building counts by def.
            var counts = new StringBuilder();
            for (int i = 0; i < Database.Buildings.Count; i++)
            {
                int n = gm.CountBuildings(Database.Buildings[i].id);
                if (n > 0) counts.Append(Database.Buildings[i].id).Append('=').Append(n).Append(' ');
            }
            sb.AppendLine("  buildings " + s.buildings.Count + ": " + counts.ToString().Trim());

            // Consistency: overlaps / bounds / ownership (a corrupt save or a placement bug shows up here).
            var occ = new int[WorldGrid.W, WorldGrid.H];
            foreach (var b in s.buildings)
            {
                var def = Database.GetBuilding(b.defId);
                if (def == null || def.kind == BuildingKind.Dock) continue; // the dock sits on the lake, outside the grid
                for (int x = b.x; x < b.x + def.width; x++)
                    for (int y = b.y; y < b.y + def.height; y++)
                    {
                        if (!WorldGrid.InBounds(x, y)) { bad++; sb.AppendLine("  !! building " + b.defId + "#" + b.uid + " outside the grid"); goto nextB; }
                        if (!gm.Grid.IsTileOwned(x, y)) { bad++; sb.AppendLine("  !! building " + b.defId + "#" + b.uid + " on a locked plot"); goto nextB; }
                        if (occ[x, y] != 0) { bad++; sb.AppendLine("  !! building " + b.defId + "#" + b.uid + " overlaps #" + occ[x, y]); goto nextB; }
                        occ[x, y] = b.uid;
                    }
                nextB:;
            }
            foreach (var o in s.obstacles)
                if (WorldGrid.InBounds(o.x, o.y) && occ[o.x, o.y] != 0)
                { bad++; sb.AppendLine("  !! obstacle #" + o.uid + " sits on building #" + occ[o.x, o.y]); }

            int active = 0;
            for (int i = 0; i < s.orders.Count; i++) if (OrderSystem.IsActive(s.orders[i])) active++;
            sb.AppendLine("  orders active " + active + "/" + s.orders.Count +
                          ", views: buildings " + CountChildren(gm.WorldObjects, "Buildings") +
                          ", ground tiles " + CountChildren(gm.WorldRenderer, "Ground"));
            return bad;
        }

        static int CountChildren(Component root, string child)
        {
            if (root == null) return 0;
            var t = root.transform.Find(child);
            return t != null ? t.childCount : 0;
        }

        // ---------------------------------------------------------------------------------------------
        // Hotkey (F9) — called from GameManager.Update in the editor and development builds only.

        internal static bool HotkeyPressed()
        {
#if ENABLE_INPUT_SYSTEM
            var kb = UnityEngine.InputSystem.Keyboard.current;
            return kb != null && kb.f9Key.wasPressedThisFrame;
#elif ENABLE_LEGACY_INPUT_MANAGER
            return Input.GetKeyDown(KeyCode.F9);
#else
            return false;
#endif
        }
    }
}
