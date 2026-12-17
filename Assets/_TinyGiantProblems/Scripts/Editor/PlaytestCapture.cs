using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace TinyGiantProblems.Editor
{
    // Enters Play mode in the Mossback scene, drives PlaytestDriver and writes
    // screenshots + report.txt to TestResults/playtest. Works from the menu or
    // headless (without -nographics):
    //   Unity -batchmode -projectPath . -executeMethod TinyGiantProblems.Editor.PlaytestCapture.Run
    [InitializeOnLoad]
    public static class PlaytestCapture
    {
        const string Flag = "TGP.PlaytestCapture";
        const string Scene = "Assets/_TinyGiantProblems/Scenes/Mossback_FirstPlayable.unity";

        static PlaytestCapture()
        {
            EditorApplication.playModeStateChanged += OnPlayMode;
        }

        [MenuItem("Tiny Giant Problems/Playtest Capture (screenshots + report)")]
        public static void Run()
        {
            if (EditorApplication.isPlaying) { Debug.LogWarning("Start the capture from Edit mode."); return; }
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            EditorSceneManager.OpenScene(Scene);
            foreach (var key in ProgressKeys)
                SessionState.SetString(Flag + key, PlayerPrefs.GetString(key, ""));
            SessionState.SetBool(Flag, true);
            EditorApplication.isPlaying = true;
        }

        // Guild House route tour only (stairs, crates, shelf tower, balcony, claw wall).
        [MenuItem("Tiny Giant Problems/Playtest Capture (Guild House routes)")]
        public static void RunHall()
        {
            SessionState.SetBool(Flag + ".Hall", true);
            Run();
        }

        // Bath Day set piece: lead, wade, soak, the big shake, climb back on.
        [MenuItem("Tiny Giant Problems/Playtest Capture (Bath Day)")]
        public static void RunBath()
        {
            SessionState.SetBool(Flag + ".Bath", true);
            Run();
        }

        [MenuItem("Tiny Giant Problems/Playtest Capture (Emotes)")]
        public static void RunEmotes()
        {
            SessionState.SetBool(Flag + ".Emotes", true);
            Run();
        }

        static readonly string[] ProgressKeys = { "TGP.Save.v1", "TGP.Placements.v1", "TGP.Missions.v1" };

        static void OnPlayMode(PlayModeStateChange change)
        {
            if (change == PlayModeStateChange.EnteredPlayMode && SessionState.GetBool(Flag, false)) Start();
            if (change == PlayModeStateChange.EnteredEditMode && SessionState.GetBool(Flag, false))
            {
                // Restore after OnApplicationQuit has flushed the temporary run.
                foreach (var key in ProgressKeys)
                {
                    var value = SessionState.GetString(Flag + key, "");
                    if (value.Length == 0) PlayerPrefs.DeleteKey(key);
                    else PlayerPrefs.SetString(key, value);
                }
                PlayerPrefs.Save();
                SessionState.EraseBool(Flag);
                if (Application.isBatchMode) EditorApplication.Exit(System.IO.File.ReadAllText("TestResults/playtest/report.txt").Contains("FAIL") ? 1 : 0);
            }
        }

        static void Start()
        {
            var driver = new GameObject("Playtest driver").AddComponent<PlaytestDriver>();
            driver.Finished = () => { if (SessionState.GetBool(Flag, false)) EditorApplication.isPlaying = false; };
            if (SessionState.GetBool(Flag + ".Hall", false)) { SessionState.EraseBool(Flag + ".Hall"); driver.Invoke(nameof(PlaytestDriver.RunHall), 1.5f); }
            else if (SessionState.GetBool(Flag + ".Emotes", false)) { SessionState.EraseBool(Flag + ".Emotes"); driver.Invoke(nameof(PlaytestDriver.RunEmotes), 1.5f); }
            else if (SessionState.GetBool(Flag + ".Bath", false)) { SessionState.EraseBool(Flag + ".Bath"); driver.Invoke(nameof(PlaytestDriver.RunBath), 1.5f); }
            else driver.Run();
        }
    }
}
