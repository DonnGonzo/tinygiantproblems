using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace TinyGiantProblems.Editor
{
    // Puts the visible extraction beacon model on Expedition.extraction in the
    // open scene, grounded on Mossback's back, and drops the stray MeshFilter
    // the harness removal left there (a mesh with no renderer = invisible).
    public static class BeaconSetup
    {
        [MenuItem("Tiny Giant Problems/Scene/Set up extraction beacon")]
        public static string Run()
        {
            var game = Object.FindAnyObjectByType<Expedition>();
            if (!game || !game.extraction || !game.creature) return "No Expedition / extraction / creature in the open scene";
            var spot = game.extraction;
            var frame = game.creature.transform;
            var before = spot.position;
            Physics.SyncTransforms();
            if (MossbackSurface.Surface(frame, spot.position, out var hit)) spot.position = hit.point;
            var stray = spot.GetComponent<MeshFilter>();
            if (stray && !spot.GetComponent<Renderer>()) Object.DestroyImmediate(stray);
            var model = ExtractionBeacon.EnsureModel(spot);
            // Decorative only: its collision policy pointed at colliders GameArt.Model strips.
            foreach (var policy in model.GetComponentsInChildren<PropCollisionPolicy>(true)) Object.DestroyImmediate(policy);
            // Tether points: drop the leftover cylinder MeshFilters (pegs are added at runtime by TetherPegs).
            int pegs = 0;
            if (game.player && game.player.anchors != null)
                foreach (var a in game.player.anchors)
                    if (a && a.TryGetComponent<MeshFilter>(out var mf) && !a.GetComponent<Renderer>()) { Object.DestroyImmediate(mf); pegs++; }
            EditorSceneManager.MarkSceneDirty(spot.gameObject.scene);
            EditorSceneManager.SaveScene(spot.gameObject.scene);
            return $"Beacon moved {before} -> {spot.position} (grounded: {hit.collider != null}); model renderers: {model.GetComponentsInChildren<Renderer>().Length}; stray anchor meshes removed: {pegs}";
        }
    }
}
