using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>
    /// Compact white "timer card" at the top-right (reference style "×2 / 02:41"). Idle: "×2" + coin price, tap opens a
    /// confirm dialog → gm.ActivateBoost(). Active: orange "×2", countdown and a draining bar.
    /// </summary>
    public class BoostCard : MonoBehaviour
    {
        const float BoostDuration = 180f; // SPEC_V2 §3: lasts 3 min (used only for the bar)
        static readonly Color BoostOrange = new Color32(0xff, 0x8a, 0x1e, 0xff);

        RectTransform _rt, _card;
        CanvasGroup _group;
        Image _bg, _icon;
        Text _mult, _sub;
        Image _coin;
        UIBar _bar;
        UIPulse _pulse;
        bool _dirty = true, _suppressed, _visible = true, _lastActive;
        int _lastSec = -1, _lastCost = -1;
        float _poll;

        GameManager gm => UIRoot.GM;

        public static BoostCard Create(RectTransform parent)
        {
            var rt = UIFactory.Rect("BoostCard", parent);
            rt.anchorMin = rt.anchorMax = new Vector2(1f, 1f);
            rt.pivot = new Vector2(1f, 1f);
            rt.anchoredPosition = new Vector2(-16f, -HUD.Height - 8f);
            rt.sizeDelta = new Vector2(200f, 112f);
            var c = rt.gameObject.AddComponent<BoostCard>();
            c._rt = rt;
            c.BuildUI();
            return c;
        }

        void BuildUI()
        {
            _group = gameObject.AddComponent<CanvasGroup>();
            _bg = UIFactory.Img(_rt, "ui_slot", null, "Card");
            _card = _bg.rectTransform;
            UIFactory.Stretch(_card);
            _bg.raycastTarget = true;
            var btn = _card.gameObject.AddComponent<Button>();
            btn.transition = Selectable.Transition.None;
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            btn.targetGraphic = _bg;
            btn.onClick.AddListener(OnTap);
            _card.gameObject.AddComponent<PressScale>();
            _pulse = _card.gameObject.AddComponent<UIPulse>();
            _pulse.amount = 0.025f;
            _pulse.speed = 4f;
            _pulse.enabled = false;

            _icon = UIFactory.Img(_card, "icon_boost", null, "Icon");
            _icon.preserveAspect = true;
            UIFactory.Place(_icon.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(12f, 4f), new Vector2(64f, 64f));

            _mult = UIFactory.Txt(_card, "×2", 40, TS.Dark, TextAnchor.MiddleLeft, true);
            _mult.horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.Place(_mult.rectTransform, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(84f, -12f), new Vector2(104f, 44f));

            // second line: coin + price (idle) or countdown (active)
            _coin = UIFactory.Img(_card, "icon_coin", null, "Coin");
            _coin.preserveAspect = true;
            UIFactory.Place(_coin.rectTransform, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(84f, 24f), new Vector2(30f, 30f));
            _sub = UIFactory.FitTxt(_card, "0", 26, TS.Muted, TextAnchor.MiddleLeft, true, 16);
            UIFactory.Place(_sub.rectTransform, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(116f, 20f), new Vector2(76f, 38f));

            _bar = UIFactory.Bar(_card, BoostOrange, 12f, false);
            var brt = (RectTransform)_bar.transform;
            brt.anchorMin = new Vector2(0f, 0f);
            brt.anchorMax = new Vector2(1f, 0f);
            brt.pivot = new Vector2(0.5f, 0f);
            brt.offsetMin = new Vector2(16f, 12f);
            brt.offsetMax = new Vector2(-16f, 24f);
            _bar.minFillWidth = 8f;
            _bar.gameObject.SetActive(false);
        }

        public void MarkDirty() { _dirty = true; }

        public void SetSuppressed(bool s)
        {
            _suppressed = s;
            _dirty = true;
        }

        void OnTap()
        {
            if (gm == null) return;
            if (gm.BoostActive)
            {
                UIRoot.Toast("Ускорение активно ещё " + UIUtil.Time(gm.BoostSecondsLeft));
                UIAnim.Punch(_card, 0.08f, 0.2f);
                return;
            }
            int cost = gm.BoostCost;
            UIRoot.Confirm.Show("Ускорение ×2", "icon_boost",
                "Урожай растёт и здания производят в 2 раза быстрее в течение 3 минут.",
                "Ускорить", UIFactory.BtnYellow, () =>
                {
                    var g = UIRoot.GM;
                    if (g == null) return true;
                    if (g.Coins < g.BoostCost)
                    {
                        UIRoot.Toast("Не хватает монет");
                        return false;
                    }
                    bool ok = g.ActivateBoost();
                    if (ok) { _dirty = true; UIAnim.PopIn(_card, 0.35f, 0.7f); }
                    return ok;
                }, cost);
        }

        void Update()
        {
            if (gm == null) return;
            bool show = !_suppressed;
            if (show != _visible)
            {
                _visible = show;
                _group.blocksRaycasts = show;
                UIAnim.Fade(_group, _group.alpha, show ? 1f : 0f, 0.18f);
            }

            bool active = gm.BoostActive;
            if (active)
            {
                float left = gm.BoostSecondsLeft;
                int sec = Mathf.CeilToInt(left);
                if (sec != _lastSec || active != _lastActive)
                {
                    _lastSec = sec;
                    _sub.text = Clock(left);
                }
                _bar.Set(left / BoostDuration);
            }
            _poll -= Time.unscaledDeltaTime;
            if (!_dirty && _poll > 0f && active == _lastActive) return;
            _dirty = false;
            _poll = 0.3f;

            if (active != _lastActive || _lastCost < 0)
            {
                _lastActive = active;
                _mult.color = active ? BoostOrange : UIColors.TextDark;
                _sub.color = active ? UIColors.TextDark : UIColors.TextMuted;
                _coin.gameObject.SetActive(!active);
                _bar.gameObject.SetActive(active);
                _pulse.enabled = active;
                if (!active) _card.localScale = Vector3.one;
                // active: timer takes the whole second line; idle: coin + price
                var srt = _sub.rectTransform;
                srt.anchoredPosition = active ? new Vector2(84f, 26f) : new Vector2(116f, 20f);
                srt.sizeDelta = active ? new Vector2(104f, 38f) : new Vector2(76f, 38f);
                _lastSec = -1;
                _lastCost = -1;
            }
            if (!active)
            {
                int cost = gm.BoostCost;
                if (cost != _lastCost)
                {
                    _lastCost = cost;
                    _sub.text = UIUtil.Num(cost);
                }
                _sub.color = gm.Coins >= cost ? UIColors.TextMuted : UIColors.Bad;
            }
            else _lastCost = 0;
        }

        /// <summary>"02:41" (reference style, always mm:ss).</summary>
        static string Clock(float seconds)
        {
            int s = Mathf.Max(0, Mathf.CeilToInt(seconds));
            return (s / 60).ToString("00") + ":" + (s % 60).ToString("00");
        }
    }
}
