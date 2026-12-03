using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace FarmTycoon.EditorTools
{
    /// <summary>
    /// Menu "Farm Tycoon/Run Self-Test": runs FarmTycoon.SelfTest (sprites, formulas, render/input setup and, in
    /// Play mode, world/state checks) and, in the Editor, also verifies the sprites' import settings.
    /// </summary>
    public static class FarmSelfTestMenu
    {
        const string SpriteDir = "Assets/FarmTycoon/Resources/FarmTycoon/Sprites/";

        [MenuItem("Farm Tycoon/Run Self-Test")]
        static void RunSelfTest()
        {
            int problems = SelfTest.Run();
            problems += CheckImportSettings();
            Debug.Log("[FarmTycoon] Self-test finished: " + (problems == 0 ? "no problems." : problems + " problem(s), see the warnings above.") +
                      (EditorApplication.isPlaying ? "" : " Press Play and run it again (or press F9) for world/state checks."));
        }

        /// <summary>Sprites must import as uncompressed, non-mipmapped, non-POT-scaled textures (FarmSpriteImporter).</summary>
        static int CheckImportSettings()
        {
            var bad = new List<string>();
            int seen = 0;
            foreach (var name in SelfTest.ExpectedSprites())
            {
                var ti = AssetImporter.GetAtPath(SpriteDir + name + ".png") as TextureImporter;
                if (ti == null) continue; // missing: already reported by SelfTest
                seen++;
                if (ti.npotScale != TextureImporterNPOTScale.None || ti.mipmapEnabled ||
                    ti.textureCompression != TextureImporterCompression.Uncompressed)
                    bad.Add(name);
            }
            if (bad.Count > 0)
                Debug.LogWarning("[FarmTycoon] " + bad.Count + "/" + seen + " sprite(s) have unexpected import settings " +
                                 "(run \"Farm Tycoon/Reimport Sprites\"): " + string.Join(", ", bad.ToArray()));
            return bad.Count > 0 ? 1 : 0;
        }
    }
}
