using UnityEngine;

namespace TinyGiantProblems
{
    // Spring physics for the Mossback's coat. Every "Fur NN" joint carries a patch of
    // hair clumps; its tip is a damped particle that trails the animated pose, so the
    // coat sways on each step, bounces when Mossback shakes and drifts in the wind.
    // Runs after MossbackSkeleton has posed the body for the frame.
    [DefaultExecutionOrder(20)]
    public sealed class MossbackFurSim : MonoBehaviour
    {
        [Range(0, 1)] public float stiffness = .2f;
        [Range(0, 1)] public float damping = .12f;
        public float gravity = 2.5f;
        public float wind = .5f;
        [Range(0, 80)] public float maxBendDegrees = 50;

        MossbackWalker walker;
        Vector3[] tip, previous;
        float carry;
        const float Step = 1f / 90f;

        void Start()
        {
            walker = GetComponent<MossbackWalker>();
            Snap();
        }

        public void Snap()
        {
            if (!walker) return;
            var fur = walker.FurJoints;
            tip = new Vector3[fur.Length]; previous = new Vector3[fur.Length];
            for (int i = 0; i < fur.Length; i++) tip[i] = previous[i] = RestTip(fur[i]);
        }

        static Vector3 RestTip(in MossbackWalker.FurJoint f) =>
            f.joint.position + f.joint.parent.rotation * f.restDirection * f.length;

        static readonly int FocusId = Shader.PropertyToID("_TGFocus");
        void LateUpdate()
        {
            // The coat shader dissolves clumps between the camera and the technician.
            var game = Expedition.Instance;
            Shader.SetGlobalVector(FocusId, game && game.player
                ? (Vector4)(game.player.transform.position + Vector3.up * .9f) + new Vector4(0, 0, 0, 1.6f)
                : Vector4.zero);
            if (!walker || walker.FurJoints.Length == 0) return;
            var fur = walker.FurJoints;
            if (tip == null || tip.Length != fur.Length) Snap();
            for (int i = 0; i < fur.Length; i++) fur[i].joint.localRotation = Quaternion.identity;

            float dt = Mathf.Min(Time.deltaTime, .05f);
            if (dt <= 0) return;
            carry += dt;
            float t = Time.time;
            var down = Vector3.down;
            var breeze = new Vector3(Mathf.Sin(t * .7f) + .4f * Mathf.Sin(t * 1.9f + 1), 0, Mathf.Cos(t * .5f) * .6f) * wind;
            while (carry >= Step)
            {
                carry -= Step;
                for (int i = 0; i < fur.Length; i++)
                {
                    ref var f = ref fur[i];
                    var root = f.joint.position;
                    var rest = RestTip(f);
                    float loose = Mathf.Lerp(.55f, 1.25f, f.floppiness);
                    var velocity = (tip[i] - previous[i]) * (1 - damping);
                    previous[i] = tip[i];
                    var pull = (rest - tip[i]) * Mathf.Clamp01(stiffness / loose);
                    var force = (down * gravity + breeze * (.6f + Mathf.Sin(i * 1.7f + t * 2.3f) * .4f)) * (f.floppiness * f.length * .02f);
                    var next = tip[i] + velocity + pull + force * (Step * 60);
                    // keep the length and limit the bend so clumps never pass into the body
                    var dir = next - root;
                    var restDir = rest - root;
                    float angle = Vector3.Angle(restDir, dir);
                    float limit = maxBendDegrees * loose;
                    if (angle > limit) dir = Vector3.Slerp(restDir, dir, limit / angle);
                    tip[i] = root + dir.normalized * f.length;
                }
            }
            for (int i = 0; i < fur.Length; i++)
            {
                var f = fur[i];
                var restDir = RestTip(f) - f.joint.position;
                var now = tip[i] - f.joint.position;
                f.joint.rotation = Quaternion.FromToRotation(restDir, now) * f.joint.rotation;
            }
        }
    }
}
