using UnityEngine;
namespace TinyGiantProblems
{
    public sealed class CreatureFrame : MonoBehaviour
    {
        public Transform visual;
        public float clock;
        public float reactionPulse;
        Vector3 origin, restScale;
        Quaternion restRotation;
        MossbackMotion motion;
        const float Radius=41f;
        public const float Stride=12f;
        public float Distance {get; private set;}
        public float Pace {get; private set;}
        public Quaternion Heading(float distance) => restRotation*Quaternion.Euler(0,distance/Radius*Mathf.Rad2Deg,0);
        public Vector3 RoutePoint(float distance, Vector3 local)
        {
            float theta=distance/Radius;
            return origin+restRotation*new Vector3(Radius*(1-Mathf.Cos(theta)),0,Radius*Mathf.Sin(theta))
                +Heading(distance)*Vector3.Scale(local,restScale);
        }
        public Vector3 RestWorldPoint(Vector3 point) => RoutePoint(Distance,point);
        public void ResetFramePose()
        {
            Distance=0;Pace=0;clock=0;reactionPulse=0;transform.localScale=restScale;transform.SetPositionAndRotation(origin,restRotation);Physics.SyncTransforms();
        }
        [Header("Living idle motion")]
        [Min(2)] public float breathSeconds = 7.5f;
        [Range(0,.02f)] public float breathAmount = .008f;
        [Range(0,1)] public float weightShiftDegrees = .35f;
        // Entire creature frame animates together: coat, collision, harness and sockets.
        // MossbackSkeleton adds local head, jaw, ear, tail and leg articulation.
        void Awake()
        {
            origin = transform.position;
            restScale = transform.localScale;
            restRotation = transform.rotation;
            motion=GetComponent<MossbackMotion>();
        }
        void Start()
        {
            // The outer feet and swinging head sweep a wider arc than the spine.
            var center=origin+restRotation*Vector3.right*Radius;
            foreach(var prop in FindObjectsByType<PropCollisionPolicy>(FindObjectsSortMode.None))
            {
                if (!prop.transform.parent || prop.transform.parent.name!="Forest clearing") continue;
                if (!prop.name.Contains("tree") && !prop.name.Contains("rock")) continue;
                var radial=Vector3.ProjectOnPlane(prop.transform.position-center,Vector3.up);
                if(radial.magnitude>89 || radial.magnitude<12) continue;
                prop.gameObject.SetActive(false);
            }
        }
        void Update()
        {
            clock += Time.deltaTime;
            reactionPulse=Mathf.Max(0,reactionPulse-Time.deltaTime);
            float warning=Expedition.Instance ? Expedition.Instance.WarningRemaining : 0;
            var game=Expedition.Instance;
            bool walking=game && game.IsPlaying && warning<=0 && reactionPulse<=0 && (!motion || motion.reactionWeight<.01f);
            Pace=Mathf.MoveTowards(Pace,walking?1:0,Time.deltaTime*.65f);
            Distance=Distance+Time.deltaTime*Pace*Stride/4f;
            float gait=Distance/Stride*Mathf.PI*2;
            float breath=Mathf.Sin(clock*Mathf.PI*2/Mathf.Max(2,breathSeconds));
            float warningBlend=warning>0 ? Mathf.Clamp01((4-warning)/2) : 0;
            float shake=motion?0:Mathf.Sin(clock*18)*reactionPulse*1.3f;
            float roll=Mathf.Sin(clock*.48f)*weightShiftDegrees+Mathf.Sin(clock*9)*warningBlend*.18f+shake;
            float pitch=Mathf.Sin(clock*.31f)*.12f-warningBlend*.22f+shake*.3f;
            var scale=Vector3.Scale(restScale,new Vector3(1+breath*breathAmount*.35f,1+breath*breathAmount,1+breath*breathAmount*.2f));
            var rotation=Heading(Distance)*Quaternion.Euler(pitch,Mathf.Sin(clock*.19f)*.45f,roll);
            if(motion) rotation*=Quaternion.AngleAxis(motion.bodyRoll,new Vector3(.38f,0,.92f));
            // Pivot breathing and weight shifts at ground level, not at the torso centre.
            var footPivot=new Vector3(0,-5.5f,0);
            var groundPivot=RoutePoint(Distance,footPivot);
            var terrain=Terrain.activeTerrain;
            if (terrain) groundPivot.y=terrain.SampleHeight(groundPivot)+terrain.transform.position.y;
            groundPivot.y+=Pace*.14f*Mathf.Sin(gait*2);
            rotation*=Quaternion.Euler(.22f*Pace*Mathf.Sin(gait*2),0,.55f*Pace*Mathf.Sin(gait));
            transform.localScale=scale;
            transform.SetPositionAndRotation(groundPivot-rotation*Vector3.Scale(footPivot,scale),rotation);
            if (visual) visual.localRotation = Quaternion.identity;
            // The technician runs after this Update. Its casts and controller
            // movement must see this frame's deck pose, including between physics ticks.
            Physics.SyncTransforms();
        }
    }
}
