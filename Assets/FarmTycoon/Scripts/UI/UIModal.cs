using System;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>
    /// Base class for every modal window: full-screen dim (tap outside closes), a cream 9-sliced window
    /// inside the safe area with a ribbon title and a round close button, pop-in / fade animations.
    /// The window itself is a VerticalLayoutGroup: subclasses add their content directly to <see cref="Window"/>.
    /// </summary>
    public class UIModal : MonoBehaviour
    {
        public RectTransform Window;
        public CanvasGroup Group;
        public Image Dim;
        public Text TitleText;
        public RectTransform Ribbon;
        public UIButton CloseButton;
        public FitSize Fit;
        public bool closeOnDimTap = true;
        public bool IsOpen { get; private set; }

        protected bool dirty;

        protected GameManager gm => UIRoot.GM;

        /// <summary>
        /// Creates the modal skeleton. maxH &lt;= 0 means "auto height" (window wraps its content).
        /// </summary>
        public static T Create<T>(string name, string title, float maxW, float maxH, bool showClose = true) where T : UIModal
        {
            var root = UIFactory.Rect(name, UIRoot.ModalLayer);
            UIFactory.Stretch(root);
            var m = root.gameObject.AddComponent<T>();
            m.Group = root.gameObject.AddComponent<CanvasGroup>();

            m.Dim = UIFactory.Img(root, null, UIColors.Dim, "Dim");
            UIFactory.Stretch(m.Dim.rectTransform, -10, -10, -10, -10);
            m.Dim.raycastTarget = true;
            var catcher = m.Dim.gameObject.AddComponent<ClickCatcher>();
            catcher.onClick = () => { if (m.closeOnDimTap) m.Close(); };

            var safe = UIFactory.Rect("Safe", root);
            UIFactory.Stretch(safe);
            safe.gameObject.AddComponent<SafeArea>();

            var win = UIFactory.Rect("Window", safe);
            win.anchorMin = win.anchorMax = new Vector2(0.5f, 0.5f);
            win.pivot = new Vector2(0.5f, 0.5f);
            win.anchoredPosition = new Vector2(0f, -10f);
            win.sizeDelta = new Vector2(Mathf.Min(maxW, 1000f), maxH > 0 ? maxH : 600f);
            var bg = win.gameObject.AddComponent<Image>();
            UIFactory.SetSprite(bg, "ui_panel");
            bg.raycastTarget = true; // swallow clicks so they don't reach the dim
            m.Window = win;

            m.Fit = win.gameObject.AddComponent<FitSize>();
            m.Fit.maxWidth = maxW;
            m.Fit.maxHeight = maxH > 0 ? maxH : 99999f;
            m.Fit.marginX = 48f;
            m.Fit.marginY = 150f;
            m.Fit.fitHeight = maxH > 0;

            bool hasTitle = !string.IsNullOrEmpty(title);
            UIFactory.VL(win, 18f, UIFactory.Pad(44, 44, hasTitle ? 92 : 56, 44), TextAnchor.UpperCenter, true, true, true, false);
            if (maxH <= 0)
            {
                var fit = win.gameObject.AddComponent<ContentSizeFitter>();
                fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
                fit.horizontalFit = ContentSizeFitter.FitMode.Unconstrained;
            }

            if (hasTitle)
            {
                var ribbonImg = UIFactory.Img(win, "ui_button_yellow", null, "Ribbon");
                m.Ribbon = ribbonImg.rectTransform;
                UIFactory.IgnoreLayout(ribbonImg);
                UIFactory.Place(m.Ribbon, new Vector2(0.5f, 1f), new Vector2(0.5f, 0.5f), new Vector2(0f, 4f), new Vector2(560f, 108f));
                m.TitleText = UIFactory.FitTxt(m.Ribbon, title, 50, TS.Title, TextAnchor.MiddleCenter, true, 28);
                UIFactory.Stretch(m.TitleText.rectTransform, 24, 24, 4, 16);
            }

            if (showClose)
            {
                m.CloseButton = UIFactory.IconBtn(win, UIFactory.BtnRed, "icon_close", 96f, () => m.Close());
                UIFactory.IgnoreLayout(m.CloseButton.bg);
                UIFactory.Place(m.CloseButton.rt, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-30f, -30f),
                    new Vector2(96f, 96f));
            }

            root.gameObject.SetActive(false);
            return m;
        }

        public void SetTitle(string title)
        {
            if (TitleText != null) TitleText.text = title;
        }

        /// <summary>Remaining height available for scrollable content in auto-height windows.</summary>
        protected float AvailableHeight(float reserved)
        {
            float ph = Fit != null ? Fit.ParentHeight : 1920f;
            return Mathf.Max(220f, ph - 150f - reserved);
        }

        public void Open()
        {
            bool wasOpen = IsOpen;
            IsOpen = true;
            gameObject.SetActive(true);
            transform.SetAsLastSibling();
            UIRoot.PushModal(this);
            Group.blocksRaycasts = true;
            Group.interactable = true;
            if (Ribbon != null) Ribbon.SetAsLastSibling();          // decorations always on top of content
            if (CloseButton != null) CloseButton.rt.SetAsLastSibling();
            OnOpen();
            dirty = true;
            Update(); // build content right away (no empty first frame)
            if (Fit != null) Fit.Apply();
            if (!wasOpen || Group.alpha < 1f)
            {
                UIAnim.Fade(Group, Group.alpha, 1f, 0.15f);
                UIAnim.PopIn(Window, 0.32f, 0.82f);
            }
            else
            {
                UIAnim.Punch(Window, 0.04f, 0.2f);
            }
        }

        public void Close()
        {
            if (!IsOpen) return;
            IsOpen = false;
            UIRoot.PopModal(this);
            Group.blocksRaycasts = false;
            Group.interactable = false;
            OnClose();
            var win = Window;
            UIAnim.Scale(win, win.localScale, new Vector3(0.9f, 0.9f, 1f), 0.14f, Ease.InQuad);
            UIAnim.Fade(Group, Group.alpha, 0f, 0.14f, () =>
            {
                if (!IsOpen && this != null)
                {
                    gameObject.SetActive(false);
                    if (win != null) win.localScale = Vector3.one;
                }
            });
        }

        /// <summary>Called by UIRoot when any game data changed.</summary>
        public virtual void MarkDirty() { dirty = true; }

        protected virtual void OnOpen() { }
        protected virtual void OnClose() { }

        /// <summary>Subclasses: rebuild/refresh when dirty; update live values every frame.</summary>
        protected virtual void Refresh() { }
        protected virtual void LiveUpdate() { }

        protected virtual void Update()
        {
            if (!IsOpen || gm == null) return;
            try
            {
                if (dirty)
                {
                    dirty = false;
                    Refresh();
                }
                LiveUpdate();
            }
            catch (Exception e)
            {
                Debug.LogException(e);
            }
        }
    }
}
