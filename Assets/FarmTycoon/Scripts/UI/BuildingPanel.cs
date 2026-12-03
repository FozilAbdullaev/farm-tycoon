using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Info / action panel for a tapped building (field, producer, house, warehouse, decoration).</summary>
    public class BuildingPanel : UIModal
    {
        BuildingState _b;
        BuildingDef _def;
        string _sig;

        // header
        Image _preview;
        Text _levelText, _descText;
        readonly List<Image> _stars = new List<Image>();

        // dynamic section
        RectTransform _section;
        RectTransform _upgradeRoot;
        RectTransform _actionsRoot;   // Переместить / Снести (SPEC_V2 §2)

        // field
        UIBar _growBar;
        Text _growText;
        LayoutElement _cropListLE;
        int _cropRows;
        readonly List<CropRow> _cropRowsList = new List<CropRow>();

        // producer
        readonly List<InputChip> _inputs = new List<InputChip>();
        UIBar _prodBar;
        Text _prodStatus, _storedText;
        UIButton _collectBtn;

        // house / warehouse
        Text _infoText, _infoText2;
        UIBar _infoBar;

        // upgrade
        UIButton _upgradeBtn;
        Text _upgradeCostText;
        int _upgradeCost;

        class CropRow
        {
            public CropDef crop;
            public Image bg;
            public Text cost;
            public bool locked;
        }

        class InputChip
        {
            public string itemId;
            public int need;
            public Text count;
        }

        public static BuildingPanel Build()
        {
            var p = Create<BuildingPanel>("BuildingPanel", "Здание", 940f, 0f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            // header: preview + level + stars + description
            var head = UIFactory.Row(Window, 24f, TextAnchor.MiddleLeft, "Header");
            var prevBg = UIFactory.Img(head, "ui_slot", null, "PreviewBg");
            UIFactory.LE(prevBg, 190, 190);
            _preview = UIFactory.Img(prevBg.transform, null, null, "Preview");
            _preview.preserveAspect = true;
            UIFactory.Stretch(_preview.rectTransform, 12, 12, 10, 12);

            var col = UIFactory.Column(head, 8f, TextAnchor.UpperLeft);
            UIFactory.LE(col, 520, -1, 1, -1);
            _levelText = UIFactory.Txt(col, "Уровень 1", 40, TS.Dark, TextAnchor.MiddleLeft, true);
            var stars = UIFactory.Row(col, 4f, TextAnchor.MiddleLeft, "Stars");
            for (int i = 0; i < 5; i++) _stars.Add(UIFactory.Icon(stars, "icon_xp", 46f));
            _descText = UIFactory.Txt(col, "", 28, TS.Muted, TextAnchor.UpperLeft);

            _section = UIFactory.Column(Window, 16f, TextAnchor.UpperCenter, "Section");
            _upgradeRoot = UIFactory.Column(Window, 10f, TextAnchor.UpperCenter, "Upgrade");
            _actionsRoot = UIFactory.Row(Window, 16f, TextAnchor.MiddleCenter, "Actions");
            var hl = _actionsRoot.GetComponent<HorizontalLayoutGroup>();
            hl.childForceExpandWidth = true;
            UIFactory.LE(_actionsRoot, -1, 96);
        }

        public void Show(BuildingState b)
        {
            if (b == null) return;
            _b = b;
            _def = Database.GetBuilding(b.defId);
            _sig = null;
            UIRoot.OpenExclusive(this);
            UIAnim.PopIn(_preview.transform, 0.4f, 0.6f);
        }

        bool StillExists()
        {
            if (_b == null || gm == null || gm.State == null || gm.State.buildings == null) return false;
            return gm.State.buildings.Contains(_b);
        }

        string Signature()
        {
            string s = _def != null ? _def.kind.ToString() : "?";
            if (_def != null && _def.kind == BuildingKind.Field)
            {
                // QA fix: include the player level so the crop list rebuilds (unlocks) on a level-up while open.
                if (string.IsNullOrEmpty(_b.cropId)) s += ":empty:L" + gm.Level;
                else s += (gm.IsFieldReady(_b) ? ":ready:" : ":grow:") + _b.cropId;
            }
            return s + ":" + _b.level;
        }

        protected override void Refresh()
        {
            if (!StillExists() || _def == null)
            {
                Close();
                return;
            }
            string sig = Signature();
            if (sig != _sig)
            {
                _sig = sig;
                Rebuild();
            }
        }

        protected override void LiveUpdate()
        {
            if (!StillExists())
            {
                Close();
                return;
            }
            if (Signature() != _sig)
            {
                _sig = Signature();
                Rebuild();
            }
            switch (_def.kind)
            {
                case BuildingKind.Field: LiveField(); break;
                case BuildingKind.Producer: LiveProducer(); break;
                case BuildingKind.House: LiveHouse(); break;
                case BuildingKind.Warehouse: LiveWarehouse(); break;
            }
            LiveUpgrade();
        }

        // ------------------------------------------------------------------ build

        void Rebuild()
        {
            UIFactory.ClearChildren(_section);
            UIFactory.ClearChildren(_upgradeRoot);
            UIFactory.ClearChildren(_actionsRoot);
            _growBar = null;
            _growText = null;
            _cropListLE = null;
            _cropRowsList.Clear();
            _inputs.Clear();
            _prodBar = null;
            _prodStatus = null;
            _storedText = null;
            _collectBtn = null;
            _infoText = _infoText2 = null;
            _infoBar = null;
            _upgradeBtn = null;
            _upgradeCostText = null;

            SetTitle(_def.name);
            UIFactory.SetSprite(_preview, _def.sprite);
            int maxLvl = Mathf.Max(1, _def.maxLevel);
            _levelText.text = maxLvl > 1 ? "Уровень " + _b.level + " из " + maxLvl : "Украшение";
            for (int i = 0; i < _stars.Count; i++)
            {
                _stars[i].gameObject.SetActive(maxLvl > 1 && i < maxLvl);
                _stars[i].color = i < _b.level ? Color.white : new Color(0.25f, 0.2f, 0.15f, 0.35f);
            }
            _descText.text = _def.description ?? "";

            switch (_def.kind)
            {
                case BuildingKind.Field:
                    if (string.IsNullOrEmpty(_b.cropId)) BuildFieldEmpty();
                    else BuildFieldGrowing();
                    break;
                case BuildingKind.Producer: BuildProducer(); break;
                case BuildingKind.House: BuildHouse(); break;
                case BuildingKind.Warehouse: BuildWarehouse(); break;
                default: BuildDecoration(); break;
            }
            if (maxLvl > 1) BuildUpgrade();
            BuildActions();
            LiveUpdateSafe();
        }

        void LiveUpdateSafe()
        {
            switch (_def.kind)
            {
                case BuildingKind.Field: LiveField(); break;
                case BuildingKind.Producer: LiveProducer(); break;
                case BuildingKind.House: LiveHouse(); break;
                case BuildingKind.Warehouse: LiveWarehouse(); break;
            }
            LiveUpgrade();
        }

        RectTransform SectionCard(Transform parent, float spacing = 16f)
        {
            var card = UIFactory.Img(parent, "ui_slot", null, "Card");
            UIFactory.HL(card, spacing, UIFactory.Pad(24, 24, 18, 20), TextAnchor.MiddleLeft, true, true, false, false);
            return card.rectTransform;
        }

        Text SectionTitle(string s)
        {
            var t = UIFactory.Txt(_section, s, 38, TS.Dark, TextAnchor.MiddleCenter, true);
            return t;
        }

        // ---- field: empty -> crop list
        void BuildFieldEmpty()
        {
            SectionTitle("Что посадим?");
            ScrollRect sr;
            var content = UIFactory.Scroll(_section, out sr, 12f, UIFactory.Pad(4, 4, 4, 8));
            var crops = Database.Crops;
            _cropRows = crops != null ? crops.Count : 0;
            _cropListLE = UIFactory.LE(sr, -1, 400, 1, -1);
            if (crops == null) return;
            for (int i = 0; i < crops.Count; i++)
            {
                var crop = crops[i];
                if (crop == null) continue;
                _cropRowsList.Add(BuildCropRow(content, crop));
            }
        }

        CropRow BuildCropRow(Transform parent, CropDef crop)
        {
            var r = new CropRow { crop = crop, locked = !gm.IsUnlocked(crop) };
            r.bg = UIFactory.Img(parent, "ui_slot", null, "Crop_" + crop.id);
            r.bg.raycastTarget = true;
            UIFactory.LE(r.bg, -1, 132);
            UIFactory.HL(r.bg, 18f, UIFactory.Pad(18, 24, 10, 12), TextAnchor.MiddleLeft, true, true, false, false);
            var btn = r.bg.gameObject.AddComponent<Button>();
            btn.transition = Selectable.Transition.None;
            btn.navigation = new Navigation { mode = Navigation.Mode.None };
            btn.onClick.AddListener(() => OnCropTap(r));
            r.bg.gameObject.AddComponent<PressScale>().pressedScale = 0.96f;

            var icon = UIFactory.Icon(r.bg.transform, UIUtil.CropIcon(crop), 100f);
            if (r.locked) icon.color = new Color(0.35f, 0.35f, 0.35f, 0.8f);

            var col = UIFactory.Column(r.bg.transform, 2f, TextAnchor.MiddleLeft);
            UIFactory.LE(col, 300, -1, 1, -1);
            var name = UIFactory.Txt(col, crop.name, 38, TS.Dark, TextAnchor.MiddleLeft, true);
            name.horizontalOverflow = HorizontalWrapMode.Overflow;
            var info = UIFactory.Row(col, 8f, TextAnchor.MiddleLeft, "Info");
            UIFactory.Icon(info, "icon_clock", 36f);
            var time = UIFactory.Txt(info, UIUtil.Time(crop.growSeconds), 30, TS.Muted, TextAnchor.MiddleLeft, true);
            time.horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.Spacer(info, 10, 0);
            int yield = crop.baseYield + Mathf.Max(0, _b.level - 1);
            var y = UIFactory.Txt(info, "Урожай ×" + yield, 30, TS.Muted, TextAnchor.MiddleLeft, true);
            y.horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.Icon(info, UIUtil.CropIcon(crop), 36f);

            if (r.locked)
            {
                r.bg.color = UIColors.GreyTint;
                var lk = UIFactory.Row(r.bg.transform, 6f, TextAnchor.MiddleRight, "Lock");
                UIFactory.Icon(lk, "icon_lock", 56f);
                var t = UIFactory.Txt(lk, "Ур. " + crop.unlockLevel, 34, TS.Dark, TextAnchor.MiddleLeft, true);
                t.horizontalOverflow = HorizontalWrapMode.Overflow;
            }
            else
            {
                var cost = UIFactory.Img(r.bg.transform, "ui_button_yellow", null, "Cost");
                UIFactory.LE(cost, 170, 84);
                UIFactory.HL(cost, 6f, UIFactory.Pad(12, 12, 4, 12), TextAnchor.MiddleCenter, true, true, false, false);
                UIFactory.Icon(cost.transform, "icon_coin", 44f);
                r.cost = UIFactory.Txt(cost.transform, crop.seedCost.ToString(), 34, TS.Light, TextAnchor.MiddleCenter, true);
                r.cost.horizontalOverflow = HorizontalWrapMode.Overflow;
            }
            return r;
        }

        void OnCropTap(CropRow r)
        {
            if (gm == null || _b == null) return;
            if (r.locked)
            {
                UIAnim.Punch(r.bg.transform, 0.05f, 0.2f);
                UIRoot.Toast("Откроется на уровне " + r.crop.unlockLevel);
                return;
            }
            if (gm.Plant(_b, r.crop.id)) Close();
            else UIAnim.Punch(r.bg.transform, 0.05f, 0.2f);
        }

        // ---- field: growing / ready
        void BuildFieldGrowing()
        {
            var crop = Database.GetCrop(_b.cropId);
            bool ready = gm.IsFieldReady(_b);
            var card = SectionCard(_section, 22f);
            var icon = UIFactory.Icon(card, UIUtil.CropIcon(crop), 130f);
            var col = UIFactory.Column(card, 10f, TextAnchor.MiddleLeft);
            UIFactory.LE(col, 400, -1, 1, -1);
            var name = UIFactory.Txt(col, (crop != null ? crop.name : _b.cropId) + (ready ? " — урожай готов!" : " растёт"),
                38, TS.Dark, TextAnchor.MiddleLeft, true);
            if (ready) name.color = UIColors.Good;
            var row = UIFactory.Row(col, 10f, TextAnchor.MiddleLeft);
            UIFactory.Icon(row, "icon_clock", 44f);
            _growBar = UIFactory.Bar(row, ready ? UIColors.Gold : UIColors.BarGreen, 48f, true, 30);
            UIFactory.LE(_growBar, 300, 48, 1, -1, 120, 48);
            _growText = _growBar.label;
            int yield = gm.GetFieldYield(_b);
            UIFactory.Txt(col, "Урожай: ×" + yield, 30, TS.Muted, TextAnchor.MiddleLeft, true);

            if (ready)
            {
                UIAnim.Punch(icon.transform, 0.2f, 0.35f);
                var b = UIFactory.Btn(_section, UIFactory.BtnGreen, "Собрать урожай", "icon_check", () =>
                {
                    if (gm.Harvest(_b)) Close();
                }, 42, 60f);
                UIFactory.LE(b.bg, -1, 120);
            }
        }

        void LiveField()
        {
            if (_growBar == null) return;
            bool ready = gm.IsFieldReady(_b);
            _growBar.Set(ready ? 1f : gm.GetProgress(_b));
            _growBar.SetLabel(ready ? "Готово!" : UIUtil.Time(gm.GetRemainingSeconds(_b)));
        }

        // ---- producer
        void BuildProducer()
        {
            var recipe = _def.recipe;
            var card = SectionCard(_section, 12f);
            ((HorizontalLayoutGroup)card.GetComponent<HorizontalLayoutGroup>()).childAlignment = TextAnchor.MiddleCenter;
            if (recipe != null)
            {
                var inputs = recipe.inputs;
                if (inputs != null)
                {
                    for (int i = 0; i < inputs.Length; i++)
                    {
                        if (i > 0)
                        {
                            var plus = UIFactory.Txt(card, "+", 48, TS.Dark, TextAnchor.MiddleCenter, true);
                            plus.horizontalOverflow = HorizontalWrapMode.Overflow;
                        }
                        _inputs.Add(Chip(card, inputs[i].itemId, inputs[i].amount, true));
                    }
                }
                if (inputs != null && inputs.Length > 0)
                {
                    var arrow = UIFactory.Txt(card, "→", 64, TS.Dark, TextAnchor.MiddleCenter, true);
                    arrow.horizontalOverflow = HorizontalWrapMode.Overflow;
                    UIFactory.LE(arrow, 60, 90);
                }
                Chip(card, recipe.output.itemId, recipe.output.amount, false);
                UIFactory.Spacer(card, 12, 0);
                var tcol = UIFactory.Column(card, 2f, TextAnchor.MiddleCenter);
                UIFactory.Icon(tcol, "icon_clock", 48f);
                var tt = UIFactory.Txt(tcol, UIUtil.Time(gm.GetCycleSeconds(_b)), 30, TS.Muted, TextAnchor.MiddleCenter, true);
                tt.horizontalOverflow = HorizontalWrapMode.Overflow;
            }

            _prodStatus = UIFactory.Txt(_section, "", 34, TS.Dark, TextAnchor.MiddleCenter, true);
            _prodBar = UIFactory.Bar(_section, UIColors.BarOrange, 50f, true, 30);

            var stored = SectionCard(_section, 18f);
            if (recipe != null) UIFactory.Icon(stored, UIUtil.ItemIcon(recipe.output.itemId), 84f);
            _storedText = UIFactory.Txt(stored, "", 36, TS.Dark, TextAnchor.MiddleLeft, true);
            UIFactory.LE(_storedText, 200, -1, 1, -1);
            _collectBtn = UIFactory.Btn(stored, UIFactory.BtnGreen, "Собрать", "icon_check", () =>
            {
                if (gm.Collect(_b)) UIAnim.Punch(_storedText.transform, 0.2f, 0.25f);
                dirty = true;
            }, 38, 52f);
            UIFactory.LE(_collectBtn.bg, 280, 104);
        }

        InputChip Chip(Transform parent, string itemId, int amount, bool isInput)
        {
            var col = UIFactory.Column(parent, 0f, TextAnchor.MiddleCenter, "Chip_" + itemId);
            var slot = UIFactory.Img(col, "ui_slot", null, "Slot");
            UIFactory.LE(slot, 104, 104);
            var ic = UIFactory.Img(slot.transform, UIUtil.ItemIcon(itemId), null, "Icon");
            ic.preserveAspect = true;
            UIFactory.Stretch(ic.rectTransform, 10, 10, 10, 10);
            var t = UIFactory.Txt(col, isInput ? "0/" + amount : "×" + amount, 30, TS.Dark, TextAnchor.MiddleCenter, true);
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            return new InputChip { itemId = itemId, need = amount, count = t };
        }

        void LiveProducer()
        {
            if (_prodBar == null) return;
            bool missing = false;
            for (int i = 0; i < _inputs.Count; i++)
            {
                var c = _inputs[i];
                int have = gm.GetItemCount(c.itemId);
                bool ok = have >= c.need;
                if (!ok) missing = true;
                c.count.text = have + "/" + c.need;
                c.count.color = ok ? UIColors.Good : UIColors.Bad;
            }
            int cap = gm.GetOutputCap(_b);
            int stored = _b.storedOutput;
            if (_b.producing)
            {
                _prodStatus.text = "Производство...";
                _prodStatus.color = UIColors.TextDark;
                _prodBar.Set(gm.GetProgress(_b));
                _prodBar.SetLabel(UIUtil.Time(gm.GetRemainingSeconds(_b)));
            }
            else if (stored >= cap)
            {
                _prodStatus.text = "Хранилище здания заполнено — заберите продукцию";
                _prodStatus.color = UIColors.BarOrange * 0.8f + Color.black * 0.2f;
                _prodBar.Set(1f);
                _prodBar.SetLabel("Стоп");
            }
            else if (missing)
            {
                _prodStatus.text = "Не хватает сырья на складе";
                _prodStatus.color = UIColors.Bad;
                _prodBar.Set(0f, true);
                _prodBar.SetLabel("—");
            }
            else
            {
                _prodStatus.text = "Запуск...";
                _prodStatus.color = UIColors.TextDark;
                _prodBar.Set(0f, true);
                _prodBar.SetLabel("");
            }
            _storedText.text = "Готово: " + stored + "/" + cap;
            _collectBtn.Interactable = stored > 0;
        }

        // ---- house
        void BuildHouse()
        {
            var card = SectionCard(_section, 22f);
            UIFactory.Icon(card, "icon_worker", 120f);
            var col = UIFactory.Column(card, 6f, TextAnchor.MiddleLeft);
            UIFactory.LE(col, 400, -1, 1, -1);
            _infoText = UIFactory.Txt(col, "", 36, TS.Dark, TextAnchor.MiddleLeft, true);
            _infoText2 = UIFactory.Txt(col, "", 30, TS.Muted, TextAnchor.MiddleLeft);
            var b = UIFactory.Btn(_section, UIFactory.BtnBlue, "Работники", "icon_worker", () => UIRoot.OpenExclusive(UIRoot.Workers), 38, 56f);
            UIFactory.LE(b.bg, -1, 108);
        }

        void LiveHouse()
        {
            if (_infoText == null) return;
            int slots = 2 + Mathf.Max(0, _b.level - 1);
            _infoText.text = "Мест для работников: " + slots;
            _infoText2.text = "Всего работников: " + gm.WorkerCount + "/" + gm.WorkerCapacity;
        }

        // ---- warehouse
        void BuildWarehouse()
        {
            var card = SectionCard(_section, 22f);
            UIFactory.Icon(card, "icon_storage", 120f);
            var col = UIFactory.Column(card, 10f, TextAnchor.MiddleLeft);
            UIFactory.LE(col, 400, -1, 1, -1);
            _infoText = UIFactory.Txt(col, "", 36, TS.Dark, TextAnchor.MiddleLeft, true);
            _infoBar = UIFactory.Bar(col, UIColors.BarGreen, 44f, false);
            var b = UIFactory.Btn(_section, UIFactory.BtnBlue, "Открыть склад", "icon_warehouse", () => UIRoot.OpenExclusive(UIRoot.Warehouse), 38, 56f);
            UIFactory.LE(b.bg, -1, 108);
        }

        void LiveWarehouse()
        {
            if (_infoText == null) return;
            int used = gm.StorageUsed, cap = gm.StorageCapacity;
            _infoText.text = "Вместимость: " + used + "/" + cap;
            float f = cap > 0 ? (float)used / cap : 0f;
            _infoBar.Set(f);
            _infoBar.SetColor(f >= 1f ? UIColors.BarRed : (f > 0.8f ? UIColors.BarOrange : UIColors.BarGreen));
        }

        // ---- decoration
        void BuildDecoration()
        {
            var card = SectionCard(_section, 18f);
            UIFactory.Icon(card, "icon_xp", 84f);
            var t = UIFactory.Txt(card, "Украшает ферму. Дало +" + _def.xpOnBuild + " опыта при постройке.", 32, TS.Dark,
                TextAnchor.MiddleLeft);
            UIFactory.LE(t, 500, -1, 1, -1);
        }

        // ---- upgrade
        static string EffectText(BuildingKind kind)
        {
            switch (kind)
            {
                case BuildingKind.Field: return "Урожай +1";
                case BuildingKind.Producer: return "Скорость +25%";
                case BuildingKind.Warehouse: return "Вместимость +40";
                case BuildingKind.House: return "+1 работник";
                default: return "";
            }
        }

        void BuildUpgrade()
        {
            var card = SectionCard(_upgradeRoot, 18f);
            card.GetComponent<Image>().color = new Color(1f, 0.97f, 0.86f, 1f);
            UIFactory.Icon(card, "icon_upgrade", 84f);
            var col = UIFactory.Column(card, 4f, TextAnchor.MiddleLeft);
            UIFactory.LE(col, 300, -1, 1, -1);
            bool max = _b.level >= _def.maxLevel;
            if (max)
            {
                UIFactory.Txt(col, "Максимальный уровень", 34, TS.Dark, TextAnchor.MiddleLeft, true);
                UIFactory.Txt(col, "Здание полностью улучшено", 28, TS.Muted, TextAnchor.MiddleLeft);
                _upgradeBtn = UIFactory.Btn(card, UIFactory.BtnGray, "Макс.", null, null, 36);
                UIFactory.LE(_upgradeBtn.bg, 250, 104);
                _upgradeBtn.Interactable = false;
                return;
            }
            UIFactory.Txt(col, "Улучшение: ур. " + _b.level + " → " + (_b.level + 1), 32, TS.Dark, TextAnchor.MiddleLeft, true);
            var eff = UIFactory.Txt(col, EffectText(_def.kind), 34, TS.Dark, TextAnchor.MiddleLeft, true);
            eff.color = UIColors.Good;
            _upgradeCost = Database.UpgradeCost(_def, _b.level);
            var right = UIFactory.Column(card, 2f, TextAnchor.MiddleCenter, "Buy");
            var costRow = UIFactory.Row(right, 6f, TextAnchor.MiddleCenter, "Cost");
            UIFactory.Icon(costRow, "icon_coin", 44f);
            _upgradeCostText = UIFactory.Txt(costRow, UIUtil.Num(_upgradeCost), 34, TS.Dark, TextAnchor.MiddleLeft, true);
            _upgradeCostText.horizontalOverflow = HorizontalWrapMode.Overflow;
            _upgradeBtn = UIFactory.Btn(right, UIFactory.BtnGreen, "Улучшить", null, OnUpgrade, 36);
            UIFactory.LE(_upgradeBtn.bg, 260, 96);
        }

        void LiveUpgrade()
        {
            if (_upgradeBtn == null || _b.level >= _def.maxLevel) return;
            bool can = gm.Coins >= _upgradeCost;
            _upgradeBtn.Interactable = can;
            if (_upgradeCostText != null) _upgradeCostText.color = can ? UIColors.TextDark : UIColors.Bad;
        }

        void OnUpgrade()
        {
            if (gm == null || _b == null) return;
            if (gm.Upgrade(_b))
            {
                UIAnim.Punch(_preview.transform, 0.25f, 0.4f);
                _sig = null;
                dirty = true;
            }
        }

        // ---- move / demolish

        static bool CanMoveDef(BuildingDef def) { return def != null && def.id != "dock"; }
        static bool CanDemolishDef(BuildingDef def) { return def != null && def.id != "dock" && def.id != "warehouse"; }

        void BuildActions()
        {
            bool move = CanMoveDef(_def), demolish = CanDemolishDef(_def);
            _actionsRoot.gameObject.SetActive(move || demolish);
            if (move)
            {
                var b = UIFactory.Btn(_actionsRoot, UIFactory.BtnBlue, "Переместить", "icon_move", OnMove, 32, 48f);
                UIFactory.LE(b.bg, 300, 96, 1, -1);
            }
            if (demolish)
            {
                var b = UIFactory.Btn(_actionsRoot, UIFactory.BtnRed, "Снести", "icon_demolish", OnDemolish, 32, 48f);
                UIFactory.LE(b.bg, 300, 96, 1, -1);
            }
        }

        void OnMove()
        {
            if (gm == null || !StillExists()) return;
            var b = _b;
            Close();
            gm.BeginMove(b);
        }

        void OnDemolish()
        {
            if (gm == null || !StillExists()) return;
            string reason;
            if (!gm.CanDemolish(_b, out reason))
            {
                UIRoot.Toast(string.IsNullOrEmpty(reason) ? "Это здание нельзя снести" : reason);
                return;
            }
            var b = _b;
            var def = _def;
            // SPEC_V2 §2: refunds 50% of the build cost (display only; CORE pays the real amount)
            var refund = new List<IconLine> { new IconLine("icon_coin", "+" + UIUtil.Num(def.cost / 2)) };
            if (def.woodCost / 2 > 0) refund.Add(new IconLine("icon_wood", "+" + def.woodCost / 2));
            UIRoot.Confirm.Show("Снести здание?", def.sprite,
                "«" + def.name + "» будет снесено. Вернётся половина стоимости постройки.",
                "Снести", UIFactory.BtnRed, () =>
                {
                    var g = UIRoot.GM;
                    if (g == null || !g.IsLive(b)) return true;
                    string r;
                    if (!g.CanDemolish(b, out r))
                    {
                        if (!string.IsNullOrEmpty(r)) UIRoot.Toast(r);
                        return true;
                    }
                    if (g.Demolish(b)) Close();
                    return true;
                }, -1, refund);
        }

        protected override void Update()
        {
            base.Update();
            // crop list height adapts to the screen (portrait vs landscape)
            if (IsOpen && _cropListLE != null)
            {
                float rowsH = _cropRows * 144f + 12f;
                float avail = AvailableHeight((_def != null && _def.maxLevel > 1 ? 560f : 420f) + 112f);
                float h = Mathf.Min(rowsH, avail);
                if (Mathf.Abs(_cropListLE.preferredHeight - h) > 1f) _cropListLE.preferredHeight = h;
            }
        }
    }
}
