using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace FarmTycoon.UI
{
    /// <summary>
    /// UI entry point (SPEC §3). Builds the whole runtime UI: canvas, event system, HUD, side menu,
    /// panels, dialogs, toasts and floating texts. Static registry for the UI parts.
    /// </summary>
    public static class UIRoot
    {
        public static GameManager GM { get; private set; }
        public static GameObject RootObject { get; private set; }
        public static Canvas Canvas { get; private set; }
        public static RectTransform CanvasRect { get; private set; }
        public static RectTransform HudLayer { get; private set; }     // safe-area layer for HUD widgets
        public static RectTransform FloatLayer { get; private set; }   // floating texts (full screen)
        public static RectTransform ModalLayer { get; private set; }   // modal panels
        public static RectTransform TopLayer { get; private set; }     // toasts (safe area, never blocks input)

        public static HUD Hud { get; private set; }
        public static QuestWidget Quest { get; private set; }
        public static SideMenu Menu { get; private set; }
        public static PlacementBar Placement { get; private set; }
        public static ToastLayer Toasts { get; private set; }
        public static FloatingTextLayer Floats { get; private set; }
        public static FlyingIconLayer Flying { get; private set; }
        public static BoostCard Boost { get; private set; }

        public static ShopPanel Shop { get; private set; }
        public static BuildingPanel Building { get; private set; }
        public static WarehousePanel Warehouse { get; private set; }
        public static OrdersPanel Orders { get; private set; }
        public static WorkersPanel Workers { get; private set; }
        public static SettingsPanel Settings { get; private set; }
        public static ShipPanel Ship { get; private set; }
        public static DailyRewardPopup Daily { get; private set; }
        public static ConfirmDialog Confirm { get; private set; }
        public static LevelUpPopup LevelUp { get; private set; }

        static readonly List<UIModal> ModalStack = new List<UIModal>();

        public static bool AnyModalOpen => ModalStack.Count > 0;

        public static void Build(GameManager gm)
        {
            if (gm == null) gm = GameManager.I;
            if (RootObject != null) UnityEngine.Object.Destroy(RootObject);
            ModalStack.Clear();
            UIAnim.ResetAll();
            GM = gm;

            EnsureEventSystem();

            // ---- canvas
            var go = new GameObject("FarmTycoonUI", typeof(RectTransform));
            go.layer = 5;
            RootObject = go;
            Canvas = go.AddComponent<Canvas>();
            Canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            Canvas.sortingOrder = 100;
            Canvas.pixelPerfect = false;
            var scaler = go.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1080f, 1920f);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = 0.5f;
            scaler.referencePixelsPerUnit = 100f;
            go.AddComponent<GraphicRaycaster>();
            CanvasRect = (RectTransform)go.transform;

            // ---- layers (order = draw order)
            HudLayer = UIFactory.Rect("HudLayer", go.transform);
            UIFactory.Stretch(HudLayer);
            HudLayer.gameObject.AddComponent<SafeArea>();

            FloatLayer = UIFactory.Rect("FloatLayer", go.transform);
            UIFactory.Stretch(FloatLayer);

            ModalLayer = UIFactory.Rect("ModalLayer", go.transform);
            UIFactory.Stretch(ModalLayer);

            TopLayer = UIFactory.Rect("TopLayer", go.transform);
            UIFactory.Stretch(TopLayer);
            TopLayer.gameObject.AddComponent<SafeArea>();
            var topGroup = TopLayer.gameObject.AddComponent<CanvasGroup>();
            topGroup.blocksRaycasts = false;
            topGroup.interactable = false;

            var controller = go.AddComponent<UIController>();

            // ---- HUD widgets
            Hud = HUD.Create(HudLayer);
            Quest = QuestWidget.Create(HudLayer);
            Boost = BoostCard.Create(HudLayer);
            Menu = SideMenu.Create(HudLayer);
            Placement = PlacementBar.Create(HudLayer);
            Floats = FloatingTextLayer.Create(FloatLayer);
            Toasts = ToastLayer.Create(TopLayer);
            Flying = FlyingIconLayer.Create(TopLayer); // above modals (rewards claimed inside panels fly over them)

            // ---- modals
            Shop = ShopPanel.Build();
            Building = BuildingPanel.Build();
            Warehouse = WarehousePanel.Build();
            Orders = OrdersPanel.Build();
            Workers = WorkersPanel.Build();
            Settings = SettingsPanel.Build();
            Ship = ShipPanel.Build();
            Daily = DailyRewardPopup.Build();
            LevelUp = LevelUpPopup.Build();
            Confirm = ConfirmDialog.Build(); // last: dialogs open over other panels

            controller.Bind(gm);

            if (gm != null && gm.IsPlacing) Placement.SetVisible(true, true);
        }

        static void EnsureEventSystem()
        {
            var es = EventSystem.current; // set by any enabled EventSystem in the scene (no obsolete Find* APIs)
            if (es == null)
            {
                es = new GameObject("EventSystem", typeof(EventSystem)).GetComponent<EventSystem>();
            }
            var go = es.gameObject;
#if ENABLE_INPUT_SYSTEM
            // New Input System: a legacy StandaloneInputModule throws when the old Input Manager is disabled.
            var legacy = go.GetComponents<StandaloneInputModule>();
            for (int i = 0; i < legacy.Length; i++)
            {
                legacy[i].enabled = false;
                UnityEngine.Object.Destroy(legacy[i]);
            }
            if (go.GetComponent<UnityEngine.InputSystem.UI.InputSystemUIInputModule>() == null)
                go.AddComponent<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();
#else
            if (go.GetComponent<BaseInputModule>() == null) go.AddComponent<StandaloneInputModule>();
#endif
        }

        internal static void SetGM(GameManager gm) { GM = gm; }

        // ------------------------------------------------------------------ modal stack

        public static void PushModal(UIModal m)
        {
            ModalStack.Remove(m);
            ModalStack.Add(m);
            UpdateInputBlock();
        }

        public static void PopModal(UIModal m)
        {
            ModalStack.Remove(m);
            UpdateInputBlock();
        }

        public static void CloseAllModals()
        {
            for (int i = ModalStack.Count - 1; i >= 0; i--)
            {
                if (i < ModalStack.Count) ModalStack[i].Close();
            }
            ModalStack.Clear();
            UpdateInputBlock();
        }

        public static UIModal TopModal => ModalStack.Count > 0 ? ModalStack[ModalStack.Count - 1] : null;

        /// <summary>Close everything and open the given panel.</summary>
        public static void OpenExclusive(UIModal m)
        {
            if (m == null) return;
            if (GM != null && GM.IsPlacing) GM.CancelPlacement();
            for (int i = ModalStack.Count - 1; i >= 0; i--)
                if (i < ModalStack.Count && ModalStack[i] != m) ModalStack[i].Close();
            m.Open();
        }

        internal static void MarkAllDirty()
        {
            for (int i = 0; i < ModalStack.Count; i++) ModalStack[i].MarkDirty();
        }

        static void UpdateInputBlock()
        {
            // drop destroyed entries
            ModalStack.RemoveAll(x => x == null);
            if (GM != null) GM.SetInputBlocked(ModalStack.Count > 0);
        }

        public static void Toast(string msg)
        {
            if (Toasts != null) Toasts.Show(msg);
        }
    }

    /// <summary>Lives on the canvas: subscribes to GameManager events and routes them to UI parts.</summary>
    public class UIController : MonoBehaviour
    {
        GameManager _gm;
        float _boundAt;
        // daily popup auto-shows once per app session (static: survives UIRoot.Build rebuilds)
        static bool _dailyAutoShown;

        public void Bind(GameManager gm)
        {
            if (_gm == gm) return;
            Unbind();
            _gm = gm;
            UIRoot.SetGM(gm);
            if (gm == null) return;
            gm.OnCoinsChanged += OnData;
            gm.OnInventoryChanged += OnData;
            gm.OnXpChanged += OnData;
            gm.OnBuildingsChanged += OnData;
            gm.OnPlotsChanged += OnData;
            gm.OnOrdersChanged += OnData;
            gm.OnWorkersChanged += OnData;
            gm.OnQuestChanged += OnQuest;
            gm.OnLevelUp += OnLevelUp;
            gm.OnBuildingTapped += OnBuildingTapped;
            gm.OnLockedPlotTapped += OnLockedPlotTapped;
            gm.OnObstacleTapped += OnObstacleTapped;
            gm.OnToast += OnToast;
            gm.OnFloatingText += OnFloatingText;
            gm.OnPlacementModeChanged += OnPlacementMode;
            gm.OnPlacementValidityChanged += OnPlacementValidity;
            gm.OnShipChanged += OnData;
            gm.OnBoostChanged += OnBoost;
            gm.OnDailyChanged += OnDaily;
            gm.OnItemsGained += OnItemsGained;
            _boundAt = Time.unscaledTime;
        }

        void Unbind()
        {
            if (_gm == null) return;
            var gm = _gm;
            _gm = null;
            gm.OnCoinsChanged -= OnData;
            gm.OnInventoryChanged -= OnData;
            gm.OnXpChanged -= OnData;
            gm.OnBuildingsChanged -= OnData;
            gm.OnPlotsChanged -= OnData;
            gm.OnOrdersChanged -= OnData;
            gm.OnWorkersChanged -= OnData;
            gm.OnQuestChanged -= OnQuest;
            gm.OnLevelUp -= OnLevelUp;
            gm.OnBuildingTapped -= OnBuildingTapped;
            gm.OnLockedPlotTapped -= OnLockedPlotTapped;
            gm.OnObstacleTapped -= OnObstacleTapped;
            gm.OnToast -= OnToast;
            gm.OnFloatingText -= OnFloatingText;
            gm.OnPlacementModeChanged -= OnPlacementMode;
            gm.OnPlacementValidityChanged -= OnPlacementValidity;
            gm.OnShipChanged -= OnData;
            gm.OnBoostChanged -= OnBoost;
            gm.OnDailyChanged -= OnDaily;
            gm.OnItemsGained -= OnItemsGained;
        }

        void OnDestroy()
        {
            Unbind();
        }

        void Update()
        {
            // GameManager may be recreated (e.g. after a reset) — follow the live instance.
            var live = GameManager.I;
            if (live != null && live != _gm)
            {
                Bind(live);
                UIRoot.MarkAllDirty();
                if (UIRoot.AnyModalOpen) live.SetInputBlocked(true);
            }

            TryAutoShowDaily();

            if (BackPressed())
            {
                var top = UIRoot.TopModal;
                if (top != null) top.Close();
                else if (_gm != null && _gm.IsPlacing) _gm.CancelPlacement();
            }
        }

        static bool BackPressed()
        {
#if ENABLE_INPUT_SYSTEM
            var kb = UnityEngine.InputSystem.Keyboard.current;
            return kb != null && kb.escapeKey.wasPressedThisFrame;
#elif ENABLE_LEGACY_INPUT_MANAGER
            return Input.GetKeyDown(KeyCode.Escape);
#else
            return false;
#endif
        }

        void TryAutoShowDaily()
        {
            if (_dailyAutoShown || _gm == null || UIRoot.Daily == null) return;
            if (Time.unscaledTime - _boundAt < 1.0f) return;        // let the world + HUD settle first
            if (UIRoot.AnyModalOpen || _gm.IsPlacing) return;      // never on top of something the player opened
            var d = _gm.Daily;
            if (DailyRewardPopup.IsNull(d)) return;
            _dailyAutoShown = true;
            if (d.claimableToday) UIRoot.OpenExclusive(UIRoot.Daily);
        }

        // ------------------------------------------------------------------ handlers

        void OnBoost()
        {
            if (UIRoot.Boost != null) UIRoot.Boost.MarkDirty();
            OnData();
        }

        void OnDaily()
        {
            if (UIRoot.Menu != null) UIRoot.Menu.MarkDirty();
            OnData();
        }

        void OnItemsGained(Vector3 worldPos, string id, int amount)
        {
            // panels fly their own rewards from the button; world sources would start under the dim
            if (UIRoot.Flying == null || UIRoot.AnyModalOpen) return;
            UIRoot.Flying.SpawnFromWorld(worldPos, id, amount);
        }

        void OnData()
        {
            UIRoot.MarkAllDirty();
            if (UIRoot.Hud != null) UIRoot.Hud.MarkDirty();
            if (UIRoot.Menu != null) UIRoot.Menu.MarkDirty();
        }

        void OnQuest()
        {
            if (UIRoot.Quest != null) UIRoot.Quest.MarkDirty();
            OnData();
        }

        void OnLevelUp(int level)
        {
            OnData();
            if (UIRoot.LevelUp != null) UIRoot.LevelUp.Show(level);
        }

        void OnBuildingTapped(BuildingState b)
        {
            if (b == null) return;
            if (b.defId == "dock")
            {
                if (UIRoot.Ship != null) UIRoot.Ship.ShowShip();
                return;
            }
            if (UIRoot.Building == null) return;
            UIRoot.Building.Show(b);
        }

        void OnLockedPlotTapped(int plot)
        {
            if (UIRoot.Confirm != null) UIRoot.Confirm.ShowPlot(plot);
        }

        void OnObstacleTapped(ObstacleState o)
        {
            if (o == null || UIRoot.Confirm == null) return;
            UIRoot.Confirm.ShowObstacle(o);
        }

        void OnToast(string msg)
        {
            UIRoot.Toast(msg);
        }

        void OnFloatingText(Vector3 worldPos, string text, string icon)
        {
            if (UIRoot.Floats != null) UIRoot.Floats.Spawn(worldPos, text, icon);
        }

        void OnPlacementMode(bool on)
        {
            if (on) UIRoot.CloseAllModals();
            if (UIRoot.Placement != null) UIRoot.Placement.SetVisible(on);
            if (UIRoot.Menu != null) UIRoot.Menu.SetVisible(!on);
            if (UIRoot.Quest != null) UIRoot.Quest.SetSuppressed(on);
            if (UIRoot.Boost != null) UIRoot.Boost.SetSuppressed(on);
        }

        void OnPlacementValidity()
        {
            if (UIRoot.Placement != null) UIRoot.Placement.RefreshValid();
        }
    }
}
