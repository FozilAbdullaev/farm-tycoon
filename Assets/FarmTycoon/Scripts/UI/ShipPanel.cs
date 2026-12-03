using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>
    /// Ship at the dock (SPEC_V2 §1): 3 crate cards (item, have/need, reward, "Загрузить"), departure timer,
    /// all-crates bonus hint and "Отправить". While the ship is away: arrival countdown.
    /// Opened by tapping the dock (OnBuildingTapped with defId "dock").
    /// </summary>
    public class ShipPanel : UIModal
    {
        Text _timer, _bonus;
        Image _timerIcon;
        RectTransform _cratesRow, _awayRoot;
        Text _awayText;
        UIButton _send;
        string _sig;

        class CrateUI
        {
            public int index;
            public Image bg;
            public Text have, reward;
            public UIButton fill;
            public GameObject done;
            public string itemId;
            public int amount;
        }

        readonly List<CrateUI> _crates = new List<CrateUI>();

        public static ShipPanel Build()
        {
            var p = Create<ShipPanel>("ShipPanel", "Корабль", 1240f, 0f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            // timer pill
            var head = UIFactory.Img(Window, "ui_tab", new Color(0.97f, 0.94f, 0.88f, 1f), "Timer");
            UIFactory.LE(head, -1, 64);
            var hrow = UIFactory.Row(head.transform, 12f, TextAnchor.MiddleCenter, "Row");
            UIFactory.Stretch(hrow, 16, 16, 4, 6);
            _timerIcon = UIFactory.Icon(hrow, "icon_clock", 44f);
            _timer = UIFactory.Txt(hrow, "", 32, TS.Dark, TextAnchor.MiddleLeft, true);
            _timer.horizontalOverflow = HorizontalWrapMode.Overflow;

            _cratesRow = UIFactory.Row(Window, 16f, TextAnchor.UpperCenter, "Crates");
            var hl = _cratesRow.GetComponent<HorizontalLayoutGroup>();
            hl.childForceExpandWidth = true;
            UIFactory.LE(_cratesRow, -1, 400);

            _awayRoot = UIFactory.Column(Window, 16f, TextAnchor.MiddleCenter, "Away");
            var shipIcon = UIFactory.Icon(_awayRoot, "icon_ship", 180f);
            shipIcon.gameObject.AddComponent<UIPulse>().amount = 0.03f;
            _awayText = UIFactory.Txt(_awayRoot, "", 34, TS.Dark, TextAnchor.MiddleCenter, true);
            UIFactory.LE(_awayText, -1, 90);

            _bonus = UIFactory.Txt(Window, "", 28, TS.Muted, TextAnchor.MiddleCenter, true);
            UIFactory.LE(_bonus, -1, 40);

            _send = UIFactory.Btn(Window, UIFactory.BtnBlue, "Отправить", "icon_ship", OnSend, 38, 56f);
            UIFactory.LE(_send.bg, -1, 112);
        }

        public void ShowShip()
        {
            if (gm == null) return;
            if (gm.Ship == null)
            {
                UIRoot.Toast("Причал откроется на 5 уровне");
                return;
            }
            _sig = null;
            UIRoot.OpenExclusive(this);
        }

        string Signature(ShipState s)
        {
            if (s == null) return "none";
            if (!s.docked || s.crates == null) return "away";
            var sb = new System.Text.StringBuilder("dock");
            for (int i = 0; i < s.crates.Count; i++)
            {
                var c = s.crates[i];
                sb.Append('|').Append(!DailyRewardPopup.IsNull(c) ? c.itemId + ":" + c.amount + ":" + c.filled : "-");
            }
            return sb.ToString();
        }

        protected override void Refresh()
        {
            var s = gm.Ship;
            if (s == null)
            {
                Close();
                return;
            }
            string sig = Signature(s);
            if (sig != _sig)
            {
                _sig = sig;
                Rebuild(s);
            }
            UpdateCrates(s);
        }

        void Rebuild(ShipState s)
        {
            UIFactory.ClearChildren(_cratesRow);
            _crates.Clear();
            bool docked = s.docked && s.crates != null;
            _cratesRow.gameObject.SetActive(docked);
            _awayRoot.gameObject.SetActive(!docked);
            _send.SetActive(docked);
            _bonus.gameObject.SetActive(docked);
            if (!docked) return;

            int filled = 0, totalCoins = 0;
            for (int i = 0; i < s.crates.Count; i++)
            {
                var c = s.crates[i];
                if (DailyRewardPopup.IsNull(c)) continue;
                _crates.Add(BuildCrate(i, c));
                if (c.filled) filled++;
                totalCoins += c.rewardCoins;
            }
            bool all = filled >= s.crates.Count;
            _bonus.text = all
                ? "Все ящики загружены! Бонус получен"
                : "Загрузите все ящики — бонус +" + UIUtil.Num(totalCoins / 2) + " монет";
            _bonus.color = all ? UIColors.Good : UIColors.TextMuted;
            _send.SetLabel(all ? "Отправить" : "Отправить сейчас");
        }

        CrateUI BuildCrate(int index, ShipCrate c)
        {
            var ui = new CrateUI { index = index, itemId = c.itemId, amount = c.amount };
            ui.bg = UIFactory.Img(_cratesRow, "ui_slot", null, "Crate" + index);
            UIFactory.VL(ui.bg, 8f, UIFactory.Pad(16, 16, 16, 16), TextAnchor.UpperCenter, true, true, true, false);
            UIFactory.LE(ui.bg, 300, 400, 1, -1, 200);

            var iconHolder = UIFactory.Rect("IconHolder", ui.bg.transform);
            UIFactory.LE(iconHolder, -1, 120);
            var crate = UIFactory.Img(iconHolder, "ui_tab", new Color(0.97f, 0.94f, 0.88f, 1f), "Plate");
            UIFactory.Stretch(crate.rectTransform, 24, 24, 0, 0);
            var icon = UIFactory.Img(iconHolder, UIUtil.ItemIcon(c.itemId), null, "Icon");
            icon.preserveAspect = true;
            UIFactory.Place(icon.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(100f, 100f));

            var name = UIFactory.FitTxt(ui.bg.transform, UIUtil.ItemName(c.itemId), 30, TS.Dark, TextAnchor.MiddleCenter, true, 18);
            UIFactory.LE(name, -1, 38);
            ui.have = UIFactory.Txt(ui.bg.transform, "0/" + c.amount, 34, TS.Dark, TextAnchor.MiddleCenter, true);
            UIFactory.LE(ui.have, -1, 40);

            var rew = UIFactory.Row(ui.bg.transform, 12f, TextAnchor.MiddleCenter, "Reward");
            UIFactory.LE(rew, -1, 44);
            RectTransform r1, r2;
            UIFactory.IconText(rew, "icon_coin", "+" + UIUtil.Num(c.rewardCoins), 28, 36f, TS.Dark, out r1, 4f);
            UIFactory.IconText(rew, "icon_xp", "+" + c.rewardXp, 28, 36f, TS.Dark, out r2, 4f);

            UIFactory.Spacer(ui.bg.transform, 0, 0, -1, 1);
            int idx = index;
            ui.fill = UIFactory.Btn(ui.bg.transform, UIFactory.BtnGreen, "Загрузить", null, () => OnFill(idx), 30);
            UIFactory.LE(ui.fill.bg, -1, 88);

            // "done" overlay: green check over the crate
            var done = UIFactory.Img(ui.bg.transform, "ui_slot", new Color(0.86f, 0.96f, 0.84f, 0.9f), "Done");
            UIFactory.IgnoreLayout(done);
            UIFactory.Stretch(done.rectTransform);
            var check = UIFactory.Img(done.transform, "icon_check", null, "Check");
            check.preserveAspect = true;
            UIFactory.Place(check.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 20f), new Vector2(130f, 130f));
            var dt = UIFactory.Txt(done.transform, "Загружено", 32, TS.Dark, TextAnchor.MiddleCenter, true);
            dt.color = UIColors.Good;
            UIFactory.Place(dt.rectTransform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 40f), new Vector2(260f, 44f));
            ui.done = done.gameObject;
            ui.done.SetActive(c.filled);
            return ui;
        }

        void UpdateCrates(ShipState s)
        {
            if (s == null || !s.docked || s.crates == null) return;
            for (int i = 0; i < _crates.Count; i++)
            {
                var ui = _crates[i];
                if (ui.index >= s.crates.Count || DailyRewardPopup.IsNull(s.crates[ui.index])) continue;
                var c = s.crates[ui.index];
                int have = gm.GetItemCount(c.itemId);
                bool ok = have >= c.amount;
                ui.have.text = Mathf.Min(have, 9999) + "/" + c.amount;
                ui.have.color = c.filled ? UIColors.TextMuted : (ok ? UIColors.Good : UIColors.Bad);
                ui.fill.SetActive(!c.filled);
                ui.fill.Interactable = ok;
                if (ui.done.activeSelf != c.filled) ui.done.SetActive(c.filled);
            }
        }

        protected override void LiveUpdate()
        {
            var s = gm.Ship;
            if (s == null)
            {
                Close();
                return;
            }
            if (Signature(s) != _sig)
            {
                dirty = true;
                return;
            }
            if (s.docked)
            {
                _timer.text = "Отплывёт через " + UIUtil.Time(gm.ShipSecondsLeft);
            }
            else
            {
                string t = UIUtil.Time(gm.ShipArrivalSecondsLeft);
                _timer.text = "Прибудет через " + t;
                _awayText.text = "Корабль в пути.\nНовый груз прибудет через " + t;
            }
            if (Time.frameCount % 15 == 0) UpdateCrates(s);
        }

        void OnFill(int index)
        {
            if (gm == null) return;
            var s = gm.Ship;
            if (s == null || s.crates == null || index >= s.crates.Count) return;
            var c = s.crates[index];
            if (DailyRewardPopup.IsNull(c) || c.filled) return;
            if (gm.GetItemCount(c.itemId) < c.amount)
            {
                UIRoot.Toast("Не хватает: " + UIUtil.ItemName(c.itemId));
                if (index < _crates.Count) UIAnim.Punch(_crates[index].bg.transform, 0.06f, 0.2f);
                return;
            }
            if (gm.FillShipCrate(index))
            {
                CrateUI ui = null;
                for (int i = 0; i < _crates.Count; i++) if (_crates[i].index == index) ui = _crates[i];
                if (ui != null)
                {
                    ui.done.SetActive(true);
                    UIAnim.PopIn(ui.done.transform, 0.35f, 0.6f);
                    if (UIRoot.Flying != null) UIRoot.Flying.SpawnFromUI(ui.fill.rt, "coins", c.rewardCoins);
                }
                dirty = true;
            }
        }

        void OnSend()
        {
            if (gm == null || gm.Ship == null) return;
            var s = gm.Ship;
            bool all = true;
            if (s.crates != null)
                for (int i = 0; i < s.crates.Count; i++)
                    if (!DailyRewardPopup.IsNull(s.crates[i]) && !s.crates[i].filled) all = false;
            if (all)
            {
                gm.SendShipAway();
                Close();
                return;
            }
            UIRoot.Confirm.ShowConfirm("Отправить корабль?", "icon_ship",
                "Не все ящики загружены — бонус за полную загрузку не будет получен.",
                "Отправить", UIFactory.BtnBlue, () =>
                {
                    if (UIRoot.GM != null) UIRoot.GM.SendShipAway();
                    Close();
                });
        }
    }
}
