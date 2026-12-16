using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace TinyGiantProblems
{
    // Mossback's bathing lake at the foot of the northern hills. Built at load:
    // the basin is carved into a copy of the meadow terrain (the asset on disk
    // is never touched), then the Blender lake (Resources/BathArt) is laid in:
    // water, a sandy bed draped over the carve, and reeds, lily pads, boulders,
    // a jetty and bath-time clutter scattered round the shore.
    public sealed class BathLake : MonoBehaviour
    {
        public static BathLake Instance { get; private set; }

        // Must match lake.py.
        public const float R0 = 66, Depth = 18;
        const float BankRise = .6f;
        public static float Shore(float theta) =>
            R0 * (1 + .10f * Mathf.Sin(2 * theta + .6f) + .06f * Mathf.Sin(3 * theta + 2.1f) + .04f * Mathf.Sin(5 * theta + .3f));

        public Vector3 Centre { get; private set; }
        public float WaterY { get; private set; }
        public Transform Jetty { get; private set; }
        Material water;
        float splashAge = 9;
        readonly List<(Transform t, float phase, float baseY)> floaters = new List<(Transform, float, float)>();
        Transform duckFloat; float duckAngle;
        AudioSource splashAudio;

        // How far out from the centre a point is, as a fraction of the shoreline (1 = the water's edge).
        public float U(Vector3 p)
        {
            var d = new Vector2(p.x - Centre.x, p.z - Centre.z);
            return d.magnitude / Shore(Mathf.Atan2(d.x, d.y));
        }
        public Vector3 ShorePoint(float theta, float u = 1)
        {
            float r = Shore(theta) * u;
            var p = Centre + new Vector3(Mathf.Sin(theta), 0, Mathf.Cos(theta)) * r;
            p.y = CreatureFrame.GroundAt(p);
            return p;
        }
        public static float Theta(Vector3 from, Vector3 centre) => Mathf.Atan2(from.x - centre.x, from.z - centre.z);

        // Water surface at a point, or NaN when the point is not over the lake.
        public static float WaterAt(Vector3 p)
        {
            var lake = Instance;
            if (!lake || lake.U(p) > 1.02f) return float.NaN;
            return lake.WaterY;
        }
        // Below this a technician has clearly fallen through the world.
        public static float LostBelow(Vector3 p)
        {
            var lake = Instance;
            if (!lake || lake.U(p) > 1.4f) return -6;
            return CreatureFrame.GroundAt(p) - 4;
        }

        public static void Build(Expedition game)
        {
            if (Instance || !game || !game.creature) return;
            var terrain = Terrain.activeTerrain;
            if (!terrain) return;
            var go = new GameObject("Bath Lake");
            var lake = go.AddComponent<BathLake>();
            Instance = lake;
            // North-north-west of Mossback's loop, beside his path and below the hills.
            var loop = game.creature.LoopCentre;
            var c = loop + Quaternion.Euler(0, 345, 0) * Vector3.forward * 130;
            lake.Centre = new Vector3(c.x, 0, c.z);
            lake.WaterY = -5.8f;
            lake.Carve(terrain);
            lake.Centre = new Vector3(c.x, lake.WaterY, c.z);
            lake.HideScenery();
            lake.Dress();
        }

        void Awake() { Instance = this; }
        void OnDestroy() { if (Instance == this) Instance = null; }

        // ---------------------------------------------------------------- basin
        float Basin(float u, float ground)
        {
            if (u < 1)
            {
                float p = Mathf.Pow(Mathf.Max(0, 1 - u * u), .7f);
                return Mathf.Min(ground, WaterY + BankRise - (Depth + BankRise) * p);
            }
            if (u < 1.3f) return Mathf.Min(ground, Mathf.Lerp(WaterY + BankRise, ground, Mathf.SmoothStep(0, 1, (u - 1) / .3f)));
            return ground;
        }

        void Carve(Terrain terrain)
        {
            var data = Instantiate(terrain.terrainData);
            data.name = terrain.terrainData.name + " (bath lake)";
            int res = data.heightmapResolution;
            var size = data.size;
            float extra = Depth + 8;
            var heights = data.GetHeights(0, 0, res, res);
            var tp = terrain.transform.position;
            float oldY = size.y, newY = oldY + extra;
            float bottom = tp.y - extra;
            for (int i = 0; i < res; i++)
                for (int j = 0; j < res; j++)
                {
                    float world = heights[i, j] * oldY + tp.y;
                    var p = new Vector3(tp.x + j / (float)(res - 1) * size.x, 0, tp.z + i / (float)(res - 1) * size.z);
                    float carved = Basin(U(p), world);
                    heights[i, j] = Mathf.Clamp01((carved - bottom) / newY);
                }
            // Hand the copy to the terrain first, then change it in place, so the
            // renderer and collider both rebuild from the carved heights.
            terrain.terrainData = data;
            var col = terrain.GetComponent<TerrainCollider>();
            if (col) col.terrainData = data;
            terrain.transform.position = new Vector3(tp.x, bottom, tp.z);
            data.size = new Vector3(size.x, newY, size.z);
            data.SetHeights(0, 0, heights);
            data.SyncHeightmap();
            terrain.Flush();
            Physics.SyncTransforms();
        }

        void HideScenery()
        {
            foreach (var prop in FindObjectsByType<PropCollisionPolicy>(FindObjectsSortMode.None))
            {
                if (!prop.transform.parent || prop.transform.parent.name != "Forest clearing") continue;
                if (U(prop.transform.position) < 1.4f) prop.gameObject.SetActive(false);
            }
        }

        // ---------------------------------------------------------------- dressing
        static Dictionary<string, List<Transform>> Groups(GameObject model)
        {
            var groups = new Dictionary<string, List<Transform>>();
            foreach (Transform child in model.transform)
            {
                var key = child.name.Split(new[] { "__" }, System.StringSplitOptions.None)[0];
                if (!groups.TryGetValue(key, out var list)) groups[key] = list = new List<Transform>();
                list.Add(child);
            }
            return groups;
        }

        static void Paint(Transform t, Material water = null)
        {
            foreach (var r in t.GetComponentsInChildren<MeshRenderer>(true))
                r.sharedMaterial = water ? water : GameArt.ColoredByName(r.name);
        }

        // A prop type from LakeProps.fbx, as one object with its parts under it.
        Transform Prop(Dictionary<string, List<Transform>> groups, string key, Vector3 at, float yaw, float scale, Transform parent)
        {
            if (!groups.TryGetValue(key, out var parts)) return null;
            var root = new GameObject(key).transform;
            root.SetParent(parent, false);
            root.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
            root.localScale = Vector3.one * scale;
            foreach (var part in parts)
            {
                var copy = Instantiate(part.gameObject, root, false);
                copy.name = part.name;
                copy.transform.localPosition = Vector3.zero; copy.transform.localRotation = Quaternion.identity; copy.transform.localScale = Vector3.one;
            }
            Paint(root);
            return root;
        }

        void Dress()
        {
            var lakeArt = Resources.Load<GameObject>("BathArt/Lake");
            var propArt = Resources.Load<GameObject>("BathArt/LakeProps");
            var shader = Resources.Load<Shader>("BathArt/LakeWater");
            if (!lakeArt || !propArt) { Debug.LogWarning("Bath lake art missing"); return; }
            water = shader ? new Material(shader) { name = "Lake water" } : GameArt.Colored(new Color(.25f, .55f, .66f), .9f);

            var lake = Instantiate(lakeArt, transform, false);
            lake.name = "Lake model";
            lake.transform.position = new Vector3(Centre.x, WaterY, Centre.z);
            foreach (Transform child in lake.transform)
            {
                bool isWater = child.name.StartsWith("Water__");
                Paint(child, isWater ? water : null);
                var r = child.GetComponent<MeshRenderer>();
                if (isWater) { r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false; continue; }
                // The bed: drape every vertex onto the carved ground.
                var mf = child.GetComponent<MeshFilter>();
                var mesh = Instantiate(mf.sharedMesh);
                var verts = mesh.vertices;
                float lift = child.name.StartsWith("BedSand") ? .35f : .15f;
                for (int i = 0; i < verts.Length; i++)
                {
                    var w = child.TransformPoint(verts[i]);
                    w.y = CreatureFrame.GroundAt(w) + lift;
                    verts[i] = child.InverseTransformPoint(w);
                }
                mesh.vertices = verts; mesh.RecalculateNormals(); mesh.RecalculateBounds();
                mf.sharedMesh = mesh;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            var groups = Groups(propArt);
            var props = new GameObject("Shore props").transform; props.SetParent(transform, false);
            var rng = new System.Random(808);
            float F(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            var loop = Expedition.Instance.creature.LoopCentre;
            float towardLoop = Theta(loop, Centre);

            // The jetty reaches out from the near bank, to the side of where Mossback wades in.
            float jt = towardLoop - .85f;
            var bank = ShorePoint(jt, 1.0f);
            var inward = -new Vector3(Mathf.Sin(jt), 0, Mathf.Cos(jt));
            Jetty = Prop(groups, "Jetty", new Vector3(bank.x, WaterY + .3f, bank.z), Quaternion.LookRotation(inward).eulerAngles.y, 1, props);
            if (Jetty)
            {
                var deck = Jetty.gameObject.AddComponent<BoxCollider>();
                deck.center = new Vector3(0, .99f, 11); deck.size = new Vector3(4.4f, .2f, 34);
                var sign = new GameObject("Sign", typeof(RectTransform));
                sign.transform.SetParent(Jetty, false);
                sign.transform.localPosition = new Vector3(0, 4.75f, -7.75f);
                sign.transform.localRotation = Quaternion.Euler(0, 180, 0);
                var text = sign.AddComponent<TextMeshPro>();
                text.font = UIKit.Font; text.text = "BATH DAY"; text.fontSize = 14; text.alignment = TextAlignmentOptions.Center;
                text.color = new Color(.18f, .37f, .48f); text.textWrappingMode = TextWrappingModes.NoWrap;
                var back = Instantiate(sign, Jetty, false); back.transform.localPosition = new Vector3(0, 4.75f, -7.25f); back.transform.localRotation = Quaternion.identity;
            }

            // Bath-time clutter on the bank beside the jetty.
            void Clutter(string key, float dt, float u, float scale)
            {
                var p = ShorePoint(jt + dt, u);
                var t = Prop(groups, key, p, F(0, 360), scale, props);
                if (t) t.gameObject.AddComponent<BoxCollider>();
            }
            Clutter("Soap", .1f, 1.12f, 1); Clutter("Bucket", .16f, 1.1f, 1); Clutter("Towel", -.12f, 1.14f, 1);
            {
                var p = ShorePoint(jt + .26f, 1.16f);
                Prop(groups, "Rock_1", p, F(0, 360), 1.2f, props);
                Prop(groups, "ScrubBrush", p + inward * 6, Quaternion.LookRotation(-inward).eulerAngles.y, 1, props);
            }

            // Boulders and reeds round the shore, lily pads out on the water.
            for (int i = 0; i < 16; i++)
            {
                float th = i / 16f * Mathf.PI * 2 + F(-.12f, .12f);
                if (Mathf.Abs(Mathf.DeltaAngle(th * Mathf.Rad2Deg, towardLoop * Mathf.Rad2Deg)) < 28) continue;   // keep his way in clear
                var t = Prop(groups, "Rock_" + rng.Next(0, 3), ShorePoint(th, F(1.02f, 1.22f)) + Vector3.down * .6f, F(0, 360), F(.8f, 1.6f), props);
                if (t) foreach (var r in t.GetComponentsInChildren<MeshRenderer>()) r.gameObject.AddComponent<MeshCollider>();
            }
            for (int i = 0; i < 34; i++)
            {
                float th = F(0, Mathf.PI * 2);
                Prop(groups, "Reeds_" + rng.Next(0, 2), ShorePoint(th, F(.93f, 1.06f)), F(0, 360), F(.8f, 1.4f), props);
            }
            for (int i = 0; i < 40; i++)
            {
                float th = F(0, Mathf.PI * 2), u = F(.45f, .95f);
                var p = Centre + new Vector3(Mathf.Sin(th), 0, Mathf.Cos(th)) * Shore(th) * u;
                var t = Prop(groups, "Lily_" + rng.Next(0, 2), new Vector3(p.x, WaterY + .02f, p.z), F(0, 360), F(.8f, 1.5f), props);
                if (t) { floaters.Add((t, F(0, 6), t.position.y)); foreach (var r in t.GetComponentsInChildren<MeshRenderer>()) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; }
            }
            duckFloat = Prop(groups, "DuckFloat", Centre + Vector3.up * .1f, 0, 1, props);
            duckAngle = towardLoop + 2.2f;

            // On its own child: splashes move it around, and it must not drag the lake along.
            splashAudio = new GameObject("Splash audio").AddComponent<AudioSource>();
            splashAudio.transform.SetParent(transform, false);
            splashAudio.spatialBlend = .6f; splashAudio.maxDistance = 400; splashAudio.playOnAwake = false;
        }

        static readonly int SplashId = Shader.PropertyToID("_Splash");
        Vector3 splashAt;
        void Update()
        {
            float t = Time.time;
            foreach (var f in floaters)
                if (f.t) f.t.position = new Vector3(f.t.position.x, f.baseY + Mathf.Sin(t * .8f + f.phase) * .12f, f.t.position.z);
            if (duckFloat)
            {
                // The giant rubber duck drifts slowly round the middle of the lake.
                duckAngle += Time.deltaTime * .025f;
                var p = Centre + new Vector3(Mathf.Sin(duckAngle), 0, Mathf.Cos(duckAngle)) * Shore(duckAngle) * .38f;
                p.y = WaterY - .3f + Mathf.Sin(t * .9f) * .25f;
                var tangent = new Vector3(Mathf.Cos(duckAngle), 0, -Mathf.Sin(duckAngle));
                duckFloat.SetPositionAndRotation(p, Quaternion.LookRotation(tangent) * Quaternion.Euler(Mathf.Sin(t * .7f) * 3, 0, Mathf.Sin(t * .9f) * 4));
            }
            splashAge += Time.deltaTime;
            if (water) water.SetVector(SplashId, new Vector4(splashAt.x, splashAt.y, splashAt.z, splashAge));
        }

        // ---------------------------------------------------------------- splashes
        static ParticleSystem drops, mist;
        public static void Splash(Vector3 at, float size)
        {
            var lake = Instance; if (!lake) return;
            at.y = lake.WaterY + .1f;
            if (size >= 2) { lake.splashAt = at; lake.splashAge = 0; }
            if (!drops)
            {
                drops = GameArt.Particles("Lake splash", lake.transform, new Color(.86f, .95f, 1f), .35f, 10, 1.4f);
                var main = drops.main; main.gravityModifier = 1.4f; main.maxParticles = 1500;
                var shape = drops.shape; shape.shapeType = ParticleSystemShapeType.Cone; shape.angle = 28; shape.radius = 1;
                shape.rotation = new Vector3(-90, 0, 0);
                mist = GameArt.Particles("Lake mist", lake.transform, new Color(.92f, .97f, 1f, .6f), 2.2f, 3, 2.2f);
                var mm = mist.main; mm.maxParticles = 600;
                var ms = mist.shape; ms.shapeType = ParticleSystemShapeType.Circle; ms.rotation = new Vector3(-90, 0, 0);
            }
            drops.transform.position = at; mist.transform.position = at;
            var dm = drops.main; dm.startSpeed = new ParticleSystem.MinMaxCurve(4 * Mathf.Sqrt(size), 10 * Mathf.Sqrt(size));
            dm.startSize = new ParticleSystem.MinMaxCurve(.2f * Mathf.Sqrt(size), .55f * Mathf.Sqrt(size));
            var dsh = drops.shape; dsh.radius = Mathf.Max(.3f, size * .5f);
            var msh = mist.shape; msh.radius = Mathf.Max(.5f, size * .7f);
            drops.Emit(Mathf.RoundToInt(Mathf.Clamp(size * 40, 25, 900)));
            mist.Emit(Mathf.RoundToInt(Mathf.Clamp(size * 6, 4, 160)));
            if (lake.splashAudio)
            {
                lake.splashAudio.transform.position = at;
                lake.splashAudio.pitch = Mathf.Lerp(1.3f, .55f, Mathf.Clamp01(size / 12));
                lake.splashAudio.PlayOneShot(ProceduralSfx.Splash, Mathf.Clamp(.35f + size * .08f, .35f, 1));
            }
        }
    }
}
