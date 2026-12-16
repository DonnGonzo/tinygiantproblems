using UnityEngine;
using System.Collections.Generic;

namespace TinyGiantProblems
{
    // One skinned mesh for the whole coat. Each sprig borrows the skinning
    // weights of its root so the leaves follow the shoulders and flanks.
    static class MossbackGarden
    {
        public static Mesh Grow(MossbackSkeleton rig)
        {
            var skin = rig.physicsSkin;
            var source = rig.collisionRestMesh;
            var points = source.vertices;
            var normals = source.normals;
            var weights = source.boneWeights;
            var roots = new List<Vector3>();
            var vertices = new List<Vector3>();
            var bones = new List<BoneWeight>();
            var faces = new List<int>[4];
            for (int i=0;i<4;i++) faces[i]=new List<int>();
            var parts = new List<(int slot, Vector3[] points, int[] indices)>();
            using (var file = new System.IO.BinaryReader(new System.IO.MemoryStream(Resources.Load<TextAsset>("GuildArt/Buttercup").bytes)))
            {
                for (int count=file.ReadInt32(); count>0; count--)
                {
                    int slot=file.ReadInt32();
                    var local=new Vector3[file.ReadInt32()];
                    var indices=new int[file.ReadInt32()*3];
                    for(int j=0;j<local.Length;j++) local[j]=new Vector3(file.ReadSingle(),file.ReadSingle(),file.ReadSingle());
                    for(int j=0;j<indices.Length;j++) indices[j]=file.ReadInt32();
                    parts.Add((slot,local,indices));
                }
            }
            var random = new System.Random(782);
            float Roll() => (float)random.NextDouble();
            for (int trial=0;trial<points.Length && roots.Count<64;trial++)
            {
                int i=random.Next(points.Length);
                var p=points[i];
                var n=normals[i].normalized;
                // Leave the crest clear for jobs and the harness.
                if (p.y<4 || p.y>12 || p.z>10 || p.z< -12 || n.y<.18f ||
                    Mathf.Abs(p.x)<3.8f || weights[i].boneIndex0!=0 ||
                    roots.Exists(q=>(q-p).sqrMagnitude<1.45f)) continue;
                roots.Add(p);
                var right=Vector3.Cross(n,Vector3.forward).normalized;
                var along=Vector3.Cross(right,n);
                var root=p-n*.07f;
                float size=.32f+.29f*Roll();
                float angle=Roll()*Mathf.PI*2;
                var x=right*Mathf.Cos(angle)+along*Mathf.Sin(angle);
                var y=Vector3.Cross(n,x);
                bool bloom=Roll()>.48f;
                foreach(var part in parts)
                {
                    if(!bloom && part.slot>=2) continue;
                    int start=vertices.Count;
                    foreach(var v in part.points)
                    {
                        vertices.Add(root+size*(v.x*x+v.y*y+v.z*n));
                        bones.Add(weights[i]);
                    }
                    foreach(int index in part.indices) faces[part.slot].Add(start+index);
                }
            }
            var mesh=new Mesh {name="Mossback meadow",subMeshCount=4};
            mesh.SetVertices(vertices);
            for(int i=0;i<4;i++) mesh.SetTriangles(faces[i],i);
            mesh.bindposes=source.bindposes;
            mesh.boneWeights=bones.ToArray();
            mesh.RecalculateNormals();
            var renderer=new GameObject("Flowering coat").AddComponent<SkinnedMeshRenderer>();
            renderer.transform.SetParent(skin.transform,false);
            renderer.sharedMesh=mesh;
            renderer.bones=skin.bones;
            renderer.rootBone=skin.rootBone;
            renderer.localBounds=rig.body.localBounds;
            renderer.sharedMaterials=new[]{
                GameArt.Colored(new Color(.24f,.45f,.15f)),GameArt.Colored(new Color(.58f,.72f,.21f)),
                GameArt.Colored(new Color(1,.89f,.59f)),GameArt.Colored(new Color(1,.49f,.08f))};
            return mesh;
        }
    }
}
