using System.Collections.Generic;
using UnityEngine;

namespace FarmTycoon
{
    /// <summary>Cosmetic animals: a few chickens pecking around each coop and cows grazing near each barn.</summary>
    public class AmbientAnimals : MonoBehaviour
    {
        const int ChickensPerCoop = 3;
        const int CowsPerBarn = 2;

        GameManager gm;
        readonly Dictionary<int, List<AmbientAnimal>> herds = new Dictionary<int, List<AmbientAnimal>>();
        readonly HashSet<int> seen = new HashSet<int>();
        readonly List<int> toRemove = new List<int>();

        public void Init(GameManager manager)
        {
            gm = manager;
            gm.OnBuildingsChanged += Sync;
            Sync();
        }

        void OnDestroy()
        {
            if (gm != null) gm.OnBuildingsChanged -= Sync;
        }

        public void RebuildAll()
        {
            foreach (var h in herds.Values)
                foreach (var a in h) if (a != null) Destroy(a.gameObject);
            herds.Clear();
            Sync();
        }

        void Sync()
        {
            seen.Clear();
            foreach (var b in gm.State.buildings)
            {
                int count = b.defId == "coop" ? ChickensPerCoop : b.defId == "barn" ? CowsPerBarn : 0;
                if (count == 0) continue;
                seen.Add(b.uid);
                List<AmbientAnimal> herd;
                if (herds.TryGetValue(b.uid, out herd))
                {
                    bool sameHome = herd.Count > 0 && herd[0] != null && herd[0].Home == b;
                    if (sameHome) continue;
                    foreach (var a in herd) if (a != null) Destroy(a.gameObject);
                }
                herd = new List<AmbientAnimal>();
                bool cow = b.defId == "barn";
                for (int i = 0; i < count; i++)
                {
                    var go = new GameObject(cow ? "Cow" : "Chicken");
                    go.transform.SetParent(transform, false);
                    var a = go.AddComponent<AmbientAnimal>();
                    a.Init(gm, b, cow);
                    herd.Add(a);
                }
                herds[b.uid] = herd;
            }
            toRemove.Clear();
            foreach (var kv in herds) if (!seen.Contains(kv.Key)) toRemove.Add(kv.Key);
            foreach (int uid in toRemove)
            {
                foreach (var a in herds[uid]) if (a != null) Destroy(a.gameObject);
                herds.Remove(uid);
            }
        }
    }

    /// <summary>One wandering animal tied to a home building (grid-space area in front of it, rendered via Iso).</summary>
    public class AmbientAnimal : MonoBehaviour
    {
        public BuildingState Home { get; private set; }

        GameManager gm;
        SpriteRenderer sr;
        Transform body;
        bool cow;
        Vector2 pos, dest;
        bool walking;
        float timer, animT, speed;

        public void Init(GameManager manager, BuildingState home, bool isCow)
        {
            gm = manager;
            Home = home;
            cow = isCow;
            speed = cow ? 0.35f : 0.7f;
            body = new GameObject("Body").transform;
            body.SetParent(transform, false);
            sr = SpriteLibrary.AddRenderer(body.gameObject, SpriteLibrary.Get(cow ? "animal_cow" : "animal_chicken"), 0);
            pos = RandomSpot();
            timer = Random.Range(0.5f, 3f);
            animT = Random.value * 5f;
            sr.flipX = Random.value < 0.5f;
            Apply();
        }

        Vector2 RandomSpot()
        {
            var def = gm.DefOf(Home);
            float w = def != null ? def.width : 2;
            float x = Random.Range(Home.x - 0.3f, Home.x + w + 0.3f);
            float y = Random.Range(Home.y - (cow ? 1.4f : 1.1f), Home.y - 0.25f);
            x = Mathf.Clamp(x, 0.3f, WorldGrid.W - 0.3f);
            y = Mathf.Clamp(y, 0.1f, WorldGrid.H - 0.3f);
            return new Vector2(x, y);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            animT += dt;
            if (walking)
            {
                Vector2 d = dest - pos;
                float step = speed * dt;
                if (d.magnitude <= step)
                {
                    pos = dest;
                    walking = false;
                    timer = Random.Range(cow ? 2f : 0.8f, cow ? 6f : 3f);
                }
                else
                {
                    pos += d.normalized * step;
                    float screenDx = d.x - d.y; // grid delta -> screen x
                    if (Mathf.Abs(screenDx) > 0.01f) sr.flipX = screenDx < 0f; // art faces right by default
                }
            }
            else
            {
                timer -= dt;
                if (timer <= 0f)
                {
                    dest = RandomSpot();
                    walking = true;
                }
            }
            Apply();
        }

        void Apply()
        {
            transform.position = Iso.GridToWorld(pos); // pos is in grid space
            sr.sortingOrder = Iso.SortOrderGrid(pos);
            if (walking)
            {
                float f = cow ? 4f : 12f;
                body.localPosition = new Vector3(0f, Mathf.Abs(Mathf.Sin(animT * f)) * (cow ? 0.03f : 0.05f), 0f);
                body.localRotation = Quaternion.identity;
            }
            else
            {
                body.localPosition = Vector3.zero;
                // Chickens peck (quick tilt), cows slowly sway.
                float rot = cow ? Mathf.Sin(animT * 0.8f) * 1.5f
                                : (Mathf.Repeat(animT, 1.6f) < 0.25f ? 18f : 0f) * (sr.flipX ? -1f : 1f);
                body.localRotation = Quaternion.Euler(0f, 0f, rot);
            }
        }
    }
}
