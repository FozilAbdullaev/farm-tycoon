using System;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace FarmTycoon.UI
{
    /// <summary>Keeps a full-stretch RectTransform inside Screen.safeArea (ScreenSpaceOverlay canvas).</summary>
    public class SafeArea : MonoBehaviour
    {
        Rect _last;
        Vector2Int _lastScreen;
        RectTransform _rt;

        void Awake() { _rt = (RectTransform)transform; Apply(); }
        void Update() { Apply(); }

        void Apply()
        {
            if (_rt == null) _rt = (RectTransform)transform;
            Rect safe = Screen.safeArea;
            var scr = new Vector2Int(Screen.width, Screen.height);
            if (safe == _last && scr == _lastScreen) return;
            _last = safe;
            _lastScreen = scr;
            if (scr.x <= 0 || scr.y <= 0) return;
            Vector2 min = safe.position, max = safe.position + safe.size;
            min.x /= scr.x; max.x /= scr.x;
            min.y /= scr.y; max.y /= scr.y;
            if (float.IsNaN(min.x) || float.IsNaN(max.y)) return;
            _rt.anchorMin = min;
            _rt.anchorMax = max;
            _rt.offsetMin = Vector2.zero;
            _rt.offsetMax = Vector2.zero;
        }
    }

    /// <summary>Sizes a centered window relative to its parent: min(max, parent - margin).</summary>
    public class FitSize : MonoBehaviour
    {
        public float maxWidth = 1000f, maxHeight = 1400f;
        public float marginX = 60f, marginY = 120f;
        public bool fitWidth = true, fitHeight = true;
        RectTransform _rt;

        void Awake() { _rt = (RectTransform)transform; }
        void OnEnable() { Apply(); }
        void LateUpdate() { Apply(); }

        public float ParentHeight
        {
            get
            {
                var p = transform.parent as RectTransform;
                return p != null ? p.rect.height : 1920f;
            }
        }

        public void Apply()
        {
            if (_rt == null) _rt = (RectTransform)transform;
            var p = transform.parent as RectTransform;
            if (p == null) return;
            Vector2 size = _rt.sizeDelta;
            Rect pr = p.rect;
            if (fitWidth) size.x = Mathf.Max(200f, Mathf.Min(maxWidth, pr.width - marginX));
            if (fitHeight) size.y = Mathf.Max(200f, Mathf.Min(maxHeight, pr.height - marginY));
            if ((size - _rt.sizeDelta).sqrMagnitude > 0.25f) _rt.sizeDelta = size;
        }
    }

    /// <summary>Uniformly scales down a rect so it fits the parent's height (and width) minus reserved space.</summary>
    public class FitScale : MonoBehaviour
    {
        public float reservedY = 0f;
        public float reservedX = 0f;
        RectTransform _rt;

        void Awake() { _rt = (RectTransform)transform; }

        void LateUpdate()
        {
            if (_rt == null) _rt = (RectTransform)transform;
            var p = transform.parent as RectTransform;
            if (p == null) return;
            float h = _rt.rect.height, w = _rt.rect.width;
            if (h <= 1f || w <= 1f) return;
            float s = 1f;
            float availH = p.rect.height - reservedY;
            float availW = p.rect.width - reservedX;
            if (availH > 1f) s = Mathf.Min(s, availH / h);
            if (availW > 1f) s = Mathf.Min(s, availW / w);
            s = Mathf.Clamp(s, 0.4f, 1f);
            if (Mathf.Abs(_rt.localScale.x - s) > 0.001f) _rt.localScale = new Vector3(s, s, 1f);
        }
    }

    /// <summary>Adjusts a GridLayoutGroup's column count / cell width to the available width.</summary>
    [RequireComponent(typeof(GridLayoutGroup))]
    public class ResponsiveGrid : MonoBehaviour
    {
        public float minCellWidth = 300f;
        public float cellHeight = 400f;
        public int minColumns = 2;
        public int maxColumns = 8;
        public bool squareCells;
        GridLayoutGroup _grid;
        RectTransform _rt;
        float _lastW = -1f;

        void Awake()
        {
            _grid = GetComponent<GridLayoutGroup>();
            _rt = (RectTransform)transform;
        }

        void LateUpdate() { Apply(false); }

        public void Apply(bool force)
        {
            if (_grid == null) Awake();
            float w = _rt.rect.width;
            if (w <= 1f) return;
            if (!force && Mathf.Abs(w - _lastW) < 0.5f) return;
            _lastW = w;
            float inner = w - _grid.padding.left - _grid.padding.right;
            float sp = _grid.spacing.x;
            int cols = Mathf.FloorToInt((inner + sp) / (minCellWidth + sp));
            cols = Mathf.Clamp(cols, minColumns, maxColumns);
            float cw = Mathf.Floor((inner - sp * (cols - 1)) / cols);
            _grid.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            _grid.constraintCount = cols;
            _grid.cellSize = new Vector2(cw, squareCells ? cw : cellHeight);
        }
    }

    /// <summary>Progress bar with a 9-sliced fill that never collapses below its corner width, smooth by default.</summary>
    public class UIBar : MonoBehaviour
    {
        public Image background;
        public Image fill;
        public Text label;
        public float inset = 5f;
        public float minFillWidth = 26f;
        public bool smooth = true;
        float _target, _shown;
        bool _init;

        public float Value => _target;

        public void Set(float v, bool instant = false)
        {
            _target = Mathf.Clamp01(float.IsNaN(v) ? 0f : v);
            if (instant || !_init || !smooth || _target < _shown - 0.5f) _shown = _target;
            _init = true;
            ApplyFill();
        }

        public void SetColor(Color c)
        {
            if (fill != null) fill.color = c;
        }

        public void SetLabel(string s)
        {
            if (label != null && label.text != s) label.text = s;
        }

        void LateUpdate()
        {
            if (Mathf.Abs(_shown - _target) > 0.0005f)
            {
                _shown = Mathf.MoveTowards(_shown, _target, Time.unscaledDeltaTime * Mathf.Max(0.6f, Mathf.Abs(_target - _shown) * 6f));
            }
            ApplyFill();
        }

        void ApplyFill()
        {
            if (fill == null) return;
            var rt = (RectTransform)transform;
            float w = rt.rect.width - inset * 2f;
            var frt = fill.rectTransform;
            if (_shown <= 0.001f || w <= 0f)
            {
                if (fill.enabled) fill.enabled = false;
                return;
            }
            if (!fill.enabled) fill.enabled = true;
            float fw = Mathf.Max(Mathf.Min(minFillWidth, w), w * _shown);
            frt.anchorMin = new Vector2(0f, 0f);
            frt.anchorMax = new Vector2(0f, 1f);
            frt.pivot = new Vector2(0f, 0.5f);
            frt.offsetMin = new Vector2(inset, inset);
            frt.offsetMax = new Vector2(inset + fw, -inset);
        }
    }

    /// <summary>Invisible click catcher (used for modal dim backgrounds).</summary>
    public class ClickCatcher : MonoBehaviour, IPointerClickHandler
    {
        public Action onClick;
        public void OnPointerClick(PointerEventData e)
        {
            if (onClick != null) onClick();
        }
    }
}
