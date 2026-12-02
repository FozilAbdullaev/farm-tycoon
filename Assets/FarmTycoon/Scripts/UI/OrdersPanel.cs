using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Orders board: up to 3 order cards (items have/need, rewards, Выполнить / Пропустить, cooldown timer).</summary>
    public class OrdersPanel : UIModal
    {
        RectTransform _content;
        ScrollRect _scroll;
        string _sig;

        class Line
        {
            public string itemId;
            public int need;
            public Text count;
        }

        class CardUI
        {
            public int slot;
            public bool cooling;
            public RectTransform rt;
            public readonly List<Line> lines = new List<Line>();
            public UIButton fulfill;
            public Text timer;
        }

        readonly List<CardUI> _cards = new List<CardUI>();

        public static OrdersPanel Build()
        {
            var p = Create<OrdersPanel>("OrdersPanel", "Заказы", 1240f, 1300f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            var hint = UIFactory.Txt(Window, "Выполняйте заказы — платят больше, чем при продаже!", 30, TS.Muted, TextAnchor.MiddleCenter);
            UIFactory.LE(hint, -1, -1);
            _content = UIFactory.Scroll(Window, out _scroll, 18f, UIFactory.Pad(4, 4, 6, 16));
            UIFactory.LE(_scroll, -1, 300, 1, 1);
        }

        protected override void OnOpen()
        {
            _sig = null;
            _scroll.verticalNormalizedPosition = 1f;
        }

        bool IsCooling(OrderState o)
        {
            return o == null || o.cooldownUntil > GameManager.Now || o.items == null || o.items.Count == 0;
        }

        string Signature()
        {
            var orders = gm.Orders;
            var sb = new StringBuilder();
            if (orders == null) return "";
            for (int i = 0; i < orders.Count; i++)
            {
                var o = orders[i];
                if (IsCooling(o))
                {
                    sb.Append("C|");
                    continue;
                }
                for (int k = 0; k < o.items.Count; k++) sb.Append(o.items[k].itemId).Append(o.items[k].amount).Append(',');
                sb.Append(o.rewardCoins).Append(':').Append(o.rewardXp).Append('|');
            }
            return sb.ToString();
        }

        protected override void Refresh()
        {
            string sig = Signature();
            if (sig == _sig) return;
            bool first = _sig == null;
            _sig = sig;
            UIFactory.ClearChildren(_content);
            _cards.Clear();
            var orders = gm.Orders;
            if (orders == null) return;
            for (int i = 0; i < orders.Count; i++)
            {
                var c = BuildCard(i, orders[i]);
                _cards.Add(c);
                if (first) UIAnim.PopIn(c.rt, 0.3f, 0.85f, 0.05f * i);
            }
        }

        CardUI BuildCard(int slot, OrderState o)
        {
            var c = new CardUI { slot = slot, cooling = IsCooling(o) };
            var bg = UIFactory.Img(_content, "ui_slot", null, "Order" + slot);
            c.rt = bg.rectTransform;
            UIFactory.LE(bg, -1, 250);

            if (c.cooling)
            {
                bg.color = new Color(0.88f, 0.84f, 0.78f, 1f);
                UIFactory.HL(bg, 18f, UIFactory.Pad(30), TextAnchor.MiddleCenter, true, true, false, false);
                var clock = UIFactory.Icon(bg.transform, "icon_clock", 90f);
                clock.gameObject.AddComponent<UIPulse>().amount = 0.06f;
                c.timer = UIFactory.Txt(bg.transform, "Новый заказ через 0:00", 38, TS.Muted, TextAnchor.MiddleLeft, true);
                c.timer.horizontalOverflow = HorizontalWrapMode.Overflow;
                return c;
            }

            UIFactory.HL(bg, 16f, UIFactory.Pad(22, 22, 18, 20), TextAnchor.MiddleLeft, true, true, false, false);

            // item chips
            var items = UIFactory.Row(bg.transform, 10f, TextAnchor.MiddleLeft, "Items");
            UIFactory.LE(items, 400, -1, 1, -1, 300);
            for (int k = 0; k < o.items.Count; k++)
            {
                var ia = o.items[k];
                var col = UIFactory.Column(items, 0f, TextAnchor.MiddleCenter, "Line");
                var slotImg = UIFactory.Img(col, "ui_slot", new Color(0.93f, 0.88f, 0.8f, 1f), "Slot");
                UIFactory.LE(slotImg, 112, 112);
                var ic = UIFactory.Img(slotImg.transform, UIUtil.ItemIcon(ia.itemId), null, "Icon");
                ic.preserveAspect = true;
                UIFactory.Stretch(ic.rectTransform, 12, 12, 12, 12);
                var t = UIFactory.Txt(col, "0/" + ia.amount, 32, TS.Dark, TextAnchor.MiddleCenter, true);
                t.horizontalOverflow = HorizontalWrapMode.Overflow;
                c.lines.Add(new Line { itemId = ia.itemId, need = ia.amount, count = t });
            }

            // rewards
            var rew = UIFactory.Column(bg.transform, 8f, TextAnchor.MiddleLeft, "Rewards");
            UIFactory.LE(rew, 170, -1);
            RectTransform r1, r2;
            UIFactory.IconText(rew, "icon_coin", "+" + UIUtil.Num(o.rewardCoins), 36, 52f, TS.Dark, out r1, 6f);
            UIFactory.IconText(rew, "icon_xp", "+" + o.rewardXp, 36, 52f, TS.Dark, out r2, 6f);

            // buttons
            var btns = UIFactory.Column(bg.transform, 10f, TextAnchor.MiddleCenter, "Buttons");
            UIFactory.LE(btns, 250, -1);
            int s = slot;
            c.fulfill = UIFactory.Btn(btns, UIFactory.BtnGreen, "Выполнить", null, () => OnFulfill(s), 34);
            UIFactory.LE(c.fulfill.bg, -1, 100);
            var skip = UIFactory.Btn(btns, UIFactory.BtnRed, "Пропустить", null, () => OnSkip(s), 26);
            UIFactory.LE(skip.bg, -1, 66);
            return c;
        }

        void OnFulfill(int slot)
        {
            if (gm == null) return;
            if (gm.FulfillOrder(slot))
            {
                for (int i = 0; i < _cards.Count; i++)
                    if (_cards[i].slot == slot) UIAnim.Punch(_cards[i].rt, 0.08f, 0.25f);
            }
            dirty = true;
        }

        void OnSkip(int slot)
        {
            if (gm == null) return;
            gm.SkipOrder(slot);
            dirty = true;
        }

        protected override void LiveUpdate()
        {
            // regenerate when a cooldown has elapsed even if no event arrived yet
            if (Time.frameCount % 20 == 0 && Signature() != _sig) dirty = true;

            var orders = gm.Orders;
            if (orders == null) return;
            for (int i = 0; i < _cards.Count; i++)
            {
                var c = _cards[i];
                if (c.slot >= orders.Count) continue;
                var o = orders[c.slot];
                if (c.cooling)
                {
                    float left = o != null ? (float)(o.cooldownUntil - GameManager.Now) : 0f;
                    c.timer.text = left > 0f ? "Новый заказ через " + UIUtil.Time(left) : "Новый заказ скоро...";
                    continue;
                }
                for (int k = 0; k < c.lines.Count; k++)
                {
                    var l = c.lines[k];
                    int have = gm.GetItemCount(l.itemId);
                    bool ok = have >= l.need;
                    l.count.text = Mathf.Min(have, 9999) + "/" + l.need;
                    l.count.color = ok ? UIColors.Good : UIColors.Bad;
                }
                c.fulfill.Interactable = gm.CanFulfillOrder(c.slot);
            }
        }
    }
}
