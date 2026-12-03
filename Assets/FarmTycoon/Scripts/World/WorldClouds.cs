using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Soft semi-transparent clouds drifting slowly over the forest at the map edges (SPEC_V2 §6). Uses
    /// fx_cloud_1..3 when present, else a generated puff of soft circles. Purely cosmetic; drawn above the world.
    /// Each cloud drifts in world +x and wraps inside its own band, fading in/out at the band ends.
    /// </summary>
    public class WorldClouds : MonoBehaviour
    {
        const int Order = 4500;    // above world sprites and the placement ghost (4000), below UI (overlay canvas)
        const float Fade = 4f;     // world units of fade at band ends

        struct Band { public float xMin, xMax, yMin, yMax; public Band(float a, float b, float c, float d) { xMin = a; xMax = b; yMin = c; yMax = d; } }
        // World-space bands: back edge (forest y>=30, x>=30) and the front-left forest (x<0).
        static readonly Band[] Bands =
        {
            new Band(-34f, 34f, 27f, 36f), new Band(-34f, 34f, 27f, 36f), new Band(-34f, 34f, 30f, 38f),
            new Band(-34f, 34f, 24f, 31f), new Band(-36f, -14f, 1f, 11f), new Band(-36f, -14f, 4f, 14f),
        };

        Transform[] clouds;
        SpriteRenderer[][] parts;
        float[] speed, baseAlpha;
        int[] band;

        public void Init(GameManager gm)
        {
            Sprite[] real = new Sprite[3];
            int nReal = 0;
            for (int i = 0; i < 3; i++)
            {
                // Only use real art: a missing fx_cloud would become a magenta placeholder square.
                if (Resources.Load<Texture2D>("FarmTycoon/Sprites/fx_cloud_" + (i + 1)) != null)
                    real[nReal++] = SpriteLibrary.Get("fx_cloud_" + (i + 1));
            }
            int n = Bands.Length;
            clouds = new Transform[n];
            parts = new SpriteRenderer[n][];
            speed = new float[n];
            baseAlpha = new float[n];
            band = new int[n];
            var rng = new System.Random(4242);
            for (int i = 0; i < n; i++)
            {
                var go = new GameObject("Cloud" + i);
                go.transform.SetParent(transform, false);
                clouds[i] = go.transform;
                band[i] = i;
                var bd = Bands[i];
                float x = Mathf.Lerp(bd.xMin, bd.xMax, (float)rng.NextDouble());
                float y = Mathf.Lerp(bd.yMin, bd.yMax, (float)rng.NextDouble());
                go.transform.position = new Vector3(x, y, 0f);
                float sc = 0.9f + (float)rng.NextDouble() * 0.6f;
                speed[i] = 0.18f + (float)rng.NextDouble() * 0.22f;
                baseAlpha[i] = 0.55f + (float)rng.NextDouble() * 0.2f;
                if (nReal > 0)
                {
                    var sr = SpriteLibrary.AddRenderer(go, real[rng.Next(nReal)], Order);
                    go.transform.localScale = new Vector3(sc, sc, 1f);
                    parts[i] = new[] { sr };
                }
                else
                {
                    // Fallback puff: 4 overlapping soft circles (white, low alpha).
                    parts[i] = new SpriteRenderer[4];
                    for (int k = 0; k < 4; k++)
                    {
                        var p = new GameObject("Puff");
                        p.transform.SetParent(go.transform, false);
                        float r = (k == 1 ? 2.2f : 1.6f) * sc;
                        p.transform.localPosition = new Vector3((k - 1.5f) * 1.1f * sc, (k == 1 || k == 2 ? 0.35f : 0f) * sc, 0f);
                        p.transform.localScale = new Vector3(r * 1.4f, r, 1f);
                        parts[i][k] = SpriteLibrary.AddRenderer(p, SpriteLibrary.Circle, Order + k);
                    }
                    baseAlpha[i] *= 0.45f;
                }
                Apply(i);
            }
        }

        void Update()
        {
            if (clouds == null) return;
            float dt = Time.deltaTime;
            for (int i = 0; i < clouds.Length; i++)
            {
                var bd = Bands[band[i]];
                var p = clouds[i].position;
                p.x += speed[i] * dt;
                if (p.x > bd.xMax) p.x = bd.xMin;
                clouds[i].position = p;
                Apply(i);
            }
        }

        void Apply(int i)
        {
            var bd = Bands[band[i]];
            float x = clouds[i].position.x;
            float a = baseAlpha[i] * Mathf.Clamp01(Mathf.Min(x - bd.xMin, bd.xMax - x) / Fade);
            var arr = parts[i];
            for (int k = 0; k < arr.Length; k++) arr[k].color = new Color(1f, 1f, 1f, a);
        }
    }
}
