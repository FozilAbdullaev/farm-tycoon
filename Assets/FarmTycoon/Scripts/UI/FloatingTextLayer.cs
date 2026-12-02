using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>"+3 [wheat]" texts that rise and fade from a world position.</summary>
    public class FloatingTextLayer : MonoBehaviour
    {
        RectTransform _rt;
        float _lastSpawnTime = -10f;
        Vector3 _lastWorld;
        int _stack;

        public static FloatingTextLayer Create(RectTransform parent)
        {
            var rt = UIFactory.Rect("FloatingTexts", parent);
            UIFactory.Stretch(rt);
            var cg = rt.gameObject.AddComponent<CanvasGroup>();
            cg.blocksRaycasts = false;
            cg.interactable = false;
            var l = rt.gameObject.AddComponent<FloatingTextLayer>();
            l._rt = rt;
            return l;
        }

        public void Spawn(Vector3 worldPos, string text, string icon)
        {
            var cam = Camera.main;
            if (cam == null || _rt == null) return;
            Vector3 screen = cam.WorldToScreenPoint(worldPos);
            if (screen.z < 0f) return;
            Vector2 local;
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(_rt, screen, null, out local)) return;

            // several texts from the same spot in quick succession: stack them
            float now = Time.unscaledTime;
            if (now - _lastSpawnTime < 0.35f && (worldPos - _lastWorld).sqrMagnitude < 1.5f) _stack++;
            else _stack = 0;
            _lastSpawnTime = now;
            _lastWorld = worldPos;
            local.y += 40f + _stack * 62f;
            local.x += UnityEngine.Random.Range(-14f, 14f);

            var row = UIFactory.Rect("Float", _rt);
            row.anchorMin = row.anchorMax = new Vector2(0.5f, 0.5f);
            row.pivot = new Vector2(0.5f, 0.5f);
            row.anchoredPosition = local;
            UIFactory.HL(row, 6f, UIFactory.Pad(0), TextAnchor.MiddleCenter, true, true, false, false);
            var fit = row.gameObject.AddComponent<ContentSizeFitter>();
            fit.horizontalFit = ContentSizeFitter.FitMode.PreferredSize;
            fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            var group = row.gameObject.AddComponent<CanvasGroup>();
            group.blocksRaycasts = false;

            var t = UIFactory.Txt(row, text ?? "", 50, TS.Title, TextAnchor.MiddleCenter, true);
            t.horizontalOverflow = HorizontalWrapMode.Overflow;
            if (!string.IsNullOrEmpty(text))
            {
                if (text.StartsWith("-")) t.color = UIColors.BadLight;
                else if (icon == "icon_coin") t.color = UIColors.Gold;
                else if (icon == "icon_xp") t.color = new Color(0.75f, 0.92f, 1f, 1f);
            }
            if (!string.IsNullOrEmpty(icon)) UIFactory.Icon(row, icon, 66f);

            Vector2 from = local;
            Vector2 to = local + new Vector2(0f, 170f);
            UIAnim.PopIn(row, 0.3f, 0.4f);
            UIAnim.Move(row, from, to, 1.4f, Ease.OutCubic);
            UIAnim.Fade(group, 1f, 0f, 0.45f, () => { if (row != null) Destroy(row.gameObject); }, 0.95f);
        }
    }
}
