using System.Linq;
using UnityEditor;
using UnityEngine;

namespace TinyGiantProblems.Editor
{
    // Import settings for the Blender-built models (Tools/blender). The runtime reads
    // their meshes to bind them to existing scene rigs, so they must stay readable.
    sealed class BlenderModelImport : AssetPostprocessor
    {
        static bool Ours(string path) =>
            path.Contains("/Resources/MossbackArt/") || path.Contains("/Resources/GuildHouseArt/");

        void OnPreprocessModel()
        {
            if (!Ours(assetPath)) return;
            var model = (ModelImporter)assetImporter;
            bool creature = assetPath.Contains("/MossbackArt/");
            model.isReadable = true;
            model.useFileScale = true;
            model.globalScale = 1;
            model.bakeAxisConversion = true;
            model.materialImportMode = ModelImporterMaterialImportMode.None;
            model.importNormals = ModelImporterNormals.Import;
            model.importTangents = ModelImporterTangents.CalculateMikk;
            model.meshCompression = ModelImporterMeshCompression.Off;
            model.importBlendShapes = false;
            model.importCameras = false;
            model.importLights = false;
            model.importVisibility = false;
            model.animationType = creature ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;
            model.importAnimation = creature;
            model.optimizeGameObjects = false;
            model.addCollider = false;
        }
    
        // World-space bounds of every mesh in a Resources model, for pipeline checks.
        public static string BoundsReport(string key)
        {
            var go = Resources.Load<GameObject>(key);
            if (!go) return "missing " + key;
            var inst = Object.Instantiate(go);
            try
            {
                return string.Join(" | ", inst.GetComponentsInChildren<MeshRenderer>(true).Select(r =>
                    r.name + " " + r.bounds.center.ToString("0.00") + " size " + r.bounds.size.ToString("0.00") + " v" + r.GetComponent<MeshFilter>().sharedMesh.vertexCount));
            }
            finally { Object.DestroyImmediate(inst); }
        }
        public static string AxisTest() => BoundsReport("GuildHouseArt/AxisTest");
        public static string HouseReport() => BoundsReport("GuildHouseArt/GuildHouse");

        // Summary of the imported Blender creature, for pipeline checks.
        public static string MossbackReport()
        {
            var go = Resources.Load<GameObject>("MossbackArt/Mossback");
            if (!go) return "missing";
            var lines = new System.Collections.Generic.List<string>();
            foreach (var smr in go.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var m = smr.sharedMesh;
                lines.Add(smr.name + " verts=" + m.vertexCount + " readable=" + m.isReadable + " bounds=" + m.bounds +
                    " bones=" + smr.bones.Length + " first=" + smr.bones[0].name + " local=" + smr.transform.localRotation.eulerAngles + "/" + smr.transform.localScale);
            }
            var clips = AssetDatabase.LoadAllAssetsAtPath("Assets/_TinyGiantProblems/Resources/MossbackArt/Mossback.fbx").OfType<AnimationClip>().Select(c => c.name + ":" + c.length.ToString("0.00"));
            lines.Add("clips " + string.Join(", ", clips));
            return string.Join(" | ", lines);
        }
    }
}
