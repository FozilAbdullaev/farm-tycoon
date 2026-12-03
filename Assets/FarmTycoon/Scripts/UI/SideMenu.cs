using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>
    /// Right edge: a dark translucent vertical toolbar with white line icons (Склад / Заказы / Работники / Земля /
    /// Настройки) and a round floating action button "Строить" in the bottom-right corner.
    /// </summary>
    public class SideMenu : MonoBehaviour
    {
        const float ItemW = 120f, ItemH = 112f;
        const float FabSize = 152f;
        const float Margin = 16f;

        RectTransform _rt, _fabRoot;
        CanvasGroup _group, _fabGroup;
        Text _ordersBadgeText, _dailyBadgeText;
        Image _ordersBadge, _dailyBadge;
        bool _lastDaily;
        int _lastFulfillable = -1;
        float _poll;
        bool _dirty = true, _visible = true;

        GameManager gm => UIRoot.GM;

        public static SideMenu Create(RectTransform parent)
        {
            var rt = UIFactory.Rect("SideMenu", parent);
            rt.anchorMin = rt.anchorMax = new Vector2(1f, 0.5f);
            rt.pivot = new Vector2(1f, 0.5f);
            rt.anchoredPosition = new Vector2(-Margin, 24f);
            var m = rt.gameObject.AddComponent<SideMenu>();
            m._rt = rt;
            m.BuildUI(parent);
            return m;
        }

        void BuildUI(RectTransform parent)
        {
            _group = gameObject.AddComponent<CanvasGroup>();
            var bar = gameObject.AddComponent<Image>();
            UIFactory.SetSprite(bar, "ui_panel_dark");
            bar.raycastTarget = true; // taps between buttons must not reach the world
            UIFactory.VL(_rt, 0f, UIFactory.Pad(8, 8, 16, 16), TextAnchor.MiddleCenter, false, false, false, false);
            var fit = gameObject.AddComponent<ContentSizeFitter>();
            fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            fit.horizontalFit = ContentSizeFitter.FitMode.PreferredSize;
            var scale = gameObject.AddComponent<FitScale>();
            // centered column must stay clear of the HUD (top) and the FAB (bottom) on both sides of the center
            scale.reservedY = 2f * Mathf.Max(HUD.Height + Margin, FabSize + Margin * 3f) + 48f;

            Add("ui_ico_warehouse", "Склад", () => UIRoot.OpenExclusive(UIRoot.Warehouse));
            var orders = Add("ui_ico_orders", "Заказы", () => UIRoot.OpenExclusive(UIRoot.Orders));
            _ordersBadgeText = UIFactory.Badge(orders.rt, out _ordersBadge, 48f);
            _ordersBadge.rectTransform.anchoredPosition = new Vector2(-24f, -14f);
            _ordersBadge.gameObject.SetActive(false);
            Add("ui_ico_worker", "Работники", () => UIRoot.OpenExclusive(UIRoot.Workers));
            Add("ui_ico_land", "Земля", () =>
            {
                UIRoot.CloseAllModals();
                UIRoot.Toast("Нажмите на участок с табличкой, чтобы купить");
            });
            var daily = Add("ui_ico_daily", "Награда", () => UIRoot.OpenExclusive(UIRoot.Daily));
            _dailyBadgeText = UIFactory.Badge(daily.rt, out _dailyBadge, 48f);
            _dailyBadgeText.text = "!";
            _dailyBadge.rectTransform.anchoredPosition = new Vector2(-24f, -14f);
            _dailyBadge.gameObject.SetActive(false);
            Add("ui_ico_settings", "Настройки", () => UIRoot.OpenExclusive(UIRoot.Settings));

            // ---- floating action button: build shop
            _fabRoot = UIFactory.Rect("BuildFab", parent);
            UIFactory.Place(_fabRoot, new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(-Margin - 8f, Margin * 3f),
                new Vector2(FabSize, FabSize + 24f));
            _fabGroup = _fabRoot.gameObject.AddComponent<CanvasGroup>();
            var fab = UIFactory.RoundBtn(_fabRoot, "icon_build", FabSize, UIColors.FabRim, () => UIRoot.OpenExclusive(UIRoot.Shop),
                "Строить", 26);
            UIFactory.Place(fab.rt, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), Vector2.zero, new Vector2(FabSize, FabSize));
            var pulse = fab.icon.gameObject.AddComponent<UIPulse>();
            pulse.amount = 0.04f;
            pulse.speed = 2.4f;
        }

        /// <summary>Toolbar entry: transparent hit area, white line icon, small white caption.</summary>
        UIButton Add(string icon, string caption, System.Action onClick)
        {
            var b = new UIButton();
            b.rt = UIFactory.Rect("Tool_" + caption, _rt);
            b.rt.sizeDelta = new Vector2(ItemW, ItemH);
            b.bgSprite = null;
            b.bg = b.rt.gameObject.AddComponent<Image>();
            b.bg.color = new Color(1f, 1f, 1f, 0f); // invisible, still a raycast target
            b.bg.raycastTarget = true;
            b.button = b.rt.gameObject.AddComponent<Button>();
            b.button.transition = Selectable.Transition.None;
            b.button.targetGraphic = b.bg;
            b.button.navigation = new Navigation { mode = Navigation.Mode.None };
            b.button.onClick.AddListener(() => onClick());
            b.rt.gameObject.AddComponent<PressScale>();

            b.icon = UIFactory.Img(b.rt, icon, null, "Icon");
            b.icon.preserveAspect = true;
            UIFactory.Place(b.icon.rectTransform, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -10f),
                new Vector2(60f, 60f));
            b.label = UIFactory.FitTxt(b.rt, caption, 22, TS.Light, TextAnchor.MiddleCenter, true, 14);
            UIFactory.Place(b.label.rectTransform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 8f),
                new Vector2(ItemW - 4f, 30f));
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
            if (_fabGroup != null)
            {
                _fabGroup.blocksRaycasts = on;
                _fabGroup.interactable = on;
                UIAnim.Fade(_fabGroup, _fabGroup.alpha, on ? 1f : 0f, 0.18f);
            }
        }

        void OnDestroy()
        {
            if (_fabRoot != null) Destroy(_fabRoot.gameObject);
        }

        void Update()
        {
            if (gm == null) return;
            _poll -= Time.unscaledDeltaTime;
            if (!_dirty && _poll > 0f) return;
            _dirty = false;
            _poll = 0.4f;

            bool daily = !DailyRewardPopup.IsNull(gm.Daily) && gm.Daily.claimableToday;
            if (daily != _lastDaily)
            {
                _lastDaily = daily;
                _dailyBadge.gameObject.SetActive(daily);
                if (daily) UIAnim.PopIn(_dailyBadge.transform, 0.4f, 0.3f);
            }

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
