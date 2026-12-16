using System.Collections.Generic;
using UnityEngine;

namespace TinyGiantProblems
{
    // Installs the Blender-authored Mossback (Resources/MossbackArt/Mossback.fbx,
    // built by Tools/blender/mb2_*.py) onto the scene's 21-joint MossbackSkeleton.
    //
    // The FBX carries four skinned meshes that share one armature:
    //   Mossback        body skin (baked colour + normal maps)
    //   MossbackFur     ~3000 hair clumps plus leaf ears, eyelids and tongue
    //   MossbackEyes    eyeballs
    //   MossbackContact the walkable surface, pushed out to the middle of the coat
    // Its armature has the 21 skeleton joints (matched by name), plus eye, lid and
    // "Fur NN" spring joints, which are created here as children of their parents.
    // MossbackSkeleton poses the joints procedurally; MossbackFurSim swings the fur.
    public sealed class MossbackWalker : MonoBehaviour
    {
        // Blender places the Spine joint at (0,0,4) Blender = (0,4,0) creature-local, and the
        // distance from the Head joint to the Tail base joint is 21.465 units (mb2_common.py).
        static readonly Vector3 SpineRest = new(0, 4, 0);
        const float HeadToTail = 21.4646f;
        readonly List<Mesh> owned = new();

        public Transform[] AllJoints { get; private set; }
        public SkinnedMeshRenderer Fur { get; private set; }
        public SkinnedMeshRenderer Eyes { get; private set; }
        public Transform EyeL { get; private set; }
        public Transform EyeR { get; private set; }
        public Transform LidL { get; private set; }
        public Transform LidR { get; private set; }
        // Creature-local height of each foot joint above the bottom of its sole.
        public readonly float[] SoleHeight = { .9f, .9f, .9f, .9f };

        public struct FurJoint
        {
            public Transform joint;
            public Vector3 restDirection;   // joint-local, toward the clump tips
            public float length;            // world units
            public float floppiness;        // 0 stiff .. 1 loose
        }
        public FurJoint[] FurJoints { get; private set; } = new FurJoint[0];

