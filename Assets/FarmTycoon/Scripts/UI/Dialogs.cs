using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    public struct IconLine
    {
        public string icon;
        public string text;
        public IconLine(string icon, string text)
        {
            this.icon = icon;
            this.text = text;
        }
    }

    /// <summary>Generic confirm dialog (also used for plot purchase and obstacle clearing).</summary>
    public class ConfirmDialog : UIModal
    {
        RectTransform _content;
        RectTransform _buttons;
        Func<bool> _onConfirm;
        long _cost = -1;
        Text _costText;
        UIButton _confirmBtn;
        // QA fix: what the dialog is about, so it closes itself when that goes away (obstacle cleared, plot bought,
        // progress reset) instead of leaving a dead "Расчистить"/"Купить" button on screen.
        ObstacleState _obstacle;
        int _plot = -1;

        public static ConfirmDialog Build()
        {
            var d = Create<ConfirmDialog>("ConfirmDialog", "Подтверждение", 820f, 0f);
            d._content = UIFactory.Column(d.Window, 16f, TextAnchor.UpperCenter, "Content");
            d._buttons = UIFactory.Row(d.Window, 24f, TextAnchor.MiddleCenter, "Buttons");
            return d;
        }

        /// <summary>
        /// Shows the dialog. onConfirm returns true to close the dialog (false keeps it open, e.g. not enough coins).
        /// cost &gt;= 0 shows a big coin price. confirmLabel null → single "Понятно" button.
        /// </summary>
        public void Show(string title, string icon, string message, string confirmLabel, string confirmSprite,
            Func<bool> onConfirm, long cost = -1, IList<IconLine> rewards = null)
        {
            SetTitle(title);
            UIFactory.ClearChildren(_content);
            UIFactory.ClearChildren(_buttons);
            _onConfirm = onConfirm;
            _obstacle = null;
            _plot = -1;
            _cost = cost;
            _costText = null;
            _confirmBtn = null;

            if (!string.IsNullOrEmpty(icon))
            {
                var holder = UIFactory.Rect("IconHolder", _content);
                UIFactory.LE(holder, -1, 210);
                var glow = UIFactory.Img(holder, null, new Color(1f, 0.92f, 0.55f, 0.55f), "Glow");
                glow.sprite = SpriteLibrary.Circle;
                UIFactory.Place(glow.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(230f, 230f));
                var ic = UIFactory.Img(holder, icon, null, "Icon");
                ic.preserveAspect = true;
                UIFactory.Place(ic.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(190f, 190f));
                UIAnim.PopIn(ic.transform, 0.45f, 0.4f, 0.05f);
            }

            if (!string.IsNullOrEmpty(message))
            {
                var t = UIFactory.Txt(_content, message, 36, TS.Dark, TextAnchor.MiddleCenter);
                UIFactory.LE(t, -1, -1);
            }

            if (rewards != null && rewards.Count > 0)
            {
                var row = UIFactory.Row(_content, 26f, TextAnchor.MiddleCenter, "Rewards");
                UIFactory.Txt(row, "Награда:", 32, TS.Muted, TextAnchor.MiddleRight, true).horizontalOverflow = HorizontalWrapMode.Overflow;
                for (int i = 0; i < rewards.Count; i++)
                {
                    RectTransform r;
                    UIFactory.IconText(row, rewards[i].icon, rewards[i].text, 34, 50f, TS.Dark, out r, 4f);
                }
            }

            if (cost >= 0)
            {
                var costBg = UIFactory.Img(_content, "ui_slot", null, "Cost");
                UIFactory.HL(costBg, 12f, UIFactory.Pad(30, 30, 12, 14), TextAnchor.MiddleCenter, true, true, false, false);
                UIFactory.LE(costBg, -1, 100);
                UIFactory.Icon(costBg.transform, "icon_coin", 70f);
                _costText = UIFactory.Txt(costBg.transform, UIUtil.Num(cost), 52, TS.Dark, TextAnchor.MiddleLeft, true);
                _costText.horizontalOverflow = HorizontalWrapMode.Overflow;
            }

            if (string.IsNullOrEmpty(confirmLabel))
            {
                var ok = UIFactory.Btn(_buttons, UIFactory.BtnYellow, "Понятно", null, Close, 40);
                UIFactory.LE(ok.bg, 340, 112);
            }
            else
            {
                var cancel = UIFactory.Btn(_buttons, UIFactory.BtnGray, "Отмена", null, Close, 38);
                UIFactory.LE(cancel.bg, 280, 112);
                _confirmBtn = UIFactory.Btn(_buttons, confirmSprite ?? UIFactory.BtnGreen, confirmLabel, "icon_check", OnConfirm, 38, 54f);
                UIFactory.LE(_confirmBtn.bg, 340, 112);
            }

            Open();
        }

        public void ShowConfirm(string title, string icon, string message, string confirmLabel, string confirmSprite, Action onConfirm)
        {
            Show(title, icon, message, confirmLabel, confirmSprite, () =>
            {
                if (onConfirm != null) onConfirm();
                return true;
            });
        }

        void OnConfirm()
        {
            if (_onConfirm == null)
            {
                Close();
                return;
            }
            Func<bool> cb = _onConfirm;
            bool close;
            try { close = cb(); }
            catch (Exception e)
            {
                Debug.LogException(e);
                close = true;
            }
            if (close) Close();
            else if (_confirmBtn != null) UIAnim.Punch(_confirmBtn.rt, 0.1f, 0.2f);
        }

        protected override void LiveUpdate()
        {
            if (gm != null && ((_obstacle != null && !gm.IsLive(_obstacle)) || (_plot >= 0 && gm.IsPlotOwned(_plot))))
            {
                Close();
                return;
            }
            if (_costText != null && _cost >= 0 && gm != null)
                _costText.color = gm.Coins >= _cost ? UIColors.TextDark : UIColors.Bad;
        }

        // ------------------------------------------------------------------ game dialogs

        public void ShowPlot(int plot)
        {
            if (gm == null || gm.IsPlotOwned(plot)) return;
            if (!gm.CanBuyPlot(plot))
            {
                Show("Купить участок?", "icon_land", "Сначала купите соседний участок", null, null, null);
                return;
            }
            int price = gm.NextPlotPrice;
            Show("Купить участок?", "icon_land", "Новая земля для полей и построек.\nНа ней будут деревья и камни, которые можно расчистить.",
                "Купить", UIFactory.BtnGreen, () => gm.BuyPlot(plot), price);
            _plot = plot;
        }

        public void ShowObstacle(ObstacleState o)
        {
            if (gm == null || o == null) return;
            string sprite, name;
            int wood, xp;
            switch (o.kind)
            {
                case "rock":
                    sprite = "obj_rock"; name = "Камень"; wood = 0; xp = 5;
                    break;
                case "bush":
                    sprite = "obj_bush"; name = "Куст"; wood = 1; xp = 2;
                    break;
                default:
                    sprite = o.variant % 2 == 1 ? "obj_tree_2" : "obj_tree_1"; name = "Дерево"; wood = 2; xp = 3;
                    break;
            }
            // QA: take rewards from Database when available (the switch above is only a fallback copy of SPEC §1).
            var od = Database.GetObstacle(o.kind);
            if (od != null) { wood = od.wood; xp = od.xp; name = od.name; }
            var rewards = new List<IconLine>();
            if (wood > 0) rewards.Add(new IconLine("icon_wood", "+" + wood));
            rewards.Add(new IconLine("icon_xp", "+" + xp));
            int cost = gm.GetClearCost(o);
            Show("Расчистить?", sprite, name + " мешает строительству. Убрать?", "Расчистить", UIFactory.BtnGreen,
                () => gm.ClearObstacle(o), cost, rewards);
            _obstacle = o;
        }
    }

    /// <summary>Level-up celebration with spinning rays and a star burst.</summary>
    public class LevelUpPopup : UIModal
    {
        RectTransform _burst;
        Image _star;
        Text _levelText, _rewardText;
        RectTransform _unlockRow;
        Text _unlockTitle;
        readonly List<Image> _sparkles = new List<Image>();

        public static LevelUpPopup Build()
        {
            var p = Create<LevelUpPopup>("LevelUpPopup", "Новый уровень!", 820f, 0f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            _burst = UIFactory.Rect("Burst", Window);
            UIFactory.LE(_burst, -1, 330);

            // rays
            var rays = UIFactory.Rect("Rays", _burst);
            UIFactory.Place(rays, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(10f, 10f));
            rays.gameObject.AddComponent<UISpin>().speed = 22f;
            for (int i = 0; i < 12; i++)
            {
                var ray = UIFactory.Img(rays, null, new Color(1f, 0.85f, 0.3f, i % 2 == 0 ? 0.35f : 0.2f), "Ray");
                var rrt = ray.rectTransform;
                rrt.anchorMin = rrt.anchorMax = new Vector2(0.5f, 0.5f);
                rrt.pivot = new Vector2(0.5f, 0f);
                rrt.sizeDelta = new Vector2(i % 2 == 0 ? 46f : 30f, 230f);
                rrt.anchoredPosition = Vector2.zero;
                rrt.localRotation = Quaternion.Euler(0f, 0f, i * 30f);
            }
            var glow = UIFactory.Img(_burst, null, new Color(1f, 0.95f, 0.6f, 0.8f), "Glow");
            glow.sprite = SpriteLibrary.Circle;
            UIFactory.Place(glow.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(250f, 250f));

            for (int i = 0; i < 14; i++)
            {
                var sp = UIFactory.Img(_burst, "fx_sparkle", null, "Sparkle");
                sp.preserveAspect = true;
                UIFactory.Place(sp.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(56f, 56f));
                _sparkles.Add(sp);
            }

            _star = UIFactory.Img(_burst, "icon_xp", null, "Star");
            _star.preserveAspect = true;
            UIFactory.Place(_star.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(270f, 270f));
            _levelText = UIFactory.Txt(_star.transform, "2", 110, TS.Title, TextAnchor.MiddleCenter, true);
            _levelText.horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.Stretch(_levelText.rectTransform, 0, 0, 14, 0);

            var title = UIFactory.Txt(Window, "Поздравляем!", 46, TS.Dark, TextAnchor.MiddleCenter, true);
            UIFactory.LE(title, -1, -1);

            var rew = UIFactory.Row(Window, 10f, TextAnchor.MiddleCenter, "Reward");
            UIFactory.Txt(rew, "Бонус:", 36, TS.Muted, TextAnchor.MiddleRight, true).horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.Icon(rew, "icon_coin", 60f);
            _rewardText = UIFactory.Txt(rew, "+0", 44, TS.Dark, TextAnchor.MiddleLeft, true);
            _rewardText.horizontalOverflow = HorizontalWrapMode.Overflow;

            _unlockTitle = UIFactory.Txt(Window, "Открыто:", 32, TS.Muted, TextAnchor.MiddleCenter, true);
            _unlockRow = UIFactory.Row(Window, 14f, TextAnchor.MiddleCenter, "Unlocks");

            var ok = UIFactory.Btn(Window, UIFactory.BtnGreen, "Отлично!", "icon_check", Close, 42, 60f);
            UIFactory.LE(ok.bg, -1, 120);
        }

        public void Show(int level)
        {
            _levelText.text = level.ToString();
            _rewardText.text = "+" + UIUtil.Num(50L * level);

            UIFactory.ClearChildren(_unlockRow);
            int n = 0;
            var crops = Database.Crops;
            if (crops != null)
            {
                for (int i = 0; i < crops.Count; i++)
                {
                    if (crops[i] != null && crops[i].unlockLevel == level && n < 5)
                    {
                        Unlock(UIUtil.CropIcon(crops[i]), crops[i].name);
                        n++;
                    }
                }
            }
            var blds = Database.Buildings;
            if (blds != null)
            {
                for (int i = 0; i < blds.Count; i++)
                {
                    var d = blds[i];
                    if (d != null && d.inShop && d.unlockLevel == level && n < 5)
                    {
                        Unlock(d.sprite, d.name);
                        n++;
                    }
                }
            }
            _unlockTitle.gameObject.SetActive(n > 0);
            _unlockRow.gameObject.SetActive(n > 0);

            Open();
            PlayBurst();
        }

        void Unlock(string sprite, string name)
        {
            var col = UIFactory.Column(_unlockRow, 2f, TextAnchor.MiddleCenter, "Unlock");
            UIFactory.LE(col, 140, -1);
            var slot = UIFactory.Img(col, "ui_slot", null, "Slot");
            UIFactory.LE(slot, 120, 120);
            var ic = UIFactory.Img(slot.transform, sprite, null, "Icon");
            ic.preserveAspect = true;
            UIFactory.Stretch(ic.rectTransform, 10, 10, 10, 10);
            var t = UIFactory.FitTxt(col, name, 24, TS.Dark, TextAnchor.MiddleCenter, true, 16);
            UIFactory.LE(t, 140, 52);
        }

        void PlayBurst()
        {
            UIAnim.Scale(_star.transform, Vector3.zero, Vector3.one, 0.6f, Ease.OutElastic, null, 0.1f);
            _star.transform.localScale = Vector3.zero;
            for (int i = 0; i < _sparkles.Count; i++)
            {
                var sp = _sparkles[i];
                var rt = sp.rectTransform;
                float ang = (i / (float)_sparkles.Count) * Mathf.PI * 2f + UnityEngine.Random.Range(-0.2f, 0.2f);
                float dist = UnityEngine.Random.Range(170f, 300f);
                Vector2 to = new Vector2(Mathf.Cos(ang), Mathf.Sin(ang)) * dist;
                float delay = 0.12f + UnityEngine.Random.Range(0f, 0.12f);
                float size = UnityEngine.Random.Range(0.6f, 1.2f);
                rt.anchoredPosition = Vector2.zero;
                rt.localScale = Vector3.zero;
                var g = sp;
                UIAnim.Run(rt, UIAnim.ChCustom, 0.9f, Ease.OutCubic, k =>
                {
                    if (rt == null) return;
                    rt.anchoredPosition = Vector2.LerpUnclamped(Vector2.zero, to, k);
                    float s = Mathf.Sin(Mathf.Clamp01(k) * Mathf.PI) * size;
                    rt.localScale = new Vector3(s, s, 1f);
                    rt.localRotation = Quaternion.Euler(0f, 0f, k * 180f);
                    var c = g.color;
                    c.a = 1f - k * 0.4f;
                    g.color = c;
                }, null, delay);
            }
        }
    }
}
