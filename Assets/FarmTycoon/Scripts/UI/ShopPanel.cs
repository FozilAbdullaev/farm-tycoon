using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Build shop: tabs (Производство / Фермы / Декор) with building cards → BeginPlacement.</summary>
    public class ShopPanel : UIModal
    {
        // Tab mapping (SPEC leaves it open): Производство = Producer, Фермы = Field + House, Декор = Decoration.
        static readonly string[] TabNames = { "Производство", "Фермы", "Декор" };
        static int _lastTab = 1; // start on "Фермы" (fields are what a new player needs first)

        readonly List<Image> _tabBgs = new List<Image>();
        readonly List<Text> _tabTexts = new List<Text>();
        RectTransform _content;
        ScrollRect _scroll;
        ResponsiveGrid _grid;
        int _tab;
        int _builtTab = -1;

        class Card
        {
            public BuildingDef def;
            public RectTransform rt;
            public CanvasGroup previewGroup;
            public Image bg;
            public GameObject lockOverlay;
            public Text owned, coinText, woodText, reason;
            public RectTransform woodRow;
        }

        readonly List<Card> _cards = new List<Card>();

        public static ShopPanel Build()
        {
            var p = Create<ShopPanel>("ShopPanel", "Строительство", 1560f, 1500f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            _tab = _lastTab;
            var tabs = UIFactory.Row(Window, 16f, TextAnchor.MiddleCenter, "Tabs");
            UIFactory.LE(tabs, -1, 80);
            for (int i = 0; i < TabNames.Length; i++)
            {
                int idx = i;
                var bg = UIFactory.Img(tabs, "ui_tab", null, "Tab");
                bg.raycastTarget = true;
                UIFactory.LE(bg, 300, 80, 0, -1, 180, 80);
                var btn = bg.gameObject.AddComponent<Button>();
                btn.transition = Selectable.Transition.None;
                btn.navigation = new Navigation { mode = Navigation.Mode.None };
                btn.onClick.AddListener(() => SelectTab(idx));
                bg.gameObject.AddComponent<PressScale>();
                var t = UIFactory.FitTxt(bg.transform, TabNames[i], 32, TS.Dark, TextAnchor.MiddleCenter, true, 20);
                UIFactory.Stretch(t.rectTransform, 16, 16, 4, 6);
                _tabBgs.Add(bg);
                _tabTexts.Add(t);
            }

            _content = UIFactory.Scroll(Window, out _scroll, 16f, null, false);
            UIFactory.LE(_scroll, -1, 300, 1, 1);
            var grid = _content.gameObject.AddComponent<GridLayoutGroup>();
            grid.spacing = new Vector2(16f, 16f);
            grid.padding = UIFactory.Pad(8, 8, 8, 24);
            grid.childAlignment = TextAnchor.UpperCenter;
            grid.startCorner = GridLayoutGroup.Corner.UpperLeft;
            grid.startAxis = GridLayoutGroup.Axis.Horizontal;
            _grid = _content.gameObject.AddComponent<ResponsiveGrid>();
            _grid.minCellWidth = 290f;
            _grid.cellHeight = 480f;
            _grid.minColumns = 2;
            _grid.maxColumns = 5;
        }

        /// <summary>Tab the shop opens on next time (0 Производство, 1 Фермы, 2 Декор).</summary>
        public static void PreferTab(int idx)
        {
            _lastTab = Mathf.Clamp(idx, 0, TabNames.Length - 1);
        }

        void SelectTab(int idx)
        {
            if (idx == _tab) return;
            _tab = idx;
            _lastTab = idx;
            dirty = true;
            _scroll.verticalNormalizedPosition = 1f;
        }

        static int TabOf(BuildingDef def)
        {
            switch (def.kind)
            {
                case BuildingKind.Producer: return 0;
                case BuildingKind.Decoration: return 2;
                default: return 1;
            }
        }

        protected override void OnOpen()
        {
            _tab = _lastTab;
            _scroll.verticalNormalizedPosition = 1f;
        }

        protected override void Refresh()
        {
            for (int i = 0; i < _tabBgs.Count; i++)
            {
                bool sel = i == _tab;
                _tabBgs[i].color = sel ? UIColors.HeadGreen : UIColors.TabOff;
                _tabTexts[i].color = sel ? Color.white : UIColors.TextMuted;
            }

            if (_builtTab == _tab && _cards.Count > 0)
            {
                UpdateCards();
                return;
            }
            _builtTab = _tab;
            UIFactory.ClearChildren(_content);
            _cards.Clear();
            var all = Database.Buildings;
            if (all == null) return;
            for (int i = 0; i < all.Count; i++)
            {
                var def = all[i];
                if (def == null || !def.inShop || TabOf(def) != _tab) continue;
                _cards.Add(BuildCard(def));
            }
            UpdateCards();
            _grid.Apply(true);
        }

        protected override void LiveUpdate()
        {
            // cheap: affordability can change while the panel is open (workers selling etc.)
            if (Time.frameCount % 15 == 0) UpdateCards();
        }

        Card BuildCard(BuildingDef def)
        {
            var c = new Card { def = def };
            c.bg = UIFactory.Img(_content, "ui_slot", null, "Card_" + def.id);
            c.bg.raycastTarget = true;
            c.rt = c.bg.rectTransform;
            UIFactory.VL(c.rt, 4f, UIFactory.Pad(16, 16, 16, 16), TextAnchor.UpperCenter, true, true, true, false);
            var btn = c.rt.gameObject.AddComponent<Button>();
            btn.transition = Selectable.Transition.None;
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            btn.onClick.AddListener(() => OnCardTap(c));
            c.rt.gameObject.AddComponent<PressScale>().pressedScale = 0.95f;

            // preview
            var prev = UIFactory.Rect("Preview", c.rt);
            UIFactory.LE(prev, -1, 192, 1, -1);
            c.previewGroup = prev.gameObject.AddComponent<CanvasGroup>();
            var sprite = UIFactory.Img(prev, def.sprite, null, "Sprite");
            sprite.preserveAspect = true;
            UIFactory.Stretch(sprite.rectTransform, 6, 6, 4, 0);

            var lockOv = UIFactory.Img(prev, "ui_slot", new Color(0.93f, 0.91f, 0.88f, 0.92f), "Lock");
            UIFactory.Stretch(lockOv.rectTransform, -4, -4, -4, -4);
            var lockIcon = UIFactory.Img(lockOv.transform, "icon_lock", null, "LockIcon");
            lockIcon.preserveAspect = true;
            UIFactory.Place(lockIcon.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, 22f), new Vector2(96f, 96f));
            var lockText = UIFactory.Txt(lockOv.transform, "Ур. " + def.unlockLevel, 36, TS.Dark, TextAnchor.MiddleCenter, true);
            lockText.horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.Place(lockText.rectTransform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 10f), new Vector2(200f, 56f));
            c.lockOverlay = lockOv.gameObject;

            // name
            var name = UIFactory.FitTxt(c.rt, def.name, 34, TS.Dark, TextAnchor.MiddleCenter, true, 22);
            UIFactory.LE(name, -1, 44);

            // description
            var desc = UIFactory.Txt(c.rt, def.description ?? "", 23, TS.Muted, TextAnchor.UpperCenter);
            desc.verticalOverflow = VerticalWrapMode.Truncate;
            UIFactory.LE(desc, -1, 64, -1, 1);

            // owned + cost
            c.owned = UIFactory.Txt(c.rt, "", 24, TS.Muted, TextAnchor.MiddleCenter, true);
            UIFactory.LE(c.owned, -1, 32);

            // cost sits on a soft cream pill at the bottom of the card
            var costBg = UIFactory.Img(c.rt, "ui_tab", new Color(0.97f, 0.94f, 0.88f, 1f), "CostBg");
            UIFactory.LE(costBg, -1, 56);
            var cost = UIFactory.Row(costBg.transform, 16f, TextAnchor.MiddleCenter, "Cost");
            UIFactory.Stretch(cost, 8, 8, 2, 4);
            RectTransform coinRow;
            c.coinText = UIFactory.IconText(cost, "icon_coin", "0", 32, 44f, TS.Dark, out coinRow, 4f);
            c.woodText = UIFactory.IconText(cost, "icon_wood", "0", 32, 44f, TS.Dark, out c.woodRow, 4f);

            c.reason = UIFactory.FitTxt(c.rt, "", 22, TS.Dark, TextAnchor.MiddleCenter, true, 16);
            c.reason.color = UIColors.Bad;
            UIFactory.LE(c.reason, -1, 30);
            return c;
        }

        void UpdateCards()
        {
            if (gm == null) return;
            long coins = gm.Coins;
            int wood = gm.GetItemCount("wood");
            for (int i = 0; i < _cards.Count; i++)
            {
                var c = _cards[i];
                if (c.rt == null) continue;
                var def = c.def;
                bool unlocked = gm.IsUnlocked(def);
                string reason;
                bool can = gm.CanBuild(def.id, out reason);
                int cost = gm.GetBuildCost(def.id);
                int count = gm.CountBuildings(def.id);

                c.lockOverlay.SetActive(!unlocked);
                c.previewGroup.alpha = unlocked ? 1f : 0.9f;
                c.owned.text = "Построено: " + count + "/" + def.maxCount;
                c.coinText.text = cost <= 0 ? "Бесплатно" : UIUtil.Num(cost);
                c.coinText.color = coins >= cost ? UIColors.TextDark : UIColors.Bad;
                c.woodRow.gameObject.SetActive(def.woodCost > 0);
                c.woodText.text = def.woodCost.ToString();
                c.woodText.color = wood >= def.woodCost ? UIColors.TextDark : UIColors.Bad;
                c.reason.text = can ? "" : (unlocked ? (reason ?? "") : "Откроется на уровне " + def.unlockLevel);
                c.bg.color = can ? Color.white : UIColors.GreyTint;
            }
        }

        void OnCardTap(Card c)
        {
            if (gm == null) return;
            string reason;
            if (!gm.CanBuild(c.def.id, out reason))
            {
                UIAnim.Punch(c.rt, 0.06f, 0.2f);
                if (!gm.IsUnlocked(c.def)) reason = "Откроется на уровне " + c.def.unlockLevel;
                if (!string.IsNullOrEmpty(reason)) UIRoot.Toast(reason);
                return;
            }
            Close();
            gm.BeginPlacement(c.def.id);
        }
    }
}
