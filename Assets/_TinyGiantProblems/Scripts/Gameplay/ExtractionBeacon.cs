using UnityEngine;

namespace TinyGiantProblems
{
    // The extraction beacon on Mossback's back (Expedition.extraction). While
    // you work it idles with a faint glow; once the mission's main objectives
    // are done it lights up: a pulsing lamp, a tall light beam you can see from
    // the meadow and the Guild House, and a chime. The model itself is saved in
    // the scene under the extraction point (BeaconSetup); if it is ever missing
    // this builds it at runtime so the beacon can never be invisible again.
    public sealed class ExtractionBeacon : MonoBehaviour
    {
        public const string ModelKey = "extraction-beacon/beacon-clean";
        public const string ModelName = "Beacon model";
        Expedition game;
        Light lamp;
        Transform beam;
        Material beamMaterial;
        Color beamColor = new Color(1f, .78f, .38f, .32f);
        float open;          // 0 idle .. 1 extraction open
        bool wasOpen;

        public static void Install(Expedition g)
        {
            if (!g || !g.extraction || g.extraction.GetComponent<ExtractionBeacon>()) return;
            g.extraction.gameObject.AddComponent<ExtractionBeacon>().game = g;
        }

        void Start()
        {
            if (!game) game = Expedition.Instance;
            EnsureModel(transform);
            lamp = new GameObject("Beacon lamp").AddComponent<Light>();
            float k = Mathf.Max(.0001f, transform.lossyScale.y);
            lamp.transform.SetParent(transform, false); lamp.transform.localPosition = Vector3.up * 2.4f / k;
            lamp.type = LightType.Point; lamp.color = new Color(1, .8f, .45f); lamp.range = 9; lamp.intensity = .4f; lamp.shadows = LightShadows.None;

            // Light beam: an unlit, soft additive column straight up.
            var lib = ItemLibrary.Instance;
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = "Beacon beam";
            Destroy(go.GetComponent<Collider>());
            beam = go.transform; beam.SetParent(transform, false);
            beam.localPosition = Vector3.up * 32 / k; beam.localScale = new Vector3(.9f, 30, .9f) / k;
            var r = go.GetComponent<Renderer>();
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false;
            beamMaterial = new Material(lib && lib.particleMaterial ? lib.particleMaterial : GameArt.Colored(beamColor, 0, 2));
            beamMaterial.name = "Beacon beam";
            r.sharedMaterial = beamMaterial;
            SetBeam(0);
        }

        // Puts the imported beacon model on the spot (editor setup or runtime fallback).
        public static GameObject EnsureModel(Transform spot)
        {
            var existing = spot.Find(ModelName);
            if (existing && existing.GetComponentInChildren<Renderer>()) return existing.gameObject;
            var model = GameArt.Model(ModelKey, spot, 2.2f);
            if (!model)
            {
                model = new GameObject(ModelName);
                model.transform.SetParent(spot, false);
                GameArt.Shape("Post", PrimitiveType.Cylinder, model.transform, Vector3.up * .9f, new Vector3(.35f, .9f, .35f), new Color(.3f, .55f, .55f));
                GameArt.Shape("Lamp", PrimitiveType.Sphere, model.transform, Vector3.up * 2f, Vector3.one * .6f, new Color(1, .8f, .45f), .4f, 1.5f);
            }
            model.name = ModelName;
            model.transform.localPosition = Vector3.zero; model.transform.localRotation = Quaternion.identity;
            return model;
        }

        void SetBeam(float k)
        {
            if (!beam) return;
            beam.gameObject.SetActive(k > .01f);
            var c = beamColor; c.a *= k;
            if (beamMaterial.HasProperty("_BaseColor")) beamMaterial.SetColor("_BaseColor", c);
            beamMaterial.color = c;
        }

        void Update()
        {
            if (!game) return;
            bool isOpen = game.Phase == ExpeditionPhase.Extraction;
            if (isOpen && !wasOpen) ProceduralSfx.Play(ProceduralSfx.Sell, 1f);   // the extraction chime
            wasOpen = isOpen;
            open = Mathf.MoveTowards(open, isOpen ? 1 : 0, Time.deltaTime * 1.5f);
            float pulse = .5f + .5f * Mathf.Sin(Time.time * 4f);
            if (lamp) { lamp.intensity = Mathf.Lerp(.4f, 2.5f + 2.5f * pulse, open); lamp.range = Mathf.Lerp(9, 16, open); }
            SetBeam(open * (.75f + .25f * pulse));
        }
    }

    // The rope launcher's tether points (TechnicianMotor.anchors) had no
    // visuals: each gets a small winch peg sitting on Mossback's coat so you
    // can see where to clip on.
    public static class TetherPegs
    {
        public static void Install(Expedition g)
        {
            if (!g || !g.player || g.player.anchors == null || !g.creature) return;
            var frame = g.creature.transform;
            foreach (var a in g.player.anchors)
            {
                if (!a || a.Find("Tether peg")) continue;
                if (a.TryGetComponent<MeshFilter>(out var stray) && !a.GetComponent<Renderer>()) Object.Destroy(stray);
                if (MossbackSurface.Surface(frame, a.position, out var hit)) a.position = hit.point;
                var peg = GameArt.Model("rescue-winch/rescue-winch", a, .9f);
                if (!peg)
                {
                    peg = new GameObject();
                    peg.transform.SetParent(a, false);
                    GameArt.Shape("Post", PrimitiveType.Cylinder, peg.transform, Vector3.up * .35f, new Vector3(.25f, .35f, .25f), new Color(.72f, .56f, .25f), .6f);
                }
                peg.name = "Tether peg";
                peg.transform.localPosition = Vector3.zero;
                peg.transform.rotation = Quaternion.FromToRotation(Vector3.up, hit.collider ? hit.normal : Vector3.up) * Quaternion.Euler(0, a.eulerAngles.y, 0);
            }
        }
    }
}
