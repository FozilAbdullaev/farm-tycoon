using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>
    /// Settings: audio (music / sounds volume + mute), save, reset progress (with confirmation), debug coins.
    /// Audio only writes the PlayerPrefs keys from SPEC_V2 (AudioManager polls them) — no reference to AudioManager.
    /// </summary>
    public class SettingsPanel : UIModal
    {
        public const string KeyMusic = "ft_music_vol", KeySfx = "ft_sfx_vol", KeyMuted = "ft_muted";
        const float DefMusic = 0.6f, DefSfx = 0.8f;

        Slider _music, _sfx;
        UIButton _mute;
        bool _prefsDirty;
        float _saveTimer;

        public static SettingsPanel Build()
        {
            var p = Create<SettingsPanel>("SettingsPanel", "Настройки", 760f, 0f);
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            // ---- audio
            var audio = UIFactory.Img(Window, "ui_slot", null, "Audio");
            UIFactory.VL(audio, 8f, UIFactory.Pad(24, 24, 16, 16), TextAnchor.UpperCenter, true, true, true, false);
            _music = SliderRow(audio.transform, "icon_music", "Музыка", KeyMusic, DefMusic);
            _sfx = SliderRow(audio.transform, "icon_sound", "Звуки", KeySfx, DefSfx);
            _mute = UIFactory.Btn(audio.transform, UIFactory.BtnGray, "Звук выключен", "icon_sound", ToggleMute, 32, 44f);
            UIFactory.LE(_mute.bg, -1, 88);
            UpdateMuteButton();

            var save = UIFactory.Btn(Window, UIFactory.BtnGreen, "Сохранить", "icon_check", () =>
            {
                if (gm == null) return;
                gm.SaveGame();
                UIRoot.Toast("Игра сохранена");
            }, 40, 60f);
            UIFactory.LE(save.bg, -1, 104);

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
            UIFactory.LE(reset.bg, -1, 104);

            var sep = UIFactory.Img(Window, null, new Color(0.55f, 0.36f, 0.18f, 0.25f), "Separator");
            UIFactory.LE(sep, -1, 4);

            var test = UIFactory.Btn(Window, UIFactory.BtnBlue, "+1000 монет (тест)", "icon_coin", () =>
            {
                if (gm != null) gm.DebugAddCoins(1000);
            }, 38, 60f);
            UIFactory.LE(test.bg, -1, 96);

            var ver = UIFactory.Txt(Window, "Ферма-Тайкун • автосохранение каждые 15 с", 26, TS.Muted, TextAnchor.MiddleCenter);
            UIFactory.LE(ver, -1, 40);
        }

        // ------------------------------------------------------------------ audio

        Slider SliderRow(Transform parent, string icon, string label, string key, float def)
        {
            var row = UIFactory.Row(parent, 16f, TextAnchor.MiddleLeft, "Row_" + key);
            UIFactory.LE(row, -1, 72);
            UIFactory.Icon(row, icon, 52f);
            var t = UIFactory.Txt(row, label, 32, TS.Dark, TextAnchor.MiddleLeft, true);
            UIFactory.LE(t, 150, 60);
            var slider = BuildSlider(row);
            UIFactory.LE(slider, 300, 56, 1, -1, 160, 56);
            var pct = UIFactory.Txt(row, "", 28, TS.Muted, TextAnchor.MiddleRight, true);
            UIFactory.LE(pct, 76, 56);
            slider.SetValueWithoutNotify(Mathf.Clamp01(PlayerPrefs.GetFloat(key, def)));
            pct.text = Mathf.RoundToInt(slider.value * 100f) + "%";
            slider.onValueChanged.AddListener(v =>
            {
                PlayerPrefs.SetFloat(key, Mathf.Clamp01(v));
                pct.text = Mathf.RoundToInt(v * 100f) + "%";
                _prefsDirty = true;
                _saveTimer = 0.5f;
                // moving a slider up while muted un-mutes (what players expect)
                if (v > 0.001f && PlayerPrefs.GetInt(KeyMuted, 0) != 0)
                {
                    PlayerPrefs.SetInt(KeyMuted, 0);
                    UpdateMuteButton();
                }
            });
            return slider;
        }

        /// <summary>uGUI Slider built from code: rounded track, colored fill, round white knob.</summary>
        static Slider BuildSlider(Transform parent)
        {
            var root = UIFactory.Rect("Slider", parent);
            var bg = UIFactory.Img(root, "ui_bar_bg", null, "Track");
            bg.rectTransform.anchorMin = new Vector2(0f, 0.5f);
            bg.rectTransform.anchorMax = new Vector2(1f, 0.5f);
            bg.rectTransform.offsetMin = new Vector2(0f, -12f);
            bg.rectTransform.offsetMax = new Vector2(0f, 12f);
            bg.raycastTarget = true;

            var fillArea = UIFactory.Rect("FillArea", root);
            fillArea.anchorMin = new Vector2(0f, 0.5f);
            fillArea.anchorMax = new Vector2(1f, 0.5f);
            fillArea.offsetMin = new Vector2(4f, -8f);
            fillArea.offsetMax = new Vector2(-4f, 8f);
            var fill = UIFactory.Img(fillArea, "ui_bar_fill", UIColors.BarGreen, "Fill");
            fill.rectTransform.sizeDelta = Vector2.zero;

            var handleArea = UIFactory.Rect("HandleArea", root);
            UIFactory.Stretch(handleArea, 22, 22, 0, 0);
            var handle = UIFactory.Img(handleArea, "ui_circle", null, "Knob");
            handle.rectTransform.sizeDelta = new Vector2(52f, 0f);
            handle.raycastTarget = true;

            var s = root.gameObject.AddComponent<Slider>();
            s.fillRect = fill.rectTransform;
            s.handleRect = handle.rectTransform;
            s.targetGraphic = handle;
            s.direction = Slider.Direction.LeftToRight;
            s.minValue = 0f;
            s.maxValue = 1f;
            s.transition = Selectable.Transition.None;
            s.navigation = new Navigation { mode = Navigation.Mode.None };
            return s;
        }

        void ToggleMute()
        {
            bool muted = PlayerPrefs.GetInt(KeyMuted, 0) != 0;
            PlayerPrefs.SetInt(KeyMuted, muted ? 0 : 1);
            PlayerPrefs.Save();
            _prefsDirty = false;
            UpdateMuteButton();
            UIAnim.Punch(_mute.rt, 0.08f, 0.2f);
        }

        void UpdateMuteButton()
        {
            if (_mute == null) return;
            bool muted = PlayerPrefs.GetInt(KeyMuted, 0) != 0;
            _mute.bgSprite = muted ? UIFactory.BtnRed : UIFactory.BtnBlue;
            _mute.bg.sprite = SpriteLibrary.Get(_mute.bgSprite);
            _mute.SetLabel(muted ? "Звук выключен" : "Звук включён");
        }

        protected override void OnOpen()
        {
            if (_music != null) _music.SetValueWithoutNotify(Mathf.Clamp01(PlayerPrefs.GetFloat(KeyMusic, DefMusic)));
            if (_sfx != null) _sfx.SetValueWithoutNotify(Mathf.Clamp01(PlayerPrefs.GetFloat(KeySfx, DefSfx)));
            UpdateMuteButton();
        }

        protected override void LiveUpdate()
        {
            // write to disk once the slider has rested for a moment (not on every drag frame)
            if (!_prefsDirty) return;
            _saveTimer -= Time.unscaledDeltaTime;
            if (_saveTimer <= 0f)
            {
                _prefsDirty = false;
                PlayerPrefs.Save();
            }
        }

        protected override void OnClose()
        {
            if (_prefsDirty)
            {
                _prefsDirty = false;
                PlayerPrefs.Save();
            }
        }
    }
}
