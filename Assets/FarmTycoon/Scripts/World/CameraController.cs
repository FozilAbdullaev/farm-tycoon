using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Orthographic camera: pan (driven by WorldInput), smooth wheel zoom and pinch zoom toward the pointer,
    /// inertia after a fling, and clamping of the camera center to the isometric map diamond.
    /// </summary>
    public class CameraController : MonoBehaviour
    {
        public const float DefaultSize = 7f, MinSize = 3.5f, MaxSize = 13f;
        // Camera CENTER is clamped to this GRID-space rectangle, i.e. to the map diamond (+ a little lake/forest).
        public static readonly Vector2 GridMin = new Vector2(-1f, -4f);
        public static readonly Vector2 GridMax = new Vector2(31f, 31f);

        public static CameraController Instance { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { Instance = null; }

        Camera cam;
        float targetSize = DefaultSize;
        Vector2 zoomAnchor;
        bool smoothZooming;
        Vector3 velocity;
        bool dragging;
        float lastDragTime;

        public Camera Cam { get { return cam; } }

        public void Init()
        {
            Instance = this;
            cam = GetComponent<Camera>();
            cam.orthographic = true;
            if (cam.orthographicSize < MinSize || cam.orthographicSize > MaxSize) cam.orthographicSize = DefaultSize;
            targetSize = cam.orthographicSize;
        }

        void Awake()
        {
            if (cam == null) cam = GetComponent<Camera>();
        }

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        public Vector3 ScreenToWorld(Vector2 screen)
        {
            if (cam == null) return Vector3.zero;
            var w = cam.ScreenToWorldPoint(new Vector3(screen.x, screen.y, -cam.transform.position.z));
            w.z = 0f;
            return w;
        }

        public void CenterOn(Vector2 p, bool resetZoom)
        {
            if (resetZoom && cam != null)
            {
                cam.orthographicSize = DefaultSize;
                targetSize = DefaultSize;
                smoothZooming = false;
            }
            velocity = Vector3.zero;
            transform.position = new Vector3(p.x, p.y, transform.position.z);
            Clamp();
        }

        // ---- pan ----

        public void BeginDrag()
        {
            dragging = true;
            velocity = Vector3.zero;
        }

        /// <summary>Moves the camera so the world point under 'from' ends up under 'to'.</summary>
        public void DragScreen(Vector2 from, Vector2 to)
        {
            Vector3 d = ScreenToWorld(from) - ScreenToWorld(to);
            Vector3 before = transform.position;
            transform.position += d;
            Clamp();
            float dt = Mathf.Max(Time.unscaledDeltaTime, 0.001f);
            Vector3 v = (transform.position - before) / dt;
            velocity = Vector3.Lerp(velocity, v, 0.5f);
            lastDragTime = Time.unscaledTime;
        }

        public void EndDrag()
        {
            dragging = false;
            if (Time.unscaledTime - lastDragTime > 0.08f) velocity = Vector3.zero; // finger stopped before release
            float max = 40f;
            if (velocity.magnitude > max) velocity = velocity.normalized * max;
        }

        public void StopInertia()
        {
            velocity = Vector3.zero;
            dragging = false;
        }

        /// <summary>Moves the camera by a world-space delta (used for edge auto-pan while dragging the ghost).</summary>
        public void PanWorld(Vector3 delta)
        {
            transform.position += delta;
            Clamp();
        }

        // ---- zoom ----

        /// <summary>Mouse wheel: positive = zoom in. Smoothly animated toward the pointer.</summary>
        public void WheelZoom(Vector2 screenPos, float wheel)
        {
            targetSize = Mathf.Clamp(targetSize * Mathf.Pow(0.85f, wheel), MinSize, EffectiveMaxSize);
            zoomAnchor = screenPos;
            smoothZooming = true;
        }

        /// <summary>Pinch: multiply size by factor immediately, keeping the world point under 'anchor' fixed.</summary>
        public void PinchZoom(Vector2 anchor, float factor)
        {
            SetSizeAnchored(cam.orthographicSize * factor, anchor);
            targetSize = cam.orthographicSize;
            smoothZooming = false;
        }

        /// <summary>Max zoom-out; on wide (landscape) screens limited so the view stays ~36 units wide.</summary>
        public float EffectiveMaxSize
        {
            get
            {
                float a = cam != null ? cam.aspect : 1f;
                return a > 1f ? Mathf.Max(MinSize + 1f, Mathf.Min(MaxSize, 18f / a)) : MaxSize;
            }
        }

        void SetSizeAnchored(float size, Vector2 anchor)
        {
            Vector3 before = ScreenToWorld(anchor);
            cam.orthographicSize = Mathf.Clamp(size, MinSize, EffectiveMaxSize);
            Vector3 after = ScreenToWorld(anchor);
            transform.position += before - after;
            Clamp();
        }

        void LateUpdate()
        {
            if (cam == null) return;
            float dt = Time.unscaledDeltaTime;
            var gm = GameManager.I;
            bool blocked = gm != null && gm.InputBlocked;

            if (smoothZooming)
            {
                float s = Mathf.Lerp(cam.orthographicSize, targetSize, 1f - Mathf.Exp(-14f * dt));
                if (Mathf.Abs(s - targetSize) < 0.005f) { s = targetSize; smoothZooming = false; }
                SetSizeAnchored(s, zoomAnchor);
            }

            if (!dragging && !blocked && velocity.sqrMagnitude > 0.0004f)
            {
                transform.position += velocity * dt;
                velocity *= Mathf.Exp(-5f * dt);
                Clamp();
            }
            else if (!dragging)
            {
                velocity = Vector3.zero;
            }
            Clamp();
        }

        /// <summary>Keeps the camera center over the isometric map diamond (clamped in grid space).</summary>
        public void Clamp()
        {
            if (cam == null) return;
            Vector3 p = transform.position;
            Vector2 g = Iso.WorldToGrid(new Vector2(p.x, p.y));
            Vector2 c = new Vector2(Mathf.Clamp(g.x, GridMin.x, GridMax.x), Mathf.Clamp(g.y, GridMin.y, GridMax.y));
            if (c == g) return;
            Vector3 w = Iso.GridToWorld(c);
            // Kill inertia along the axis that hit the edge.
            if (Mathf.Abs(w.x - p.x) > 1e-4f) velocity.x = 0f;
            if (Mathf.Abs(w.y - p.y) > 1e-4f) velocity.y = 0f;
            transform.position = new Vector3(w.x, w.y, p.z);
        }
    }
}
