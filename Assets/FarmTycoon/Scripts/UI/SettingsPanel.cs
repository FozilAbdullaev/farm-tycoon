using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Settings: save, reset progress (with confirmation), debug coins.</summary>
    public class SettingsPanel : UIModal
    {
        public static SettingsPanel Build()
        {
            var p = Create<SettingsPanel>("SettingsPanel", "Настройки", 760f, 0f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            var save = UIFactory.Btn(Window, UIFactory.BtnGreen, "Сохранить", "icon_check", () =>
            {
                if (gm == null) return;
                gm.SaveGame();
                UIRoot.Toast("Игра сохранена");
            }, 40, 60f);
            UIFactory.LE(save.bg, -1, 120);

            var reset = UIFactory.Btn(Window, UIFactory.BtnRed, "Сбросить прогресс", "icon_close", () =>
            {
                UIRoot.Confirm.ShowConfirm("Сбросить прогресс?", "icon_settings",
                    "Весь прогресс фермы будет удалён без возможности восстановления.",
                    "Сбросить", UIFactory.BtnRed, () =>
                    {
                        UIRoot.CloseAllModals();
                        if (UIRoot.GM != null) UIRoot.GM.ResetProgress();
                    });
            }, 40, 56f);
            UIFactory.LE(reset.bg, -1, 120);

            var sep = UIFactory.Img(Window, null, new Color(0.55f, 0.36f, 0.18f, 0.25f), "Separator");
            UIFactory.LE(sep, -1, 4);

            var test = UIFactory.Btn(Window, UIFactory.BtnBlue, "+1000 монет (тест)", "icon_coin", () =>
            {
                if (gm != null) gm.DebugAddCoins(1000);
            }, 38, 60f);
            UIFactory.LE(test.bg, -1, 110);

            var ver = UIFactory.Txt(Window, "Ферма-Тайкун 2D • автосохранение каждые 15 с", 26, TS.Muted, TextAnchor.MiddleCenter);
            UIFactory.LE(ver, -1, 40);
        }
    }
}
