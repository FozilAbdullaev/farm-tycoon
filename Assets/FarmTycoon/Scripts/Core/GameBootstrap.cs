using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Zero-setup entry point: builds the whole game at runtime in any scene (even an empty one).
    /// </summary>
    public static class GameBootstrap
    {
        public static readonly Color BackgroundColor = new Color32(0x4f, 0x8a, 0x3c, 0xff);
        static bool uiBuilt;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { uiBuilt = false; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            Application.targetFrameRate = 60;
            EnsureCamera();

            var gm = GameManager.I;
            if (gm == null)
            {
                var go = new GameObject("FarmTycoon");
                gm = go.AddComponent<GameManager>();
            }
            gm.Initialize();

            if (!uiBuilt)
            {
                uiBuilt = true;
                try
                {
                    FarmTycoon.UI.UIRoot.Build(GameManager.I);
                }
                catch (System.Exception e)
                {
                    Debug.LogException(e);
                }
            }
        }

        static void EnsureCamera()
        {
            var cam = Camera.main;
            if (cam == null && Camera.allCamerasCount > 0)
            {
                cam = Camera.allCameras[0];
                cam.gameObject.tag = "MainCamera";
            }
            if (cam == null)
            {
                var go = new GameObject("Main Camera");
                go.tag = "MainCamera";
                cam = go.AddComponent<Camera>();
                go.AddComponent<AudioListener>();
            }
            cam.orthographic = true;
            cam.orthographicSize = CameraController.DefaultSize;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = BackgroundColor;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 100f;
            cam.transform.position = new Vector3(GameManager.StartCameraX, GameManager.StartCameraY, -10f);
            cam.transform.rotation = Quaternion.identity;
            DisablePostProcessing(cam);
        }

        /// <summary>
        /// URP template scenes ship with post-processing (tonemapping) that shifts our colors. Without a compile-time
        /// URP reference: turn off UniversalAdditionalCameraData.renderPostProcessing and disable every "Volume".
        /// </summary>
        static void DisablePostProcessing(Camera cam)
        {
            try
            {
                foreach (var c in cam.GetComponents<Component>())
                {
                    if (c == null || c.GetType().Name != "UniversalAdditionalCameraData") continue;
                    var prop = c.GetType().GetProperty("renderPostProcessing");
                    if (prop != null && prop.CanWrite && prop.PropertyType == typeof(bool)) prop.SetValue(c, false, null);
                }
            }
            catch (System.Exception e) { Debug.LogWarning("[FarmTycoon] Could not disable camera post-processing: " + e.Message); }

            try
            {
                var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
                if (!scene.IsValid()) return;
                foreach (var root in scene.GetRootGameObjects())
                    foreach (var b in root.GetComponentsInChildren<Behaviour>(true))
                        if (b != null && b.GetType().Name == "Volume") b.enabled = false;
            }
            catch (System.Exception e) { Debug.LogWarning("[FarmTycoon] Could not disable volumes: " + e.Message); }
        }
    }
}
