using System;
using UnityEngine;

namespace FarmTycoon
{
    /// <summary>
    /// Runtime font provider (no font assets needed).
    /// Order: built-in "LegacyRuntime.ttf" (Unity 2022.2+), built-in "Arial.ttf" (older Unity),
    /// then an OS dynamic font. On Unity versions known to lack one of the built-ins we try the
    /// other one first to avoid a needless error in the console.
    /// </summary>
    public static class Fonts
    {
        static Font _main;

        public static Font Main
        {
            get
            {
                if (_main == null) _main = Load();
                return _main;
            }
        }

        static Font Load()
        {
            bool newUnity = IsUnity2022_2OrNewer();
            Font f = newUnity ? TryBuiltin("LegacyRuntime.ttf") : TryBuiltin("Arial.ttf");
            if (f == null) f = newUnity ? TryBuiltin("Arial.ttf") : TryBuiltin("LegacyRuntime.ttf");
            if (f == null)
            {
                try { f = Font.CreateDynamicFontFromOSFont(new[] { "Arial", "Segoe UI", "Roboto" }, 32); }
                catch (Exception e) { Debug.LogWarning("[Fonts] OS font fallback failed: " + e.Message); }
            }
            if (f == null) Debug.LogError("[Fonts] No font could be loaded; UI text will be invisible.");
            return f;
        }

        static Font TryBuiltin(string name)
        {
            try { return Resources.GetBuiltinResource<Font>(name); }
            catch (Exception) { return null; }
        }

        static bool IsUnity2022_2OrNewer()
        {
            try
            {
                string v = Application.unityVersion; // e.g. "2021.3.5f1", "6000.0.23f1"
                string[] parts = v.Split('.');
                int major = int.Parse(parts[0]);
                int minor = parts.Length > 1 ? int.Parse(parts[1]) : 0;
                return major > 2022 || (major == 2022 && minor >= 2);
            }
            catch (Exception) { return true; }
        }
    }
}
