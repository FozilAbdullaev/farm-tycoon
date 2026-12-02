using UnityEditor;
using UnityEngine;

namespace FarmTycoon.EditorTools
{
    /// <summary>
    /// Forces correct import settings for game sprites under Resources/FarmTycoon/Sprites:
    /// Sprite texture type (no power-of-two rescaling), no mipmaps, bilinear, uncompressed RGBA, PPU 128.
    /// Runtime code loads these as Texture2D and builds Sprites itself (pivot/border by name prefix).
    /// </summary>
    public class FarmSpriteImporter : AssetPostprocessor
    {
        const string Folder = "/Resources/FarmTycoon/Sprites/";

        void OnPreprocessTexture()
        {
            if (!assetPath.Replace('\\', '/').Contains(Folder)) return;
            var ti = (TextureImporter)assetImporter;
            ti.textureType = TextureImporterType.Sprite;
            ti.spriteImportMode = SpriteImportMode.Single;
            ti.spritePixelsPerUnit = 128f;
            ti.mipmapEnabled = false;
            ti.npotScale = TextureImporterNPOTScale.None;
            ti.alphaIsTransparency = true;
            ti.filterMode = FilterMode.Bilinear;
            ti.wrapMode = TextureWrapMode.Clamp;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.maxTextureSize = 1024;
        }

        [MenuItem("Farm Tycoon/Reimport Sprites")]
        static void ReimportAll()
        {
            AssetDatabase.ImportAsset("Assets/FarmTycoon/Resources/FarmTycoon/Sprites",
                ImportAssetOptions.ImportRecursive | ImportAssetOptions.ForceUpdate);
        }

        [MenuItem("Farm Tycoon/Reset Save (PlayerPrefs)")]
        static void ResetSave()
        {
            PlayerPrefs.DeleteKey("FarmTycoon_Save_v1");
            PlayerPrefs.Save();
            Debug.Log("Farm Tycoon: save deleted.");
        }
    }
}
