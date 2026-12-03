# HANDOFF — Farm Tycoon 2D (for the local Claude Code session)

You are continuing a game started by a cloud Claude session (the "lead") with 4 sub-agents (art, core, UI, QA).
The user's Unity project is the current folder: Unity **6000.4.8f1**, **URP 17.4 (3D Universal Renderer)**,
**new Input System only** (com.unity.inputsystem 1.19), ugui 2.0. Talk to the user in Russian.

## What is in this package
- `Assets/FarmTycoon/` — the whole game (drop into the project's `Assets/`):
  - `Scripts/Core|Data|Systems|World|Input|Art` — gameplay (GameManager facade, save, orders, quests, world, workers, camera, placement)
  - `Scripts/UI` — runtime-built uGUI (Russian text)
  - `Scripts/Editor/FarmSpriteImporter.cs` — import settings for sprites + menu "Farm Tycoon/…"
  - `Resources/FarmTycoon/Sprites/*.png` — procedural placeholder-quality art (PPU 128)
- `docs/SPEC.md` — design + binding API contract. `docs/CORE_NOTES.md`, `docs/UI_NOTES.md` — implementation notes & deviations.
- `docs/GEMINI_PROMPTS.md` + `tools/art/postprocess_gemini.py` — re-skin pipeline with Gemini images.
- `qa/` is NOT included (Linux-only compile harness). Every config compiled clean there: 0 errors, 0 warnings,
  0 obsolete APIs, against real Unity 6.x reference DLLs.

## Zero-setup design
No scenes/prefabs needed. `GameBootstrap` (`[RuntimeInitializeOnLoadMethod(AfterSceneLoad)]`) builds camera config,
world, UI and EventSystem in ANY open scene. It reuses `Camera.main`, makes it orthographic, disables URP
post-processing (reflection) and all `Volume`s, and uses an unlit sprite material.
Recommended: create an empty scene `Assets/Scenes/Farm.unity` (File > New Scene > Empty, keep only nothing or a camera) and press Play.
Save lives in PlayerPrefs key `FarmTycoon_Save_v1` (menu Farm Tycoon > Reset Save).

## Your first tasks (in order)
1. Copy/unzip `Assets/FarmTycoon` into `Assets/`. Let Unity import (if Unity is open it will recompile by itself).
   If the editor is closed you can run a batch compile check:
   `"<Unity.exe path>" -batchmode -nographics -projectPath . -quit -logFile unity_log.txt` and inspect errors in the log
   (find Unity.exe under `C:\Program Files\Unity\Hub\Editor\6000.4.8f1\Editor\`). Don't run batchmode while the editor has the project open.
2. Fix any compile errors / obsolete-API errors specific to 6.4 (the harness used 6.2/6.3-era DLLs).
3. Ask the user to press Play and send a screenshot / the Console errors (or capture the screen yourself if you have a tool for it).
   Things most likely to need tuning on first run:
   - sprite tinting/darkness under URP (material choice in SpriteLibrary / world factory),
   - UI scale on their Game view aspect (CanvasScaler 1080×1920, match 0.5),
   - tap vs drag thresholds, camera start position/zoom,
   - sorting of tall sprites.
4. Art upgrade with Gemini (the user wants Gemini used through their own browser, not the API):
   the user (or you via the Chrome extension, if connected) pastes prompts from `docs/GEMINI_PROMPTS.md` into the Gemini app,
   saves each image as `<spritename>.png` into a folder, then:
   `python tools/art/postprocess_gemini.py <that_folder>` → writes processed PNGs into the Sprites folder at the right size/pivot.
   Do the most visible sprites first: tile_grass_*, bld_field + crop_*, bld_house, bld_warehouse, bld_coop, obj_tree_*, char_worker_*.

## Game summary
30×30 grid, 25 plots of 6×6 (buy adjacent plots), 5 crops, producers chain (coop/bakery/barn/dairy/kitchen/sawmill),
houses → worker slots, workers auto-harvest/replant/collect, 3 orders, 12 guided quests, levels to 30, upgrades to lvl 5,
offline progress (2h cap). Debug: Settings panel → "+1000 монет (тест)".

## Ideas backlog (next features the user may want)
Animals needing feed, more crops by level, a market truck/boat that ships orders (dock on the lake), daily rewards,
sound/music (AudioSource from Resources), particle FX on harvest, an "expedition" boat, decorations giving sell bonuses,
build-move/demolish, x2 speed boost.

## Update (v2 merged into claude/farm-v1)
- Art is now the stylized 3D isometric set (tools/art3d, Blender as a Python module); ui_* restyled (tools/ui).
- v2 features: dock + ship shipments (lvl 5), move/demolish, ×2 boost, daily reward, stone paths, FX, clouds, audio
  (Scripts/Audio/AudioManager.cs + Resources/FarmTycoon/Audio/*.wav, volumes in PlayerPrefs ft_music_vol/ft_sfx_vol/ft_muted).
- First run: Console → "Farm Tycoon self-test" summary (also menu Farm Tycoon/Run Self-Test or F9). Fix anything it lists first.
- See docs/SPEC_V2.md and docs/CORE_NOTES.md ("v2 wave") for contracts and the boost-time scheme.
