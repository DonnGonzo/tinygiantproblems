using UnityEngine;

namespace TinyGiantProblems
{
    // Keeps an object stuck to one spot of Mossback's skinned coat surface.
    // It skins the three corners of the triangle it sits on every frame (the same
    // maths the GPU uses), so grime, burrs and care jobs ride the shoulders, back
    // and flanks exactly as they bend instead of following the nearest joint.
    [DefaultExecutionOrder(25)]
    public sealed class SkinPin : MonoBehaviour
    {
        SkinnedMeshRenderer skin;
        Transform[] bones;
        Matrix4x4[] bindposes;
        Vector3[] rest;
        BoneWeight[] weights;
        int a, b, c;
        Vector3 bary, offset;
        Quaternion relative;
        float flip = 1;

        // Pins t where a ray hit Mossback's contact collider. False if it was another collider.
        public static bool Pin(Transform t, MossbackSkeleton rig, RaycastHit hit)
        {
            if (!t || !rig || !rig.physicsSkin || hit.collider != rig.bodyCollider || hit.triangleIndex < 0) return false;
            var mesh = rig.physicsSkin.sharedMesh;
            var tris = Cache.Triangles(mesh);
            int i = hit.triangleIndex * 3;
            if (i + 2 >= tris.Length) return false;
            var pin = t.GetComponent<SkinPin>() ?? t.gameObject.AddComponent<SkinPin>();
            pin.skin = rig.physicsSkin;
            pin.bones = rig.physicsSkin.bones;
            pin.bindposes = Cache.Bindposes(mesh);
            pin.rest = Cache.Vertices(mesh);
            pin.weights = Cache.Weights(mesh);
            pin.a = tris[i]; pin.b = tris[i + 1]; pin.c = tris[i + 2];
            pin.bary = hit.barycentricCoordinate;
            pin.Frame(out var p, out var r, 1);
            // Keep the triangle's normal pointing out of the body.
            if (Vector3.Dot(r * Vector3.up, hit.normal) < 0) { pin.flip = -1; pin.Frame(out p, out r, -1); }
            pin.offset = Quaternion.Inverse(r) * (t.position - p);
            pin.relative = Quaternion.Inverse(r) * t.rotation;
            return true;
        }

        // Pins t to whatever part of the coat is directly below it.
        public static bool PinBelow(Transform t, MossbackSkeleton rig)
        {
            if (!t || !rig) return false;
            Physics.SyncTransforms();
            return MossbackSurface.Surface(rig.creature.transform, t.position, out var hit) && Pin(t, rig, hit);
        }

        Vector3 Skinned(int v)
        {
            var w = weights[v]; var p = rest[v];
            var sum = Vector3.zero;
            if (w.weight0 > 0) sum += (bones[w.boneIndex0].localToWorldMatrix * bindposes[w.boneIndex0]).MultiplyPoint3x4(p) * w.weight0;
            if (w.weight1 > 0) sum += (bones[w.boneIndex1].localToWorldMatrix * bindposes[w.boneIndex1]).MultiplyPoint3x4(p) * w.weight1;
            if (w.weight2 > 0) sum += (bones[w.boneIndex2].localToWorldMatrix * bindposes[w.boneIndex2]).MultiplyPoint3x4(p) * w.weight2;
            if (w.weight3 > 0) sum += (bones[w.boneIndex3].localToWorldMatrix * bindposes[w.boneIndex3]).MultiplyPoint3x4(p) * w.weight3;
            float total = w.weight0 + w.weight1 + w.weight2 + w.weight3;
            return total > 0 ? sum / total : skin.transform.TransformPoint(p);
        }

        void Frame(out Vector3 point, out Quaternion rotation, float sign)
        {
            var pa = Skinned(a); var pb = Skinned(b); var pc = Skinned(c);
            point = pa * bary.x + pb * bary.y + pc * bary.z;
            var n = Vector3.Cross(pb - pa, pc - pa) * sign;
            var along = pb - pa;
            rotation = n.sqrMagnitude > 1e-12f && along.sqrMagnitude > 1e-12f ? Quaternion.LookRotation(along, n) : Quaternion.identity;
        }

        void LateUpdate()
        {
            if (!skin || bones == null) { Destroy(this); return; }
            Frame(out var p, out var r, flip);
            transform.SetPositionAndRotation(p + r * offset, r * relative);
        }

        // Mesh arrays are read once and shared by every pin.
        static class Cache
        {
            static Mesh mesh;
            static int[] triangles; static Vector3[] vertices; static BoneWeight[] boneWeights; static Matrix4x4[] poses;
            static void Load(Mesh m)
            {
                if (mesh == m && triangles != null) return;
                mesh = m; triangles = m.triangles; vertices = m.vertices; boneWeights = m.boneWeights; poses = m.bindposes;
            }
            public static int[] Triangles(Mesh m) { Load(m); return triangles; }
            public static Vector3[] Vertices(Mesh m) { Load(m); return vertices; }
            public static BoneWeight[] Weights(Mesh m) { Load(m); return boneWeights; }
            public static Matrix4x4[] Bindposes(Mesh m) { Load(m); return poses; }
        }
    }
}
