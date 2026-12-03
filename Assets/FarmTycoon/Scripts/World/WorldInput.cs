using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// World gesture handling: tap (10px threshold) vs drag-pan vs ghost drag, wheel and pinch zoom.
    /// Taps are dispatched to GameManager.TapBuilding / TapObstacle / TapLockedPlot (SPEC §3 Tap behaviour).
    /// Ignores pointers that start over UI and everything while input is blocked.
    /// </summary>
    public class WorldInput : MonoBehaviour
    {
        enum Gesture { None, Pending, Pan, DragGhost, Pinch, Ignored }

        const float TapThresholdPx = 10f;  // minimum; scaled up with screen DPI (see TapThreshold)
        const float EdgePanZone = 0.08f;   // fraction of screen size
        const float EdgePanSpeed = 9f;     // world units per second at full push

        GameManager gm;
        Gesture gesture = Gesture.None;
        Vector2 downPos, lastPos;
        Vector2 grabOffset;
        float lastPinchDist;
        Vector2 lastPinchMid;

        public void Init(GameManager manager) { gm = manager; }

        CameraController Cam { get { return gm != null ? gm.CameraController : null; } }

        void Update()
        {
            if (gm == null || !gm.Initialized) return;
            var cam = Cam;
            if (cam == null) return;

            if (gm.InputBlocked)
            {
                if (gesture == Gesture.Pan) cam.StopInertia();
                gesture = InputHelper.PointerHeld ? Gesture.Ignored : Gesture.None;
                return;
            }

            // ---- pinch (two fingers) ----
            int touches = InputHelper.TouchCount;
            if (touches >= 2)
            {
                Vector2 a = InputHelper.GetTouchPosition(0), b = InputHelper.GetTouchPosition(1);
                float dist = Vector2.Distance(a, b);
                Vector2 mid = (a + b) * 0.5f;
                if (gesture != Gesture.Pinch)
                {
                    bool overUI = InputHelper.IsOverUI(a) || InputHelper.IsOverUI(b);
                    if (gesture == Gesture.Ignored || (gesture == Gesture.None && overUI))
                    {
                        gesture = Gesture.Ignored;
                        return;
                    }
                    gesture = Gesture.Pinch;
                    cam.StopInertia();
                }
                else
                {
                    if (dist > 1f && lastPinchDist > 1f) cam.PinchZoom(mid, lastPinchDist / dist);
                    cam.DragScreen(lastPinchMid, mid);
                }
                lastPinchDist = dist;
                lastPinchMid = mid;
                return;
            }
            if (gesture == Gesture.Pinch)
            {
                // One finger lifted: wait until all are released before starting a new gesture.
                if (!InputHelper.PointerHeld || touches == 0) gesture = Gesture.None;
                else { gesture = Gesture.Ignored; }
                cam.EndDrag();
                return;
            }

            Vector2 pos = InputHelper.PointerPosition;

            // ---- mouse wheel ----
            float wheel = InputHelper.ScrollDelta;
            if (Mathf.Abs(wheel) > 0.01f && !InputHelper.IsOverUI(pos)) cam.WheelZoom(pos, wheel);

            // ---- pointer down ----
            if (InputHelper.PointerDown)
            {
                if (InputHelper.IsOverUI(pos))
                {
                    gesture = Gesture.Ignored;
                }
                else
                {
                    downPos = lastPos = pos;
                    cam.StopInertia();
                    Vector2 world = cam.ScreenToWorld(pos);
                    var pc = gm.Placement;
                    if (pc != null && pc.IsPlacing && pc.HitTest(world))
                    {
                        gesture = Gesture.DragGhost;
                        grabOffset = Iso.WorldToGrid(world) - pc.OriginGrid; // grid space
                    }
                    else gesture = Gesture.Pending;
                }
            }

            // ---- held ----
            if (InputHelper.PointerHeld && !InputHelper.PointerDown)
            {
                float tap = TapThreshold;
                if (gesture == Gesture.Pending && (pos - downPos).sqrMagnitude > tap * tap)
                {
                    gesture = Gesture.Pan;
                    cam.BeginDrag();
                }
                if (gesture == Gesture.Pan)
                {
                    cam.DragScreen(lastPos, pos);
                }
                else if (gesture == Gesture.DragGhost)
                {
                    EdgeAutoPan(cam, pos);
                    Vector2 world = cam.ScreenToWorld(pos);
                    gm.Placement.DragOriginTo(Iso.WorldToGrid(world) - grabOffset);
                }
                lastPos = pos;
            }

            // ---- up ----
            if (InputHelper.PointerUp)
            {
                if (gesture == Gesture.Pending) HandleTap(cam.ScreenToWorld(pos));
                else if (gesture == Gesture.Pan) cam.EndDrag();
                gesture = Gesture.None;
            }
            else if (!InputHelper.PointerHeld && gesture != Gesture.None && !InputHelper.PointerDown)
            {
                // Missed the release event (focus loss etc.): reset.
                if (gesture == Gesture.Pan) cam.EndDrag();
                gesture = Gesture.None;
            }
        }

        /// <summary>
        /// QA fix: a fixed 10 px slop is ~1 mm on a 400+ dpi phone, so ordinary finger jitter turned taps into pans
        /// (fields "didn't react"). Use ~2.5 mm of physical travel, never less than 10 px. Screen.dpi is 0 when unknown.
        /// </summary>
        static float TapThreshold
        {
            get
            {
                float dpi = Screen.dpi;
                return dpi > 0f ? Mathf.Max(TapThresholdPx, dpi * 0.1f) : TapThresholdPx;
            }
        }

        void EdgeAutoPan(CameraController cam, Vector2 pos)
        {
            float w = Screen.width, h = Screen.height;
            if (w <= 0 || h <= 0) return;
            float zx = w * EdgePanZone, zy = h * EdgePanZone;
            Vector2 push = Vector2.zero;
            if (pos.x < zx) push.x = -(1f - pos.x / zx);
            else if (pos.x > w - zx) push.x = 1f - (w - pos.x) / zx;
            if (pos.y < zy) push.y = -(1f - pos.y / zy);
            else if (pos.y > h - zy) push.y = 1f - (h - pos.y) / zy;
            if (push != Vector2.zero)
                cam.PanWorld(new Vector3(push.x, push.y, 0f) * EdgePanSpeed * Time.unscaledDeltaTime);
        }

        void HandleTap(Vector2 world)
        {
            var pc = gm.Placement;
            if (pc != null && pc.IsPlacing)
            {
                pc.MoveCenterTo(world);
                return;
            }

            BuildingState b;
            ObstacleState o;
            // v2: tapping the ship opens the dock (the ship is drawn in front of the dock, so it is tested first).
            if (gm.ShipView != null && gm.ShipView.HitTest(world))
            {
                var dock = gm.DockBuilding;
                if (dock != null) { gm.TapBuilding(dock); return; }
            }
            var objs = gm.WorldObjects;
            if (objs != null && objs.HitTest(world, out b, out o))
            {
                if (b != null) { gm.TapBuilding(b); return; }
                if (o != null) { objs.PopObstacle(o.uid); gm.TapObstacle(o); return; }
            }

            var t = Iso.WorldToTile(world);
            if (WorldGrid.InBounds(t.x, t.y))
            {
                int plot = WorldGrid.PlotIndexOfTile(t.x, t.y);
                if (!gm.IsPlotOwned(plot)) gm.TapLockedPlot(plot);
            }
        }
    }
}
