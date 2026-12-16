using System;
using System.IO;
using System.Reflection;
using UnityEditor;
using UnityEngine;

namespace TinyGiantProblems.Editor
{
    // Development aid: lets external tools (build scripts, Blender pipeline, assistants)
    // drive the open editor. Write one command per line to Temp/EditorBridge/command.txt:
    //   refresh                          AssetDatabase.Refresh
    //   reimport <asset path>            force-reimport one asset
    //   invoke <Namespace.Type.Method>   call a static method (string result is logged)
    // Results are appended to Temp/EditorBridge/log.txt. Nothing runs unless the file exists.
    [InitializeOnLoad]
    static class EditorCommandBridge
    {
        const string Folder = "Temp/EditorBridge";
        static double next;

        static EditorCommandBridge()
        {
            EditorApplication.update += Poll;
            Application.logMessageReceived += (msg, stack, type) =>
            {
                if (type == LogType.Error || type == LogType.Exception) Log("[" + type + "] " + msg);
            };
        }

        static void Log(string line)
        {
            try { Directory.CreateDirectory(Folder); File.AppendAllText(Folder + "/log.txt", DateTime.Now.ToString("HH:mm:ss ") + line + "\n"); }
            catch (IOException) { }
        }

        static void Poll()
        {
            if (EditorApplication.timeSinceStartup < next) return;
            next = EditorApplication.timeSinceStartup + .5;
            string path = Folder + "/command.txt";
            if (!File.Exists(path) || EditorApplication.isCompiling || EditorApplication.isUpdating) return;
            string[] lines;
            try { lines = File.ReadAllLines(path); File.Delete(path); }
            catch (IOException) { return; }
            foreach (var raw in lines)
            {
                var line = raw.Trim();
                if (line.Length == 0) continue;
                Log("> " + line);
                try { Run(line); }
                catch (Exception e) { Log("FAILED " + (e.InnerException ?? e)); }
            }
        }

        static void Run(string line)
        {
            int space = line.IndexOf(' ');
            string verb = space < 0 ? line : line.Substring(0, space);
            string arg = space < 0 ? "" : line.Substring(space + 1).Trim();
            switch (verb)
            {
                case "refresh": AssetDatabase.Refresh(); Log("refreshed"); break;
                case "reimport": AssetDatabase.ImportAsset(arg, ImportAssetOptions.ForceUpdate); Log("reimported " + arg); break;
                case "invoke":
                    int dot = arg.LastIndexOf('.');
                    var type = FindType(arg.Substring(0, dot)) ?? throw new Exception("No type " + arg.Substring(0, dot));
                    var method = type.GetMethod(arg.Substring(dot + 1), BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, Type.EmptyTypes, null)
                        ?? throw new Exception("No method " + arg);
                    Log("result: " + method.Invoke(null, null));
                    break;
                default: Log("unknown command " + verb); break;
            }
        }

        static Type FindType(string name)
        {
            foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
            {
                var t = asm.GetType(name);
                if (t != null) return t;
            }
            return null;
        }
    }
}
