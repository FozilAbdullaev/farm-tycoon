using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Short messages stacked at the top-center; each fades out after ~2 s.</summary>
    public class ToastLayer : MonoBehaviour
    {
        const int MaxToasts = 4;
        const float Life = 2f;

        class Item
        {
            public RectTransform rt;
            public CanvasGroup group;
            public Text text;
            public string message;
            public float age;
            public bool fading;
        }

        readonly List<Item> _items = new List<Item>();
        RectTransform _rt;

        public static ToastLayer Create(RectTransform parent)
        {
            var rt = UIFactory.Rect("Toasts", parent);
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 1f);
            rt.pivot = new Vector2(0.5f, 1f);
            rt.anchoredPosition = new Vector2(0f, -HUD.Height - 24f);
            rt.sizeDelta = new Vector2(940f, 600f);
            var t = rt.gameObject.AddComponent<ToastLayer>();
            t._rt = rt;
            UIFactory.VL(rt, 12f, UIFactory.Pad(0), TextAnchor.UpperCenter, true, true, false, false);
            return t;
        }

        public void Show(string message)
        {
            if (string.IsNullOrEmpty(message)) return;

            // same message again: refresh instead of stacking duplicates
            for (int i = 0; i < _items.Count; i++)
            {
                var it = _items[i];
                if (it.message == message && !it.fading)
                {
                    it.age = 0f;
                    UIAnim.Punch(it.rt, 0.1f, 0.2f);
                    return;
                }
            }

            while (_items.Count >= MaxToasts)
            {
                var old = _items[0];
                _items.RemoveAt(0);
                if (old.rt != null) Destroy(old.rt.gameObject);
            }

            var bg = UIFactory.Img(_rt, "ui_panel_dark", null, "Toast");
            var rt = bg.rectTransform;
            UIFactory.HL(rt, 0f, UIFactory.Pad(44, 44, 20, 24), TextAnchor.MiddleCenter, true, true, false, false);
            var text = UIFactory.Txt(rt, message, 38, TS.Light, TextAnchor.MiddleCenter, true);
            if (message.Length > 34)
            {
                UIFactory.LE(text, 800, -1);
            }
            else
            {
                text.horizontalOverflow = HorizontalWrapMode.Overflow;
            }
            var group = rt.gameObject.AddComponent<CanvasGroup>();
            group.blocksRaycasts = false;
            var item = new Item { rt = rt, group = group, text = text, message = message };
            _items.Add(item);
            UIAnim.PopIn(rt, 0.3f, 0.6f);
            UIAnim.Fade(group, 0f, 1f, 0.12f);
        }

        void Update()
        {
            // portrait: drop below the quest card; landscape: right under the HUD
            var parent = _rt.parent as RectTransform;
            if (parent != null)
            {
                bool portrait = parent.rect.height > parent.rect.width;
                float y = portrait ? -HUD.Height - 250f : -HUD.Height - 24f;
                if (Mathf.Abs(_rt.anchoredPosition.y - y) > 0.5f) _rt.anchoredPosition = new Vector2(0f, y);
            }

            float dt = Time.unscaledDeltaTime;
            for (int i = _items.Count - 1; i >= 0; i--)
            {
                var it = _items[i];
                if (it.rt == null)
                {
                    _items.RemoveAt(i);
                    continue;
                }
                it.age += dt;
                if (!it.fading && it.age >= Life)
                {
                    it.fading = true;
                    var dead = it;
                    UIAnim.Fade(it.group, it.group.alpha, 0f, 0.35f, () =>
                    {
                        _items.Remove(dead);
                        if (dead.rt != null) Destroy(dead.rt.gameObject);
                    });
                }
            }
        }
    }
}
