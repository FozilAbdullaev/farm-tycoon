// Harness self-test (editor config only).
using UnityEditor;
using UnityEngine;

namespace FarmTycoon.QaSample.EditorTools
{
    public class SampleImporter : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.Contains("FarmTycoon/Sprites")) return;
            var ti = (TextureImporter)assetImporter;
            ti.textureType = TextureImporterType.Sprite;
            ti.spriteImportMode = SpriteImportMode.Single;
            ti.mipmapEnabled = false;
            ti.alphaIsTransparency = true;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
        }

        [MenuItem("FarmTycoon/QA Sample")]
        static void Menu() { Debug.Log(EditorApplication.isPlaying); }
    }
}
