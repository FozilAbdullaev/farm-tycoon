// Harness self-test: exercises the Unity API surface the game relies on. Never copied into Assets.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace FarmTycoon.QaSample
{
    [Serializable]
    public class SampleSave { public int coins; public List<string> items = new List<string>(); }

    public class SampleBehaviour : MonoBehaviour
    {
        [SerializeField] private SpriteRenderer sr;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            var go = new GameObject("Sample");
            go.AddComponent<SampleBehaviour>();
        }

        private void Awake()
        {
            sr = gameObject.AddComponent<SpriteRenderer>();
            var tex = new Texture2D(4, 4, TextureFormat.RGBA32, false);
            tex.filterMode = FilterMode.Bilinear;
            sr.sprite = Sprite.Create(tex, new Rect(0, 0, 4, 4), new Vector2(0.5f, 0f), 128f);
            sr.sortingOrder = 5;
            var loaded = Resources.Load<Sprite>("FarmTycoon/Sprites/icon_coin");

            var canvasGo = new GameObject("Canvas", typeof(RectTransform));
            var canvas = canvasGo.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvasGo.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1080, 1920);
            scaler.matchWidthOrHeight = 0.5f;
            canvasGo.AddComponent<GraphicRaycaster>();

            var textGo = new GameObject("Text", typeof(RectTransform));
            textGo.transform.SetParent(canvasGo.transform, false);
            var text = textGo.AddComponent<Text>();
            Font font = null;
            try { font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf"); } catch (Exception) { }
            if (font == null) font = Resources.GetBuiltinResource<Font>("Arial.ttf");
            text.font = font;
            text.text = "Привет";
            text.alignment = TextAnchor.MiddleCenter;
            text.resizeTextForBestFit = true;

            var img = new GameObject("Img", typeof(RectTransform)).AddComponent<Image>();
            img.sprite = loaded;
            img.type = Image.Type.Sliced;
            img.fillAmount = 0.5f;
            var btn = img.gameObject.AddComponent<Button>();
            btn.onClick.AddListener(() => Debug.Log("click"));
            btn.interactable = true;

            var scroll = new GameObject("Scroll", typeof(RectTransform)).AddComponent<ScrollRect>();
            scroll.horizontal = false;
            scroll.content = img.rectTransform;
            scroll.movementType = ScrollRect.MovementType.Clamped;
            var layout = img.gameObject.AddComponent<VerticalLayoutGroup>();
            layout.spacing = 8;
            img.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;

            if (EventSystem.current == null)
            {
                var es = new GameObject("EventSystem");
                es.AddComponent<EventSystem>();
#if ENABLE_INPUT_SYSTEM
                es.AddComponent<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();
#else
                es.AddComponent<StandaloneInputModule>();
#endif
            }

            var save = new SampleSave { coins = 10 };
            string json = JsonUtility.ToJson(save);
            var back = JsonUtility.FromJson<SampleSave>(json);
            PlayerPrefs.SetString("save", json);
            PlayerPrefs.Save();
            Debug.Log(back.coins + PlayerPrefs.GetString("save", ""));
            var cam = Camera.main;
            if (cam != null) cam.orthographicSize = 8f;
            var col = gameObject.AddComponent<BoxCollider2D>();
            var hit = Physics2D.OverlapPoint(Vector2.zero);
            var src = gameObject.AddComponent<AudioSource>();
            GUI.Label(new Rect(0, 0, 10, 10), "x");
        }

        private void Update()
        {
            Vector2 p = PointerPosition();
            bool overUi = EventSystem.current != null && EventSystem.current.IsPointerOverGameObject();
            transform.position = Vector3.Lerp(transform.position, new Vector3(p.x, p.y, 0), Time.deltaTime);
        }

        private static Vector2 PointerPosition()
        {
#if ENABLE_INPUT_SYSTEM
            var mouse = UnityEngine.InputSystem.Mouse.current;
            var touch = UnityEngine.InputSystem.Touchscreen.current;
            if (touch != null && touch.primaryTouch.press.isPressed) return touch.primaryTouch.position.ReadValue();
            if (mouse != null)
            {
                float wheel = mouse.scroll.ReadValue().y / 120f;
                if (mouse.leftButton.wasPressedThisFrame) return mouse.position.ReadValue();
            }
            return Vector2.zero;
#else
            if (Input.touchCount > 0) return Input.GetTouch(0).position;
            float wheel = Input.mouseScrollDelta.y;
            return Input.mousePosition;
#endif
        }
    }
}