        public bool Install(MossbackSkeleton rig)
        {
            var model = Resources.Load<GameObject>("MossbackArt/Mossback");
            if (!model) { Debug.LogWarning("Mossback model missing from Resources/MossbackArt"); return false; }
            SkinnedMeshRenderer visual = null, proxy = null, fur = null, eyes = null;
            foreach (var s in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                switch (s.name)
                {
                    case "Mossback": visual = s; break;
                    case "MossbackContact": proxy = s; break;
                    case "MossbackFur": fur = s; break;
                    case "MossbackEyes": eyes = s; break;
                }
            if (!visual || !proxy || !visual.sharedMesh.isReadable)
            {
                Debug.LogWarning("Mossback model is not imported as a readable skinned mesh");
                return false;
            }
            rig.ResetPose();

            // Bind positions (mesh space) of every bone any renderer uses.
            var bind = new Dictionary<string, Vector3>();
            foreach (var s in new[] { visual, proxy, fur, eyes })
            {
                if (!s) continue;
                var bones = s.bones; var poses = s.sharedMesh.bindposes;
                for (int b = 0; b < bones.Length; b++)
                    if (bones[b] && !bind.ContainsKey(bones[b].name)) bind[bones[b].name] = poses[b].inverse.GetColumn(3);
            }
            foreach (var j in rig.joints)
                if (!bind.ContainsKey(j.name)) { Debug.LogWarning("Mossback model is missing joint " + j.name); return false; }

            // Mesh space -> creature-local space: face +Z, stand on +Y, Blender units.
            Vector3 P(int i) => bind[rig.joints[i].name];
            Vector3 forward = P(2) - P(6);
            Vector3 up = P(0) - (P(11) + P(14) + P(17) + P(20)) / 4;
            float scale = HeadToTail / forward.magnitude;
            var rotation = Quaternion.Inverse(Quaternion.LookRotation(Vector3.ProjectOnPlane(forward, up), up));
            var toRoot = Matrix4x4.TRS(SpineRest - rotation * P(0) * scale, rotation, Vector3.one * scale);
            Vector3 Place(Vector3 meshPoint) => transform.TransformPoint(toRoot.MultiplyPoint3x4(meshPoint));

            // Scene joints are ordered parent first, so world placement never disturbs a placed child.
            var index = new Dictionary<string, int>();
            var all = new List<Transform>();
            for (int i = 0; i < rig.joints.Length; i++)
            {
                var joint = rig.joints[i];
                joint.localRotation = Quaternion.identity;
                joint.position = Place(bind[joint.name]);
                rig.restPositions[i] = joint.localPosition;
                index[joint.name] = i; all.Add(joint);
            }
            // Extra joints follow the model's own hierarchy (walked parent first).
            foreach (var t in model.GetComponentsInChildren<Transform>(true))
            {
                if (index.ContainsKey(t.name) || !bind.ContainsKey(t.name) || !t.parent) continue;
                if (!index.TryGetValue(t.parent.name, out int parent)) continue;
                var joint = new GameObject(t.name).transform;
                joint.SetParent(all[parent], false);
                joint.localRotation = Quaternion.identity;
                joint.position = Place(bind[t.name]);
                index[t.name] = all.Count; all.Add(joint);
            }
            AllJoints = all.ToArray();
            EyeL = Find("Eye L"); EyeR = Find("Eye R"); LidL = Find("Lid L"); LidR = Find("Lid R");

            var body = Convert(visual, index, toRoot, rig.body.transform, "Mossback skin");
            var contact = Convert(proxy, index, toRoot, rig.physicsSkin.transform, "Mossback contact");
            Inset(contact, CoatInset * rig.creature.transform.lossyScale.y / rig.physicsSkin.transform.lossyScale.y);
            rig.body.sharedMesh = body;
            rig.body.bones = AllJoints;
            rig.body.rootBone = AllJoints[0];
            rig.body.quality = SkinQuality.Bone4;
            var skin = Resources.Load<Material>("MossbackArt/MossbackSkin");
            if (skin) rig.body.sharedMaterials = new[] { skin };
            var bounds = body.bounds; bounds.Expand(8);
            rig.body.localBounds = bounds;
            rig.physicsSkin.sharedMesh = rig.collisionRestMesh = rig.bodyCollider.sharedMesh = contact;
            rig.physicsSkin.bones = AllJoints;

            if (fur) Fur = Attach(rig, Convert(fur, index, toRoot, rig.body.transform, "Mossback fur"), "Mossback fur", "MossbackArt/MossbackFur", bounds);
            if (eyes) Eyes = Attach(rig, Convert(eyes, index, toRoot, rig.body.transform, "Mossback eyes"), "Mossback eyes", "MossbackArt/MossbackEyes", bounds);

            MeasureSoles(rig, body);
            if (Fur) MeasureFur();

            // The sneeze puff rides on the snout tip.
            var motion = rig.creature.GetComponent<MossbackMotion>();
            if (motion && motion.sneezePuff)
            {
                var nose = motion.sneezePuff.transform;
                nose.SetParent(rig.joints[2], true);
                nose.position = rig.body.transform.TransformPoint(Snout(body));
                nose.rotation = transform.rotation;
            }
            return true;
        }

        Transform Find(string name) => System.Array.Find(AllJoints, j => j.name == name);

        SkinnedMeshRenderer Attach(MossbackSkeleton rig, Mesh mesh, string name, string material, Bounds bounds)
        {
            var go = new GameObject(name);
            go.layer = rig.body.gameObject.layer;
            go.transform.SetParent(rig.body.transform.parent, false);
            go.transform.localPosition = rig.body.transform.localPosition;
            go.transform.localRotation = rig.body.transform.localRotation;
            go.transform.localScale = rig.body.transform.localScale;
            var r = go.AddComponent<SkinnedMeshRenderer>();
            r.sharedMesh = mesh;
            r.bones = AllJoints;
            r.rootBone = AllJoints[0];
            r.quality = SkinQuality.Bone4;
            r.localBounds = bounds;
            r.shadowCastingMode = rig.body.shadowCastingMode;
            var m = Resources.Load<Material>(material);
            if (m) r.sharedMaterial = m;
            return r;
        }

        void MeasureSoles(MossbackSkeleton rig, Mesh body)
        {
            var verts = body.vertices; var weights = body.boneWeights;
            var up = rig.creature.transform.up;
            float scale = rig.creature.transform.lossyScale.y;
            for (int leg = 0; leg < 4; leg++)
            {
                int foot = 11 + leg * 3;
                float low = 0; bool any = false;
                for (int i = 0; i < verts.Length; i++)
                {
                    var w = weights[i];
                    float wf = (w.boneIndex0 == foot ? w.weight0 : 0) + (w.boneIndex1 == foot ? w.weight1 : 0);
                    if (wf < .5f) continue;
                    float h = Vector3.Dot(rig.body.transform.TransformPoint(verts[i]) - rig.joints[foot].position, up);
                    if (!any || h < low) { low = h; any = true; }
                }
                if (any) SoleHeight[leg] = -low / scale;
            }
        }

        void MeasureFur()
        {
            var mesh = Fur.sharedMesh; var verts = mesh.vertices; var weights = mesh.boneWeights;
            var sum = new Dictionary<int, Vector3>(); var count = new Dictionary<int, float>();
            for (int i = 0; i < verts.Length; i++)
            {
                var w = weights[i];
                if (w.weight0 < .45f || !AllJoints[w.boneIndex0].name.StartsWith("Fur ")) continue;
                var p = Fur.transform.TransformPoint(verts[i]);
                sum[w.boneIndex0] = (sum.TryGetValue(w.boneIndex0, out var s) ? s : Vector3.zero) + p;
                count[w.boneIndex0] = (count.TryGetValue(w.boneIndex0, out var c) ? c : 0) + 1;
            }
            var list = new List<FurJoint>();
            foreach (var kv in sum)
            {
                var joint = AllJoints[kv.Key];
                var tip = kv.Value / count[kv.Key];
                var d = tip - joint.position;
                if (d.magnitude < .05f) continue;
                // tufts on the head and tail are looser than the body coat
                string parent = joint.parent ? joint.parent.name : "";
                float floppy = parent.StartsWith("Tail") ? 1f : parent == "Head" ? .8f : parent.EndsWith("knee") || parent.EndsWith("hip") ? .45f : .65f;
                list.Add(new FurJoint { joint = joint, restDirection = joint.InverseTransformDirection(d).normalized, length = d.magnitude, floppiness = floppy });
            }
            FurJoints = list.ToArray();
        }

        static Vector3 Snout(Mesh mesh)
        {
            var best = Vector3.zero;
            foreach (var v in mesh.vertices) if (v.z > best.z) best = v;
            return best + new Vector3(0, .3f, .2f);
        }

        // The exported walk surface floats in the middle of the coat; sink it a little so
        // boots press into the fur instead of hovering over the gaps between clumps.
        const float CoatInset = .38f;
        static void Inset(Mesh mesh, float distance)
        {
            mesh.RecalculateNormals();
            var v = mesh.vertices; var n = mesh.normals;
            for (int i = 0; i < v.Length; i++) v[i] -= n[i] * distance;
            mesh.vertices = v;
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
        }

        // Re-expresses an imported skinned mesh in the target renderer's space,
        // weighted to the installed joints (matched by name) with fresh bind poses.
        Mesh Convert(SkinnedMeshRenderer source, Dictionary<string, int> jointIndex, Matrix4x4 toRoot, Transform target, string name)
        {
            var src = source.sharedMesh;
            var toTarget = target.worldToLocalMatrix * transform.localToWorldMatrix * toRoot;
            var normalMatrix = toTarget.inverse.transpose;
            var vertices = src.vertices;
            var normals = src.normals;
            var tangents = src.tangents;
            for (int i = 0; i < vertices.Length; i++)
            {
                vertices[i] = toTarget.MultiplyPoint3x4(vertices[i]);
                if (i < normals.Length) normals[i] = normalMatrix.MultiplyVector(normals[i]).normalized;
                if (i < tangents.Length)
                {
                    var t = toTarget.MultiplyVector(tangents[i]).normalized;
                    tangents[i] = new Vector4(t.x, t.y, t.z, tangents[i].w);
                }
            }
            var map = new int[source.bones.Length];
            for (int b = 0; b < map.Length; b++) map[b] = source.bones[b] && jointIndex.TryGetValue(source.bones[b].name, out int j) ? j : 0;
            var weights = src.boneWeights;
            for (int i = 0; i < weights.Length; i++)
            {
                var w = weights[i];
                w.boneIndex0 = map[w.boneIndex0]; w.boneIndex1 = map[w.boneIndex1];
                w.boneIndex2 = map[w.boneIndex2]; w.boneIndex3 = map[w.boneIndex3];
                weights[i] = w;
            }
            var bind = new Matrix4x4[AllJoints.Length];
            for (int j = 0; j < AllJoints.Length; j++) bind[j] = AllJoints[j].worldToLocalMatrix * target.localToWorldMatrix;
            var mesh = new Mesh
            {
                name = name,
                indexFormat = vertices.Length > 65000 ? UnityEngine.Rendering.IndexFormat.UInt32 : UnityEngine.Rendering.IndexFormat.UInt16,
            };
            mesh.vertices = vertices;
            if (normals.Length == vertices.Length) mesh.normals = normals;
            if (tangents.Length == vertices.Length) mesh.tangents = tangents;
            mesh.uv = src.uv;
            mesh.subMeshCount = src.subMeshCount;
            for (int s = 0; s < src.subMeshCount; s++) mesh.SetTriangles(src.GetTriangles(s), s);
            mesh.boneWeights = weights;
            mesh.bindposes = bind;
            mesh.RecalculateBounds();
            owned.Add(mesh);
            return mesh;
        }

        void OnDestroy() { foreach (var m in owned) if (m) Destroy(m); }
    }
}
