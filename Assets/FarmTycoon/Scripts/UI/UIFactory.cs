using System;
using System.Text;
using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    public enum TS
    {
        Light,      // white with dark outline + drop shadow (over world / colored buttons)
        Dark,       // dark brown, no effects (on cream panels)
        Title,      // white, thick outline (ribbons, big numbers)
        Muted,      // soft brown (secondary info on panels)
    }

    public static class UIColors
    {
        // Clean light style: warm charcoal text on cream/white cards, soft shadows instead of heavy outlines.
        public static readonly Color TextDark = new Color32(0x3f, 0x35, 0x2c, 0xff);
        public static readonly Color TextMuted = new Color32(0x94, 0x86, 0x76, 0xff);
        public static readonly Color OutlineC = new Color32(0x24, 0x1c, 0x14, 0xff);
        public static readonly Color Good = new Color32(0x2f, 0xa8, 0x3c, 0xff);
        public static readonly Color Bad = new Color32(0xe0, 0x45, 0x3a, 0xff);
        public static readonly Color BadLight = new Color32(0xff, 0x7a, 0x68, 0xff);
        public static readonly Color Gold = new Color32(0xff, 0xcf, 0x3a, 0xff);
        public static readonly Color Dim = new Color(0.05f, 0.07f, 0.09f, 0.45f);
        public static readonly Color BarXp = new Color32(0x5c, 0xc0, 0xff, 0xff);
        public static readonly Color BarGreen = new Color32(0x6c, 0xd0, 0x4e, 0xff);
        public static readonly Color BarOrange = new Color32(0xff, 0xa8, 0x2e, 0xff);
        public static readonly Color BarRed = new Color32(0xf0, 0x55, 0x40, 0xff);
        public static readonly Color GreyTint = new Color(0.86f, 0.85f, 0.84f, 1f);
        public static readonly Color TabOff = new Color(0.93f, 0.90f, 0.85f, 1f);
        public static readonly Color Highlight = new Color32(0xff, 0xc9, 0x3c, 0xff);

        // header strips (modal windows)
        public static readonly Color HeadGreen = new Color32(0x5c, 0xc2, 0x4c, 0xff);
        public static readonly Color HeadOrange = new Color32(0xff, 0xa3, 0x3a, 0xff);
        public static readonly Color HeadBlue = new Color32(0x4a, 0xa6, 0xef, 0xff);
        public static readonly Color HeadPurple = new Color32(0x9a, 0x7b, 0xe6, 0xff);
        public static readonly Color HeadSlate = new Color32(0x6f, 0x82, 0x96, 0xff);
        public static readonly Color HeadGold = new Color32(0xf5, 0xb9, 0x2e, 0xff);
        public static readonly Color HeadRed = new Color32(0xf0, 0x5f, 0x52, 0xff);

        // HUD
        public static readonly Color FabRim = new Color32(0xf2, 0x4f, 0x45, 0xff);
        public static readonly Color PillText = Color.white;
    }

    /// <summary>Button wrapper with icon + label and a grey disabled look.</summary>
    public class UIButton
    {
        public RectTransform rt;
        public Button button;
        public Image bg;
        public Image icon;
        public Text label;
        public string bgSprite;
        public LayoutElement layout;
        bool _interactable = true;

        public GameObject gameObject => rt.gameObject;

        public bool Interactable
        {
            get => _interactable;
            set
            {
                if (_interactable == value && button.interactable == value) return;
                _interactable = value;
                button.interactable = value;
                if (bgSprite != null && bgSprite.StartsWith("ui_button_"))
                    bg.sprite = SpriteLibrary.Get(value ? bgSprite : "ui_button_gray");
                else
                    bg.color = value ? Color.white : UIColors.GreyTint; // round / pill buttons: grey tint
                if (icon != null) icon.color = value ? Color.white : new Color(1f, 1f, 1f, 0.6f);
                if (label != null) label.color = value ? Color.white : new Color(0.93f, 0.93f, 0.93f, 1f);
            }
        }

        public void SetLabel(string s)
        {
            if (label != null && label.text != s) label.text = s;
        }

        public void SetActive(bool on)
        {
            if (rt.gameObject.activeSelf != on) rt.gameObject.SetActive(on);
        }
    }

    public static class UIFactory
    {
        public const string BtnGreen = "ui_button_green";
        public const string BtnYellow = "ui_button_yellow";
        public const string BtnRed = "ui_button_red";
        public const string BtnBlue = "ui_button_blue";
        public const string BtnGray = "ui_button_gray";

        // ------------------------------------------------------------------ basics

        public static RectTransform Rect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.layer = 5; // UI
            var rt = (RectTransform)go.transform;
            if (parent != null) rt.SetParent(parent, false);
            rt.localScale = Vector3.one;
            return rt;
        }

        public static void Stretch(RectTransform rt, float left = 0, float right = 0, float top = 0, float bottom = 0)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.offsetMin = new Vector2(left, bottom);
            rt.offsetMax = new Vector2(-right, -top);
        }

        public static void Place(RectTransform rt, Vector2 anchor, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            rt.anchorMin = anchor;
            rt.anchorMax = anchor;
            rt.pivot = pivot;
            rt.sizeDelta = size;
            rt.anchoredPosition = pos;
        }

        static bool IsSliced(string name, Sprite s)
        {
            if (s == null || string.IsNullOrEmpty(name) || !name.StartsWith("ui_")) return false;
            return s.border.sqrMagnitude > 0.01f;
        }

        public static void SetSprite(Image img, string sprite)
        {
            if (img == null) return;
            if (string.IsNullOrEmpty(sprite))
            {
                img.sprite = null;
                img.type = Image.Type.Simple;
                return;
            }
            var s = SpriteLibrary.Get(sprite);
            img.sprite = s;
            if (IsSliced(sprite, s))
            {
                img.type = Image.Type.Sliced;
                img.fillCenter = true;
            }
            else
            {
                img.type = Image.Type.Simple;
                img.preserveAspect = !sprite.StartsWith("ui_");
            }
        }

        /// <summary>Image filling its own rect (caller positions it). sprite null = solid color.</summary>
        public static Image Img(Transform parent, string sprite, Color? color = null, string name = null)
        {
            var rt = Rect(name ?? (sprite ?? "Image"), parent);
            var img = rt.gameObject.AddComponent<Image>();
            SetSprite(img, sprite);
            img.color = color ?? Color.white;
            img.raycastTarget = false;
            return img;
        }

        /// <summary>Icon with a fixed preferred size for layout groups (preserve aspect).</summary>
        public static Image Icon(Transform parent, string sprite, float size, Color? color = null)
        {
            var img = Img(parent, sprite, color, "Icon");
            img.preserveAspect = true;
            img.rectTransform.sizeDelta = new Vector2(size, size);
            LE(img, size, size);
            return img;
        }

        public static Text Txt(Transform parent, string s, int size, TS style, TextAnchor anchor = TextAnchor.MiddleCenter,
            bool bold = false)
        {
            var rt = Rect("Text", parent);
            var t = rt.gameObject.AddComponent<Text>();
            t.font = Fonts.Main;
            t.text = s;
            t.fontSize = size;
            t.alignment = anchor;
            t.fontStyle = bold ? FontStyle.Bold : FontStyle.Normal;
            t.horizontalOverflow = HorizontalWrapMode.Wrap;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            t.supportRichText = true;
            t.raycastTarget = false;
            t.lineSpacing = 0.95f;
            ApplyStyle(t, style, size);
            return t;
        }

        public static void ApplyStyle(Text t, TS style, int size)
        {
            switch (style)
            {
                case TS.Light:
                {
                    // white with a soft drop shadow and a faint thin outline (legible on light and dark backgrounds)
                    t.color = Color.white;
                    var sh = t.gameObject.AddComponent<Shadow>();
                    sh.effectColor = new Color(0f, 0f, 0f, 0.28f);
                    sh.effectDistance = new Vector2(0f, -Mathf.Max(1.5f, size * 0.06f));
                    var o = t.gameObject.AddComponent<Outline>();
                    o.effectColor = new Color(0.10f, 0.08f, 0.06f, 0.38f);
                    float d = Mathf.Max(1f, size * 0.035f);
                    o.effectDistance = new Vector2(d, -d);
                    break;
                }
                case TS.Title:
                {
                    // bold white for header strips, badges and floating numbers over the world
                    t.color = Color.white;
                    t.fontStyle = FontStyle.Bold;
                    var sh = t.gameObject.AddComponent<Shadow>();
                    sh.effectColor = new Color(0f, 0f, 0f, 0.32f);
                    sh.effectDistance = new Vector2(0f, -Mathf.Max(2f, size * 0.07f));
                    var o = t.gameObject.AddComponent<Outline>();
                    o.effectColor = new Color(0.12f, 0.09f, 0.06f, 0.5f);
                    float d = Mathf.Max(1.5f, size * 0.045f);
                    o.effectDistance = new Vector2(d, -d);
                    break;
                }
                case TS.Muted:
                    t.color = UIColors.TextMuted;
                    break;
                default:
                    t.color = UIColors.TextDark;
                    break;
            }
        }

        /// <summary>Single-line text that shrinks to fit (best fit).</summary>
        public static Text FitTxt(Transform parent, string s, int size, TS style, TextAnchor anchor = TextAnchor.MiddleCenter,
            bool bold = false, int minSize = 18)
        {
            var t = Txt(parent, s, size, style, anchor, bold);
            t.resizeTextForBestFit = true;
            t.resizeTextMinSize = Mathf.Min(minSize, size);
            t.resizeTextMaxSize = size;
            t.horizontalOverflow = HorizontalWrapMode.Wrap;
            t.verticalOverflow = VerticalWrapMode.Truncate;
            return t;
        }

        // ------------------------------------------------------------------ layout helpers

        public static LayoutElement LE(Component c, float prefW = -1, float prefH = -1, float flexW = -1, float flexH = -1,
            float minW = -1, float minH = -1)
        {
            var le = c.GetComponent<LayoutElement>();
            if (le == null) le = c.gameObject.AddComponent<LayoutElement>();
            le.preferredWidth = prefW;
            le.preferredHeight = prefH;
            le.flexibleWidth = flexW;
            le.flexibleHeight = flexH;
            le.minWidth = minW;
            le.minHeight = minH;
            return le;
        }

        public static void IgnoreLayout(Component c)
        {
            var le = c.GetComponent<LayoutElement>();
            if (le == null) le = c.gameObject.AddComponent<LayoutElement>();
            le.ignoreLayout = true;
        }

        public static VerticalLayoutGroup VL(Component c, float spacing, RectOffset pad = null,
            TextAnchor align = TextAnchor.UpperCenter, bool controlW = true, bool controlH = true, bool expandW = true,
            bool expandH = false)
        {
            var g = c.gameObject.AddComponent<VerticalLayoutGroup>();
            g.spacing = spacing;
            g.padding = pad ?? new RectOffset(0, 0, 0, 0);
            g.childAlignment = align;
            g.childControlWidth = controlW;
            g.childControlHeight = controlH;
            g.childForceExpandWidth = expandW;
            g.childForceExpandHeight = expandH;
            return g;
        }

        public static HorizontalLayoutGroup HL(Component c, float spacing, RectOffset pad = null,
            TextAnchor align = TextAnchor.MiddleCenter, bool controlW = true, bool controlH = true, bool expandW = false,
            bool expandH = false)
        {
            var g = c.gameObject.AddComponent<HorizontalLayoutGroup>();
            g.spacing = spacing;
            g.padding = pad ?? new RectOffset(0, 0, 0, 0);
            g.childAlignment = align;
            g.childControlWidth = controlW;
            g.childControlHeight = controlH;
            g.childForceExpandWidth = expandW;
            g.childForceExpandHeight = expandH;
            return g;
        }

        public static RectOffset Pad(int all) { return new RectOffset(all, all, all, all); }
        public static RectOffset Pad(int l, int r, int t, int b) { return new RectOffset(l, r, t, b); }

        /// <summary>Horizontal row container (sizes to content when inside a layout group).</summary>
        public static RectTransform Row(Transform parent, float spacing, TextAnchor align = TextAnchor.MiddleCenter, string name = "Row")
        {
            var rt = Rect(name, parent);
            HL(rt, spacing, null, align);
            return rt;
        }

        public static RectTransform Column(Transform parent, float spacing, TextAnchor align = TextAnchor.UpperCenter, string name = "Column")
        {
            var rt = Rect(name, parent);
            VL(rt, spacing, null, align, true, true, true, false);
            return rt;
        }

        public static RectTransform Spacer(Transform parent, float w = 0, float h = 0, float flexW = -1, float flexH = -1)
        {
            var rt = Rect("Spacer", parent);
            LE(rt, w, h, flexW, flexH, w, h);
            return rt;
        }

        /// <summary>Icon followed by a label in a row.</summary>
        public static Text IconText(Transform parent, string icon, string text, int size, float iconSize, TS style,
            out RectTransform row, float spacing = 8f)
        {
            row = Row(parent, spacing, TextAnchor.MiddleLeft, "IconText");
            Icon(row, icon, iconSize);
            var t = Txt(row, text, size, style, TextAnchor.MiddleLeft, true);
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            return t;
        }

        public static void ClearChildren(Transform t)
        {
            for (int i = t.childCount - 1; i >= 0; i--)
            {
                var c = t.GetChild(i).gameObject;
                c.SetActive(false);
                UnityEngine.Object.Destroy(c);
            }
        }

        // ------------------------------------------------------------------ widgets

        public static UIButton Btn(Transform parent, string bgSprite, string label, string icon, Action onClick,
            int fontSize = 40, float iconSize = 64f)
        {
            var b = new UIButton();
            b.rt = Rect("Btn_" + (label ?? icon ?? "x"), parent);
            b.bgSprite = bgSprite;
            b.bg = b.rt.gameObject.AddComponent<Image>();
            SetSprite(b.bg, bgSprite);
            b.bg.raycastTarget = true;
            b.button = b.rt.gameObject.AddComponent<Button>();
            b.button.transition = Selectable.Transition.None;
            b.button.targetGraphic = b.bg;
            var nav = new Navigation { mode = Navigation.Mode.None };
            b.button.navigation = nav;
            if (onClick != null) b.button.onClick.AddListener(() => onClick());
            b.rt.gameObject.AddComponent<PressScale>();

            // content: padding leaves room for the bottom "lip" of the button sprite (8-pt grid)
            HL(b.rt, 12f, Pad(24, 24, 4, 12), TextAnchor.MiddleCenter, true, true, false, false);
            if (!string.IsNullOrEmpty(icon)) b.icon = Icon(b.rt, icon, iconSize);
            if (!string.IsNullOrEmpty(label))
            {
                b.label = Txt(b.rt, label, fontSize, TS.Light, TextAnchor.MiddleCenter, true);
                b.label.horizontalOverflow = HorizontalWrapMode.Overflow;
            }
            return b;
        }

        /// <summary>Square-ish icon button (icon only, optional caption under the icon inside the button).</summary>
        public static UIButton IconBtn(Transform parent, string bgSprite, string icon, float size, Action onClick,
            string caption = null, int captionSize = 26)
        {
            var b = new UIButton();
            b.rt = Rect("IconBtn_" + icon, parent);
            b.rt.sizeDelta = new Vector2(size, size);
            b.bgSprite = bgSprite;
            b.bg = b.rt.gameObject.AddComponent<Image>();
            SetSprite(b.bg, bgSprite);
            b.bg.raycastTarget = true;
            b.button = b.rt.gameObject.AddComponent<Button>();
            b.button.transition = Selectable.Transition.None;
            b.button.targetGraphic = b.bg;
            b.button.navigation = new Navigation { mode = Navigation.Mode.None };
            if (onClick != null) b.button.onClick.AddListener(() => onClick());
            b.rt.gameObject.AddComponent<PressScale>();

            bool hasCaption = !string.IsNullOrEmpty(caption);
            float isz = hasCaption ? size * 0.62f : size * 0.66f;
            b.icon = Img(b.rt, icon, null, "Icon");
            b.icon.preserveAspect = true;
            Place(b.icon.rectTransform, new Vector2(0.5f, hasCaption ? 0.6f : 0.55f), new Vector2(0.5f, 0.5f), Vector2.zero,
                new Vector2(isz, isz));
            if (hasCaption)
            {
                b.label = Txt(b.rt, caption, captionSize, TS.Light, TextAnchor.MiddleCenter, true);
                b.label.horizontalOverflow = HorizontalWrapMode.Overflow;
                Place(b.label.rectTransform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, size * 0.07f),
                    new Vector2(size, captionSize + 8));
            }
            return b;
        }

        /// <summary>
        /// Round floating action button: white disc with a colored rim (ui_ring tinted), icon in the middle and an
        /// optional caption pill under it. bgSprite of the returned button is "ui_circle" (disabled = grey disc).
        /// </summary>
        public static UIButton RoundBtn(Transform parent, string icon, float size, Color rim, Action onClick,
            string caption = null, int captionSize = 24)
        {
            var b = new UIButton();
            b.rt = Rect("RoundBtn_" + icon, parent);
            b.rt.sizeDelta = new Vector2(size, size);
            b.bgSprite = "ui_circle";
            b.bg = b.rt.gameObject.AddComponent<Image>();
            SetSprite(b.bg, "ui_circle");
            b.bg.raycastTarget = true;
            b.button = b.rt.gameObject.AddComponent<Button>();
            b.button.transition = Selectable.Transition.None;
            b.button.targetGraphic = b.bg;
            b.button.navigation = new Navigation { mode = Navigation.Mode.None };
            if (onClick != null) b.button.onClick.AddListener(() => onClick());
            b.rt.gameObject.AddComponent<PressScale>();

            var ring = Img(b.rt, "ui_ring", rim, "Rim");
            Stretch(ring.rectTransform);
            b.icon = Img(b.rt, icon, null, "Icon");
            b.icon.preserveAspect = true;
            Place(b.icon.rectTransform, new Vector2(0.5f, 0.52f), new Vector2(0.5f, 0.5f), Vector2.zero,
                new Vector2(size * 0.52f, size * 0.52f));
            if (!string.IsNullOrEmpty(caption))
            {
                var pill = Img(b.rt, "ui_panel_dark", null, "CaptionBg");
                Place(pill.rectTransform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0.5f), new Vector2(0f, 4f),
                    new Vector2(Mathf.Max(size * 0.9f, caption.Length * captionSize * 0.62f + 28f), captionSize + 16f));
                b.label = Txt(pill.transform, caption, captionSize, TS.Light, TextAnchor.MiddleCenter, true);
                b.label.horizontalOverflow = HorizontalWrapMode.Overflow;
                Stretch(b.label.rectTransform, 0, 0, 0, 2);
            }
            return b;
        }

        /// <summary>Dark translucent rounded pill (HUD resources, toasts, captions).</summary>
        public static Image Pill(Transform parent, string name = "Pill")
        {
            return Img(parent, "ui_panel_dark", null, name);
        }

        /// <summary>Progress bar. Height is set via LayoutElement (when in a layout) and sizeDelta.</summary>
        public static UIBar Bar(Transform parent, Color fillColor, float height, bool withLabel, int labelSize = 26)
        {
            var rt = Rect("Bar", parent);
            rt.sizeDelta = new Vector2(300f, height);
            LE(rt, -1, height, 1, -1, 40, height);
            var bg = rt.gameObject.AddComponent<Image>();
            SetSprite(bg, "ui_bar_bg");
            bg.raycastTarget = false;
            var fill = Img(rt, "ui_bar_fill", fillColor, "Fill");
            var bar = rt.gameObject.AddComponent<UIBar>();
            bar.background = bg;
            bar.fill = fill;
            bar.inset = Mathf.Clamp(height * 0.12f, 3f, 6f);
            bar.minFillWidth = Mathf.Min(28f, height * 0.9f);
            if (withLabel)
            {
                var t = Txt(rt, "", labelSize, TS.Light, TextAnchor.MiddleCenter, true);
                t.horizontalOverflow = HorizontalWrapMode.Overflow;
                Stretch(t.rectTransform);
                bar.label = t;
            }
            bar.Set(0f, true);
            return bar;
        }

        /// <summary>Vertical scroll view. Returns the content transform (VerticalLayoutGroup + ContentSizeFitter).</summary>
        public static RectTransform Scroll(Transform parent, out ScrollRect sr, float spacing = 14f, RectOffset pad = null,
            bool addVerticalLayout = true)
        {
            var root = Rect("Scroll", parent);
            sr = root.gameObject.AddComponent<ScrollRect>();
            var vp = Rect("Viewport", root);
            Stretch(vp);
            var vpImg = vp.gameObject.AddComponent<Image>();
            vpImg.color = new Color(1f, 1f, 1f, 0f);
            vpImg.raycastTarget = true;
            vp.gameObject.AddComponent<RectMask2D>();
            var content = Rect("Content", vp);
            content.anchorMin = new Vector2(0f, 1f);
            content.anchorMax = new Vector2(1f, 1f);
            content.pivot = new Vector2(0.5f, 1f);
            content.sizeDelta = Vector2.zero;
            content.anchoredPosition = Vector2.zero;
            if (addVerticalLayout)
                VL(content, spacing, pad ?? Pad(6, 6, 8, 16), TextAnchor.UpperCenter, true, true, true, false);
            var fit = content.gameObject.AddComponent<ContentSizeFitter>();
            fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            fit.horizontalFit = ContentSizeFitter.FitMode.Unconstrained;
            sr.viewport = vp;
            sr.content = content;
            sr.horizontal = false;
            sr.vertical = true;
            sr.movementType = ScrollRect.MovementType.Elastic;
            sr.elasticity = 0.1f;
            sr.inertia = true;
            sr.decelerationRate = 0.135f;
            sr.scrollSensitivity = 40f;
            return content;
        }

        /// <summary>Panel-ish card background (inset slot sprite) with a layout group.</summary>
        public static Image Card(Transform parent, string sprite = "ui_slot", Color? color = null, string name = "Card")
        {
            var img = Img(parent, sprite, color, name);
            return img;
        }

        /// <summary>Red notification badge with a number, anchored to the top-right of parent.</summary>
        public static Text Badge(Transform parent, out Image badgeImg, float size = 58f)
        {
            badgeImg = Img(parent, "ui_badge", null, "Badge");
            Place(badgeImg.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-14f, -14f),
                new Vector2(size, size));
            IgnoreLayout(badgeImg);
            var t = Txt(badgeImg.transform, "0", Mathf.RoundToInt(size * 0.58f), TS.Light, TextAnchor.MiddleCenter, true);
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            Stretch(t.rectTransform, 0, 0, 0, 3);
            return t;
        }
    }

    public static class UIUtil
    {
        /// <summary>12345 -> "12 345" (narrow no-break space grouping).</summary>
        public static string Num(long v)
        {
            bool neg = v < 0;
            ulong u = neg ? (ulong)(-(v + 1)) + 1UL : (ulong)v;
            string s = u.ToString();
            if (s.Length <= 4) return neg ? "-" + s : s;
            var sb = new StringBuilder();
            int first = s.Length % 3;
            if (first > 0) sb.Append(s, 0, first);
            for (int i = first; i < s.Length; i += 3)
            {
                if (sb.Length > 0) sb.Append(' ');
                sb.Append(s, i, 3);
            }
            return neg ? "-" + sb : sb.ToString();
        }

        /// <summary>Seconds -> "0:42", "12:05", "1:02:03".</summary>
        public static string Time(float seconds)
        {
            if (float.IsNaN(seconds) || seconds < 0f) seconds = 0f;
            int s = Mathf.CeilToInt(seconds);
            int h = s / 3600, m = (s / 60) % 60, sec = s % 60;
            if (h > 0) return h + ":" + m.ToString("00") + ":" + sec.ToString("00");
            return m + ":" + sec.ToString("00");
        }

        public static string Colorize(string s, Color c)
        {
            return "<color=#" + ColorUtility.ToHtmlStringRGB(c) + ">" + s + "</color>";
        }

        public static string ItemIcon(string itemId)
        {
            if (string.IsNullOrEmpty(itemId)) return "icon_coin";
            var def = Database.GetItem(itemId);
            if (def != null && !string.IsNullOrEmpty(def.icon)) return def.icon;
            return "icon_" + itemId;
        }

        public static string ItemName(string itemId)
        {
            var def = Database.GetItem(itemId);
            return def != null ? def.name : itemId;
        }

        public static string CropIcon(CropDef c)
        {
            return c == null ? "icon_wheat" : ItemIcon(c.itemId);
        }
    }
}
