using UnityEngine;
using UnityEngine.UI;

namespace FarmTycoon.UI
{
    /// <summary>
    /// Juice for GameManager.OnItemsGained: a few item/coin icons burst out at the world position and fly along a
    /// curve into the matching HUD pill (coins → coin pill, wood → wood pill, xp → level star, other items → storage),
    /// which then gets a little punch. Lives in the FloatLayer, never blocks input.
    /// </summary>
    public class FlyingIconLayer : MonoBehaviour
    {
        const int MaxLive = 40;
        RectTransform _rt;
        int _live;

        public static FlyingIconLayer Create(RectTransform parent)
        {
            var rt = UIFactory.Rect("FlyingIcons", parent);
            UIFactory.Stretch(rt);
            var cg = rt.gameObject.AddComponent<CanvasGroup>();
            cg.blocksRaycasts = false;
            cg.interactable = false;
            var l = rt.gameObject.AddComponent<FlyingIconLayer>();
            l._rt = rt;
            return l;
        }

        /// <summary>From a world position (harvest, collect, order…). id: item id, "coins" or "xp".</summary>
        public void SpawnFromWorld(Vector3 worldPos, string id, int amount)
        {
            var cam = Camera.main;
            if (cam == null || _rt == null) return;
            Vector3 screen = cam.WorldToScreenPoint(worldPos);
            if (screen.z < 0f) return;
            SpawnFromScreen(screen, id, amount);
        }

        /// <summary>From a UI element (e.g. the daily reward claim button).</summary>
        public void SpawnFromUI(RectTransform from, string id, int amount)
        {
            if (from == null) return;
            SpawnFromScreen(RectTransformUtility.WorldToScreenPoint(null, from.position), id, amount);
        }

        void SpawnFromScreen(Vector2 screen, string id, int amount)
        {
            if (_rt == null || amount <= 0 || string.IsNullOrEmpty(id)) return;
            var hud = UIRoot.Hud;
            RectTransform target = hud != null ? hud.TargetFor(id) : null;
            if (target == null) return;
            Vector2 start, end;
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(_rt, screen, null, out start)) return;
            Vector2 targetScreen = RectTransformUtility.WorldToScreenPoint(null, target.position);
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(_rt, targetScreen, null, out end)) return;

            bool coins = id == "coins";
            bool xp = id == "xp";
            string icon = coins ? "icon_coin" : xp ? "icon_xp" : UIUtil.ItemIcon(id);
            int n = coins ? Mathf.Clamp(1 + amount / 25, 2, 7) : Mathf.Clamp(amount, 1, 5);
            for (int i = 0; i < n; i++)
            {
                if (_live >= MaxLive) break;
                FlyOne(icon, start, end, i * 0.06f, id, i == n - 1);
            }
        }

        void FlyOne(string icon, Vector2 start, Vector2 end, float delay, string id, bool last)
        {
            var img = UIFactory.Img(_rt, icon, null, "Fly");
            img.preserveAspect = true;
            var rt = img.rectTransform;
            UIFactory.Place(rt, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), start, new Vector2(64f, 64f));
            rt.localScale = Vector3.zero;
            _live++;

            // burst point around the start, then a curve that bows upwards/sideways into the target
            Vector2 burst = start + new Vector2(Random.Range(-70f, 70f), Random.Range(30f, 110f));
            Vector2 ctrl = Vector2.Lerp(burst, end, 0.5f) + new Vector2(Random.Range(-160f, 160f), 120f);
            float dur = 0.75f + Random.Range(0f, 0.15f);
            UIAnim.Run(rt, 7, dur, Ease.Linear, k =>
            {
                if (rt == null) return;
                if (k < 0.22f)
                {
                    float a = Ease01(k / 0.22f);
                    rt.anchoredPosition = Vector2.LerpUnclamped(start, burst, a);
                    float s = Mathf.Lerp(0.2f, 1.15f, a);
                    rt.localScale = new Vector3(s, s, 1f);
                }
                else
                {
                    float t = (k - 0.22f) / 0.78f;
                    t = t * t * (3f - 2f * t) * 0.35f + t * t * 0.65f; // slow start, accelerate into the pill
                    Vector2 p = (1 - t) * (1 - t) * burst + 2 * (1 - t) * t * ctrl + t * t * end;
                    rt.anchoredPosition = p;
                    float s = Mathf.Lerp(1.15f, 0.7f, t);
                    rt.localScale = new Vector3(s, s, 1f);
                }
            }, () =>
            {
                _live--;
                if (rt != null) Destroy(rt.gameObject);
                if (last && UIRoot.Hud != null) UIRoot.Hud.Bump(id);
            }, delay);
        }

        static float Ease01(float x) { x = Mathf.Clamp01(x); return 1f - (1f - x) * (1f - x); }
    }
}
