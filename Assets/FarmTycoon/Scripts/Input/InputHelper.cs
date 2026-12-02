using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace FarmTycoon
{
    /// <summary>
    /// Thin pointer/touch abstraction over the new Input System (preferred when enabled) and the legacy Input Manager.
    /// "Pointer" = left mouse button or the primary touch.
    /// </summary>
    public static class InputHelper
    {
        static readonly List<RaycastResult> raycastResults = new List<RaycastResult>();
        static PointerEventData eventData;
        static EventSystem eventDataOwner;
        static Vector2 lastPointerPos;

#if ENABLE_INPUT_SYSTEM
        static readonly List<Vector2> touchPositions = new List<Vector2>();
        static int touchCacheFrame = -1;

        static void CacheTouches()
        {
            if (touchCacheFrame == Time.frameCount) return;
            touchCacheFrame = Time.frameCount;
            touchPositions.Clear();
            var ts = Touchscreen.current;
            if (ts == null) return;
            var touches = ts.touches;
            for (int i = 0; i < touches.Count; i++)
                if (touches[i].press.isPressed) touchPositions.Add(touches[i].position.ReadValue());
        }
#endif

        public static bool PointerDown
        {
            get
            {
#if ENABLE_INPUT_SYSTEM
                var ts = Touchscreen.current;
                if (ts != null && ts.primaryTouch.press.wasPressedThisFrame) return true;
                var m = Mouse.current;
                return m != null && m.leftButton.wasPressedThisFrame;
#elif ENABLE_LEGACY_INPUT_MANAGER
                if (Input.touchCount > 0) return Input.GetTouch(0).phase == TouchPhase.Began;
                return Input.GetMouseButtonDown(0);
#else
                return false;
#endif
            }
        }

        public static bool PointerHeld
        {
            get
            {
#if ENABLE_INPUT_SYSTEM
                var ts = Touchscreen.current;
                if (ts != null && ts.primaryTouch.press.isPressed) return true;
                var m = Mouse.current;
                return m != null && m.leftButton.isPressed;
#elif ENABLE_LEGACY_INPUT_MANAGER
                if (Input.touchCount > 0)
                {
                    var ph = Input.GetTouch(0).phase;
                    return ph != TouchPhase.Ended && ph != TouchPhase.Canceled;
                }
                return Input.GetMouseButton(0);
#else
                return false;
#endif
            }
        }

        public static bool PointerUp
        {
            get
            {
#if ENABLE_INPUT_SYSTEM
                var ts = Touchscreen.current;
                if (ts != null && ts.primaryTouch.press.wasReleasedThisFrame) return true;
                var m = Mouse.current;
                return m != null && m.leftButton.wasReleasedThisFrame;
#elif ENABLE_LEGACY_INPUT_MANAGER
                if (Input.touchCount > 0)
                {
                    var ph = Input.GetTouch(0).phase;
                    return ph == TouchPhase.Ended || ph == TouchPhase.Canceled;
                }
                return Input.GetMouseButtonUp(0);
#else
                return false;
#endif
            }
        }

        public static Vector2 PointerPosition
        {
            get
            {
#if ENABLE_INPUT_SYSTEM
                var ts = Touchscreen.current;
                if (ts != null)
                {
                    var p = ts.primaryTouch.press;
                    if (p.isPressed || p.wasReleasedThisFrame)
                    {
                        lastPointerPos = ts.primaryTouch.position.ReadValue();
                        return lastPointerPos;
                    }
                }
                var m = Mouse.current;
                if (m != null) lastPointerPos = m.position.ReadValue();
                return lastPointerPos;
#elif ENABLE_LEGACY_INPUT_MANAGER
                if (Input.touchCount > 0) lastPointerPos = Input.GetTouch(0).position;
                else lastPointerPos = Input.mousePosition;
                return lastPointerPos;
#else
                return lastPointerPos;
#endif
            }
        }

        /// <summary>Mouse wheel; one notch ~= 1. Positive = scroll up (zoom in).</summary>
        public static float ScrollDelta
        {
            get
            {
#if ENABLE_INPUT_SYSTEM
                var m = Mouse.current;
                if (m == null) return 0f;
                float v = m.scroll.ReadValue().y;
                // Raw wheel deltas are 120 per notch on most platforms; some setups already report ~1 per notch.
                if (Mathf.Abs(v) >= 10f) v /= 120f;
                return Mathf.Clamp(v, -3f, 3f);
#elif ENABLE_LEGACY_INPUT_MANAGER
                return Mathf.Clamp(Input.mouseScrollDelta.y, -3f, 3f);
#else
                return 0f;
#endif
            }
        }

        public static int TouchCount
        {
            get
            {
#if ENABLE_INPUT_SYSTEM
                CacheTouches();
                return touchPositions.Count;
#elif ENABLE_LEGACY_INPUT_MANAGER
                return Input.touchCount;
#else
                return 0;
#endif
            }
        }

        public static Vector2 GetTouchPosition(int i)
        {
#if ENABLE_INPUT_SYSTEM
            CacheTouches();
            if (i >= 0 && i < touchPositions.Count) return touchPositions[i];
            return lastPointerPos;
#elif ENABLE_LEGACY_INPUT_MANAGER
            if (i >= 0 && i < Input.touchCount) return Input.GetTouch(i).position;
            return lastPointerPos;
#else
            return lastPointerPos;
#endif
        }

        /// <summary>True when the pointer is over any raycastable uGUI element.</summary>
        public static bool IsPointerOverUI()
        {
            var es = EventSystem.current;
            if (es == null) return false;
            // Position-based raycast works for mouse and touch with either input module.
            if (IsOverUI(PointerPosition)) return true;
#if ENABLE_INPUT_SYSTEM
            // Mouse hover check from the module (only when no finger is down; touch ids are covered by the raycast).
            if (TouchCount == 0 && Mouse.current != null && es.IsPointerOverGameObject()) return true;
#elif ENABLE_LEGACY_INPUT_MANAGER
            if (Input.touchCount > 0) return es.IsPointerOverGameObject(Input.GetTouch(0).fingerId);
            if (es.IsPointerOverGameObject()) return true;
#endif
            return false;
        }

        /// <summary>True when the given screen position is over any raycastable uGUI element.</summary>
        public static bool IsOverUI(Vector2 screenPos)
        {
            var es = EventSystem.current;
            if (es == null) return false;
            if (eventData == null || eventDataOwner != es)
            {
                eventData = new PointerEventData(es);
                eventDataOwner = es;
            }
            eventData.Reset();
            eventData.position = screenPos;
            raycastResults.Clear();
            es.RaycastAll(eventData, raycastResults);
            bool over = raycastResults.Count > 0;
            raycastResults.Clear();
            return over;
        }
    }
}
