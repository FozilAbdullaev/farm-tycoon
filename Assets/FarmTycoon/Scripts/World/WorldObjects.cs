using System.Collections.Generic;
using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Keeps BuildingView / ObstacleView objects in sync with the GameState and does world hit testing.
    /// </summary>
    public class WorldObjects : MonoBehaviour
    {
        GameManager gm;
        Transform bRoot, oRoot;
        readonly Dictionary<int, BuildingView> bviews = new Dictionary<int, BuildingView>();
        readonly Dictionary<int, ObstacleView> oviews = new Dictionary<int, ObstacleView>();
        readonly HashSet<int> seen = new HashSet<int>();
        readonly List<int> toRemove = new List<int>();
        readonly HashSet<int> hiddenBuildings = new HashSet<int>(); // v2: building being moved (ghost shows instead)

        public IEnumerable<BuildingView> BuildingViews { get { return bviews.Values; } }

        public void Init(GameManager manager)
        {
            gm = manager;
            bRoot = new GameObject("Buildings").transform;
            bRoot.SetParent(transform, false);
            oRoot = new GameObject("Obstacles").transform;
            oRoot.SetParent(transform, false);
            RebuildAll();
            gm.OnBuildingsChanged += SyncBuildings;
            gm.OnObstaclesChanged += SyncObstacles;
            gm.OnBuildingPop += PopBuilding;
        }

        void OnDestroy()
        {
            if (gm == null) return;
            gm.OnBuildingsChanged -= SyncBuildings;
            gm.OnObstaclesChanged -= SyncObstacles;
            gm.OnBuildingPop -= PopBuilding;
        }

        /// <summary>Destroys and recreates every view (no animations). Used on init and reset.</summary>
        public void RebuildAll()
        {
            foreach (var v in bviews.Values) if (v != null) Destroy(v.gameObject);
            foreach (var v in oviews.Values) if (v != null) Destroy(v.gameObject);
            bviews.Clear();
            oviews.Clear();
            SyncBuildingsInternal(false);
            SyncObstaclesInternal(false);
        }

        void SyncBuildings() { SyncBuildingsInternal(true); }
        void SyncObstacles() { SyncObstaclesInternal(true); }

        void SyncBuildingsInternal(bool animate)
        {
            var list = gm.State.buildings;
            seen.Clear();
            for (int i = 0; i < list.Count; i++)
            {
                var b = list[i];
                seen.Add(b.uid);
                BuildingView v;
                if (bviews.TryGetValue(b.uid, out v) && v != null && v.State == b)
                {
                    v.Refresh();
                    continue;
                }
                if (v != null) Destroy(v.gameObject);
                var go = new GameObject("B" + b.uid + "_" + b.defId);
                go.transform.SetParent(bRoot, false);
                v = go.AddComponent<BuildingView>();
                v.Init(b, animate);
                bviews[b.uid] = v;
                if (hiddenBuildings.Contains(b.uid)) go.SetActive(false);
                if (animate)
                    WorldFx.Burst("fx_dust", gm.BuildingAnchor(b, 0.15f), 6, 0.9f);
            }
            toRemove.Clear();
            foreach (var kv in bviews) if (!seen.Contains(kv.Key)) toRemove.Add(kv.Key);
            for (int i = 0; i < toRemove.Count; i++)
            {
                var v = bviews[toRemove[i]];
                if (v != null) Destroy(v.gameObject);
                bviews.Remove(toRemove[i]);
            }
        }

        void SyncObstaclesInternal(bool animate)
        {
            var list = gm.State.obstacles;
            seen.Clear();
            for (int i = 0; i < list.Count; i++)
            {
                var o = list[i];
                seen.Add(o.uid);
                ObstacleView v;
                if (oviews.TryGetValue(o.uid, out v) && v != null && v.State == o) continue;
                if (v != null) Destroy(v.gameObject);
                var go = new GameObject("O" + o.uid + "_" + o.kind);
                go.transform.SetParent(oRoot, false);
                v = go.AddComponent<ObstacleView>();
                v.Init(o);
                if (animate) v.Pop();
                oviews[o.uid] = v;
            }
            toRemove.Clear();
            foreach (var kv in oviews) if (!seen.Contains(kv.Key)) toRemove.Add(kv.Key);
            for (int i = 0; i < toRemove.Count; i++)
            {
                var v = oviews[toRemove[i]];
                if (v != null)
                {
                    if (animate && v.State != null)
                        WorldFx.Burst("fx_dust", Iso.TileCenter(v.State.x, v.State.y) + new Vector3(0f, 0.3f, 0f), 7, 0.6f);
                    Destroy(v.gameObject);
                }
                oviews.Remove(toRemove[i]);
            }
        }

        void PopBuilding(int uid)
        {
            BuildingView v;
            if (bviews.TryGetValue(uid, out v) && v != null) v.Pop();
        }

        /// <summary>Hides/shows a building's view (move mode). Hidden views are not hit-tested.</summary>
        public void SetBuildingHidden(int uid, bool hidden)
        {
            if (hidden) hiddenBuildings.Add(uid); else hiddenBuildings.Remove(uid);
            BuildingView v;
            if (bviews.TryGetValue(uid, out v) && v != null) v.gameObject.SetActive(!hidden);
        }

        public BuildingView GetBuildingView(int uid)
        {
            BuildingView v;
            return bviews.TryGetValue(uid, out v) ? v : null;
        }

        public void PopObstacle(int uid)
        {
            ObstacleView v;
            if (oviews.TryGetValue(uid, out v) && v != null) v.Pop();
        }

        /// <summary>
        /// Finds what is under a world point: bubbles first, then the frontmost (lowest y) building/obstacle whose
        /// footprint or sprite contains the point (lowest sort y = frontmost). Returns false when nothing was hit.
        /// </summary>
        public bool HitTest(Vector2 p, out BuildingState building, out ObstacleState obstacle)
        {
            building = null;
            obstacle = null;
            float bestY = float.MaxValue;
            bool bestFoot = false;

            foreach (var v in bviews.Values)
            {
                if (v == null || !v.gameObject.activeSelf) continue;
                bool onBubble, onFoot;
                if (!v.HitTest(p, out onBubble, out onFoot)) continue;
                if (onBubble) { building = v.State; obstacle = null; return true; }
                float y = v.SortY;
                if (y < bestY || (Mathf.Approximately(y, bestY) && onFoot && !bestFoot))
                {
                    bestY = y; bestFoot = onFoot; building = v.State; obstacle = null;
                }
            }
            foreach (var v in oviews.Values)
            {
                if (v == null) continue;
                bool onFoot;
                if (!v.HitTest(p, out onFoot)) continue;
                float y = v.SortY;
                if (y < bestY || (Mathf.Approximately(y, bestY) && onFoot && !bestFoot))
                {
                    bestY = y; bestFoot = onFoot; obstacle = v.State; building = null;
                }
            }
            return building != null || obstacle != null;
        }
    }
}
