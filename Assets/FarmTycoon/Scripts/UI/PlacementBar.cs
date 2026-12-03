using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Bottom-center bar shown while placing a building: hint + ✓ Поставить / ✕ Отмена.</summary>
    public class PlacementBar : MonoBehaviour
    {
        RectTransform _rt;
        CanvasGroup _group;
        UIButton _ok, _cancel;
        Text _hint, _name;
        bool _visible;
        bool _lastValid = true;
        string _lastDef;

        GameManager gm => UIRoot.GM;

        public static PlacementBar Create(RectTransform parent)
        {
            var rt = UIFactory.Rect("PlacementBar", parent);
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0f);
            rt.pivot = new Vector2(0.5f, 0f);
            rt.anchoredPosition = new Vector2(0f, 36f);
            var p = rt.gameObject.AddComponent<PlacementBar>();
            p._rt = rt;
            p.BuildUI();
            return p;
        }

        void BuildUI()
        {
            _group = gameObject.AddComponent<CanvasGroup>();
            UIFactory.VL(_rt, 16f, UIFactory.Pad(0), TextAnchor.LowerCenter, true, true, false, false);
            var fit = gameObject.AddComponent<ContentSizeFitter>();
            fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            fit.horizontalFit = ContentSizeFitter.FitMode.PreferredSize;

            // hint pill
            var hint = UIFactory.Img(_rt, "ui_panel_dark", null, "Hint");
            UIFactory.VL(hint, 2f, UIFactory.Pad(40, 40, 14, 18), TextAnchor.MiddleCenter, true, true, false, false);
            _name = UIFactory.Txt(hint.transform, "", 40, TS.Title, TextAnchor.MiddleCenter, true);
            _name.horizontalOverflow = HorizontalWrapMode.Overflow;
            _hint = UIFactory.Txt(hint.transform, "Перетащите здание", 32, TS.Light, TextAnchor.MiddleCenter);
            _hint.horizontalOverflow = HorizontalWrapMode.Overflow;

            var row = UIFactory.Row(_rt, 30f, TextAnchor.MiddleCenter);
            _cancel = UIFactory.Btn(row, UIFactory.BtnRed, "Отмена", "icon_close", OnCancel, 40, 60f);
            UIFactory.LE(_cancel.bg, 320, 124);
            _ok = UIFactory.Btn(row, UIFactory.BtnGreen, "Поставить", "icon_check", OnConfirm, 40, 60f);
            UIFactory.LE(_ok.bg, 360, 124);

            _group.alpha = 0f;
            _group.blocksRaycasts = false;
            gameObject.SetActive(false);
        }

        void OnConfirm()
        {
            if (gm == null) return;
            if (!gm.PlacementValid)
            {
                UIAnim.Punch(_ok.rt, 0.1f, 0.2f);
                return;
            }
            gm.ConfirmPlacement();
        }

        void OnCancel()
        {
            if (gm != null) gm.CancelPlacement();
        }

        public void SetVisible(bool on, bool instant = false)
        {
            if (on == _visible && !instant) return;
            _visible = on;
            if (on)
            {
                gameObject.SetActive(true);
                _group.blocksRaycasts = true;
                RefreshName();
                RefreshValid();
                if (instant) _group.alpha = 1f;
                else
                {
                    UIAnim.Fade(_group, _group.alpha, 1f, 0.15f);
                    UIAnim.Move(_rt, new Vector2(0f, -160f), new Vector2(0f, 36f), 0.35f, Ease.OutBack);
                }
            }
            else
            {
                _group.blocksRaycasts = false;
                UIAnim.Fade(_group, _group.alpha, 0f, 0.15f, () => { if (!_visible && this != null) gameObject.SetActive(false); });
            }
        }

        void RefreshName()
        {
            if (gm == null) return;
            string id = gm.PlacingDefId;
            _lastDef = id;
            var def = string.IsNullOrEmpty(id) ? null : Database.GetBuilding(id);
            bool moving = gm.IsMoving;
            _name.text = def != null ? (moving ? "Перемещение: " + def.name : def.name) : "Строительство";
            _ok.SetLabel(moving ? "Сюда" : "Поставить");
        }

        public void RefreshValid()
        {
            if (gm == null || _ok == null) return;
            bool valid = gm.PlacementValid;
            _ok.Interactable = valid;
            if (valid != _lastValid)
            {
                _lastValid = valid;
                _hint.text = valid ? "Перетащите здание" : "Здесь строить нельзя — перетащите здание";
                _hint.color = valid ? Color.white : UIColors.BadLight;
                if (valid) UIAnim.Punch(_ok.rt, 0.08f, 0.2f);
            }
        }

        void Update()
        {
            if (!_visible || gm == null) return;
            if (gm.PlacingDefId != _lastDef) RefreshName();
            RefreshValid(); // cheap safety poll in case validity events are coalesced
        }
    }
}
