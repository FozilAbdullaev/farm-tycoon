using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Warehouse: capacity header, item grid (non-zero only), selection detail with sell buttons.</summary>
    public class WarehousePanel : UIModal
    {
        Text _capText, _emptyText;
        UIBar _capBar;
        RectTransform _grid;
        ScrollRect _scroll;

        // detail
        RectTransform _detail, _detailInfo;
        Image _detailIcon;
        Text _detailName, _detailPrice, _detailCount, _detailHint;
        UIButton _sell1, _sellAll;

        string _selected;
        string _gridSig;

        class Slot
        {
            public string itemId;
            public Image bg, highlight;
            public Text count;
        }

        readonly List<Slot> _slots = new List<Slot>();

        public static WarehousePanel Build()
        {
            var p = Create<WarehousePanel>("WarehousePanel", "Склад", 1300f, 1400f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            // capacity header
            var head = UIFactory.Row(Window, 14f, TextAnchor.MiddleLeft, "Capacity");
            UIFactory.LE(head, -1, 70);
            UIFactory.Icon(head, "icon_storage", 64f);
            _capText = UIFactory.Txt(head, "0/0", 38, TS.Dark, TextAnchor.MiddleLeft, true);
            _capText.horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.LE(_capText, 190, -1);
            _capBar = UIFactory.Bar(head, UIColors.BarGreen, 42f, false);
            UIFactory.LE(_capBar, 300, 42, 1, -1, 100, 42);

            // grid
            var gridHolder = UIFactory.Img(Window, "ui_panel_dark", new Color(0.55f, 0.45f, 0.32f, 0.10f), "GridHolder");
            UIFactory.LE(gridHolder, -1, 300, 1, 1);
            _grid = UIFactory.Scroll(gridHolder.transform, out _scroll, 0f, null, false);
            UIFactory.Stretch((RectTransform)_scroll.transform, 10, 10, 10, 10);
            var g = _grid.gameObject.AddComponent<GridLayoutGroup>();
            g.spacing = new Vector2(14f, 14f);
            g.padding = UIFactory.Pad(8, 8, 8, 12);
            g.childAlignment = TextAnchor.UpperLeft;
            var rg = _grid.gameObject.AddComponent<ResponsiveGrid>();
            rg.minCellWidth = 150f;
            rg.minColumns = 3;
            rg.maxColumns = 10;
            rg.squareCells = true;
            _emptyText = UIFactory.Txt(gridHolder.transform, "Склад пуст.\nСобирайте урожай и продукцию!", 36, TS.Muted,
                TextAnchor.MiddleCenter, true);
            UIFactory.Stretch(_emptyText.rectTransform, 40, 40, 40, 40);

            // detail
            var detailBg = UIFactory.Img(Window, "ui_slot", null, "Detail");
            _detail = detailBg.rectTransform;
            UIFactory.LE(detailBg, -1, 200);
            UIFactory.HL(detailBg, 18f, UIFactory.Pad(22, 22, 16, 18), TextAnchor.MiddleLeft, true, true, false, false);
            _detailIcon = UIFactory.Icon(_detail, "icon_wheat", 130f);
            _detailInfo = UIFactory.Column(_detail, 2f, TextAnchor.MiddleLeft);
            UIFactory.LE(_detailInfo, 240, -1, 1, -1);
            _detailName = UIFactory.FitTxt(_detailInfo, "", 38, TS.Dark, TextAnchor.MiddleLeft, true, 24);
            UIFactory.LE(_detailName, -1, 48);
            RectTransform priceRow;
            _detailPrice = UIFactory.IconText(_detailInfo, "icon_coin", "", 32, 40f, TS.Dark, out priceRow, 6f);
            _detailCount = UIFactory.Txt(_detailInfo, "", 30, TS.Muted, TextAnchor.MiddleLeft);

            var btns = UIFactory.Column(_detail, 10f, TextAnchor.MiddleCenter, "Buttons");
            UIFactory.LE(btns, 340, -1);
            _sell1 = UIFactory.Btn(btns, UIFactory.BtnYellow, "Продать 1", null, () => Sell(false), 30);
            UIFactory.LE(_sell1.bg, -1, 76);
            _sellAll = UIFactory.Btn(btns, UIFactory.BtnGreen, "Продать все", null, () => Sell(true), 28);
            UIFactory.LE(_sellAll.bg, -1, 76);

            _detailHint = UIFactory.Txt(_detail, "Выберите товар, чтобы продать его", 34, TS.Muted, TextAnchor.MiddleCenter);
            UIFactory.IgnoreLayout(_detailHint);
            UIFactory.Stretch(_detailHint.rectTransform, 20, 20, 10, 10);
        }

        protected override void OnOpen()
        {
            _gridSig = null;
            _scroll.verticalNormalizedPosition = 1f;
        }

        void Sell(bool all)
        {
            if (gm == null || string.IsNullOrEmpty(_selected)) return;
            int have = gm.GetItemCount(_selected);
            if (have <= 0) return;
            int amount = all ? have : 1;
            if (gm.SellItem(_selected, amount))
            {
                UIAnim.Punch(all ? _sellAll.rt : _sell1.rt, 0.12f, 0.2f);
                var s = FindSlot(_selected);
                if (s != null) UIAnim.Punch(s.bg.transform, 0.15f, 0.2f);
            }
            dirty = true;
        }

        Slot FindSlot(string id)
        {
            for (int i = 0; i < _slots.Count; i++) if (_slots[i].itemId == id) return _slots[i];
            return null;
        }

        protected override void Refresh()
        {
            int used = gm.StorageUsed, cap = gm.StorageCapacity;
            bool full = cap > 0 && used >= cap;
            _capText.text = used + "/" + cap;
            _capText.color = full ? UIColors.Bad : UIColors.TextDark;
            float f = cap > 0 ? (float)used / cap : 0f;
            _capBar.Set(f);
            _capBar.SetColor(full ? UIColors.BarRed : (f > 0.8f ? UIColors.BarOrange : UIColors.BarGreen));
            SetTitle(full ? "Склад (полон!)" : "Склад");

            // rebuild grid only if the set of items changed
            var items = Database.Items;
            var ids = new List<string>();
            var sig = new System.Text.StringBuilder();
            if (items != null)
            {
                for (int i = 0; i < items.Count; i++)
                {
                    if (items[i] == null) continue;
                    if (gm.GetItemCount(items[i].id) > 0)
                    {
                        ids.Add(items[i].id);
                        sig.Append(items[i].id).Append(',');
                    }
                }
            }
            string s = sig.ToString();
            if (s != _gridSig)
            {
                _gridSig = s;
                UIFactory.ClearChildren(_grid);
                _slots.Clear();
                for (int i = 0; i < ids.Count; i++) _slots.Add(BuildSlot(ids[i]));
                var rg = _grid.GetComponent<ResponsiveGrid>();
                if (rg != null) rg.Apply(true);
            }
            _emptyText.gameObject.SetActive(ids.Count == 0);

            for (int i = 0; i < _slots.Count; i++)
            {
                var sl = _slots[i];
                sl.count.text = UIUtil.Num(gm.GetItemCount(sl.itemId));
                bool sel = sl.itemId == _selected;
                sl.highlight.gameObject.SetActive(sel);
            }

            if (!string.IsNullOrEmpty(_selected) && gm.GetItemCount(_selected) <= 0) _selected = null;
            if (string.IsNullOrEmpty(_selected) && ids.Count > 0) Select(ids[0], false);
            UpdateDetail();
        }

        Slot BuildSlot(string itemId)
        {
            var s = new Slot { itemId = itemId };
            var root = UIFactory.Rect("Item_" + itemId, _grid);
            s.highlight = UIFactory.Img(root, "ui_slot", UIColors.Highlight, "Highlight");
            UIFactory.Stretch(s.highlight.rectTransform, -8, -8, -8, -8);
            s.highlight.gameObject.SetActive(false);
            s.bg = UIFactory.Img(root, "ui_slot", null, "Bg");
            UIFactory.Stretch(s.bg.rectTransform);
            s.bg.raycastTarget = true;
            var btn = s.bg.gameObject.AddComponent<Button>();
            btn.transition = Selectable.Transition.None;
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            btn.onClick.AddListener(() => Select(itemId, true));
            s.bg.gameObject.AddComponent<PressScale>();
            var icon = UIFactory.Img(s.bg.transform, UIUtil.ItemIcon(itemId), null, "Icon");
            icon.preserveAspect = true;
            UIFactory.Stretch(icon.rectTransform, 16, 16, 12, 26);
            s.count = UIFactory.Txt(s.bg.transform, "0", 34, TS.Dark, TextAnchor.LowerRight, true);
            s.count.horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.Stretch(s.count.rectTransform, 8, 14, 8, 8);
            return s;
        }

        void Select(string itemId, bool anim)
        {
            _selected = itemId;
            for (int i = 0; i < _slots.Count; i++) _slots[i].highlight.gameObject.SetActive(_slots[i].itemId == itemId);
            if (anim)
            {
                var s = FindSlot(itemId);
                if (s != null) UIAnim.Punch(s.bg.transform, 0.12f, 0.2f);
                UIAnim.PopIn(_detailIcon.transform, 0.25f, 0.7f);
            }
            UpdateDetail();
        }

        void UpdateDetail()
        {
            bool has = !string.IsNullOrEmpty(_selected);
            _detailIcon.gameObject.SetActive(has);
            _detailInfo.gameObject.SetActive(has);
            _sell1.SetActive(has);
            _sellAll.SetActive(has);
            _detailHint.gameObject.SetActive(!has);
            if (!has) return;
            var def = Database.GetItem(_selected);
            int count = gm.GetItemCount(_selected);
            int price = def != null ? def.sellPrice : 0;
            UIFactory.SetSprite(_detailIcon, UIUtil.ItemIcon(_selected));
            _detailIcon.preserveAspect = true;
            _detailName.text = def != null ? def.name : _selected;
            _detailPrice.text = "Цена: " + price;
            _detailCount.text = "На складе: " + count;
            _sell1.SetLabel("Продать 1  +" + price);
            _sellAll.SetLabel("Продать все  +" + UIUtil.Num((long)price * count));
            _sell1.Interactable = count > 0;
            _sellAll.Interactable = count > 0;
        }
    }
}
