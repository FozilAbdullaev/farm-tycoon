using UnityEngine;

namespace FarmTycoon
{
    /// <summary>Visual for a clearable obstacle (tree / rock / bush) with a tap "pop" and a gentle sway for trees.</summary>
    public class ObstacleView : MonoBehaviour
    {
        public ObstacleState State { get; private set; }
        SpriteRenderer sr;
        float spriteHeight = 1f, spriteHalfW = 0.5f;
        public float SortY { get; private set; }
        float popT = -1f, phase;
        bool sways;

        public void Init(ObstacleState s)
        {
            State = s;
            var def = Database.GetObstacle(s.kind);
            string spr = def != null && def.sprites.Length > 0 ? def.sprites[Mathf.Abs(s.variant) % def.sprites.Length] : "obj_rock";
            Vector3 wp = Iso.TileCenter(s.x, s.y);
            transform.position = wp;
            SortY = wp.y;
            sr = SpriteLibrary.AddRenderer(gameObject, SpriteLibrary.Get(spr), Iso.SortOrder(wp.y));
            if (sr.sprite != null)
            {
                spriteHeight = sr.sprite.bounds.max.y;
                spriteHalfW = sr.sprite.bounds.size.x * 0.5f;
            }
            sways = s.kind == "tree" || s.kind == "bush";
            phase = Random.value * 10f;
            if ((s.uid & 1) == 1) sr.flipX = true;
        }

        public void Pop() { popT = 0f; }

        void Update()
        {
            Vector3 scale = Vector3.one;
            float rot = 0f;
            if (popT >= 0f)
            {
                popT += Time.deltaTime;
                float k = Mathf.Clamp01(popT / 0.3f);
                float s = Mathf.Sin(k * Mathf.PI * 3f) * 0.12f * (1f - k);
                scale = new Vector3(1f + s, 1f - s, 1f);
                if (k >= 1f) popT = -1f;
            }
            else if (sways)
            {
                rot = Mathf.Sin((Time.time + phase) * 1.3f) * 1.5f;
            }
            transform.localScale = scale;
            transform.localRotation = Quaternion.Euler(0f, 0f, rot);
        }

        public bool HitTest(Vector2 world, out bool onFootprint)
        {
            onFootprint = false;
            if (State == null) return false;
            Vector2 g = Iso.WorldToGrid(world);
            if (g.x >= State.x && g.x < State.x + 1 && g.y >= State.y && g.y < State.y + 1) { onFootprint = true; return true; }
            Vector3 b = transform.position;
            float half = Mathf.Min(spriteHalfW * 0.7f, 0.8f);
            return world.x >= b.x - half && world.x <= b.x + half && world.y >= b.y && world.y <= b.y + spriteHeight * 0.9f;
        }
    }
}
