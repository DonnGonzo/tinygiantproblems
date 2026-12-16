using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace TinyGiantProblems
{
    // Blender exports each part with its palette index and the existing technician joint ID.
    internal static class GuildModels
    {
        static readonly Dictionary<string, Mesh> meshes = new();
        static readonly string[] palette = { "266C69", "35857B", "215856", "643B26", "FFBE54", "507B39", "DE6850" };

        static Mesh Load(string key, int[] slots, Mesh rig = null)
        {
            if (meshes.TryGetValue(key, out var cached) && cached) return cached;
            var data = Resources.Load<TextAsset>("GuildArt/" + key);
            if (!data) return null;
            using var reader = new BinaryReader(new MemoryStream(data.bytes));
            Vector3 ReadVector() => new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var weights = new List<BoneWeight>();
            var faces = new List<int>[slots.Length];
            for (int i = 0; i < slots.Length; i++) faces[i] = new List<int>();
            for (int part = reader.ReadInt32(); part > 0; part--)
            {
                int slot = System.Array.IndexOf(slots, reader.ReadInt32());
                int joint = reader.ReadInt32(), count = reader.ReadInt32(), triangles = reader.ReadInt32();
                int start = vertices.Count;
                for (int i = 0; i < count; i++)
                {
                    var p = ReadVector();
                    vertices.Add(p);
                    normals.Add(ReadVector());
                    if (!rig) continue;
                    var weight = new BoneWeight { boneIndex0 = joint, weight0 = 1 };
                    if (joint == 3 && slot == TechnicianLook.Hat && p.y > .77f)
                    {
                        weight.boneIndex1 = 4;
                        weight.weight1 = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.09f, .21f, p.x));
                        weight.weight0 -= weight.weight1;
                    }
                    weights.Add(weight);
                }
                for (int i = 0; i < 3 * triangles; i++) faces[slot].Add(start + reader.ReadInt32());
            }
            var mesh = new Mesh { name = key, subMeshCount = slots.Length };
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            for (int i = 0; i < faces.Length; i++) mesh.SetTriangles(faces[i], i);
            if (rig)
            {
                mesh.bindposes = rig.bindposes;
                mesh.boneWeights = weights.ToArray();
            }
            mesh.RecalculateBounds();
            return meshes[key] = mesh;
        }

        public static void Dress(SkinnedMeshRenderer body)
        {
            if (!body || !body.sharedMesh) return;
            var mesh = Load("Pip", new[]{0,1,2,3,4,5,6,7}, body.sharedMesh);
            if (!mesh) return;
            body.sharedMesh = mesh;
            var materials = new Material[8];
            for (int i = 0; i < 8; i++)
                materials[i] = GameArt.Colored(TechnicianLook.Defaults[i], i == 7 ? .85f : i == 6 ? .55f : .18f);
            body.sharedMaterials = materials;
            TechnicianLook.Apply(body);
        }

        public static void Place(Transform parent, string key, Vector3 position, Quaternion rotation, Vector3 scale, params int[] slots)
        {
            var mesh = Load(key, slots);
            if (!mesh) return;
            var go = new GameObject(key);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            go.transform.localRotation = rotation;
            go.transform.localScale = scale;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var materials = new Material[slots.Length];
            for (int i = 0; i < slots.Length; i++)
            {
                ColorUtility.TryParseHtmlString("#" + palette[slots[i]], out var color);
                materials[i] = GameArt.Colored(color, .2f, key == "Lantern" && slots[i] == 4 ? 1.6f : 0);
            }
            go.AddComponent<MeshRenderer>().sharedMaterials = materials;
        }
    }
}
