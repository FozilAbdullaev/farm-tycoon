using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Workers: count/capacity, explanation, hire button (NextWorkerCost) or "build a house" hint.</summary>
    public class WorkersPanel : UIModal
    {
        Text _count, _hint;
        Image _icon;
        UIButton _hire, _build;
        Text _costText;
        RectTransform _costRow;
        int _lastCount = -1;

        public static WorkersPanel Build()
        {
            var p = Create<WorkersPanel>("WorkersPanel", "Работники", 860f, 0f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            var top = UIFactory.Row(Window, 26f, TextAnchor.MiddleCenter, "Top");
            var slot = UIFactory.Img(top, "ui_slot", null, "Slot");
            UIFactory.LE(slot, 190, 190);
            _icon = UIFactory.Img(slot.transform, "icon_worker", null, "Icon");
            _icon.preserveAspect = true;
            UIFactory.Stretch(_icon.rectTransform, 18, 18, 14, 18);
            var col = UIFactory.Column(top, 4f, TextAnchor.MiddleLeft);
            UIFactory.LE(col, 420, -1, 1, -1);
            UIFactory.Txt(col, "Работники фермы", 34, TS.Muted, TextAnchor.MiddleLeft, true);
            _count = UIFactory.Txt(col, "0/0", 72, TS.Dark, TextAnchor.MiddleLeft, true);

            var info = UIFactory.Txt(Window,
                "Работники сами собирают урожай, пересаживают ту же культуру (если хватает монет на семена) и забирают готовую продукцию из зданий.",
                31, TS.Dark, TextAnchor.MiddleCenter);
            UIFactory.LE(info, -1, -1);

            _hint = UIFactory.Txt(Window, "", 32, TS.Dark, TextAnchor.MiddleCenter, true);
            _hint.color = UIColors.Bad;

            _costRow = UIFactory.Row(Window, 8f, TextAnchor.MiddleCenter, "Cost");
            UIFactory.Txt(_costRow, "Стоимость найма:", 32, TS.Muted, TextAnchor.MiddleRight).horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.Icon(_costRow, "icon_coin", 48f);
            _costText = UIFactory.Txt(_costRow, "0", 38, TS.Dark, TextAnchor.MiddleLeft, true);
            _costText.horizontalOverflow = HorizontalWrapMode.Overflow;

            _hire = UIFactory.Btn(Window, UIFactory.BtnGreen, "Нанять работника", "icon_worker", OnHire, 40, 64f);
            UIFactory.LE(_hire.bg, -1, 120);
            _build = UIFactory.Btn(Window, UIFactory.BtnBlue, "Построить Домик фермера", "icon_build", () =>
            {
                ShopPanel.PreferTab(1);
                UIRoot.OpenExclusive(UIRoot.Shop);
            }, 36, 56f);
            UIFactory.LE(_build.bg, -1, 110);
        }

        void OnHire()
        {
            if (gm == null) return;
            if (gm.HireWorker())
            {
                UIAnim.Punch(_icon.transform, 0.3f, 0.4f);
                UIAnim.Punch(_count.transform, 0.25f, 0.3f);
            }
            dirty = true;
        }

        protected override void OnOpen() { _lastCount = -1; }

        protected override void Refresh() { LiveUpdate(); }

        protected override void LiveUpdate()
        {
            int n = gm.WorkerCount, cap = gm.WorkerCapacity, cost = gm.NextWorkerCost;
            _count.text = n + "/" + cap;
            bool full = n >= cap;
            _hint.gameObject.SetActive(full);
            _hint.text = cap <= 0 ? "Постройте Домик фермера, чтобы нанимать работников"
                                  : "Все места заняты. Постройте Домик фермера или улучшите его";
            _costRow.gameObject.SetActive(!full);
            _costText.text = UIUtil.Num(cost);
            _costText.color = gm.Coins >= cost ? UIColors.TextDark : UIColors.Bad;
            _hire.Interactable = !full && gm.Coins >= cost;
            _hire.SetActive(!full);
            _build.SetActive(full);
            if (n != _lastCount) _lastCount = n;
        }
    }
}
