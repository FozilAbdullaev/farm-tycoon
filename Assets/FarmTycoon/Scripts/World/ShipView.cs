using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Cosmetic ship (SPEC_V2 §1), driven purely by GameState.ship times so it is right after load/offline:
    /// arriving: sails in from the far up-right end of the lake heading down-left (obj_ship), easing out at the dock;
    /// docked: bobs in front of the dock; leaving: turns around and sails back up-right (obj_ship_r), easing in.
    /// Moves along grid x on a fixed water lane in front of the dock. Tapping the ship = tapping the dock.
    /// </summary>
    public class ShipView : MonoBehaviour
    {
        public const float SailSeconds = 10f;
        const float LaneY = -4.9f;          // grid y of the ship's waterline center (water tiles are y <= -3)
        const float FarX = 46f;             // grid x where it appears / disappears (beyond the camera clamp)

        GameManager gm;
        Transform body;
        SpriteRenderer sr;
        Sprite spriteIn, spriteOut;
        bool visible;
        float phase;

        float DockX { get { return Database.DockX + 1.5f; } }

        public void Init(GameManager manager)
        {
            gm = manager;
            spriteIn = SpriteLibrary.Get("obj_ship");     // faces down-left (arriving)
            spriteOut = SpriteLibrary.Get("obj_ship_r");  // faces up-right (leaving)
            body = new GameObject("Body").transform;
            body.SetParent(transform, false);
            sr = SpriteLibrary.AddRenderer(body.gameObject, spriteIn, 0);
            phase = Random.value * 10f;
            SetVisible(false);
        }

        void SetVisible(bool v)
        {
            if (visible == v && sr.enabled == v) return;
            visible = v;
            sr.enabled = v;
        }

        void Update()
        {
            var sh = gm != null && gm.Initialized ? gm.Ship : null;
            if (sh == null) { SetVisible(false); return; }
            double now = GameManager.Now;
            float x, alpha = 1f;
            bool leaving = false;
            if (sh.docked)
            {
                x = DockX;
            }
            else
            {
                float since = (float)(now - sh.leaveTime);
                float until = (float)(sh.arriveTime - now);
                if (sh.leaveTime > 0 && since >= 0f && since < SailSeconds)
                {
                    float u = since / SailSeconds;
                    x = DockX + (FarX - DockX) * u * u; // accelerate away
                    leaving = true;
                    alpha = Mathf.Clamp01((1f - u) * 4f);
                }
                else if (until >= 0f && until < SailSeconds)
                {
                    float u = until / SailSeconds;
                    x = DockX + (FarX - DockX) * u * u; // decelerate into the dock
                    alpha = Mathf.Clamp01((1f - u) * 4f);
                }
                else { SetVisible(false); return; }
            }
            SetVisible(true);
            sr.sprite = leaving ? spriteOut : spriteIn;
            var g = new Vector2(x, LaneY);
            transform.position = Iso.GridToWorld(g);
            sr.sortingOrder = Iso.SortOrderGrid(g);
            float t = Time.time + phase;
            body.localPosition = new Vector3(0f, Mathf.Sin(t * 1.6f) * 0.05f, 0f);
            body.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(t * 1.1f) * 1.2f);
            var c = sr.color; c.a = alpha; sr.color = c;
        }

        /// <summary>True when a world point is on the visible ship sprite.</summary>
        public bool HitTest(Vector2 world)
        {
            if (!visible || sr.sprite == null) return false;
            var b = sr.bounds;
            float shrinkX = b.extents.x * 0.15f;
            return world.x >= b.min.x + shrinkX && world.x <= b.max.x - shrinkX && world.y >= b.min.y && world.y <= b.max.y * 0.92f + b.min.y * 0.08f;
        }
    }
}
