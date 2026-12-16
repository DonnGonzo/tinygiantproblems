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
            path.Contains("/Resources/MossbackArt/") || path.Contains("/Resources/GuildHouseArt/") || path.Contains("/Resources/JunkArt/") || path.Contains("/Resources/BathArt/");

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
    
        // Mossback v2 textures (Tools/blender/mb2_*.py).
        void OnPreprocessTexture()
        {
            if (!assetPath.Contains("/Art/MossbackBlender/MossbackV2_")) return;
            var t = (TextureImporter)assetImporter;
            bool normal = assetPath.EndsWith("_Normal.png");
            t.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            t.sRGBTexture = !normal;
            t.mipmapEnabled = true;
            t.anisoLevel = 4;
            t.alphaSource = TextureImporterAlphaSource.None;
            if (assetPath.EndsWith("_Fur.png"))
            {
                t.maxTextureSize = 512; t.wrapMode = TextureWrapMode.Clamp;
                t.textureCompression = TextureImporterCompression.Uncompressed;
                t.mipMapsPreserveCoverage = false;
            }
            else if (assetPath.EndsWith("_Eye.png")) { t.maxTextureSize = 512; t.wrapMode = TextureWrapMode.Clamp; t.textureCompression = TextureImporterCompression.CompressedHQ; }
            else { t.maxTextureSize = 4096; t.textureCompression = TextureImporterCompression.CompressedHQ; }
        }

        // Points the Mossback materials at the v2 textures and creates the fur and eye materials.
        [MenuItem("Tiny Giant Problems/Art/Set Up Mossback Materials")]
        public static string SetupMossbackMaterials()
        {
            const string art = "Assets/_TinyGiantProblems/Art/MossbackBlender/";
            const string res = "Assets/_TinyGiantProblems/Resources/MossbackArt/";
            Texture2D Tex(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>(art + n + ".png");
            var skin = AssetDatabase.LoadAssetAtPath<Material>(res + "MossbackSkin.mat");
            if (!skin) return "MossbackSkin.mat missing";
            Material Make(string name)
            {
                var m = AssetDatabase.LoadAssetAtPath<Material>(res + name + ".mat");
                if (!m) { m = new Material(skin.shader); AssetDatabase.CreateAsset(m, res + name + ".mat"); }
                return m;
            }
            void Set(Material m, Texture2D baseMap, Texture2D normal, float smooth)
            {
                m.SetTexture("_BaseMap", baseMap); m.SetTexture("_MainTex", baseMap);
                m.SetColor("_BaseColor", Color.white); m.SetColor("_Color", Color.white);
                m.SetTexture("_BumpMap", normal); m.SetFloat("_BumpScale", 1);
                if (normal) m.EnableKeyword("_NORMALMAP"); else m.DisableKeyword("_NORMALMAP");
                m.SetTexture("_MetallicGlossMap", null); m.DisableKeyword("_METALLICSPECGLOSSMAP");
                m.SetTexture("_OcclusionMap", null); m.DisableKeyword("_OCCLUSIONMAP");
                m.SetFloat("_Metallic", 0); m.SetFloat("_Smoothness", smooth); m.SetFloat("_Glossiness", smooth);
                m.SetFloat("_Cull", 2);
                EditorUtility.SetDirty(m);
            }
            Set(skin, Tex("MossbackV2_Color"), Tex("MossbackV2_Normal"), .22f);
            var fur = Make("MossbackFur");
            var furShader = Shader.Find("TinyGiant/Moss Fur");
            if (furShader && fur.shader != furShader) fur.shader = furShader;
            Set(fur, Tex("MossbackV2_Fur"), null, .18f);
            Set(Make("MossbackEyes"), Tex("MossbackV2_Eye"), null, .9f);
            AssetDatabase.SaveAssets();
            return "materials ready";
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
    
        // Play mode only: where each foot's sole sits relative to the ground under it.
        public static string FootReport()
        {
            if (!Application.isPlaying) { EditorApplication.isPlaying = true; return "entering play, invoke again"; }
            var rig = Object.FindFirstObjectByType<TinyGiantProblems.MossbackSkeleton>();
            if (!rig) return "no rig";
            var baked = new Mesh(); rig.body.BakeMesh(baked, true);
            var verts = baked.vertices; var tr = rig.body.transform;
            var terrain = Terrain.activeTerrain;
            var lines = new System.Collections.Generic.List<string>();
            lines.Add($"pace {rig.creature.Pace:0.00} scale {rig.creature.transform.lossyScale.y:0.00}");
            for (int leg = 0; leg < 4; leg++)
            {
                var foot = rig.joints[11 + leg * 3];
                float ground = terrain.SampleHeight(foot.position) + terrain.transform.position.y;
                float low = float.MaxValue;
                foreach (var v in verts)
                {
                    var w = tr.TransformPoint(v);
                    var d = w - foot.position; d.y = 0;
                    if (d.magnitude < 6) low = Mathf.Min(low, w.y);
                }
                lines.Add($"{foot.name} joint {foot.position.y - ground:0.00} above ground, sole {low - ground:0.00} above ground");
            }
            Object.Destroy(baked);
            return string.Join(" | ", lines);
        }
    
        // Play mode only: renders the Mossback from a few angles to TestResults/mossback/.
        public static string CreatureShots()
        {
            if (!Application.isPlaying) { EditorApplication.isPlaying = true; return "entering play, invoke again"; }
            var rig = Object.FindFirstObjectByType<TinyGiantProblems.MossbackSkeleton>();
            if (!rig) return "no rig";
            var frame = rig.creature.transform;
            var dir = System.IO.Path.GetFullPath("TestResults/mossback"); System.IO.Directory.CreateDirectory(dir);
            var go = new GameObject("Shot camera"); var cam = go.AddComponent<Camera>();
            cam.fieldOfView = 40; cam.farClipPlane = 3000; cam.nearClipPlane = .3f;
            var rt = new RenderTexture(1400, 1000, 24); cam.targetTexture = rt;
            var views = new (string, Vector3, Vector3)[]
            {
                ("front", new Vector3(-30, 14, 46), new Vector3(0, 4, 2)),
                ("side", new Vector3(62, 6, -2), new Vector3(0, 3.5f, 0)),
                ("face", new Vector3(-7, 11, 34), new Vector3(0, 8.5f, 14)),
                ("back", new Vector3(34, 22, -40), new Vector3(0, 4, -2)),
                ("feet", new Vector3(40, -3, 4), new Vector3(0, -3.5f, 0)),
                ("feet2", new Vector3(-40, -3, 4), new Vector3(0, -3.5f, 0)),
            };
            var tex = new Texture2D(1400, 1000, TextureFormat.RGB24, false);
            foreach (var (name, eye, look) in views)
            {
                go.transform.position = frame.TransformPoint(eye);
                go.transform.rotation = Quaternion.LookRotation(frame.TransformPoint(look) - go.transform.position, frame.up);
                cam.Render();
                RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, 1400, 1000), 0, 0); tex.Apply(); RenderTexture.active = null;
                System.IO.File.WriteAllBytes(dir + "/" + name + ".png", tex.EncodeToPNG());
            }
            Object.Destroy(tex); cam.targetTexture = null; Object.Destroy(rt); Object.Destroy(go);
            return "shots in " + dir;
        }
    
        // Play mode only: how far pinned mess sits from the live coat surface.
        public static string PinReport()
        {
            if (!Application.isPlaying) { EditorApplication.isPlaying = true; return "entering play, invoke again"; }
            var rig = Object.FindFirstObjectByType<TinyGiantProblems.MossbackSkeleton>();
            if (!rig) return "no rig";
            rig.RefreshCollision(); Physics.SyncTransforms();
            int n = 0, pinned = 0; float worst = 0, sum = 0;
            foreach (var spot in Object.FindObjectsByType<TinyGiantProblems.MessSpot>(FindObjectsSortMode.None))
            {
                n++;
                if (!spot.GetComponent<TinyGiantProblems.SkinPin>()) continue;
                pinned++;
                var up = spot.transform.up; if (!rig.bodyCollider.Raycast(new Ray(spot.transform.position + up * 4, -up), out var h, 12)) { worst = 99; continue; } float d = Mathf.Abs(h.distance - 4);
                worst = Mathf.Max(worst, d); sum += d;
            }
            var motor = Object.FindFirstObjectByType<TinyGiantProblems.TechnicianMotor>();
            return $"spots {n}, pinned {pinned}, mean gap {(pinned > 0 ? sum / pinned : 0):F2}, worst {worst:F2} (world units); pace {rig.creature.Pace:F2}";
        }
    
        // Checks every junk item has a model and renders an icon sheet to TestResults/junk-icons.png.
        public static string JunkReport()
        {
            var missing = new System.Collections.Generic.List<string>();
            var ids = TinyGiantProblems.JunkCatalog.All;
            var sheet = new Texture2D(6 * 128, 4 * 128, TextureFormat.RGBA32, false);
            var clear = new Color32[sheet.width * sheet.height]; for (int i = 0; i < clear.Length; i++) clear[i] = new Color32(40, 60, 55, 255);
            sheet.SetPixels32(clear);
            for (int i = 0; i < ids.Count; i++)
            {
                var def = TinyGiantProblems.ItemCatalog.Get(ids[i]);
                var holder = new GameObject("probe");
                var m = TinyGiantProblems.JunkArt.Build(def, holder.transform, 1);
                if (!m) missing.Add(def.name);
                Object.DestroyImmediate(holder);
                var tex = TinyGiantProblems.ItemIcons.Render(def, 128);
                if (!tex) continue;
                var px = tex.GetPixels();
                for (int k = 0; k < px.Length; k++) if (px[k].a < .5f) px[k] = new Color(.16f, .24f, .22f, 1);
                sheet.SetPixels((i % 6) * 128, (3 - i / 6) * 128, 128, 128, px);
                Object.DestroyImmediate(tex);
            }
            sheet.Apply();
            System.IO.Directory.CreateDirectory("TestResults");
            System.IO.File.WriteAllBytes("TestResults/junk-icons.png", sheet.EncodeToPNG());
            return $"junk {ids.Count}, missing models: {(missing.Count == 0 ? "none" : string.Join(", ", missing))}";
        }
    
        public static string CabinetReport()
        {
            var c = Object.FindFirstObjectByType<TinyGiantProblems.CurioCabinet>();
            var r = TinyGiantProblems.GuildHall.Root;
            if (!c || !r) return "no cabinet";
            var rs = c.GetComponentsInChildren<Renderer>();
            var b = rs[0].bounds; foreach (var x in rs) b.Encapsulate(x.bounds);
            var shelfPart = System.Array.Find(rs, x => x.name.Contains("PlankLight"));
            return $"renderers {rs.Length} center {r.InverseTransformPoint(b.center)} size {b.size} fwd {r.InverseTransformDirection(c.transform.forward)} shelf {(shelfPart ? r.InverseTransformPoint(shelfPart.bounds.center).ToString() : "none")}";
        }
    
        public static string LakeReport()
        {
            if (!Application.isPlaying) { EditorApplication.isPlaying = true; return "entering play, invoke again"; }
            var lake = TinyGiantProblems.BathLake.Instance; if (!lake) return "no lake";
            var lines = new System.Collections.Generic.List<string>();
            lines.Add($"centre {lake.Centre} waterY {lake.WaterY} ground {TinyGiantProblems.CreatureFrame.GroundAt(lake.Centre)}");
            foreach (var t in Terrain.activeTerrains) lines.Add($"terrain {t.name} {t.transform.position} {t.terrainData.size} active {t.isActiveAndEnabled} h {t.SampleHeight(lake.Centre) + t.transform.position.y}");
            foreach (var r in lake.GetComponentsInChildren<MeshRenderer>(true))
                if (r.name.Contains("Water__") || r.name.Contains("Bed")) lines.Add($"{r.name} on {r.enabled}/{r.gameObject.activeInHierarchy} bounds {r.bounds.center} {r.bounds.size} mat {r.sharedMaterial?.shader?.name} verts {r.GetComponent<MeshFilter>().sharedMesh?.vertexCount}");
            var cam = new GameObject("lake shot").AddComponent<Camera>();
            cam.farClipPlane = 2000;
            void Shot(string file, Vector3 eye)
            {
                cam.transform.position = eye; cam.transform.LookAt(lake.Centre);
                var rt = new RenderTexture(1280, 720, 24); cam.targetTexture = rt; cam.Render();
                RenderTexture.active = rt; var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); tex.Apply(); RenderTexture.active = null;
                System.IO.File.WriteAllBytes("TestResults/playtest/" + file, tex.EncodeToPNG());
                cam.targetTexture = null; Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
            }
            Shot("lake-top.png", lake.Centre + new Vector3(0, 190, -90));
            Shot("lake-side.png", lake.Centre + new Vector3(110, 35, -60));
            Object.DestroyImmediate(cam.gameObject);
            return string.Join("\n", lines);
        }

        public static string WorldReport()
        {
            if (!Application.isPlaying) { EditorApplication.isPlaying = true; return "entering play, invoke again"; }
            var g = TinyGiantProblems.Expedition.Instance; var f = g.creature.transform;
            var t = Terrain.activeTerrain;
            var lines = new System.Collections.Generic.List<string>();
            lines.Add($"creature {f.position} fwd {f.forward} right {f.right} scale {f.lossyScale}");
            lines.Add($"circle centre {f.position + f.right * 41}");
            lines.Add($"terrain {t.transform.position} size {t.terrainData.size} res {t.terrainData.heightmapResolution}");
            if (TinyGiantProblems.GuildHall.Root) lines.Add($"guild {TinyGiantProblems.GuildHall.Root.position}");
            lines.Add($"extraction {g.extraction.position}");
            var rs = g.creature.GetComponentsInChildren<SkinnedMeshRenderer>();
            var bb = rs[0].bounds; foreach (var x in rs) bb.Encapsulate(x.bounds);
            lines.Add($"creature bounds min {bb.min} max {bb.max}");
            foreach (var l in t.terrainData.terrainLayers) lines.Add("layer " + (l ? l.name : "null"));
            lines.Add($"details {t.terrainData.detailPrototypes.Length} trees {t.terrainData.treeInstanceCount} alpha {t.terrainData.alphamapResolution}");
            lines.Add($"player {g.player.transform.position} cc {g.player.GetComponent<CharacterController>()?.height}");
            var c = f.position + f.right * 41;
            for (int a = 0; a < 360; a += 30)
            {
                var row = $"a{a}:";
                for (int r = 50; r <= 150; r += 25)
                {
                    var p = c + Quaternion.Euler(0, a, 0) * Vector3.forward * r;
                    row += $" r{r}={t.SampleHeight(p) + t.transform.position.y:0.0}";
                }
                lines.Add(row);
            }
            return string.Join(" | ", lines);
        }
    }
}
