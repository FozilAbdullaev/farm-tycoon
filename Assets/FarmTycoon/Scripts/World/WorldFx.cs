using UnityEngine;

namespace FarmTycoon
{
    /// <summary>Tiny self-destroying sprite effect (sparkle / dust puff): scales, rises and fades.</summary>
    public class WorldFx : MonoBehaviour
    {
        SpriteRenderer sr;
        float duration, t, scaleFrom, scaleTo, rise, spin;
        Vector3 start;
        Color baseColor;

        /// <summary>Spawns an effect at a world position. Safe to call before the world exists (no-op).</summary>
        public static void Spawn(string sprite, Vector3 pos, float duration, float scaleFrom, float scaleTo, float rise)
        {
            Spawn(sprite, pos, duration, scaleFrom, scaleTo, rise, Color.white);
        }

        public static void Spawn(string sprite, Vector3 pos, float duration, float scaleFrom, float scaleTo, float rise, Color color)
        {
            var gm = GameManager.I;
            if (gm == null || !gm.Initialized) return;
            var go = new GameObject("fx_" + sprite);
            go.transform.SetParent(gm.transform, false);
            go.transform.position = pos;
            var fx = go.AddComponent<WorldFx>();
            fx.sr = SpriteLibrary.AddRenderer(go, SpriteLibrary.Get(sprite), Iso.SortOrder(pos.y - 2f) + 3000);
            fx.sr.color = color;
            fx.baseColor = color;
            fx.duration = Mathf.Max(0.05f, duration);
            fx.scaleFrom = scaleFrom;
            fx.scaleTo = scaleTo;
            fx.rise = rise;
            fx.start = pos;
            fx.spin = Random.Range(-90f, 90f);
            go.transform.localScale = Vector3.one * scaleFrom;
        }

        /// <summary>Burst of several small puffs around a point (used when clearing / building).</summary>
        public static void Burst(string sprite, Vector3 center, int count, float radius)
        {
            for (int i = 0; i < count; i++)
            {
                Vector2 o = Random.insideUnitCircle * radius;
                Spawn(sprite, center + new Vector3(o.x, o.y * 0.5f, 0f), Random.Range(0.35f, 0.6f),
                      Random.Range(0.3f, 0.5f), Random.Range(0.8f, 1.2f), Random.Range(0.1f, 0.4f));
            }
        }

        void Update()
        {
            t += Time.deltaTime;
            float k = Mathf.Clamp01(t / duration);
            float e = 1f - (1f - k) * (1f - k); // ease out
            transform.position = start + new Vector3(0f, rise * e, 0f);
            transform.localScale = Vector3.one * Mathf.Lerp(scaleFrom, scaleTo, e);
            transform.localRotation = Quaternion.Euler(0f, 0f, spin * k);
            var c = baseColor;
            c.a = baseColor.a * (k < 0.5f ? 1f : 1f - (k - 0.5f) * 2f);
            sr.color = c;
            if (k >= 1f) Destroy(gameObject);
        }
    }
}
