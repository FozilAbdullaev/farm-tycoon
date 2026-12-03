using System.Collections.Generic;
using UnityEngine;

namespace FarmTycoon
{
    /// <summary>Spawns/despawns WorkerAgents to match GameState.workers.</summary>
    public class WorkerManager : MonoBehaviour
    {
        GameManager gm;
        readonly List<WorkerAgent> agents = new List<WorkerAgent>();

        public IReadOnlyList<WorkerAgent> Agents { get { return agents; } }

        public void Init(GameManager manager)
        {
            gm = manager;
            gm.OnWorkersChanged += Sync;
            Sync();
        }

        void OnDestroy()
        {
            if (gm != null) gm.OnWorkersChanged -= Sync;
        }

        public void RebuildAll()
        {
            for (int i = 0; i < agents.Count; i++) if (agents[i] != null) Destroy(agents[i].gameObject);
            agents.Clear();
            Sync();
        }

        void Sync()
        {
            agents.RemoveAll(a => a == null);
            int want = gm.State.workers;
            while (agents.Count < want)
            {
                var go = new GameObject("Worker" + agents.Count);
                go.transform.SetParent(transform, false);
                var a = go.AddComponent<WorkerAgent>();
                Vector2 spawn = SpawnPoint();
                a.Init(gm, spawn);
                agents.Add(a);
                WorldFx.Spawn("fx_sparkle", Iso.GridToWorld(spawn) + new Vector3(0f, 0.5f, 0f), 0.6f, 0.4f, 1.2f, 0.5f);
            }
            while (agents.Count > want)
            {
                var a = agents[agents.Count - 1];
                agents.RemoveAt(agents.Count - 1);
                if (a != null) Destroy(a.gameObject);
            }
        }

        Vector2 SpawnPoint()
        {
            BuildingState home = null;
            foreach (var b in gm.State.buildings)
            {
                if (b.defId == "house") { home = b; break; }
                if (home == null && b.defId == "warehouse") home = b;
            }
            if (home == null) return new Vector2(15f, 15f);
            var def = gm.DefOf(home);
            return new Vector2(home.x + def.width * 0.5f + Random.Range(-0.4f, 0.4f), home.y - 0.25f);
        }
    }

    /// <summary>
    /// Farm worker (SPEC §1 Workers): straight-line walking at 2.2 tiles/s in grid space (rendered via Iso).
    /// Priority 1: ripe unreserved field → harvest (+replant last crop). Priority 2: producer with output → collect.
    /// Otherwise wander inside owned plots and idle 1–3 s.
    /// </summary>
    public class WorkerAgent : MonoBehaviour
    {
        enum Mode { Idle, Walk, Work }
        enum Job { None, Harvest, Collect }

        const float Speed = 2.2f;
        const float WorkSeconds = 1.0f;

        GameManager gm;
        Mode mode = Mode.Idle;
        Job job = Job.None;
        BuildingState target;
        int targetX, targetY; // v2: position when the job was taken (a moved building invalidates the walk)
        Vector2 pos, dest;
        float timer, animT, scanTimer;
        Transform body;
        SpriteRenderer sr;
        Sprite idle, walk1, walk2;

        public void Init(GameManager manager, Vector2 start)
        {
            gm = manager;
            pos = start;
            idle = SpriteLibrary.Get("char_worker_idle");
            walk1 = SpriteLibrary.Get("char_worker_walk1");
            walk2 = SpriteLibrary.Get("char_worker_walk2");
            body = new GameObject("Body").transform;
            body.SetParent(transform, false);
            sr = SpriteLibrary.AddRenderer(body.gameObject, idle, 0);
            timer = Random.Range(0.2f, 0.8f);
            animT = Random.value;
            Apply();
        }

        void OnDestroy() { Release(); }

        void Release()
        {
            if (target != null) target.reserved = false;
            target = null;
            job = Job.None;
        }

        void Update()
        {
            if (gm == null || !gm.Initialized) return;
            float dt = Time.deltaTime;
            animT += dt;

            switch (mode)
            {
                case Mode.Idle:
                    timer -= dt;
                    scanTimer -= dt;
                    if (scanTimer <= 0f)
                    {
                        scanTimer = 0.4f;
                        if (TryTakeJob()) break;
                    }
                    if (timer <= 0f) Wander();
                    break;

                case Mode.Walk:
                    if (job != Job.None && !JobStillValid())
                    {
                        Release();
                        mode = Mode.Idle;
                        timer = 0.2f;
                        scanTimer = 0f;
                        break;
                    }
                    if (job == Job.None)
                    {
                        // While wandering, respond quickly to new work.
                        scanTimer -= dt;
                        if (scanTimer <= 0f)
                        {
                            scanTimer = 0.4f;
                            if (TryTakeJob()) break;
                        }
                    }
                    Vector2 d = dest - pos;
                    float step = Speed * dt;
                    if (d.magnitude <= step)
                    {
                        pos = dest;
                        if (job != Job.None) { mode = Mode.Work; timer = WorkSeconds; }
                        else { mode = Mode.Idle; timer = Random.Range(1f, 3f); }
                    }
                    else
                    {
                        pos += d.normalized * step;
                        float screenDx = d.x - d.y; // grid delta -> screen x direction
                        if (Mathf.Abs(screenDx) > 0.01f) sr.flipX = screenDx < 0f;
                    }
                    break;

                case Mode.Work:
                    if (!JobStillValid())
                    {
                        Release();
                        mode = Mode.Idle;
                        timer = 0.2f;
                        break;
                    }
                    timer -= dt;
                    if (timer <= 0f)
                    {
                        var b = target;
                        var j = job;
                        Release();
                        if (j == Job.Harvest) gm.WorkerHarvest(b);
                        else if (j == Job.Collect) gm.WorkerCollect(b);
                        mode = Mode.Idle;
                        timer = Random.Range(0.3f, 0.8f);
                        scanTimer = 0.1f;
                    }
                    break;
            }
            Apply();
        }

