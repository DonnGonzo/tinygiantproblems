using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace TinyGiantProblems.Editor
{
    // Studio shots of the technician holding every tool: front, side and in use,
    // on a plain platform high above the map. Writes TestResults/tools/*.png.
    [InitializeOnLoad]
    public static class ToolGripStudy
    {
        const string Flag = "TGP.ToolGripStudy";
        const string Scene = "Assets/_TinyGiantProblems/Scenes/Mossback_FirstPlayable.unity";
        const string Folder = "TestResults/tools";
        static readonly ItemId[] Order = { ItemId.Brush, ItemId.Vacuum, ItemId.Sprayer, ItemId.Grabber, ItemId.Scanner, ItemId.SnackLauncher, ItemId.RopeLauncher, ItemId.Claw, ItemId.Glider };

        static ToolGripStudy() { EditorApplication.playModeStateChanged += OnPlayMode; }

        [MenuItem("Tiny Giant Problems/Tool Grip Study (screenshots)")]
        public static void Run()
        {
            if (EditorApplication.isPlaying) { Begin(); return; }
            EditorSceneManager.OpenScene(Scene);
            SessionState.SetBool(Flag, true);
            EditorApplication.isPlaying = true;
        }

        static void OnPlayMode(PlayModeStateChange change)
        {
            if (change == PlayModeStateChange.EnteredPlayMode && SessionState.GetBool(Flag, false)) Begin();
            if (change == PlayModeStateChange.EnteredEditMode) SessionState.EraseBool(Flag);
        }

        static IEnumerator<float> routine;
        static double wakeAt;

        static void Begin()
        {
            routine = Steps();
            wakeAt = EditorApplication.timeSinceStartup + 2.5;
            EditorApplication.update -= Tick;
            EditorApplication.update += Tick;
        }

        static void Tick()
        {
            if (!EditorApplication.isPlaying) { EditorApplication.update -= Tick; return; }
            if (EditorApplication.timeSinceStartup < wakeAt) return;
            try
            {
                if (routine.MoveNext()) wakeAt = EditorApplication.timeSinceStartup + routine.Current;
                else { EditorApplication.update -= Tick; Debug.Log("Tool grip study done"); EditorApplication.isPlaying = !SessionState.GetBool(Flag, false); }
            }
            catch (System.Exception e) { Debug.LogException(e); EditorApplication.update -= Tick; }
        }

        static Transform stage;

        static IEnumerator<float> Steps()
        {
            Directory.CreateDirectory(Folder);
            var g = Expedition.Instance; var p = g.player; var econ = GuildEconomy.Instance;
            g.Begin(); g.nextReaction = 99999;
            p.automate = true;
            foreach (var item in ItemCatalog.ShopOrder) econ.Earn(item.price, "Grip study");
            foreach (var d in ItemCatalog.ShopOrder) econ.TryBuy(d);
            var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.name = "Grip study floor";
            stage = floor.transform;
            stage.position = new Vector3(0, 300, 0);
            stage.localScale = new Vector3(8, 1, 8);
            floor.GetComponent<Renderer>().sharedMaterial = GameArt.Colored(new Color(.42f, .46f, .4f), .1f);
            p.Warp(stage.position + Vector3.up * .6f);
            yield return 1.2f;
            foreach (var id in Order)
            {
                if (!Select(econ, id)) { Debug.LogWarning("Grip study: no " + id); continue; }
                p.Warp(stage.position + Vector3.up * .6f);
                p.UseOverride = false;
                yield return .7f;
                Shot(p, id + "-a-front", 0, 1.6f);
                Shot(p, id + "-b-right", 90, 1.6f);
                Shot(p, id + "-c-back", 200, 1.8f);
                p.UseOverride = true;
                yield return .45f;
                Shot(p, id + "-d-use", 60, 1.8f);
                p.UseOverride = false;
                yield return .3f;
            }
            Object.Destroy(floor);
        }

        static bool Select(GuildEconomy e, ItemId id)
        {
            for (int i = 0; i < Inventory.Size; i++)
                if (e.Inventory.slots[i].id == id)
                {
                    if (i >= Inventory.HotbarSize) { e.Inventory.MoveOrSwap(i, 8); i = 8; }
                    e.Inventory.Select(i); return true;
                }
            return false;
        }

        // Angle 0 looks at the technician's face; 90 is their right side.
        static void Shot(TechnicianMotor p, string name, float angle, float dist)
        {
            var fwd = p.model.forward; fwd.y = 0; fwd.Normalize();
            var dir = Quaternion.AngleAxis(angle, Vector3.up) * fwd;
            var target = p.transform.position + Vector3.up * .75f;
            var camGo = new GameObject("Grip study camera");
            var cam = camGo.AddComponent<Camera>();
            cam.fieldOfView = 35; cam.nearClipPlane = .05f;
            cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.78f, .82f, .86f);
            cam.transform.position = target + dir * dist * 1.6f + Vector3.up * .35f;
            cam.transform.LookAt(target);
            var rt = new RenderTexture(900, 900, 24);
            cam.targetTexture = rt; cam.Render();
            var prev = RenderTexture.active; RenderTexture.active = rt;
            var tex = new Texture2D(900, 900, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 900, 900), 0, 0); tex.Apply();
            File.WriteAllBytes($"{Folder}/{name}.png", tex.EncodeToPNG());
            RenderTexture.active = prev; cam.targetTexture = null;
            Object.Destroy(tex); rt.Release(); Object.Destroy(rt); Object.Destroy(camGo);
        }
    }
}
