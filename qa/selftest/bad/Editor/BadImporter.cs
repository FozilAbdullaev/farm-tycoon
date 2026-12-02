// Harness self-test: must FAIL in [editor] only.
using UnityEditor;
public class BadImporter : AssetPostprocessor
{
    void OnPreprocessTexture() { ((TextureImporter)assetImporter).textureType = TextureImporterType.NotAType; } // CS0117
}
