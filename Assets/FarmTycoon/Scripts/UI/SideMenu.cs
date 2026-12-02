using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Right-edge vertical column of chunky icon buttons.</summary>
    public class SideMenu : MonoBehaviour
    {
        const float ButtonSize = 148f;

        RectTransform _rt;
        CanvasGroup _group;
        Text _ordersBadgeText;
        Image _ordersBadge;
        int _lastFulfillable = -1;
        float _poll;
        bool _dirty = true, _visible = true;

        GameManager gm => UIRoot.GM;

        public static SideMenu Create(RectTransform parent)
        {
            var rt = UIFactory.Rect("SideMenu", parent);
            rt.anchorMin = rt.anchorMax = new Vector2(1f, 0.5f);
            rt.pivot = new Vector2(1f, 0.5f);
            rt.anchoredPosition = new Vector2(-14f, -40f);
            var m = rt.gameObject.AddComponent<SideMenu>();
            m._rt = rt;
            m.BuildUI();
            return m;
        }

        void BuildUI()
        {
            _group = gameObject.AddComponent<CanvasGroup>();
            UIFactory.VL(_rt, 12f, UIFactory.Pad(0), TextAnchor.MiddleRight, false, false, false, false);
            var fit = gameObject.AddComponent<ContentSizeFitter>();
            fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            fit.horizontalFit = ContentSizeFitter.FitMode.PreferredSize;
            var scale = gameObject.AddComponent<FitScale>();
            scale.reservedY = HUD.Height * 2f - 60f; // centered column (offset -40) stays clear of the HUD

            Add("icon_build", "Строить", UIFactory.BtnGreen, () => UIRoot.OpenExclusive(UIRoot.Shop));
            Add("icon_warehouse", "Склад", UIFactory.BtnYellow, () => UIRoot.OpenExclusive(UIRoot.Warehouse));
            var orders = Add("icon_orders", "Заказы", UIFactory.BtnYellow, () => UIRoot.OpenExclusive(UIRoot.Orders));
            _ordersBadgeText = UIFactory.Badge(orders.rt, out _ordersBadge, 60f);
            _ordersBadge.rectTransform.anchoredPosition = new Vector2(-10f, -10f);
            _ordersBadge.gameObject.SetActive(false);
            Add("icon_worker", "Работники", UIFactory.BtnYellow, () => UIRoot.OpenExclusive(UIRoot.Workers));
            Add("icon_land", "Земля", UIFactory.BtnYellow, () =>
            {
                UIRoot.CloseAllModals();
                UIRoot.Toast("Нажмите на участок с табличкой, чтобы купить");
            });
            Add("icon_settings", "Настройки", UIFactory.BtnBlue, () => UIRoot.OpenExclusive(UIRoot.Settings));
        }

        UIButton Add(string icon, string caption, string bg, System.Action onClick)
        {
            var b = UIFactory.IconBtn(_rt, bg, icon, ButtonSize, onClick, caption, caption.Length > 7 ? 22 : 26);
            return b;
        }

        public void MarkDirty() { _dirty = true; }

        public void SetVisible(bool on)
        {
            if (_visible == on) return;
            _visible = on;
            _group.blocksRaycasts = on;
            _group.interactable = on;
            UIAnim.Fade(_group, _group.alpha, on ? 1f : 0f, 0.18f);
        }

        void Update()
        {
            if (gm == null) return;
            _poll -= Time.unscaledDeltaTime;
            if (!_dirty && _poll > 0f) return;
            _dirty = false;
            _poll = 0.4f;

            int count = 0;
            var orders = gm.Orders;
            if (orders != null)
            {
                for (int i = 0; i < orders.Count; i++)
                {
                    if (gm.CanFulfillOrder(i)) count++;
                }
            }
            if (count != _lastFulfillable)
            {
                bool grew = count > _lastFulfillable && _lastFulfillable >= 0;
                _lastFulfillable = count;
                _ordersBadge.gameObject.SetActive(count > 0);
                _ordersBadgeText.text = count.ToString();
                if (count > 0 && grew) UIAnim.PopIn(_ordersBadge.transform, 0.4f, 0.3f);
            }
        }
    }
}