        void Apply()
        {
            // pos is in GRID space; feet are the sort point.
            transform.position = Iso.GridToWorld(pos);
            sr.sortingOrder = Iso.SortOrderGrid(pos);
            float bob = 0f;
            if (mode == Mode.Walk)
            {
                sr.sprite = ((int)(animT / 0.16f) & 1) == 0 ? walk1 : walk2;
                bob = Mathf.Abs(Mathf.Sin(animT * Mathf.PI / 0.16f)) * 0.05f;
            }
            else if (mode == Mode.Work)
            {
                // Quick crouch/hop while working.
                sr.sprite = ((int)(animT / 0.25f) & 1) == 0 ? idle : walk1;
                bob = Mathf.Abs(Mathf.Sin(animT * 10f)) * 0.07f;
            }
            else
            {
                sr.sprite = idle;
                bob = Mathf.Sin(animT * 2.5f) * 0.01f;
            }
            body.localPosition = new Vector3(0f, bob, 0f);
        }

        bool JobStillValid()
        {
            if (target == null || !gm.IsLive(target)) return false;
            if (target.x != targetX || target.y != targetY) return false;
            if (job == Job.Harvest) return gm.IsFieldReady(target);
            if (job == Job.Collect) return target.storedOutput > 0;
            return false;
        }

        bool TryTakeJob()
        {
            var s = gm.State;
            int free = gm.StorageFree;
            BuildingState best = null;
            float bestD = float.MaxValue;

            // Priority 1: ripe fields.
            for (int i = 0; i < s.buildings.Count; i++)
            {
                var b = s.buildings[i];
                if (b.reserved || b.defId != "field" || !gm.IsFieldReady(b)) continue;
                if (gm.GetFieldYield(b, b.cropId) > free) continue;
                float d = (FrontOf(b, false) - pos).sqrMagnitude;
                if (d < bestD) { bestD = d; best = b; }
            }
            if (best != null) { Take(best, Job.Harvest); return true; }

            // Priority 2: producers with output.
            if (free > 0)
            {
                for (int i = 0; i < s.buildings.Count; i++)
                {
                    var b = s.buildings[i];
                    if (b.reserved || b.storedOutput <= 0) continue;
                    var def = gm.DefOf(b);
                    if (def == null || def.kind != BuildingKind.Producer) continue;
                    float d = (FrontOf(b, false) - pos).sqrMagnitude;
                    if (d < bestD) { bestD = d; best = b; }
                }
                if (best != null) { Take(best, Job.Collect); return true; }
            }
            return false;
        }

        void Take(BuildingState b, Job j)
        {
            Release();
            target = b;
            targetX = b.x;
            targetY = b.y;
            job = j;
            b.reserved = true;
            dest = FrontOf(b, true);
            mode = Mode.Walk;
        }

        /// <summary>Grid stand point just in front of the building's front-right face (draws in front of it).</summary>
        Vector2 FrontOf(BuildingState b, bool jitter)
        {
            var def = gm.DefOf(b);
            float w = def != null ? def.width : 1;
            float jx = jitter ? Random.Range(-0.35f, 0.35f) * (w - 0.5f) : 0f;
            return new Vector2(b.x + w * 0.5f + jx, b.y - 0.18f);
        }

        void Wander()
        {
            var s = gm.State;
            if (s.ownedPlots.Count == 0) { timer = 1f; return; }
            Vector2 p = pos;
            for (int attempt = 0; attempt < 12; attempt++)
            {
                // Mostly stroll around the current plot, sometimes visit another owned plot.
                int here = WorldGrid.PlotIndexOfTile(Mathf.FloorToInt(pos.x), Mathf.FloorToInt(pos.y));
                int plot = gm.Grid.IsPlotOwned(here) && Random.value < 0.7f
                    ? here : s.ownedPlots[Random.Range(0, s.ownedPlots.Count)];
                var r = WorldGrid.PlotRect(plot);
                int tx = Random.Range(r.xMin, r.xMax), ty = Random.Range(r.yMin, r.yMax);
                if (!gm.Grid.IsFree(tx, ty)) continue;
                p = new Vector2(tx + Random.Range(0.2f, 0.8f), ty + Random.Range(0.1f, 0.6f));
                break;
            }
            dest = p;
            mode = Mode.Walk;
            scanTimer = 0.4f;
        }
    }
}
