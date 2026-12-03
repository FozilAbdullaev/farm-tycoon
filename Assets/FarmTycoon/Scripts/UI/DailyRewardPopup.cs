using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>
    /// Daily reward (SPEC_V2 §4): 7-day calendar (4 + 3 cells, day 7 wide), today's cell highlighted, claimed days
    /// ticked, "Забрать" → gm.ClaimDaily(). Auto-shown once per session by UIController when Daily.claimableToday.
    ///
    /// Reading of DailyRewardInfo.streakDay (1..7): the day that is (or was) claimed today — while claimableToday,
    /// days &lt; streakDay are already collected; after claiming, days &lt;= streakDay are collected.
    /// </summary>
    public class DailyRewardPopup : UIModal
    {
        static readonly int[] DefaultCoins = { 100, 150, 200, 300, 400, 500, 1000 };
        const int Day7Wood = 10;

        RectTransform _row1, _row2;
        Text _hint;
        UIButton _claim;
        string _sig;

        class Cell
        {
            public Image bg;
            public GameObject check;
            public Text day;
        }

        readonly List<Cell> _cells = new List<Cell>();

        public static DailyRewardPopup Build()
        {
            var p = Create<DailyRewardPopup>("DailyRewardPopup", "Ежедневная награда", 960f, 0f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            var sub = UIFactory.Txt(Window, "Заходите каждый день — награда растёт!", 30, TS.Muted, TextAnchor.MiddleCenter, true);
            UIFactory.LE(sub, -1, 44);
            _row1 = UIFactory.Row(Window, 16f, TextAnchor.MiddleCenter, "Week1");
            _row1.GetComponent<HorizontalLayoutGroup>().childForceExpandWidth = true;
            UIFactory.LE(_row1, -1, 200);
            _row2 = UIFactory.Row(Window, 16f, TextAnchor.MiddleCenter, "Week2");
            _row2.GetComponent<HorizontalLayoutGroup>().childForceExpandWidth = true;
            UIFactory.LE(_row2, -1, 200);
            _hint = UIFactory.Txt(Window, "", 28, TS.Muted, TextAnchor.MiddleCenter, true);
            UIFactory.LE(_hint, -1, 40);
            _claim = UIFactory.Btn(Window, UIFactory.BtnGreen, "Забрать", "icon_coin", OnClaim, 40, 56f);
            UIFactory.LE(_claim.bg, -1, 116);
        }

        /// <summary>Null check that compiles whether CORE makes DailyRewardInfo a class or a struct.</summary>
        internal static bool IsNull(object o) { return o == null; }

        static int CoinsFor(DailyRewardInfo d, int day)
        {
            if (!IsNull(d) && d.coins != null && day - 1 < d.coins.Length && d.coins[day - 1] > 0) return d.coins[day - 1];
            return DefaultCoins[Mathf.Clamp(day - 1, 0, 6)];
        }

        void BuildCells(DailyRewardInfo d)
        {
            UIFactory.ClearChildren(_row1);
            UIFactory.ClearChildren(_row2);
            _cells.Clear();
            for (int day = 1; day <= 7; day++)
            {
                var parent = day <= 4 ? _row1 : _row2;
                var c = new Cell();
                c.bg = UIFactory.Img(parent, "ui_slot", null, "Day" + day);
                UIFactory.LE(c.bg, day == 7 ? 420 : 200, 200, day == 7 ? 2 : 1, -1, 120);
                c.day = UIFactory.Txt(c.bg.transform, "День " + day, 26, TS.Muted, TextAnchor.MiddleCenter, true);
                UIFactory.Place(c.day.rectTransform, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -12f), new Vector2(200f, 34f));
                var rew = UIFactory.Row(c.bg.transform, 12f, TextAnchor.MiddleCenter, "Reward");
                UIFactory.Place(rew, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -4f), new Vector2(380f, 80f));
                UIFactory.Icon(rew, "icon_coin", day == 7 ? 72f : 60f);
                if (day == 7)
                {
                    UIFactory.Icon(rew, "icon_wood", 64f);
                }
                var amount = UIFactory.Txt(c.bg.transform, day == 7 ? UIUtil.Num(CoinsFor(d, day)) + " + " + Day7Wood : UIUtil.Num(CoinsFor(d, day)),
                    30, TS.Dark, TextAnchor.MiddleCenter, true);
                amount.horizontalOverflow = HorizontalWrapMode.Overflow;
                UIFactory.Place(amount.rectTransform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 14f), new Vector2(200f, 38f));

                var check = UIFactory.Img(c.bg.transform, "ui_circle", UIColors.Good, "Done");
                UIFactory.Place(check.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-22f, -22f), new Vector2(52f, 52f));
                var tick = UIFactory.Img(check.transform, "icon_check", Color.white, "Tick");
                tick.preserveAspect = true;
                UIFactory.Stretch(tick.rectTransform, 10, 10, 10, 12);
                c.check = check.gameObject;
                _cells.Add(c);
            }
        }

        protected override void Refresh()
        {
            var d = gm.Daily;
            if (IsNull(d))
            {
                Close();
                return;
            }
            if (_cells.Count == 0) BuildCells(d);
            int today = Mathf.Clamp(d.streakDay, 1, 7);
            string sig = today + ":" + d.claimableToday;
            if (sig == _sig) return;
            _sig = sig;
            for (int i = 0; i < _cells.Count; i++)
            {
                int day = i + 1;
                var c = _cells[i];
                bool collected = d.claimableToday ? day < today : day <= today;
                bool isToday = day == today;
                c.check.SetActive(collected);
                c.bg.color = isToday && d.claimableToday ? UIColors.Highlight
                    : collected ? new Color(0.93f, 0.97f, 0.91f, 1f) : Color.white;
                c.day.text = isToday ? "Сегодня" : "День " + day;
                c.day.color = isToday && d.claimableToday ? UIColors.TextDark : UIColors.TextMuted;
                var pulse = c.bg.GetComponent<UIPulse>();
                if (isToday && d.claimableToday)
                {
                    if (pulse == null) { pulse = c.bg.gameObject.AddComponent<UIPulse>(); pulse.amount = 0.03f; pulse.speed = 4f; }
                    pulse.enabled = true;
                }
                else if (pulse != null)
                {
                    pulse.enabled = false;
                    c.bg.transform.localScale = Vector3.one;
                }
            }
            _claim.Interactable = d.claimableToday;
            _claim.SetLabel(d.claimableToday ? "Забрать +" + UIUtil.Num(CoinsFor(d, today)) : "Забрано");
            _hint.text = d.claimableToday
                ? "Пропуск дня сбрасывает серию"
                : "Следующая награда — завтра";
        }

        void OnClaim()
        {
            if (gm == null || IsNull(gm.Daily) || !gm.Daily.claimableToday) return;
            int day = Mathf.Clamp(gm.Daily.streakDay, 1, 7);
            int coins = CoinsFor(gm.Daily, day);
            if (!gm.ClaimDaily())
            {
                UIAnim.Punch(_claim.rt, 0.1f, 0.2f);
                return;
            }
            if (UIRoot.Flying != null)
            {
                UIRoot.Flying.SpawnFromUI(_claim.rt, "coins", coins);
                if (day == 7) UIRoot.Flying.SpawnFromUI(_claim.rt, "wood", Day7Wood);
            }
            if (day - 1 < _cells.Count) UIAnim.PopIn(_cells[day - 1].check.transform, 0.4f, 0.3f);
            _sig = null;
            dirty = true;
            UIAnim.Run(this, 9, 0.9f, Ease.Linear, null, () => { if (this != null && IsOpen) Close(); });
        }
    }
}
