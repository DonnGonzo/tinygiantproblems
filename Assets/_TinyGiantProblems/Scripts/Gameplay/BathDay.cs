using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace TinyGiantProblems
{
    // Blender parts from Resources/BathArt, rebuilt as plain objects (like JunkArt).
    public static class BathArt
    {
        static readonly Dictionary<string, GameObject> libraries = new Dictionary<string, GameObject>();
        public static GameObject Build(string resource, string prefix, Transform parent, float scale)
        {
            if (!libraries.TryGetValue(resource, out var lib)) libraries[resource] = lib = Resources.Load<GameObject>(resource);
            if (!lib) return null;
            var root = new GameObject(prefix.TrimEnd('_'));
            root.transform.SetParent(parent, false);
            root.transform.localScale = Vector3.one * scale;
            foreach (Transform p in lib.GetComponentsInChildren<Transform>(true))
            {
                if (!p.name.StartsWith(prefix) || !p.GetComponent<MeshFilter>()) continue;
                var go = new GameObject(p.name);
                go.transform.SetParent(root.transform, false);
                go.transform.localPosition = lib.transform.InverseTransformPoint(p.position);
                go.transform.localRotation = Quaternion.Inverse(lib.transform.rotation) * p.rotation;
                go.AddComponent<MeshFilter>().sharedMesh = p.GetComponent<MeshFilter>().sharedMesh;
                go.AddComponent<MeshRenderer>().sharedMaterial = GameArt.ColoredByName(p.name);
            }
            return root;
        }
        public static GameObject Balloon(Transform parent, float worldSize)
        {
            float s = worldSize / 2 / (parent ? Mathf.Max(.0001f, parent.lossyScale.x) : 1);
            return Build("BathArt/CabbageBalloon", "Cabbage__", parent, s);
        }
    }

    // A mallard that lands on Mossback's back and waddles for his face. Walk
    // into it to shoo it off; if it gets to his ear it pecks, and he panics.
    public sealed class BathDuck : MonoBehaviour
    {
        enum State { FlyIn, Waddle, FlyAway }
        State state;
        Transform frame, wingL, wingR, body;
        Vector3 from, local, flyTo; float t, flyTime;
        float bob, nextQuack;
        public bool Gone => state == State.FlyAway;
        public bool Landed => state == State.Waddle;
        public System.Action<BathDuck, bool> Done;   // (duck, pecked his ear)

        public static BathDuck Spawn(Transform frame, Vector3 fromWorld, Vector3 landLocal)
        {
            var go = new GameObject("Bath duck");
            var d = go.AddComponent<BathDuck>();
            d.frame = frame; d.from = fromWorld; d.local = landLocal; d.flyTime = 3.4f;
            var art = BathArt.Build("BathArt/Duck", "Duck_", go.transform, 1.35f);
            if (art)
            {
                d.body = art.transform;
                d.wingL = d.Pivot(art.transform, "Duck_WingL", new Vector3(-.14f, .42f, .1f));
                d.wingR = d.Pivot(art.transform, "Duck_WingR", new Vector3(.14f, .42f, .1f));
            }
            else GameArt.Shape("Duck", PrimitiveType.Sphere, go.transform, Vector3.up * .3f, new Vector3(.4f, .35f, .7f), new Color(.5f, .4f, .3f));
            go.transform.position = fromWorld;
            return d;
        }
        Transform Pivot(Transform art, string prefix, Vector3 shoulder)
        {
            var pivot = new GameObject(prefix + " pivot").transform;
            pivot.SetParent(art, false); pivot.localPosition = shoulder;
            foreach (Transform c in art.GetComponentsInChildren<Transform>()) if (c.name.StartsWith(prefix + "__")) c.SetParent(pivot, true);
            return pivot;
        }

        Vector3 OnCoat(Vector3 localPoint, out Vector3 normal)
        {
            // Cast from well above his back, down onto the coat.
            var w = frame.TransformPoint(new Vector3(localPoint.x, 16, localPoint.z));
            normal = frame.up;
            if (MossbackSurface.Surface(frame, w, out var hit)) { normal = hit.normal; return hit.point; }
            return w;
        }

        void Flap(float speed, float amount)
        {
            float a = Mathf.Sin(Time.time * speed) * amount;
            if (wingL) wingL.localRotation = Quaternion.Euler(0, 0, -a - 10);
            if (wingR) wingR.localRotation = Quaternion.Euler(0, 0, a + 10);
        }

        void Quack(float volume)
        {
            if (Time.time < nextQuack) return;
            nextQuack = Time.time + Random.Range(1.5f, 3.5f);
            var src = Expedition.Instance ? Expedition.Instance.effects : null;
            if (src) { src.pitch = 1; src.PlayOneShot(ProceduralSfx.Quack, volume); }
        }

        public void Shoo()
        {
            if (state == State.FlyAway) return;
            state = State.FlyAway; t = 0; from = transform.position;
            var away = Vector3.ProjectOnPlane(transform.position - frame.position, Vector3.up).normalized;
            if (away.sqrMagnitude < .01f) away = Random.onUnitSphere;
            flyTo = transform.position + away * 60 + Vector3.up * 40;
            nextQuack = 0; Quack(.9f);
            GameArt.Burst(null, transform.position + Vector3.up * .4f, 10, Vector3.up * 2, 1.4f);
            Done?.Invoke(this, false);
        }

        void Update()
        {
            if (!frame) { Destroy(gameObject); return; }
            t += Time.deltaTime;
            switch (state)
            {
                case State.FlyIn:
                {
                    float k = Mathf.Clamp01(t / flyTime);
                    var to = OnCoat(local, out _);
                    var mid = Vector3.Lerp(from, to, .5f) + Vector3.up * 14;
                    var p = Vector3.Lerp(Vector3.Lerp(from, mid, k), Vector3.Lerp(mid, to, k), k);
                    var dir = p - transform.position;
                    transform.position = p;
                    if (dir.sqrMagnitude > 1e-4f) transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(Vector3.ProjectOnPlane(dir, Vector3.up).normalized + Vector3.up * .01f), Time.deltaTime * 6);
                    Flap(22, 55);
                    if (k >= 1) { state = State.Waddle; t = 0; Quack(.7f); }
                    break;
                }
                case State.Waddle:
                {
                    // Head for his face: +z in the creature frame, along the spine.
                    var target = new Vector3(local.x * .6f, local.y, 10.5f);
                    float speed = 1.5f / Mathf.Max(.1f, frame.lossyScale.x);
                    local = Vector3.MoveTowards(local, target, speed * Time.deltaTime);
                    var p = OnCoat(local, out var normal);
                    bob += Time.deltaTime * 9;
                    transform.position = p + normal * .02f;
                    var fwd = Vector3.ProjectOnPlane(frame.TransformDirection(target - local), normal);
                    if (fwd.sqrMagnitude > 1e-4f) transform.rotation = Quaternion.LookRotation(fwd.normalized, normal) * Quaternion.Euler(0, 0, Mathf.Sin(bob) * 9);
                    Flap(3, 4);
                    if (body) body.localPosition = Vector3.up * Mathf.Abs(Mathf.Sin(bob)) * .05f;
                    Quack(.45f);
                    if (local.z >= 10.4f)
                    {
                        // Peck! Then off it goes, very pleased with itself.
                        var src = Expedition.Instance ? Expedition.Instance.effects : null;
                        if (src) { src.PlayOneShot(ProceduralSfx.Quack, 1); src.PlayOneShot(ProceduralSfx.Whine, .8f); }
                        state = State.FlyAway; t = 0; from = transform.position;
                        flyTo = transform.position + frame.forward * 40 + Vector3.up * 45;
                        Done?.Invoke(this, true);
                    }
                    break;
                }
                case State.FlyAway:
                {
                    float k = t / 5;
                    transform.position = Vector3.Lerp(from, flyTo, k * k * (3 - 2 * k));
                    var dir = flyTo - from;
                    transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(Vector3.ProjectOnPlane(dir, Vector3.up).normalized + Vector3.up * .3f), Time.deltaTime * 5);
                    Flap(24, 60);
                    if (k >= 1) Destroy(gameObject);
                    break;
                }
            }
        }
    }

    // Bath Day: lead Mossback to the lake with the cabbage balloon, keep him
    // calm while he wades in and soaks, then survive his giant wet-dog shake.
    // The cabbage balloon also works on any other day: hold USE on his back
    // and he follows it, let go and he wanders back to his migration loop.
    public sealed class BathDay : MonoBehaviour
    {
        public static BathDay Instance { get; private set; }
        public const string MissionId = "08-bath-day";
        public const string BigShake = "BIG WET SHAKE";
        public enum Stage { Off, Lead, Wade, Soak, WadeOut, Shake, Climb, Done }
        public Stage stage { get; private set; }
        public float Panic { get; private set; }
        public float Soak { get; private set; }
        public float Wet { get; private set; }
        public bool Bolted { get; private set; }
        public bool SplashedDown { get; private set; }
        public bool Luring { get; private set; }
        public bool Bolting => boltUntil > 0;
        public bool Brushing { get; private set; }
        public int DucksOnBack { get { int n = 0; foreach (var d in ducks) if (d && !d.Gone) n++; return n; } }
        public bool BalloonHeld { get; private set; }
        public Transform BalloonTransform => balloon;

        Expedition game;
        CreatureFrame creature;
        readonly List<BathDuck> ducks = new List<BathDuck>();
        float nextDuck, boltUntil, shakeTime = -1, scritchSfx, captionHold, poof, sink, pitch;
        bool lureOwned;
        Transform balloon; LineRenderer balloonString; Vector3 balloonVelocity;
        // Coat looks
        Renderer[] coat; Color[] coatColor; float[] coatSmooth; MossbackFurSim furSim; float furGravity, furStiffness;
        MossbackWalker walker;
        BathHUD hud;

        static bool IsBathMission { get { var m = MissionManager.Instance; return m && m.Active && m.Active.id == MissionId; } }
        public static bool OnMossback(TechnicianMotor p)
        {
            var game = Expedition.Instance;
            if (!game || !p) return false;
            if (p.climbing) return true;
            return Physics.Raycast(p.transform.position + Vector3.up * .5f, Vector3.down, out var under, 2.5f, ~0, QueryTriggerInteraction.Ignore) && under.collider.transform.IsChildOf(game.creature.transform);
        }

        void Awake() { Instance = this; }
        void OnDestroy() { if (Instance == this) Instance = null; if (game) { game.Began -= OnBegin; game.ReactionImpact -= OnImpact; } }
        void Start()
        {
            game = Expedition.Instance;
            if (!game) { enabled = false; return; }
            creature = game.creature;
            game.Began += OnBegin;
            game.ReactionImpact += OnImpact;
            game.player.Splashed += OnSplash;
            walker = creature.GetComponentInChildren<MossbackWalker>();
            furSim = creature.GetComponentInChildren<MossbackFurSim>();
            if (furSim) { furGravity = furSim.gravity; furStiffness = furSim.stiffness; }
            var list = new List<Renderer>();
            foreach (var r in creature.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                if (r.sharedMesh && (r.sharedMesh.name == "Mossback skin" || walker && r == walker.Fur)) list.Add(r);
            coat = list.ToArray(); coatColor = new Color[coat.Length]; coatSmooth = new float[coat.Length];
            for (int i = 0; i < coat.Length; i++)
            {
                var m = coat[i].material;
                coatColor[i] = m.HasProperty("_BaseColor") ? m.GetColor("_BaseColor") : Color.white;
                coatSmooth[i] = m.HasProperty("_Smoothness") ? m.GetFloat("_Smoothness") : .2f;
            }
            hud = gameObject.AddComponent<BathHUD>();
            hud.bath = this;
        }

        void OnBegin()
        {
            foreach (var d in ducks) if (d) Destroy(d.gameObject);
            ducks.Clear();
            Panic = 0; Soak = 0; Wet = 0; poof = 0; sink = 0; pitch = 0; Bolted = false; SplashedDown = false; boltUntil = 0; shakeTime = -1; lureOwned = false;
            creature.Lure = null; creature.PaceTarget = -1; creature.SpeedScale = 1; creature.Sink = 0; creature.SitPitch = 0;
            ApplyCoat();
            stage = IsBathMission ? Stage.Lead : Stage.Off;
            if (stage == Stage.Off) return;
            var econ = GuildEconomy.Instance;
            if (econ && !econ.Inventory.Has(ItemId.CabbageBalloon)) econ.Inventory.Add(ItemId.CabbageBalloon, 1);
            creature.PaceTarget = 0;
            nextDuck = 6;
            Say($"Bath day! Mossback hates baths. Select the Cabbage Balloon, hold {GameInput.Display(GameInput.Use)} on his back and look toward the lake in the north: he follows the cabbage.", 9);
        }

        void Say(string text, float hold = 4) { if (game) game.Caption = text; captionHold = hold; }
        void Report(TaskKind kind, int subtype = -1) => GuildEconomy.Instance?.Report(kind, 1, subtype);
        float Depth => BathLake.Instance ? Mathf.Max(0, BathLake.Instance.WaterY - CreatureFrame.GroundAt(creature.GroundPosition)) : 0;
        float LakeU => BathLake.Instance ? BathLake.Instance.U(creature.GroundPosition) : 9;

        void Update()
        {
            if (!game || !game.IsPlaying || game.Paused) { if (balloon) balloon.gameObject.SetActive(BalloonHeld && game && game.IsPlaying); return; }
            float dt = Time.deltaTime;
            captionHold -= dt;
            UpdateBalloon(dt);
            if (stage != Stage.Off && stage != Stage.Done)
            {
                // Bath day has one reaction only, and it is the big one.
                if (stage != Stage.Shake) game.nextReaction = 9999;
                Brushing = game.player.Using && game.player.selected == CareTool.Groomer && OnMossback(game.player) && GuildEconomy.Instance?.Inventory.SelectedDef?.id == ItemId.Brush;
                if (Brushing && (stage == Stage.Wade || stage == Stage.Soak))
                {
                    Panic = Mathf.Max(0, Panic - dt * 16);
                    scritchSfx -= dt;
                    if (scritchSfx <= 0) { ProceduralSfx.Play(ProceduralSfx.Scrub, .35f); scritchSfx = .45f; }
                    if (captionHold <= 0) Say("Shhh... good boy. (scritch scritch scritch)", 1.5f);
                }
                Ducks(dt);
            }
            switch (stage)
            {
                case Stage.Lead:
                    if (LakeU < 1.15f)
                    {
                        Report(TaskKind.BathStep, 0); stage = Stage.Wade; Panic = 15;
                        ProceduralSfx.Play(ProceduralSfx.Whine, .8f);
                        Say("He's at the water's edge... and he is NOT happy about it. Lead him out to the middle. Brush him to keep him calm, and shoo the ducks off his back!", 7);
                    }
                    break;
                case Stage.Wade:
                    if (Bolting) { TickBolt(dt); break; }
                    if (LakeU < 1.05f) Panic += dt * (Luring && creature.Pace > .2f ? (2 + Depth * .32f) * creature.Pace : Depth > 1 ? 1.2f : 0);
                    Panic = Mathf.Clamp(Panic, 0, 100);
                    if (Panic >= 100) { Bolt(); break; }
                    if (LakeU < .3f)
                    {
                        Report(TaskKind.BathStep, 1); stage = Stage.Soak;
                        ReleaseLure(); creature.PaceTarget = 0;
                        BathLake.Splash(creature.GroundPosition, 14);
                        ProceduralSfx.Play(ProceduralSfx.Thud, 1);
                        game.player.Shake(.5f, 1.2f);
                        Say("SPLOOSH! He sits down in the bath. Keep him calm while he soaks!", 5);
                    }
                    break;
                case Stage.Soak:
                    Panic = Mathf.Clamp(Panic + dt * 1.6f, 0, 100);
                    if (Panic >= 100) { Bolt(); stage = Stage.Wade; break; }
                    Soak = Mathf.Min(100, Soak + dt * 100 / 32);
                    if (Soak >= 100)
                    {
                        Report(TaskKind.BathStep, 2); stage = Stage.WadeOut;
                        WashGrime();
                        // Out he goes, the way he came, dripping.
                        var lake = BathLake.Instance;
                        var away = creature.GroundPosition - lake.Centre; away.y = 0;
                        var home = creature.LoopCentre - lake.Centre; home.y = 0;
                        var dir = (away.normalized * .3f + home.normalized).normalized;
                        float th = Mathf.Atan2(dir.x, dir.z);
                        LureTo(lake.ShorePoint(th, 1.35f), 1.1f);
                        Say("All soaked! He's wading out, dripping from every hair... uh oh.", 5);
                    }
                    break;
                case Stage.WadeOut:
                    if (LakeU > 1.18f)
                    {
                        ReleaseLure(); creature.PaceTarget = 0; stage = Stage.Shake; shakeTime = -1;
                        game.WarnBig(BigShake, 6);
                        Say("He's going to shake like a wet dog. NOTHING holds on through this one! Get ready to fly (and aim for the lake).", 6);
                    }
                    break;
                case Stage.Shake:
                    if (shakeTime >= 0 && Time.time - shakeTime > 1.2f)
                    {
                        var p = game.player;
                        bool down = p.swimming || p.grounded && !OnMossback(p);
                        if (down || !OnMossback(p) && Time.time - shakeTime > 10)
                        {
                            Report(TaskKind.BathStep, 3); stage = Stage.Climb;
                            Say(SplashedDown ? "SPLASHDOWN! Now look at him: dry, and twice the size. Climb back aboard the poofy Mossback." : "What a shake. Look at him: dry, and twice as fluffy. Climb back aboard the poofy Mossback.", 6);
                        }
                    }
                    break;
                case Stage.Climb:
                    if (OnMossback(game.player))
                    {
                        Report(TaskKind.BathStep, 4); stage = Stage.Done;
                        creature.PaceTarget = -1;
                        Say("Squeaky clean and extra fluffy. Off he goes, home to his loop. Finish at the beacon on his back!", 6);
                    }
                    break;
            }
            // Coat: wet while he soaks, then a huge poof after the shake.
            float wetTarget = stage == Stage.Soak ? Mathf.Lerp(.35f, 1, Soak / 100) : stage == Stage.Wade || stage == Stage.WadeOut ? Mathf.Max(Wet, Mathf.Clamp01(Depth / 10) * .5f) : stage == Stage.Shake && shakeTime < 0 ? Wet : 0;
            Wet = Mathf.MoveTowards(Wet, wetTarget, dt * (wetTarget > Wet ? .25f : .5f));
            float poofTarget = shakeTime >= 0 || stage == Stage.Climb || stage == Stage.Done ? 1 : 0;
            poof = Mathf.MoveTowards(poof, poofTarget, dt * (poofTarget > poof ? 2.5f : 1));
            float sinkTarget = stage == Stage.Soak ? 9 : 0, pitchTarget = stage == Stage.Soak ? 5 : 0;
            sink = Mathf.MoveTowards(sink, sinkTarget, dt * (sinkTarget > sink ? 7 : 4));
            pitch = Mathf.MoveTowards(pitch, pitchTarget, dt * 4);
            creature.Sink = sink; creature.SitPitch = pitch;
            ApplyCoat();
        }

        void LureTo(Vector3 world, float speed) { creature.Lure = world; creature.PaceTarget = 1; creature.SpeedScale = speed; lureOwned = true; }
        void ReleaseLure() { creature.Lure = null; creature.SpeedScale = 1; lureOwned = false; }

        void Bolt()
        {
            Bolted = true;
            var lake = BathLake.Instance;
            var away = creature.GroundPosition - lake.Centre; away.y = 0;
            if (away.sqrMagnitude < 1) away = creature.LoopCentre - lake.Centre;
            float th = Mathf.Atan2(away.x, away.z);
            LureTo(lake.ShorePoint(th, 1.3f), 2.3f);
            boltUntil = Time.time + 9;
            sink = Mathf.Min(sink, 4);
            BathLake.Splash(creature.GroundPosition, 8);
            var src = game.effects; if (src) src.PlayOneShot(ProceduralSfx.Whine, 1);
            game.player.Shake(.4f, 1.5f);
            Say("NOPE NOPE NOPE! He panics and bolts for the bank! Calm him down and lead him back in.", 6);
        }
        void TickBolt(float dt)
        {
            Panic = Mathf.MoveTowards(Panic, 60, dt * 6);
            if (LakeU > 1.2f || Time.time > boltUntil)
            {
                boltUntil = 0; ReleaseLure(); creature.PaceTarget = 0; Panic = 55;
                Say("He's back on the bank, shivering. Brush him calm, then lead him in again with the balloon.", 5);
            }
        }

        void WashGrime()
        {
            var mess = MessField.Instance;
            if (!mess) return;
            var grime = mess.spots.FindAll(s => s && !s.Cleared && s.kind == MessKind.Grime);
            grime.Sort((a, b) => a.transform.position.y.CompareTo(b.transform.position.y));
            int n = 0;
            foreach (var s in grime) { if (n >= 6) break; mess.Wash(s); n++; }
            if (n > 0) GuildEconomy.Instance?.Notify($"The bath washed away {n} grime patch{(n == 1 ? "" : "es")}");
        }

        // ---------------------------------------------------------------- ducks
        void Ducks(float dt)
        {
            ducks.RemoveAll(d => !d);
            bool season = stage == Stage.Wade || stage == Stage.Soak;
            if (!season || Bolting) return;
            nextDuck -= dt;
            if (nextDuck > 0 || DucksOnBack >= 3) return;
            nextDuck = Random.Range(9f, 15f);
            var lake = BathLake.Instance;
            float th = Random.Range(0, Mathf.PI * 2);
            var from = (lake ? lake.ShorePoint(th, .8f) : creature.GroundPosition + Random.onUnitSphere * 40) + Vector3.up * 3;
            var land = new Vector3(Random.Range(-3f, 3f), 0, Random.Range(-7f, 3f));
            var duck = BathDuck.Spawn(creature.transform, from, land);
            duck.Done = OnDuckDone;
            ducks.Add(duck);
            if (captionHold <= 0) Say("QUACK! A duck has landed on his back and it's heading for his face. Run into it to shoo it off!", 4);
        }
        void OnDuckDone(BathDuck duck, bool pecked)
        {
            if (pecked)
            {
                Panic = Mathf.Min(100, Panic + 28);
                game.player.Shake(.3f, .8f);
                Say("A duck pecked his ear! He's twitching all over. Keep those ducks off him!", 4);
            }
            else { Report(TaskKind.ShooDuck); ProceduralSfx.Play(ProceduralSfx.Whoosh, .4f); }
        }
        void LateUpdate()
        {
            // Shooing: walk into a duck on his back.
            if (!game || !game.IsPlaying) return;
            var p = game.player.transform.position + Vector3.up * .4f;
            foreach (var d in ducks) if (d && !d.Gone && (d.transform.position - p).sqrMagnitude < 2.6f * 2.6f) d.Shoo();
        }

        // ---------------------------------------------------------------- the big shake
        void OnImpact(string reaction)
        {
            if (reaction != BigShake) return;
            shakeTime = Time.time;
            Wet = 0;
            // Water flies off him in every direction.
            var f = creature.transform;
            for (int i = 0; i < 14; i++)
            {
                var local = new Vector3(Random.Range(-10f, 10f), Random.Range(-2f, 7f), Random.Range(-11f, 11f));
                SprayFrom(f.TransformPoint(local));
            }
            if (BathLake.Instance) BathLake.Splash(creature.GroundPosition, 10);
        }
        static ParticleSystem spray;
        void SprayFrom(Vector3 at)
        {
            if (!spray)
            {
                spray = GameArt.Particles("Shake spray", transform, new Color(.85f, .95f, 1f), 2.4f, 34, 2.6f);
                var main = spray.main; main.gravityModifier = 1.1f; main.maxParticles = 6000;
                var shape = spray.shape; shape.shapeType = ParticleSystemShapeType.Sphere; shape.radius = 10;
            }
            spray.transform.position = at;
            spray.Emit(320);
        }
        void OnSplash(float speed)
        {
            if (stage == Stage.Shake && shakeTime >= 0 && Time.time - shakeTime < 12 && speed > 6)
            {
                SplashedDown = true;
                game.Caption = "SPLASHDOWN! A perfect landing in the lake.";
            }
        }

        // ---------------------------------------------------------------- cabbage balloon
        void UpdateBalloon(float dt)
        {
            var econ = GuildEconomy.Instance;
            var p = game.player;
            BalloonHeld = econ && econ.Inventory.SelectedDef?.id == ItemId.CabbageBalloon;
            bool on = BalloonHeld && OnMossback(p);
            Luring = BalloonHeld && p.Using && on && !Bolting && stage != Stage.Soak && stage != Stage.WadeOut && stage != Stage.Shake;
            if (BalloonHeld && p.Using && !on && p.UsePressedThisFrame) Say("Climb onto Mossback first: he has to see the cabbage in front of his nose.", 3);
            if (Luring)
            {
                var look = p.orbitCamera ? p.orbitCamera.transform.forward : p.model.forward;
                look.y = 0; if (look.sqrMagnitude < .01f) look = creature.Forward; look.Normalize();
                creature.Lure = creature.GroundPosition + look * 45;
                creature.PaceTarget = 1; creature.SpeedScale = 1; lureOwned = false;
            }
            else if (!lureOwned && creature.Lure.HasValue && !Bolting)
            {
                creature.Lure = null;
                creature.PaceTarget = stage == Stage.Off || stage == Stage.Done ? -1 : 0;
            }
            else if (!lureOwned && (stage == Stage.Lead || stage == Stage.Wade) && !Bolting) creature.PaceTarget = 0;

            if (!BalloonHeld) { if (balloon) balloon.gameObject.SetActive(false); return; }
            if (!balloon)
            {
                balloon = new GameObject("Cabbage balloon").transform;
                var art = BathArt.Balloon(balloon, 12);
                if (!art) GameArt.Shape("Cabbage", PrimitiveType.Sphere, balloon, Vector3.up * 6, Vector3.one * 12, new Color(.55f, .8f, .35f));
                balloonString = new GameObject("Balloon string").AddComponent<LineRenderer>();
                balloonString.transform.SetParent(balloon, false);
                balloonString.positionCount = 12; balloonString.startWidth = .05f; balloonString.endWidth = .08f;
                balloonString.sharedMaterial = GameArt.Colored(new Color(.95f, .92f, .82f));
                balloon.position = p.transform.position + Vector3.up * 8;
            }
            balloon.gameObject.SetActive(true);
            float t = Time.time;
            Vector3 target;
            if (Luring)
            {
                var look = creature.Lure.Value - creature.GroundPosition; look.y = 0; look.Normalize();
                var nose = walker && walker.EyeL && walker.EyeR ? (walker.EyeL.position + walker.EyeR.position) / 2 : creature.transform.TransformPoint(new Vector3(0, 3, 14));
                target = nose + look * 30 + Vector3.up * (2 + Mathf.Sin(t * 1.3f) * 1.5f);
            }
            else target = p.transform.position + Vector3.up * 9 + new Vector3(Mathf.Sin(t * .7f), Mathf.Sin(t * 1.1f) * .5f, Mathf.Cos(t * .6f)) * 1.2f;
            balloon.position = Vector3.SmoothDamp(balloon.position, target, ref balloonVelocity, Luring ? .6f : .35f, 120);
            var sway = new Vector3(Mathf.Clamp(-balloonVelocity.z * 1.5f, -25, 25), t * 12, Mathf.Clamp(balloonVelocity.x * 1.5f, -25, 25));
            balloon.rotation = Quaternion.Euler(sway.x + Mathf.Sin(t) * 4, sway.y, sway.z);
            // A sagging string from the technician's hand up to the knot.
            var hand = p.model.position + Vector3.up * 1.15f + p.model.forward * .25f;
            var knot = balloon.position;
            float span = Vector3.Distance(hand, knot);
            for (int i = 0; i < 12; i++)
            {
                float k = i / 11f;
                var pt = Vector3.Lerp(hand, knot, k) + Vector3.down * Mathf.Sin(k * Mathf.PI) * span * .08f;
                balloonString.SetPosition(i, pt);
            }
        }

        // ---------------------------------------------------------------- coat looks
        static readonly int BaseColorId = Shader.PropertyToID("_BaseColor"), SmoothId = Shader.PropertyToID("_Smoothness");
        float appliedWet = -1, appliedPoof = -1;
        void ApplyCoat()
        {
            if (coat == null) return;
            if (Mathf.Abs(Wet - appliedWet) > .002f)
            {
                appliedWet = Wet;
                for (int i = 0; i < coat.Length; i++)
                {
                    if (!coat[i]) continue;
                    var m = coat[i].material;
                    var c = coatColor[i];
                    m.SetColor(BaseColorId, Color.Lerp(c, new Color(c.r * .52f, c.g * .6f, c.b * .62f, c.a), Wet));
                    m.SetFloat(SmoothId, Mathf.Lerp(coatSmooth[i], .62f, Wet));
                }
                if (furSim) { furSim.gravity = Mathf.Lerp(furGravity, furGravity * 4, Wet); furSim.stiffness = Mathf.Lerp(furStiffness, furStiffness * .5f, Wet); }
            }
            if (Mathf.Abs(poof - appliedPoof) > .002f && walker)
            {
                appliedPoof = poof;
                // A little overshoot when it first puffs out.
                float s = 1 + .32f * poof + (poof > 0 && poof < 1 ? Mathf.Sin(poof * Mathf.PI) * .12f : 0);
                foreach (var f in walker.FurJoints) if (f.joint) f.joint.localScale = Vector3.one * s;
            }
        }
    }

    // Panic and soak meters while Bath Day is on.
    public sealed class BathHUD : MonoBehaviour
    {
        public BathDay bath;
        RectTransform root; Image panicFill, soakFill; TextMeshProUGUI title, panicLabel, soakLabel, tip;
        void Start()
        {
            var canvas = UIKit.MakeCanvas("Bath Day HUD", 12, out _);
            canvas.SetParent(transform, false);
            var panel = UIKit.Panel(canvas, "Bath meters", new Vector2(.5f, 1), new Vector2(0, -18), new Vector2(470, 118), UIKit.Ink);
            root = (RectTransform)panel.transform;
            title = UIKit.Label(root, "BATH DAY", 15, UIKit.Gold, new Vector2(0, 1), new Vector2(18, -10), new Vector2(300, 22));
            panicLabel = UIKit.Label(root, "Panic", 14, UIKit.Cream, new Vector2(0, 1), new Vector2(18, -38), new Vector2(110, 20));
            UIKit.Panel(root, "Panic track", new Vector2(0, 1), new Vector2(128, -40), new Vector2(322, 16), UIKit.InkLight);
            panicFill = UIKit.Panel(root, "Panic fill", new Vector2(0, 1), new Vector2(128, -40), new Vector2(322, 16), UIKit.Bad);
            soakLabel = UIKit.Label(root, "Soak", 14, UIKit.Cream, new Vector2(0, 1), new Vector2(18, -64), new Vector2(110, 20));
            UIKit.Panel(root, "Soak track", new Vector2(0, 1), new Vector2(128, -66), new Vector2(322, 16), UIKit.InkLight);
            soakFill = UIKit.Panel(root, "Soak fill", new Vector2(0, 1), new Vector2(128, -66), new Vector2(322, 16), new Color(.4f, .75f, .95f));
            tip = UIKit.Label(root, "", 12, UIKit.Muted, new Vector2(0, 1), new Vector2(18, -88), new Vector2(440, 24));
        }
        void Update()
        {
            if (!root || !bath) return;
            var game = Expedition.Instance;
            bool show = game && game.IsPlaying && bath.stage != BathDay.Stage.Off && bath.stage != BathDay.Stage.Done && !GameUI.CapturesInput;
            if (root.gameObject.activeSelf != show) root.gameObject.SetActive(show);
            if (!show) return;
            panicFill.rectTransform.sizeDelta = new Vector2(322 * bath.Panic / 100, 16);
            panicFill.color = Color.Lerp(UIKit.Good, UIKit.Bad, bath.Panic / 100);
            soakFill.rectTransform.sizeDelta = new Vector2(322 * bath.Soak / 100, 16);
            panicLabel.text = bath.Panic > 75 ? "<color=#FF7366>PANIC!</color>" : "Panic";
            string stage = bath.stage switch
            {
                BathDay.Stage.Lead => "Lead him to the lake",
                BathDay.Stage.Wade => bath.Bolting ? "He's bolting!" : "Coax him into the deep water",
                BathDay.Stage.Soak => "Let him soak",
                BathDay.Stage.WadeOut => "Wading out...",
                BathDay.Stage.Shake => "BIG WET SHAKE",
                BathDay.Stage.Climb => "Climb back aboard",
                _ => ""
            };
            title.text = "BATH DAY  ·  " + stage.ToUpperInvariant();
            int ducks = bath.DucksOnBack;
            tip.text = bath.stage == BathDay.Stage.Lead || bath.stage == BathDay.Stage.Wade && !bath.Bolting
                ? (bath.BalloonHeld ? $"Hold {GameInput.Display(GameInput.Use)} and look where to go" : "Select the Cabbage Balloon to lead him") + (ducks > 0 ? $"  ·  {ducks} duck{(ducks == 1 ? "" : "s")} on his back!" : "  ·  Brush him to calm him")
                : ducks > 0 ? $"{ducks} duck{(ducks == 1 ? "" : "s")} on his back! Run into them to shoo them off" : "Brush his back to keep him calm";
        }
    }
}
