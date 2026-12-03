using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>Compact white quest card under the HUD (top-left). Pulses + shows a claim button when complete.</summary>
    public class QuestWidget : MonoBehaviour
    {
        RectTransform _rt, _card;
        Text _title, _progress;
        UIBar _bar;
        UIButton _claim;
        UIPulse _pulse;
        Image _icon;
        CanvasGroup _group;
        string _lastTitle;
        bool _lastComplete;
        bool _dirty = true, _suppressed, _visible = true;
        float _poll;

        GameManager gm => UIRoot.GM;

        public static QuestWidget Create(RectTransform parent)
        {
            var rt = UIFactory.Rect("Quest", parent);
            rt.anchorMin = rt.anchorMax = new Vector2(0f, 1f);
            rt.pivot = new Vector2(0f, 1f);
            rt.anchoredPosition = new Vector2(16f, -HUD.Height - 8f);
            rt.sizeDelta = new Vector2(440f, 160f);
            var w = rt.gameObject.AddComponent<QuestWidget>();
            w._rt = rt;
            w.BuildUI();
            return w;
        }

        void BuildUI()
        {
            _group = gameObject.AddComponent<CanvasGroup>();
            UIFactory.VL(_rt, 8f, UIFactory.Pad(0), TextAnchor.UpperLeft, true, true, true, false);
            var fit = gameObject.AddComponent<ContentSizeFitter>();
            fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            // the pulsing card (separate object so the pulse doesn't fight the pop-in)
            var cardImg = UIFactory.Img(_rt, "ui_slot", null, "Card");
            _card = cardImg.rectTransform;
            _card.pivot = new Vector2(0.5f, 0.5f);
            cardImg.raycastTarget = true;
            UIFactory.HL(_card, 16f, UIFactory.Pad(16, 24, 16, 20), TextAnchor.MiddleLeft, true, true, false, false);
            _pulse = _card.gameObject.AddComponent<UIPulse>();
            _pulse.amount = 0.035f;
            _pulse.speed = 6f;
            _pulse.enabled = false;

            _icon = UIFactory.Icon(_card, "icon_quest", 72f);

            var col = UIFactory.Column(_card, 6f, TextAnchor.UpperLeft);
            UIFactory.LE(col, 300, -1, 1, -1);
            _title = UIFactory.Txt(col, "", 28, TS.Dark, TextAnchor.UpperLeft, true);
            var row = UIFactory.Row(col, 10f, TextAnchor.MiddleLeft);
            _bar = UIFactory.Bar(row, UIColors.BarGreen, 24f, false);
            UIFactory.LE(_bar, 200, 24, 1, -1, 80, 24);
            _progress = UIFactory.Txt(row, "0/1", 26, TS.Muted, TextAnchor.MiddleRight, true);
            _progress.horizontalOverflow = HorizontalWrapMode.Overflow;
            UIFactory.LE(_progress, 80, 32);

            _claim = UIFactory.Btn(_rt, UIFactory.BtnGreen, "Забрать +0", "icon_coin", OnClaim, 34, 48f);
            _claim.layout = UIFactory.LE(_claim.bg, -1, 88);
            _claim.SetActive(false);
        }

        void OnClaim()
        {
            if (gm == null) return;
            if (gm.ClaimQuest())
            {
                UIAnim.Punch(_claim.rt, 0.2f, 0.25f);
            }
            _dirty = true;
        }

        public void MarkDirty() { _dirty = true; }

        public void SetSuppressed(bool s)
        {
            _suppressed = s;
            _dirty = true;
        }

        void Update()
        {
            if (gm == null) return;
            _poll -= Time.unscaledDeltaTime;
            if (!_dirty && _poll > 0f) return;
            _dirty = false;
            _poll = 0.3f;

            QuestInfo q = gm.CurrentQuest;
            bool show = q != null && !_suppressed;
            if (show != _visible)
            {
                _visible = show;
                _card.gameObject.SetActive(show);
                if (!show) _claim.SetActive(false);
                if (show) UIAnim.PopIn(_card, 0.3f, 0.8f);
            }
            if (!show) return;

            bool complete = q.IsComplete;
            if (q.title != _lastTitle)
            {
                bool first = _lastTitle == null;
                _lastTitle = q.title;
                _title.text = q.title;
                if (!first) UIAnim.PopIn(_card, 0.35f, 0.7f);
                _lastComplete = !complete; // force refresh below
            }
            int target = Mathf.Max(1, q.target);
            int prog = Mathf.Clamp(q.progress, 0, target);
            _progress.text = prog + "/" + target;
            _bar.Set((float)prog / target);

            if (complete != _lastComplete)
            {
                _lastComplete = complete;
                _pulse.enabled = complete;
                _bar.SetColor(complete ? UIColors.Gold : UIColors.BarGreen);
                _claim.SetActive(complete);
                if (complete)
                {
                    _claim.SetLabel("Забрать +" + UIUtil.Num(q.rewardCoins));
                    UIAnim.PopIn(_claim.rt, 0.35f, 0.5f);
                    UIAnim.Punch(_icon.transform, 0.3f, 0.4f);
                }
            }
            else if (complete)
            {
                _claim.SetLabel("Забрать +" + UIUtil.Num(q.rewardCoins));
            }
        }
    }
}
