using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Build-placement ghost: snaps to the grid, tinted green (valid) / red (invalid), with a footprint highlight.
    /// WorldInput drives it (drag on the ghost moves it, tap elsewhere jumps it there).
    /// </summary>
    public class PlacementController : MonoBehaviour
    {
        GameManager gm;
        BuildingDef def;
        Transform ghostRoot;
        SpriteRenderer ghostSr, footSr;
        float spriteHeight, spriteHalfW;
        float bounceT = -1f;

        public bool IsPlacing { get; private set; }
        public bool Valid { get; private set; }
        public string DefId { get { return def != null ? def.id : null; } }
        public int X { get; private set; }
        public int Y { get; private set; }
        public BuildingDef Def { get { return def; } }
        /// <summary>v2: the existing building being moved (null for a new build).</summary>
        public BuildingState Moving { get; private set; }
        int IgnoreUid { get { return Moving != null ? Moving.uid : 0; } }

        static readonly Color ValidTint = new Color(0.65f, 1f, 0.65f, 0.8f);
        static readonly Color InvalidTint = new Color(1f, 0.45f, 0.45f, 0.75f);
        static readonly Color ValidFoot = new Color(0.3f, 0.95f, 0.3f, 0.38f);
        static readonly Color InvalidFoot = new Color(1f, 0.2f, 0.2f, 0.38f);

        public void Init(GameManager manager)
        {
            gm = manager;
            ghostRoot = new GameObject("Ghost").transform;
            ghostRoot.SetParent(transform, false);
            var foot = new GameObject("Footprint");
            foot.transform.SetParent(ghostRoot, false);
            footSr = SpriteLibrary.AddRenderer(foot, SpriteLibrary.Diamond, -15000);
            var g = new GameObject("Sprite");
            g.transform.SetParent(ghostRoot, false);
            ghostSr = SpriteLibrary.AddRenderer(g, null, 0);
            ghostRoot.gameObject.SetActive(false);
        }

        public void Begin(BuildingDef d) { BeginInternal(d, null); }

        /// <summary>v2 move mode: the ghost shows the building at its current spot; its own tiles count as free.</summary>
        public void BeginMove(BuildingState b, BuildingDef d)
        {
            if (b == null || d == null) return;
            BeginInternal(d, b);
        }

        void BeginInternal(BuildingDef d, BuildingState moving)
        {
            if (d == null) return;
            def = d;
            Moving = moving;
            ghostSr.sprite = SpriteLibrary.Get(moving != null ? Database.SpriteFor(d, moving.x, moving.y, gm.Level) : d.sprite);
            spriteHeight = ghostSr.sprite != null ? ghostSr.sprite.bounds.max.y : d.height;
            spriteHalfW = ghostSr.sprite != null ? ghostSr.sprite.bounds.size.x * 0.5f : d.width;
            // Diamond footprint: center of an N×N footprint is N*0.5 units above its front vertex.
            footSr.transform.localScale = new Vector3(d.width, d.height, 1f);
            footSr.transform.localPosition = new Vector3(0f, d.width * Iso.HalfH, 0f);

            // Start at screen center, then search outwards for the nearest valid spot.
            Vector2 centerWorld = new Vector2(GameManager.StartCameraX, GameManager.StartCameraY);
            var cc = gm.CameraController;
            if (cc != null) centerWorld = cc.ScreenToWorld(new Vector2(Screen.width * 0.5f, Screen.height * 0.5f));
            Vector2 center = Iso.WorldToGrid(centerWorld);
            int ox = Mathf.RoundToInt(center.x - d.width * 0.5f), oy = Mathf.RoundToInt(center.y - d.height * 0.5f);
            Vector2Int best = new Vector2Int(ox, oy);
            bool found = false;
            if (moving != null) { best = new Vector2Int(moving.x, moving.y); found = true; } // start where it stands
            for (int r = 0; r <= 8 && !found; r++)
                for (int dx = -r; dx <= r && !found; dx++)
                    for (int dy = -r; dy <= r && !found; dy++)
                    {
                        if (Mathf.Max(Mathf.Abs(dx), Mathf.Abs(dy)) != r) continue;
                        if (gm.Grid.CanPlace(ox + dx, oy + dy, d.width, d.height, IgnoreUid))
                        {
                            best = new Vector2Int(ox + dx, oy + dy);
                            found = true;
                        }
                    }

            IsPlacing = true;
            ghostRoot.gameObject.SetActive(true);
            if (moving != null && gm.WorldObjects != null) gm.WorldObjects.SetBuildingHidden(moving.uid, true);
            X = int.MinValue;
            SetOrigin(best.x, best.y, true);
            bounceT = 0f;
            gm.NotifyPlacementMode(true);
            gm.NotifyPlacementValidity();
        }

        public void Cancel()
        {
            if (!IsPlacing) return;
            End();
        }

        public bool Confirm()
        {
            if (!IsPlacing) return false;
            if (!Valid)
            {
                gm.Toast("Здесь нельзя строить");
                bounceT = 0f;
                return false;
            }
            bool ok = Moving != null ? gm.MoveBuilding(Moving, X, Y) : gm.PlaceBuilding(def.id, X, Y);
            if (ok) End();
            return ok;
        }

        void End()
        {
            IsPlacing = false;
            Valid = false;
            def = null;
            if (Moving != null && gm.WorldObjects != null) gm.WorldObjects.SetBuildingHidden(Moving.uid, false);
            Moving = null;
            ghostRoot.gameObject.SetActive(false);
            gm.NotifyPlacementMode(false);
        }

        /// <summary>Moves the ghost so its bottom-left tile is (x,y) (clamped to the grid).</summary>
        public void SetOrigin(int x, int y, bool force)
        {
            if (def == null) return;
            x = Mathf.Clamp(x, 0, WorldGrid.W - def.width);
            y = Mathf.Clamp(y, 0, WorldGrid.H - def.height);
            if (!force && x == X && y == Y) return;
            bool moved = x != X || y != Y;
            X = x; Y = y;
            ghostRoot.position = Iso.FootprintBase(x, y);
            // QA fix: was SortOrder(centerY) + 2000, which still drew the ghost BEHIND buildings in front of it
            // (body orders span about -3000..0 over the 30×30 grid), so a dragged ghost could vanish. Standing objects
            // stay below 0 and building bars/bubbles use 0..~3000, so a constant above that is always on top.
            ghostSr.sortingOrder = 4000;
            bool v = gm.Grid.CanPlace(x, y, def.width, def.height, IgnoreUid);
            bool changed = v != Valid;
            Valid = v;
            ghostSr.color = v ? ValidTint : InvalidTint;
            footSr.color = v ? ValidFoot : InvalidFoot;
            if (moved && !force) bounceT = 0f;
            if (changed || moved) gm.NotifyPlacementValidity();
        }

        /// <summary>Moves the ghost so that its footprint is centered on a world point.</summary>
        public void MoveCenterTo(Vector2 world)
        {
            if (def == null) return;
            Vector2 g = Iso.WorldToGrid(world);
            SetOrigin(Mathf.RoundToInt(g.x - def.width * 0.5f), Mathf.RoundToInt(g.y - def.height * 0.5f), false);
        }

        /// <summary>Continuous origin in GRID coordinates -> snapped origin.</summary>
        public void DragOriginTo(Vector2 originGrid)
        {
            SetOrigin(Mathf.RoundToInt(originGrid.x), Mathf.RoundToInt(originGrid.y), false);
        }

        /// <summary>Footprint origin (bottom-left corner) in GRID coordinates.</summary>
        public Vector2 OriginGrid { get { return new Vector2(X, Y); } }

        /// <summary>True if the world point grabs the ghost (footprint grown by half a tile, or its sprite).</summary>
        public bool HitTest(Vector2 world)
        {
            if (!IsPlacing || def == null) return false;
            const float m = 0.5f;
            Vector2 g = Iso.WorldToGrid(world);
            if (g.x >= X - m && g.x <= X + def.width + m && g.y >= Y - m && g.y <= Y + def.height + m) return true;
            Vector3 b = ghostRoot.position;
            return world.x >= b.x - spriteHalfW * 0.8f && world.x <= b.x + spriteHalfW * 0.8f && world.y >= b.y && world.y <= b.y + spriteHeight;
        }

        void Update()
        {
            if (!IsPlacing) return;
            // v2: the building being moved vanished (reset / demolished elsewhere): leave move mode.
            if (Moving != null && !gm.IsLive(Moving)) { Cancel(); return; }
            // Re-validate in case the world changed under the ghost (e.g. new obstacle or plot purchase).
            if (def != null)
            {
                bool v = gm.Grid.CanPlace(X, Y, def.width, def.height, IgnoreUid);
                if (v != Valid)
                {
                    Valid = v;
                    ghostSr.color = v ? ValidTint : InvalidTint;
                    footSr.color = v ? ValidFoot : InvalidFoot;
                    gm.NotifyPlacementValidity();
                }
            }
            // Hover bob + snap bounce.
            float bob = Mathf.Sin(Time.time * 4f) * 0.04f;
            Vector3 s = Vector3.one;
            if (bounceT >= 0f)
            {
                bounceT += Time.deltaTime;
                float k = Mathf.Clamp01(bounceT / 0.2f);
                float q = Mathf.Sin(k * Mathf.PI) * 0.08f;
                s = new Vector3(1f + q, 1f - q, 1f);
                if (k >= 1f) bounceT = -1f;
            }
            ghostSr.transform.localPosition = new Vector3(0f, 0.08f + bob, 0f);
            ghostSr.transform.localScale = s;
        }
    }
}
