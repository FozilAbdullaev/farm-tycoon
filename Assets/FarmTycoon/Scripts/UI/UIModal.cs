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

        /// <summary>Height of the colored header strip (canvas units).</summary>
        public const float HeaderHeight = 104f;
        /// <summary>Side inset of the ui_panel fill inside its sprite (4 px at PPU 128 → canvas units).</summary>
        const float PanelInsetX = 3f;

        static Color HeaderColorFor(string name)
        {
            switch (name)
            {
                case "ShopPanel": return UIColors.HeadGreen;
                case "BuildingPanel": return UIColors.HeadOrange;
                case "WarehousePanel": return UIColors.HeadGold;
                case "OrdersPanel": return UIColors.HeadBlue;
                case "WorkersPanel": return UIColors.HeadPurple;
                case "SettingsPanel": return UIColors.HeadSlate;
                case "LevelUpPopup": return UIColors.HeadGold;
                default: return UIColors.HeadBlue;
            }
        }

        /// <summary>Recolor the header strip (and the close icon) at runtime, e.g. for a destructive confirm.</summary>
        public void SetHeaderColor(Color c)
        {
            if (Ribbon == null) return;
            var imgs = Ribbon.GetComponentsInChildren<Image>(true);
            for (int i = 0; i < imgs.Length; i++) imgs[i].color = c;
            if (CloseButton != null && CloseButton.icon != null) CloseButton.icon.color = c * 0.85f + Color.black * 0.15f;
        }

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
            win.anchoredPosition = new Vector2(0f, -8f);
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
            UIFactory.VL(win, 16f, UIFactory.Pad(40, 40, hasTitle ? (int)HeaderHeight + 32 : 48, 40), TextAnchor.UpperCenter,
                true, true, true, false);
            if (maxH <= 0)
            {
                var fit = win.gameObject.AddComponent<ContentSizeFitter>();
                fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
                fit.horizontalFit = ContentSizeFitter.FitMode.Unconstrained;
            }

            if (hasTitle)
            {
                // Colored header strip: same 9-sliced card sprite tinted (its rounded top corners match the window),
                // plus a flat filler that squares off its bottom edge.
                Color head = HeaderColorFor(name);
                var headImg = UIFactory.Img(win, "ui_panel", head, "Header");
                m.Ribbon = headImg.rectTransform;
                UIFactory.IgnoreLayout(headImg);
                m.Ribbon.anchorMin = new Vector2(0f, 1f);
                m.Ribbon.anchorMax = new Vector2(1f, 1f);
                m.Ribbon.pivot = new Vector2(0.5f, 1f);
                m.Ribbon.offsetMin = new Vector2(0f, -HeaderHeight - 8f);
                m.Ribbon.offsetMax = new Vector2(0f, 0f);
                var filler = UIFactory.Img(m.Ribbon, null, head, "Square");
                filler.rectTransform.anchorMin = new Vector2(0f, 0f);
                filler.rectTransform.anchorMax = new Vector2(1f, 0f);
                filler.rectTransform.pivot = new Vector2(0.5f, 0f);
                filler.rectTransform.offsetMin = new Vector2(PanelInsetX, 8f);
                filler.rectTransform.offsetMax = new Vector2(-PanelInsetX, 48f);
                m.TitleText = UIFactory.FitTxt(m.Ribbon, title, 46, TS.Title, TextAnchor.MiddleCenter, true, 26);
                UIFactory.Stretch(m.TitleText.rectTransform, 112, 112, 4, 10);
            }

            if (showClose)
            {
                m.CloseButton = UIFactory.RoundBtn(win, "ui_ico_close", 76f, Color.white, () => m.Close());
                m.CloseButton.icon.color = hasTitle ? HeaderColorFor(name) * 0.85f + Color.black * 0.15f : UIColors.TextMuted;
                m.CloseButton.icon.rectTransform.sizeDelta = new Vector2(38f, 38f);
                UIFactory.IgnoreLayout(m.CloseButton.bg);
                float cy = hasTitle ? -HeaderHeight * 0.5f - 2f : -44f;
                UIFactory.Place(m.CloseButton.rt, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-62f, cy),
                    new Vector2(76f, 76f));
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
