using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace FarmTycoon.UI
{
    public enum Ease { Linear, InQuad, OutQuad, InOutQuad, OutCubic, OutBack, OutElastic }

    /// <summary>Tiny tween engine (unscaled time). Tweens die automatically when their owner is destroyed.</summary>
    public class UIAnim : MonoBehaviour
    {
        public const int ChScale = 1, ChFade = 2, ChMove = 3, ChRotate = 4, ChCustom = 5, ChColor = 6;

        class Tween
        {
            public UnityEngine.Object owner;
            public int channel;
            public float time, duration, delay;
            public Ease ease;
            public Action<float> step;
            public Action done;
            public bool dead;
        }

        static UIAnim _runner;
        static readonly List<Tween> Tweens = new List<Tween>();
        static readonly List<Tween> Buffer = new List<Tween>();

        public static void ResetAll()
        {
            Tweens.Clear();
            Buffer.Clear();
        }

        static void EnsureRunner()
        {
            if (_runner != null) return;
            var go = new GameObject("UIAnimRunner");
            if (UIRoot.RootObject != null) go.transform.SetParent(UIRoot.RootObject.transform, false);
            _runner = go.AddComponent<UIAnim>();
        }

        public static void Kill(UnityEngine.Object owner, int channel)
        {
            for (int i = 0; i < Tweens.Count; i++)
            {
                var t = Tweens[i];
                if (t.owner == owner && t.channel == channel) t.dead = true;
            }
        }

        public static void KillAll(UnityEngine.Object owner)
        {
            for (int i = 0; i < Tweens.Count; i++)
                if (Tweens[i].owner == owner) Tweens[i].dead = true;
        }

        /// <summary>Runs step(easedT) every frame for duration seconds (after delay), then done.</summary>
        public static void Run(UnityEngine.Object owner, int channel, float duration, Ease ease, Action<float> step,
            Action done = null, float delay = 0f)
        {
            if (owner == null) return;
            EnsureRunner();
            Kill(owner, channel);
            var tw = new Tween
            {
                owner = owner, channel = channel, duration = Mathf.Max(0.0001f, duration), delay = delay,
                ease = ease, step = step, done = done
            };
            Tweens.Add(tw);
            if (delay <= 0f && step != null) step(0f);
        }

        void Update()
        {
            float dt = Mathf.Min(Time.unscaledDeltaTime, 0.1f);
            Buffer.Clear();
            Buffer.AddRange(Tweens);
            for (int i = 0; i < Buffer.Count; i++)
            {
                var tw = Buffer[i];
                if (tw.dead) continue;
                if (tw.owner == null) { tw.dead = true; continue; }
                if (tw.delay > 0f)
                {
                    tw.delay -= dt;
                    if (tw.delay > 0f) continue;
                }
                tw.time += dt;
                float p = Mathf.Clamp01(tw.time / tw.duration);
                try
                {
                    if (tw.step != null) tw.step(Evaluate(tw.ease, p));
                    if (p >= 1f)
                    {
                        tw.dead = true;
                        if (tw.done != null) tw.done();
                    }
                }
                catch (Exception e)
                {
                    tw.dead = true;
                    Debug.LogException(e);
                }
            }
            Tweens.RemoveAll(t => t.dead);
        }

        void OnDestroy()
        {
            if (_runner == this) _runner = null;
        }

        public static float Evaluate(Ease e, float t)
        {
            switch (e)
            {
                case Ease.InQuad: return t * t;
                case Ease.OutQuad: return 1f - (1f - t) * (1f - t);
                case Ease.InOutQuad: return t < 0.5f ? 2f * t * t : 1f - Mathf.Pow(-2f * t + 2f, 2f) / 2f;
                case Ease.OutCubic: return 1f - Mathf.Pow(1f - t, 3f);
                case Ease.OutBack:
                {
                    const float c1 = 1.70158f, c3 = c1 + 1f;
                    float u = t - 1f;
                    return 1f + c3 * u * u * u + c1 * u * u;
                }
                case Ease.OutElastic:
                {
                    if (t <= 0f) return 0f;
                    if (t >= 1f) return 1f;
                    const float c4 = (2f * Mathf.PI) / 3f;
                    return Mathf.Pow(2f, -10f * t) * Mathf.Sin((t * 10f - 0.75f) * c4) + 1f;
                }
                default: return t;
            }
        }

        // ------------------------------------------------------------------ helpers

        public static void Scale(Transform t, Vector3 from, Vector3 to, float dur, Ease ease, Action done = null, float delay = 0f)
        {
            if (t == null) return;
            Run(t, ChScale, dur, ease, k => { if (t != null) t.localScale = Vector3.LerpUnclamped(from, to, k); }, done, delay);
        }

        /// <summary>Pop in from small to 1 with overshoot.</summary>
        public static void PopIn(Transform t, float dur = 0.28f, float from = 0.75f, float delay = 0f)
        {
            if (t == null) return;
            t.localScale = Vector3.one * from;
            Scale(t, Vector3.one * from, Vector3.one, dur, Ease.OutBack, null, delay);
        }

        /// <summary>Quick "boing" around scale 1.</summary>
        public static void Punch(Transform t, float amount = 0.15f, float dur = 0.25f)
        {
            if (t == null) return;
            Run(t, ChScale, dur, Ease.Linear, k =>
            {
                if (t == null) return;
                float s = 1f + Mathf.Sin(k * Mathf.PI) * amount * (1f - k * 0.5f);
                t.localScale = new Vector3(s, s, 1f);
            }, () => { if (t != null) t.localScale = Vector3.one; });
        }

        public static void Fade(CanvasGroup cg, float from, float to, float dur, Action done = null, float delay = 0f)
        {
            if (cg == null) return;
            Run(cg, ChFade, dur, Ease.Linear, k => { if (cg != null) cg.alpha = Mathf.Lerp(from, to, k); }, done, delay);
        }

        public static void Move(RectTransform rt, Vector2 from, Vector2 to, float dur, Ease ease, Action done = null, float delay = 0f)
        {
            if (rt == null) return;
            Run(rt, ChMove, dur, ease, k => { if (rt != null) rt.anchoredPosition = Vector2.LerpUnclamped(from, to, k); }, done, delay);
        }
    }

    /// <summary>Squash on press, bounce back on release. Respects Selectable.interactable.</summary>
    public class PressScale : MonoBehaviour, IPointerDownHandler, IPointerUpHandler, IPointerExitHandler
    {
        public float pressedScale = 0.9f;
        bool _down;
        Selectable _sel;

        void Awake() { _sel = GetComponent<Selectable>(); }

        public void OnPointerDown(PointerEventData e)
        {
            if (_sel != null && !_sel.IsInteractable()) return;
            _down = true;
            UIAnim.Scale(transform, transform.localScale, new Vector3(pressedScale, pressedScale, 1f), 0.07f, Ease.OutQuad);
        }

        public void OnPointerUp(PointerEventData e) { Release(); }
        public void OnPointerExit(PointerEventData e) { Release(); }

        void Release()
        {
            if (!_down) return;
            _down = false;
            UIAnim.Scale(transform, transform.localScale, Vector3.one, 0.3f, Ease.OutBack);
        }

        void OnDisable()
        {
            _down = false;
            transform.localScale = Vector3.one;
        }
    }

    /// <summary>Endless gentle scale pulse (used for "claim" highlights).</summary>
    public class UIPulse : MonoBehaviour
    {
        public float amount = 0.05f;
        public float speed = 5f;
        float _t;

        void OnEnable() { _t = 0f; }

        void Update()
        {
            _t += Time.unscaledDeltaTime;
            float s = 1f + Mathf.Sin(_t * speed) * amount;
            transform.localScale = new Vector3(s, s, 1f);
        }

        void OnDisable() { transform.localScale = Vector3.one; }
    }

    /// <summary>Endless rotation (degrees per second).</summary>
    public class UISpin : MonoBehaviour
    {
        public float speed = 30f;
        void Update() { transform.Rotate(0f, 0f, speed * Time.unscaledDeltaTime); }
    }
}
