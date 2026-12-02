# UI notes (uGUI, built at runtime)

Entry point: `FarmTycoon.UI.UIRoot.Build(GameManager gm)`. It can be called again; the old UI is destroyed first.

## Structure (`Assets/FarmTycoon/Scripts/UI/`)
| File | Contents |
|---|---|
| UIRoot.cs | Canvas (Overlay, 1080×1920, match 0.5), EventSystem, layers, modal stack, `UIController` (subscribes to every GameManager event, rebinds automatically if `GameManager.I` changes, Esc/back closes the top modal) |
| UIFactory.cs | `UIFactory` (Img/Icon/Txt/FitTxt/Btn/IconBtn/Bar/Scroll/Badge, layout helpers), `UIButton`, `UIColors`, `TS` text styles, `UIUtil` (number/time formatting, item icons) |
| UIComponents.cs | `SafeArea`, `FitSize` (relative size with a maximum), `FitScale`, `ResponsiveGrid`, `UIBar` (smooth 9-slice progress bar), `ClickCatcher` |
| UIAnim.cs | Tween engine with unscaled time, owner-safe (`Scale/PopIn/Punch/Fade/Move/Run`), plus `PressScale`, `UIPulse`, `UISpin` |
| UIModal.cs | Base modal: dim background (tap closes it), cream window, ribbon title, red close button, pop animation, `SetInputBlocked` via the stack, `Refresh()` when data changes and `LiveUpdate()` every frame |
| HUD, QuestWidget, SideMenu, PlacementBar, ToastLayer, FloatingTextLayer | Always-on widgets |
| ShopPanel, BuildingPanel, WarehousePanel, OrdersPanel, WorkersPanel, SettingsPanel | Panels |
| Dialogs.cs | `ConfirmDialog` (generic dialog, plot purchase, obstacle) and `LevelUpPopup` |

Layers, from bottom to top: HudLayer (safe area), FloatLayer, ModalLayer, TopLayer (toasts, never block input).

## Behaviour
- Only one main panel is open at a time (`UIRoot.OpenExclusive`). Dialogs such as the reset confirmation stack on top of it. `gm.SetInputBlocked(stack.Count > 0)` runs on every push and pop.
- Panels refresh on GameManager change events (`MarkDirty`) and also poll cheaply, so they stay correct if an event is missed. Timers and progress bars update every frame while a panel is open.
- Placement mode closes all modals, hides the side menu and quest card, and shows the placement bar.
- Shop tab mapping (the spec left it open): Производство = Producer, Фермы = Field + House, Декор = Decoration. The shop opens on Фермы first, then remembers the last tab.
- Obstacle rewards in the dialog (wood/xp) are hard-coded from SPEC §1 and are for display only.
- Input: the EventSystem gets `InputSystemUIInputModule` under `ENABLE_INPUT_SYSTEM`. Any `StandaloneInputModule` already on an existing EventSystem is removed. The only legacy `Input` call (Esc key) is inside `#elif ENABLE_LEGACY_INPUT_MANAGER`, so it is never compiled when the new Input System is active. No obsolete `Find*` APIs are used.
