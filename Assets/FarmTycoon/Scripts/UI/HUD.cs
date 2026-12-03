using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Top bar of dark translucent pills: level star + XP bar, coins (count-up), wood, storage used/cap.</summary>
    public class HUD : MonoBehaviour
    {
        public const float Height = 124f;

        Text _levelText, _coinsText, _woodText, _storageText;
        Image _coinIcon, _woodIcon, _storageIcon, _star, _storageBg;
        UIBar _xpBar;
        RectTransform _coinPill, _woodPill, _storagePill;

        double _shownCoins = -1;
        long _targetCoins;
        int _lastLevel = -1, _lastWood = -1, _lastUsed = -1, _lastCap = -1, _lastXp = -1, _lastXpNext = -1;
        bool _dirty = true;
        float _pollTimer;

        GameManager gm => UIRoot.GM;

        public static HUD Create(RectTransform parent)
        {
            var rt = UIFactory.Rect("HUD", parent);
            rt.anchorMin = new Vector2(0f, 1f);
            rt.anchorMax = new Vector2(1f, 1f);
            rt.pivot = new Vector2(0.5f, 1f);
            rt.sizeDelta = new Vector2(0f, Height);
            rt.anchoredPosition = Vector2.zero;
            var hud = rt.gameObject.AddComponent<HUD>();
            hud.BuildUI(rt);
            return hud;
        }

        void BuildUI(RectTransform rt)
        {
            UIFactory.HL(rt, 16f, UIFactory.Pad(16, 16, 16, 8), TextAnchor.MiddleLeft, true, true, false, true);

            // ---- level star + xp bar
            var lvl = UIFactory.Rect("Level", rt);
            UIFactory.LE(lvl, 340, -1, 0, -1, 260);
            var xpBg = UIFactory.Img(lvl, "ui_panel_dark", null, "XpBg");
            xpBg.rectTransform.anchorMin = new Vector2(0f, 0.5f);
            xpBg.rectTransform.anchorMax = new Vector2(1f, 0.5f);
            xpBg.rectTransform.pivot = new Vector2(0.5f, 0.5f);
            xpBg.rectTransform.offsetMin = new Vector2(48f, -32f);
            xpBg.rectTransform.offsetMax = new Vector2(0f, 32f);
            _xpBar = UIFactory.Bar(xpBg.transform, UIColors.BarXp, 32f, true, 22);
            var xbrt = (RectTransform)_xpBar.transform;
            xbrt.anchorMin = new Vector2(0f, 0.5f);
            xbrt.anchorMax = new Vector2(1f, 0.5f);
            xbrt.pivot = new Vector2(0.5f, 0.5f);
            xbrt.offsetMin = new Vector2(64f, -16f);
            xbrt.offsetMax = new Vector2(-16f, 16f);

            _star = UIFactory.Img(lvl, "icon_xp", null, "Star");
            _star.preserveAspect = true;
            UIFactory.Place(_star.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(-4f, 0f), new Vector2(108f, 108f));
            _levelText = UIFactory.Txt(_star.transform, "1", 40, TS.Title, TextAnchor.MiddleCenter, true);
            _levelText.horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.Stretch(_levelText.rectTransform, 0, 0, 6, 0);

            // flexible gap (pushes resources to the right in landscape)
            UIFactory.Spacer(rt, 0, 0, 1, -1);

            _coinPill = Pill(rt, "icon_coin", 270, 210, out _coinsText, out _coinIcon, out _);
            _woodPill = Pill(rt, "icon_wood", 180, 150, out _woodText, out _woodIcon, out _);
            _storagePill = Pill(rt, "icon_storage", 230, 190, out _storageText, out _storageIcon, out _storageBg);

            // storage pill opens the warehouse
            var btn = _storagePill.gameObject.AddComponent<Button>();
            btn.transition = Selectable.Transition.None;
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            btn.targetGraphic = _storageBg;
            _storageBg.raycastTarget = true;
            btn.onClick.AddListener(() => UIRoot.OpenExclusive(UIRoot.Warehouse));
            _storagePill.gameObject.AddComponent<PressScale>();
        }

        static RectTransform Pill(Transform parent, string icon, float prefW, float minW, out Text text, out Image iconImg, out Image bg)
        {
            var rt = UIFactory.Rect("Pill_" + icon, parent);
            UIFactory.LE(rt, prefW, -1, 0, -1, minW);
            bg = UIFactory.Img(rt, "ui_panel_dark", null, "Bg");
            var brt = bg.rectTransform;
            brt.anchorMin = new Vector2(0f, 0.5f);
            brt.anchorMax = new Vector2(1f, 0.5f);
            brt.pivot = new Vector2(0.5f, 0.5f);
            brt.offsetMin = new Vector2(36f, -32f);
            brt.offsetMax = new Vector2(0f, 32f);
            iconImg = UIFactory.Img(rt, icon, null, "Icon");
            iconImg.preserveAspect = true;
            UIFactory.Place(iconImg.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(0f, 0f), new Vector2(80f, 80f));
            text = UIFactory.FitTxt(bg.transform, "0", 38, TS.Light, TextAnchor.MiddleCenter, true, 22);
            UIFactory.Stretch(text.rectTransform, 48, 16, 4, 4);
            return rt;
        }

        public void MarkDirty() { _dirty = true; }

        /// <summary>Where flying icons for this id land: "coins", "wood", "xp", any other item → storage.</summary>
        public RectTransform TargetFor(string id)
        {
            Image img;
            if (id == "coins") img = _coinIcon;
            else if (id == "wood") img = _woodIcon;
            else if (id == "xp") img = _star;
            else img = _storageIcon;
            return img != null ? img.rectTransform : null;
        }

        /// <summary>Little punch on the pill a flying icon just reached.</summary>
        public void Bump(string id)
        {
            var t = TargetFor(id);
            if (t != null) UIAnim.Punch(t, 0.3f, 0.3f);
            _dirty = true;
        }

        void Update()
        {
            if (gm == null) return;
            _pollTimer -= Time.unscaledDeltaTime;
            if (_dirty || _pollTimer <= 0f)
            {
                _dirty = false;
                _pollTimer = 0.25f;
                Poll();
            }
            AnimateCoins();
        }

        void Poll()
        {
            // coins
            long coins = gm.Coins;
            if (_shownCoins < 0)
            {
                _shownCoins = coins;
                _targetCoins = coins;
                _coinsText.text = UIUtil.Num(coins);
            }
            if (coins > _targetCoins && _shownCoins >= 0 && _lastLevel >= 0)
            {
                UIAnim.Punch(_coinIcon.transform, 0.25f, 0.3f);
            }
            _targetCoins = coins;

            // level / xp
            int level = gm.Level, xp = gm.Xp, xpNext = gm.XpToNext;
            if (level != _lastLevel)
            {
                if (_lastLevel >= 0) UIAnim.Punch(_star.transform, 0.35f, 0.45f);
                _lastLevel = level;
                _levelText.text = level.ToString();
            }
            if (xp != _lastXp || xpNext != _lastXpNext)
            {
                _lastXp = xp;
                _lastXpNext = xpNext;
                bool max = level >= Database.MaxLevel || xpNext <= 0;
                _xpBar.Set(max ? 1f : (float)xp / Mathf.Max(1, xpNext));
                _xpBar.SetLabel(max ? "МАКС" : xp + "/" + xpNext);
            }

            // wood
            int wood = gm.GetItemCount("wood");
            if (wood != _lastWood)
            {
                if (_lastWood >= 0 && wood > _lastWood) UIAnim.Punch(_woodIcon.transform, 0.25f, 0.3f);
                _lastWood = wood;
                _woodText.text = UIUtil.Num(wood);
            }

            // storage
            int used = gm.StorageUsed, cap = gm.StorageCapacity;
            if (used != _lastUsed || cap != _lastCap)
            {
                if (_lastUsed >= 0 && used != _lastUsed) UIAnim.Punch(_storageIcon.transform, 0.2f, 0.25f);
                _lastUsed = used;
                _lastCap = cap;
                bool full = cap > 0 && used >= cap;
                _storageText.text = used + "/" + cap;
                _storageText.color = full ? UIColors.BadLight : Color.white;
                _storageBg.color = full ? new Color(1f, 0.45f, 0.4f, 1f) : Color.white;
            }
        }

        void AnimateCoins()
        {
            if (_shownCoins < 0) return;
            double diff = _targetCoins - _shownCoins;
            if (System.Math.Abs(diff) < 0.5)
            {
                if (_shownCoins != _targetCoins)
                {
                    _shownCoins = _targetCoins;
                    _coinsText.text = UIUtil.Num(_targetCoins);
                }
                return;
            }
            float dt = Time.unscaledDeltaTime;
            double step = diff * Mathf.Min(1f, dt * 7f);
            double minStep = System.Math.Max(1.0, System.Math.Abs(diff) * 0.02) * System.Math.Sign(diff);
            if (System.Math.Abs(step) < System.Math.Abs(minStep)) step = minStep;
            if (System.Math.Abs(step) > System.Math.Abs(diff)) step = diff;
            _shownCoins += step;
            _coinsText.text = UIUtil.Num((long)System.Math.Round(_shownCoins));
        }
    }
}
