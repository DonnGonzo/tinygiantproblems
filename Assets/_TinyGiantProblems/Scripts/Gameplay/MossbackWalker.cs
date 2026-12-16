using System.Collections.Generic;
using UnityEngine;

namespace TinyGiantProblems
{
    // Installs the Blender-authored Mossback (Resources/MossbackArt/Mossback.fbx,
    // built by Tools/blender/mb_*.py) onto the scene's 21-joint MossbackSkeleton.
    // The FBX bones share the joint names, so the rest pose, skin weights and the
    // skinned contact proxy all come from Blender; MossbackSkeleton keeps posing
    // the joints procedurally (walk IK, looks, reactions).
    public sealed class MossbackWalker : MonoBehaviour
    {
        // Blender places the Spine joint at (0,0,4) Blender = (0,4,0) creature-local, and the
        // distance from the Head joint to the Tail base joint is 21.84 units.
        static readonly Vector3 SpineRest = new(0, 4, 0);
        const float HeadToTail = 21.84f;
        Mesh body, contact;

        public void Install(MossbackSkeleton rig)
        {
            var model = Resources.Load<GameObject>("MossbackArt/Mossback");
            if (!model) { Debug.LogWarning("Mossback model missing from Resources/MossbackArt"); return; }
            SkinnedMeshRenderer visual = null, proxy = null;
            foreach (var s in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                if (s.name == "MossbackContact") proxy = s; else if (s.name == "Mossback") visual = s;
            if (!visual || !proxy || !visual.sharedMesh.isReadable)
            {
                Debug.LogWarning("Mossback model is not imported as a readable skinned mesh");
                return;
            }
            rig.ResetPose();

            var jointIndex = new Dictionary<string, int>();
            for (int i = 0; i < rig.joints.Length; i++) jointIndex[rig.joints[i].name] = i;
            var bones = visual.bones;
            var binds = visual.sharedMesh.bindposes;
            var meshSpace = new Vector3[rig.joints.Length];
            var found = new bool[rig.joints.Length];
            for (int b = 0; b < bones.Length; b++)
                if (jointIndex.TryGetValue(bones[b].name, out int j))
                {
                    meshSpace[j] = binds[b].inverse.GetColumn(3);
                    found[j] = true;
                }
            foreach (bool ok in found)
                if (!ok) { Debug.LogWarning("Mossback model is missing a joint"); return; }

            // Mesh space -> creature-local space: face +Z, stand on +Y, Blender units.
            Vector3 forward = meshSpace[2] - meshSpace[6];
            Vector3 up = meshSpace[0] - (meshSpace[11] + meshSpace[14] + meshSpace[17] + meshSpace[20]) / 4;
            float scale = HeadToTail / forward.magnitude;
            var rotation = Quaternion.Inverse(Quaternion.LookRotation(Vector3.ProjectOnPlane(forward, up), up));
            var toRoot = Matrix4x4.TRS(SpineRest - rotation * meshSpace[0] * scale, rotation, Vector3.one * scale);

            // Joints are ordered parent first, so world placement never disturbs a placed child.
            for (int i = 0; i < rig.joints.Length; i++)
            {
                var joint = rig.joints[i];
                joint.localRotation = Quaternion.identity;
                joint.position = transform.TransformPoint(toRoot.MultiplyPoint3x4(meshSpace[i]));
                rig.restPositions[i] = joint.localPosition;
            }

            body = Convert(visual, jointIndex, toRoot, transform, rig.body.transform, rig.joints, "Mossback skin");
            contact = Convert(proxy, jointIndex, toRoot, transform, rig.physicsSkin.transform, rig.joints, "Mossback contact");
            rig.body.sharedMesh = body;
            rig.body.bones = rig.joints;
            rig.body.rootBone = rig.joints[0];
            var skin = Resources.Load<Material>("MossbackArt/MossbackSkin");
            if (skin) rig.body.sharedMaterials = new[] { skin };
            var bounds = body.bounds; bounds.Expand(6);
            rig.body.localBounds = bounds;
            rig.physicsSkin.sharedMesh = rig.collisionRestMesh = rig.bodyCollider.sharedMesh = contact;
            rig.physicsSkin.bones = rig.joints;

            // The sneeze puff rides on the snout tip.
            var motion = rig.creature.GetComponent<MossbackMotion>();
            if (motion && motion.sneezePuff)
            {
                var nose = motion.sneezePuff.transform;
                nose.SetParent(rig.joints[2], true);
                nose.position = rig.body.transform.TransformPoint(Snout(body));
                nose.rotation = transform.rotation;
            }
        }

        static Vector3 Snout(Mesh mesh)
        {
            var best = Vector3.zero;
            foreach (var v in mesh.vertices) if (v.z > best.z) best = v;
            return best + new Vector3(0, .3f, .2f);
        }

        // Re-expresses an imported skinned mesh in the target renderer's space,
        // weighted to the scene joints (matched by name) with fresh bind poses.
        static Mesh Convert(SkinnedMeshRenderer source, Dictionary<string, int> jointIndex, Matrix4x4 toRoot,
            Transform root, Transform target, Transform[] joints, string name)
        {
            var src = source.sharedMesh;
            var toTarget = target.worldToLocalMatrix * root.localToWorldMatrix * toRoot;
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
            for (int b = 0; b < map.Length; b++) map[b] = jointIndex[source.bones[b].name];
            var weights = src.boneWeights;
            for (int i = 0; i < weights.Length; i++)
            {
                var w = weights[i];
                w.boneIndex0 = map[w.boneIndex0]; w.boneIndex1 = map[w.boneIndex1];
                w.boneIndex2 = map[w.boneIndex2]; w.boneIndex3 = map[w.boneIndex3];
                weights[i] = w;
            }
            var bind = new Matrix4x4[joints.Length];
            for (int j = 0; j < joints.Length; j++) bind[j] = joints[j].worldToLocalMatrix * target.localToWorldMatrix;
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
            return mesh;
        }

        void OnDestroy() { if (body) Destroy(body); if (contact) Destroy(contact); }
    }
}
