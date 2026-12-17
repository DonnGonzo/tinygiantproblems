using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace TinyGiantProblems
{
    public enum EmoteId { None, Wave, Cheer, Dance, Laugh, Shrug, Point, Sit, Facepalm }

    // Emote data and the procedural poses the technician rig layers in.
    public static class Emotes
    {
        public static readonly EmoteId[] Wheel = { EmoteId.Wave, EmoteId.Cheer, EmoteId.Dance, EmoteId.Laugh, EmoteId.Shrug, EmoteId.Point, EmoteId.Sit, EmoteId.Facepalm };

        // Seconds the emote plays; 0 loops until you move.
        public static float Duration(EmoteId id)
        {
            switch (id)
            {
                case EmoteId.Wave: return 2.4f;
                case EmoteId.Cheer: return 2.2f;
                case EmoteId.Laugh: return 2.6f;
                case EmoteId.Shrug: return 1.8f;
                case EmoteId.Point: return 2.2f;
                case EmoteId.Facepalm: return 2.4f;
                default: return 0;
            }
        }

        public static string Name(EmoteId id) => id.ToString();

        public static string Bubble(EmoteId id)
        {
            switch (id)
            {
                case EmoteId.Wave: return "Hi!";
                case EmoteId.Cheer: return "Woo!";
                case EmoteId.Dance: return "La la la!";
                case EmoteId.Laugh: return "Ha ha ha!";
                case EmoteId.Shrug: return "Dunno?";
                case EmoteId.Point: return "Look!";
                case EmoteId.Sit: return "Phew...";
                case EmoteId.Facepalm: return "Ugh...";
                default: return "";
            }
        }

        static float Ease(float x) { x = Mathf.Clamp01(x); return x * x * (3 - 2 * x); }

        // Adds the emote's pose (euler degrees per bone, plus a hip offset) at weight w, t seconds in.
        public static void Pose(EmoteId id, float t, float w, Vector3[] e, ref Vector3 hip)
        {
            const int Hips = (int)TechnicianRig.Bone.Hips, Spine = (int)TechnicianRig.Bone.Spine, Chest = (int)TechnicianRig.Bone.Chest,
                Head = (int)TechnicianRig.Bone.Head, Hat = (int)TechnicianRig.Bone.HatTip,
                UpL = (int)TechnicianRig.Bone.UpperArmL, ForeL = (int)TechnicianRig.Bone.ForeArmL, HandL = (int)TechnicianRig.Bone.HandL,
                UpR = (int)TechnicianRig.Bone.UpperArmR, ForeR = (int)TechnicianRig.Bone.ForeArmR, HandR = (int)TechnicianRig.Bone.HandR,
                ThighL = (int)TechnicianRig.Bone.ThighL, ShinL = (int)TechnicianRig.Bone.ShinL, FootL = (int)TechnicianRig.Bone.FootL,
                ThighR = (int)TechnicianRig.Bone.ThighR, ShinR = (int)TechnicianRig.Bone.ShinR, FootR = (int)TechnicianRig.Bone.FootR;
            switch (id)
            {
                case EmoteId.Wave:
                {
                    float wag = Mathf.Sin(t * 11) * Ease(t / .4f);
                    e[UpR] += new Vector3(-15, 0, 150) * w;
                    e[ForeR] += new Vector3(-25, 0, wag * 38) * w;
                    e[HandR] += new Vector3(0, 0, wag * 15) * w;
                    e[UpL] += new Vector3(0, 0, -6) * w;
                    e[Head] += new Vector3(-4, 12, -8) * w;
                    e[Chest] += new Vector3(0, 6, -5) * w;
                    e[Hat] += new Vector3(0, 0, wag * 8) * w;
                    break;
                }
                case EmoteId.Cheer:
                {
                    float hop = Mathf.Abs(Mathf.Sin(t * 7.5f)), crouch = 1 - hop;
                    e[UpL] += new Vector3(-10, 0, -165 + Mathf.Sin(t * 15) * 8) * w;
                    e[UpR] += new Vector3(-10, 0, 165 - Mathf.Sin(t * 15) * 8) * w;
                    e[ForeL] += new Vector3(-15, 0, 0) * w; e[ForeR] += new Vector3(-15, 0, 0) * w;
                    e[ThighL] += new Vector3(-28 * crouch, 0, 0) * w; e[ThighR] += new Vector3(-28 * crouch, 0, 0) * w;
                    e[ShinL] += new Vector3(50 * crouch, 0, 0) * w; e[ShinR] += new Vector3(50 * crouch, 0, 0) * w;
                    e[FootL] += new Vector3(-20 * crouch, 0, 0) * w; e[FootR] += new Vector3(-20 * crouch, 0, 0) * w;
                    e[Head] += new Vector3(-18, 0, 0) * w; e[Spine] += new Vector3(-6, 0, 0) * w;
                    e[Hat] += new Vector3(hop * 30 - 10, 0, 0) * w;
                    hip += new Vector3(0, hop * .16f - crouch * .06f, 0) * w;
                    break;
                }
                case EmoteId.Dance:
                {
                    float k = t * 7.2f, bounce = Mathf.Abs(Mathf.Sin(k)), arm = (Mathf.Sin(t * 3.6f) + 1) * .5f;
                    hip += new Vector3(Mathf.Sin(k * .5f) * .07f, -bounce * .06f, 0) * w;
                    e[Hips] += new Vector3(0, Mathf.Sin(k * .5f) * 22, Mathf.Sin(k * .5f) * 9) * w;
                    e[ThighL] += new Vector3(-12 - bounce * 18, 0, 0) * w; e[ThighR] += new Vector3(-12 - bounce * 18, 0, 0) * w;
                    e[ShinL] += new Vector3(25 + bounce * 32, 0, 0) * w; e[ShinR] += new Vector3(25 + bounce * 32, 0, 0) * w;
                    e[UpR] += new Vector3(-20, 0, 15 + 140 * arm) * w;
                    e[UpL] += new Vector3(-20, 0, -(15 + 140 * (1 - arm))) * w;
                    e[ForeR] += new Vector3(-30 * (1 - arm), 0, 0) * w; e[ForeL] += new Vector3(-30 * arm, 0, 0) * w;
                    e[Head] += new Vector3(Mathf.Sin(k) * 6, 0, Mathf.Sin(k * .5f) * 12) * w;
                    e[Chest] += new Vector3(0, -Mathf.Sin(k * .5f) * 10, 0) * w;
                    e[Hat] += new Vector3(Mathf.Sin(k) * 15, 0, Mathf.Sin(k * .5f) * 25) * w;
                    break;
                }
                case EmoteId.Laugh:
                {
                    float shake = Mathf.Sin(t * 19), bend = Mathf.Sin(Mathf.Clamp01(t / 2.6f) * Mathf.PI);
                    e[Spine] += new Vector3(-12 * bend + 22 * Mathf.Max(0, Mathf.Sin(t * 2.4f)) + shake * 5, 0, 0) * w;
                    e[Chest] += new Vector3(shake * 5, 0, 0) * w;
                    e[Head] += new Vector3(-22 + shake * 7, 0, 0) * w;
                    e[UpL] += new Vector3(-35, 0, -12) * w; e[UpR] += new Vector3(-35, 0, 12) * w;
                    e[ForeL] += new Vector3(-95, 0, 0) * w; e[ForeR] += new Vector3(-95, 0, 0) * w;
                    e[Hat] += new Vector3(shake * 10, 0, 0) * w;
                    hip += new Vector3(0, shake * .01f, 0) * w;
                    break;
                }
                case EmoteId.Shrug:
                {
                    float env = Ease(t / .35f) * Ease((1.8f - t) / .4f);
                    e[UpL] += new Vector3(-25, 0, -32) * w * env; e[UpR] += new Vector3(-25, 0, 32) * w * env;
                    e[ForeL] += new Vector3(-80, 0, 0) * w * env; e[ForeR] += new Vector3(-80, 0, 0) * w * env;
                    e[HandL] += new Vector3(0, 0, -30) * w * env; e[HandR] += new Vector3(0, 0, 30) * w * env;
                    e[Head] += new Vector3(-4, 0, 16) * w * env;
                    e[Chest] += new Vector3(-6, 0, 0) * w * env;
                    hip += new Vector3(0, .02f, 0) * w * env;
                    break;
                }
                case EmoteId.Point:
                {
                    float bob = Mathf.Sin(t * 6) * 4;
                    e[UpR] += new Vector3(-88 + bob, 0, 8) * w;
                    e[ForeR] += new Vector3(-4, 0, 0) * w;
                    e[UpL] += new Vector3(10, 0, -45) * w; e[ForeL] += new Vector3(-110, 0, 0) * w;
                    e[Spine] += new Vector3(7, -8, 0) * w; e[Head] += new Vector3(-6, 6, 0) * w;
                    e[ThighR] += new Vector3(-12, 0, 0) * w; e[ShinR] += new Vector3(14, 0, 0) * w;
                    break;
                }
                case EmoteId.Sit:
                {
                    float settle = Ease(t / .6f), look = Mathf.Sin(t * .55f);
                    hip += new Vector3(0, -.5f * settle, -.08f * settle) * w;
                    e[ThighL] += new Vector3(-85, 0, -8) * w * settle; e[ThighR] += new Vector3(-85, 0, 8) * w * settle;
                    e[ShinL] += new Vector3(70, 0, 0) * w * settle; e[ShinR] += new Vector3(70, 0, 0) * w * settle;
                    e[FootL] += new Vector3(-10, 0, 0) * w * settle; e[FootR] += new Vector3(-10, 0, 0) * w * settle;
                    e[Spine] += new Vector3(12 + Mathf.Sin(t * 1.4f) * 2, 0, 0) * w * settle;
                    e[UpL] += new Vector3(-45, 0, -8) * w * settle; e[UpR] += new Vector3(-45, 0, 8) * w * settle;
                    e[ForeL] += new Vector3(-30, 0, 0) * w * settle; e[ForeR] += new Vector3(-30, 0, 0) * w * settle;
                    e[Head] += new Vector3(-6, look * 28, 0) * w * settle;
                    break;
                }
                case EmoteId.Facepalm:
                {
                    float up = Ease(t / .3f), shake = t > .7f ? Mathf.Sin(t * 6) * 7 : 0;
                    e[UpR] += new Vector3(-118, 0, 22) * w * up; e[ForeR] += new Vector3(-128, 0, 0) * w * up;
                    e[HandR] += new Vector3(-10, 0, 0) * w * up;
                    e[Head] += new Vector3(24, shake, 0) * w * up;
                    e[Spine] += new Vector3(12, 0, 0) * w * up; e[Chest] += new Vector3(6, 0, 0) * w * up;
                    e[UpL] += new Vector3(4, 0, -4) * w;
                    e[Hat] += new Vector3(25, 0, 0) * w * up;
                    break;
                }
            }
        }
    }

    // The local technician's emotes: tap the emote key to repeat the last one,
    // hold it for the wheel. Moving, jumping or using a tool cancels.
    public sealed class TechnicianEmotes : MonoBehaviour
    {
        public TechnicianMotor motor;
        public EmoteId Current { get; private set; }
        public int Sequence { get; private set; }
        public EmoteId Last { get; private set; } = EmoteId.Wave;
        public static TechnicianEmotes Local { get; private set; }
        float startedAt, pressedAt = -1, dancedOnHim;
        bool danceRewarded;
        TechnicianRig rig;
        EmoteWheel wheel;

        void Awake() { if (!motor) motor = GetComponent<TechnicianMotor>(); }
        void OnEnable() { if (Expedition.Instance && Expedition.Instance.player == motor) Local = this; }
        void Start() { if (Expedition.Instance && Expedition.Instance.player == motor) Local = this; }

        TechnicianRig Rig => rig ? rig : rig = motor ? motor.GetComponentInChildren<TechnicianRig>() : null;

        public bool CanEmote(out string why)
        {
            why = null;
            if (!motor || !motor.Active) { why = "Not now."; return false; }
            if (motor.climbing || motor.clawing || ClimbingClaw.IsClimbing(motor)) { why = "Hands are busy climbing."; return false; }
            if (motor.tumbling || motor.stunned > 0 || FallHurt.IsHurt(motor)) { why = "Too dizzy to emote."; return false; }
            if (motor.swimming) { why = "Can't emote while swimming."; return false; }
            if (!motor.grounded) { why = "Land first."; return false; }
            if (motor.braced) { why = "Let go of the coat first."; return false; }
            return true;
        }

        public bool Play(EmoteId id)
        {
            if (id == EmoteId.None) { Stop(); return false; }
            if (!CanEmote(out var why))
            {
                ProceduralSfx.Play(ProceduralSfx.Deny, .5f);
                if (Expedition.Instance) Expedition.Instance.Caption = why;
                return false;
            }
            Current = id; Last = id; Sequence++; startedAt = Time.time;
            dancedOnHim = 0; danceRewarded = false;
            if (Rig) { Rig.emote = id; Rig.emoteStart = Time.time; }
            ProceduralSfx.Play(ProceduralSfx.EmoteVoice((int)id), .8f);
            EmoteBubble.Show(motor.model ? motor.model : transform, Emotes.Bubble(id));
            return true;
        }

        public void Stop()
        {
            Current = EmoteId.None;
            if (Rig) Rig.emote = EmoteId.None;
        }

        void Update()
        {
            if (!motor) return;
            if (!wheel) wheel = EmoteWheel.Create(this);
            ReadInput();

            if (Current == EmoteId.None) return;
            float dur = Emotes.Duration(Current);
            bool moved = !motor.automate && !GameUI.CapturesInput && (GameInput.Move.ReadValue<Vector2>().sqrMagnitude > .09f || GameInput.Jump.WasPressedThisFrame());
            if (motor.automate) moved = motor.MoveOverride.sqrMagnitude > .09f || motor.JumpOverride;
            if ((dur > 0 && Time.time - startedAt > dur) || moved || motor.UsePressedThisFrame || !CanEmote(out _)) { Stop(); return; }
            if (Rig && Rig.emote != Current) { Rig.emote = Current; Rig.emoteStart = startedAt; }

            // A little dance on his back: Mossback's ear twitches along, and he cheers up a bit.
            if (Current == EmoteId.Dance && !danceRewarded && BathDay.OnMossback(motor))
            {
                dancedOnHim += Time.deltaTime;
                var game = Expedition.Instance;
                if (dancedOnHim > 4 && game)
                {
                    danceRewarded = true;
                    game.Comfort = Mathf.Min(100, game.Comfort + 3);
                    game.Caption = "Mossback's ear twitches along to your little dance. He seems to like it.";
                    ProceduralSfx.Play(ProceduralSfx.Objective, .5f);
                }
            }
        }

        void ReadInput()
        {
            if (motor.automate || Expedition.Instance == null || Expedition.Instance.player != motor) return;
            var action = GameInput.Emote;
            if (wheel.IsOpen)
            {
                for (int i = 0; i < Emotes.Wheel.Length && i < 9; i++)
                    if (GameInput.Slot(i).WasPressedThisFrame()) { wheel.Close(); Play(Emotes.Wheel[i]); return; }
                if (GameInput.Use.WasPressedThisFrame() && wheel.Selected >= 0) { var pick = Emotes.Wheel[wheel.Selected]; wheel.Close(); Play(pick); return; }
                if (action.WasReleasedThisFrame()) { int pick = wheel.Selected; wheel.Close(); if (pick >= 0) Play(Emotes.Wheel[pick]); }
                return;
            }
            if (GameUI.CapturesInput || !motor.Active) { pressedAt = -1; return; }
            if (action.WasPressedThisFrame()) pressedAt = Time.unscaledTime;
            if (pressedAt >= 0 && action.IsPressed() && Time.unscaledTime - pressedAt > .18f) { pressedAt = -1; wheel.Open(); return; }
            if (pressedAt >= 0 && action.WasReleasedThisFrame()) { pressedAt = -1; Play(Last); }
        }
    }

    // Hold-to-open radial menu of the eight emotes.
    public sealed class EmoteWheel : MonoBehaviour, GameUI.IWindow
    {
        TechnicianEmotes owner;
        RectTransform root;
        Image[] slots; TextMeshProUGUI[] labels; TextMeshProUGUI centre;
        Vector2 aim;
        public bool IsOpen { get; private set; }
        public int Selected { get; private set; } = -1;
        const float Radius = 150;

        public static EmoteWheel Create(TechnicianEmotes owner)
        {
            var canvasRoot = UIKit.MakeCanvas("Emote wheel", 60, out _);
            var wheel = canvasRoot.gameObject.AddComponent<EmoteWheel>();
            wheel.owner = owner;
            wheel.Build(canvasRoot);
            GameUI.Register(wheel);
            return wheel;
        }

        void OnDestroy() => GameUI.Unregister(this);

        void Build(RectTransform canvas)
        {
            root = UIKit.Rect(canvas, "Wheel", new Vector2(.5f, .5f), Vector2.zero, new Vector2(460, 460));
            var hub = UIKit.Panel(root, "Hub", new Vector2(.5f, .5f), Vector2.zero, new Vector2(150, 70), UIKit.Ink);
            centre = UIKit.Label(hub.transform, "Emotes", 17, UIKit.Cream, new Vector2(.5f, .5f), Vector2.zero, new Vector2(146, 66), TextAlignmentOptions.Center);
            int n = Emotes.Wheel.Length;
            slots = new Image[n]; labels = new TextMeshProUGUI[n];
            for (int i = 0; i < n; i++)
            {
                float a = i * Mathf.PI * 2 / n;
                var pos = new Vector2(Mathf.Sin(a), Mathf.Cos(a)) * Radius;
                slots[i] = UIKit.Panel(root, "Slot " + i, new Vector2(.5f, .5f), pos, new Vector2(124, 52), UIKit.InkLight);
                labels[i] = UIKit.Label(slots[i].transform, $"<size=12><color=#B3CFC4>{i + 1}</color></size>  {Emotes.Name(Emotes.Wheel[i])}", 18, UIKit.Cream, new Vector2(.5f, .5f), Vector2.zero, new Vector2(120, 48), TextAlignmentOptions.Center);
            }
            root.gameObject.SetActive(false);
        }

        public void Open()
        {
            IsOpen = true; aim = Vector2.zero; Selected = -1;
            root.gameObject.SetActive(true);
            UIAnimPop();
            ProceduralSfx.Play(ProceduralSfx.Hover, .6f);
        }

        public void Close()
        {
            if (!IsOpen) return;
            IsOpen = false;
            root.gameObject.SetActive(false);
            GameUI.MarkClosed();
            GameUI.RefreshCursor();
        }

        void UIAnimPop() { root.localScale = Vector3.one * .85f; }

        void Update()
        {
            if (!IsOpen) return;
            root.localScale = Vector3.Lerp(root.localScale, Vector3.one, 1 - Mathf.Exp(-18 * Time.unscaledDeltaTime));
            var g = Expedition.Instance;
            if (!g || !g.IsPlaying || g.Paused) { Close(); return; }
            var look = GameInput.Look.ReadValue<Vector2>();
            if (GameInput.UsingGamepad) aim = look.sqrMagnitude > .1f ? look * Radius : aim;
            else aim = Vector2.ClampMagnitude(aim + look, Radius);
            int pick = -1;
            if (aim.magnitude > 35)
            {
                float a = Mathf.Atan2(aim.x, aim.y);
                if (a < 0) a += Mathf.PI * 2;
                pick = Mathf.RoundToInt(a / (Mathf.PI * 2 / slots.Length)) % slots.Length;
            }
            if (pick != Selected)
            {
                Selected = pick;
                if (pick >= 0) ProceduralSfx.Play(ProceduralSfx.Hover, .4f);
                for (int i = 0; i < slots.Length; i++)
                {
                    slots[i].color = i == pick ? UIKit.ButtonColor : UIKit.InkLight;
                    slots[i].transform.localScale = Vector3.one * (i == pick ? 1.12f : 1);
                }
                centre.text = pick >= 0 ? $"<color=#FFBC4A>{Emotes.Name(Emotes.Wheel[pick])}</color>" : "Emotes";
            }
        }
    }

    // A speech bubble that pops over a technician's head and floats away.
    public sealed class EmoteBubble : MonoBehaviour
    {
        Transform anchor; float born; TextMeshPro text;
        const float Life = 1.7f;
        static readonly System.Collections.Generic.List<EmoteBubble> live = new System.Collections.Generic.List<EmoteBubble>();
        void OnEnable() => live.Add(this);
        void OnDisable() => live.Remove(this);
        // Turn every bubble to a camera that is about to render (photo shots).
        public static void FaceAll(Camera cam) { foreach (var b in live) if (b && cam) b.transform.rotation = Quaternion.LookRotation(b.transform.position - cam.transform.position); }

        public static void Show(Transform anchor, string message)
        {
            if (!anchor || string.IsNullOrEmpty(message)) return;
            var go = new GameObject("Emote bubble");
            var b = go.AddComponent<EmoteBubble>();
            b.anchor = anchor; b.born = Time.time;
            b.text = go.AddComponent<TextMeshPro>();
            if (UIKit.Font) b.text.font = UIKit.Font;
            b.text.text = message; b.text.fontSize = 3.2f; b.text.alignment = TextAlignmentOptions.Center;
            b.text.color = UIKit.Cream; b.text.outlineWidth = .28f; b.text.outlineColor = new Color32(12, 28, 30, 255);
            b.text.rectTransform.sizeDelta = new Vector2(6, 1.5f);
            b.Follow(0);
        }

        void Follow(float age)
        {
            var cam = Camera.main;
            transform.position = anchor.position + Vector3.up * (1.95f + age * .3f);
            if (cam) transform.rotation = Quaternion.LookRotation(transform.position - cam.transform.position);
            float pop = age < .18f ? Mathf.Lerp(.3f, 1.15f, age / .18f) : Mathf.Lerp(1.15f, 1, Mathf.Clamp01((age - .18f) / .12f));
            transform.localScale = Vector3.one * pop;
            var c = text.color; c.a = Mathf.Clamp01((Life - age) / .35f); text.color = c;
        }

        void LateUpdate()
        {
            float age = Time.time - born;
            if (!anchor || age > Life) { Destroy(gameObject); return; }
            Follow(age);
        }
    }
}
