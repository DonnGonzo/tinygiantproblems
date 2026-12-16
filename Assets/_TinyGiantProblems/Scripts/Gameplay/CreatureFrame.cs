using System.Collections.Generic;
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
        float restYaw;
        MossbackMotion motion;
        public const float Radius=41f;
        public const float Stride=12f;
        // Tightest turn he will make, in degrees per metre walked (about an 18 m radius).
        const float MaxTurn=3.2f;
        // Following a lure he will turn harder, about a 12 m radius.
        const float LureTurn=4.8f;
        public float Distance {get; private set;}
        public float Pace {get; private set;}

        // ---- Steering --------------------------------------------------------
        // Mossback walks his migration loop around the meadow unless something
        // leads him off it. Set Lure to a world point and he walks toward it;
        // clear it and he finds his way back onto the loop.
        [System.NonSerialized] public Vector3? Lure;
        // -1 walks whenever the expedition is running; 0 stands still; 1 walks.
        [System.NonSerialized] public float PaceTarget=-1;
        [System.NonSerialized] public float SpeedScale=1;
        // Lowers the body (sitting down in the bath); the legs fold to suit.
        [System.NonSerialized] public float Sink;
        [System.NonSerialized] public float SitPitch;

        // His ground track: walked samples behind him and an arc ahead, so legs
        // can plant at points on the path he has taken or is about to take.
        struct Sample { public float d, yaw; public Vector2 p; }
        readonly List<Sample> track=new List<Sample>();
        Vector2 pos; float yaw, turn;
        public Vector3 GroundPosition => new Vector3(pos.x,origin.y,pos.y);
        public Vector3 Forward => new Vector3(Mathf.Sin(yaw*Mathf.Deg2Rad),0,Mathf.Cos(yaw*Mathf.Deg2Rad));
        public Vector3 LoopCentre => origin+restRotation*Vector3.right*Radius;
        float LoopTurn => Radius>0 ? Mathf.Rad2Deg/Radius : 0;

        public Quaternion Heading(float distance) { Pose(distance,out _,out float y); return Quaternion.Euler(0,y-restYaw,0)*restRotation; }
        public Vector3 RoutePoint(float distance, Vector3 local)
        {
            Pose(distance,out var p,out float y);
            return new Vector3(p.x,origin.y,p.y)+Quaternion.Euler(0,y-restYaw,0)*restRotation*Vector3.Scale(local,restScale);
        }
        public Vector3 RestWorldPoint(Vector3 point) => RoutePoint(Distance,point);
        public void ResetFramePose()
        {
            Distance=0;Pace=0;clock=0;reactionPulse=0;
            pos=new Vector2(origin.x,origin.z);yaw=restYaw;turn=LoopTurn;track.Clear();
            Lure=null;PaceTarget=-1;SpeedScale=1;Sink=0;SitPitch=0;
            transform.localScale=restScale;transform.SetPositionAndRotation(origin,restRotation);Physics.SyncTransforms();
        }

        // Host to crew: the route state, so a led Mossback looks the same everywhere.
        public float[] RouteState() => new[]{pos.x,pos.y,yaw,Distance,turn,Sink,SitPitch,Lure.HasValue?1:0,Lure?.x??0,Lure?.z??0,PaceTarget,SpeedScale};
        public void ApplyRouteState(float[] s)
        {
            if(s==null||s.Length<12) return;
            float d=s[3];
            while(track.Count>0&&track[track.Count-1].d>=d) track.RemoveAt(track.Count-1);
            pos=new Vector2(s[0],s[1]);yaw=s[2];Distance=d;turn=s[4];Sink=s[5];SitPitch=s[6];
            Lure=s[7]>0?new Vector3(s[8],0,s[9]):(Vector3?)null;PaceTarget=s[10];SpeedScale=s[11];
        }

        static Vector2 Dir(float yawDeg) => new Vector2(Mathf.Sin(yawDeg*Mathf.Deg2Rad),Mathf.Cos(yawDeg*Mathf.Deg2Rad));
        // Exact arc of s metres from (p, yaw) turning `rate` degrees per metre.
        static Vector2 Arc(Vector2 p,float yawDeg,float rate,float s)
        {
            if(Mathf.Abs(rate)<1e-4f) return p+Dir(yawDeg)*s;
            float k=rate*Mathf.Deg2Rad,t0=yawDeg*Mathf.Deg2Rad,t1=t0+k*s;
            return p+new Vector2((Mathf.Cos(t0)-Mathf.Cos(t1))/k,(Mathf.Sin(t1)-Mathf.Sin(t0))/k);
        }
        void Pose(float d,out Vector2 p,out float y)
        {
            if(d>=Distance||track.Count==0)
            {
                float s=d-Distance;
                if(s>=0){p=Arc(pos,yaw,turn,s);y=yaw+turn*s;}
                else {p=pos+Dir(yaw)*s;y=yaw;}
                return;
            }
            if(d<=track[0].d){var a=track[0];p=a.p+Dir(a.yaw)*(d-a.d);y=a.yaw;return;}
            // Binary search for the walked samples around d (the current state closes the list).
            int lo=0,hi=track.Count-1;
            if(d>=track[hi].d)
            {
                var a=track[hi];float k=Mathf.InverseLerp(a.d,Distance,d);
                p=Vector2.Lerp(a.p,pos,k);y=Mathf.LerpAngle(a.yaw,yaw,k);return;
            }
            while(hi-lo>1){int mid=(lo+hi)>>1;if(track[mid].d<=d)lo=mid;else hi=mid;}
            var s0=track[lo];var s1=track[hi];float t=Mathf.InverseLerp(s0.d,s1.d,d);
            p=Vector2.Lerp(s0.p,s1.p,t);y=Mathf.LerpAngle(s0.yaw,s1.yaw,t);
        }

        // Pure pursuit: the arc through his feet that reaches the target point.
        float PursuitTurn(Vector2 target)
        {
            var v=target-pos;float ld=v.magnitude;
            if(ld<.5f) return 0;
            float max=Lure.HasValue?LureTurn:MaxTurn;
            float alpha=Mathf.DeltaAngle(yaw,Mathf.Atan2(v.x,v.y)*Mathf.Rad2Deg);
            // Well off to the side or behind him: swing round as tightly as he can.
            // (Pure pursuit alone barely turns for a target straight behind.)
            if(Mathf.Abs(alpha)>25) return Mathf.Sign(alpha)*max;
            return Mathf.Clamp(2*Mathf.Sin(alpha*Mathf.Deg2Rad)/ld*Mathf.Rad2Deg,-max,max);
        }
        Vector2 LoopTarget()
        {
            var c3=LoopCentre;var c=new Vector2(c3.x,c3.z);
            var r=pos-c;if(r.sqrMagnitude<.01f) r=Vector2.left;
            r=r.normalized*Radius;
            float a=12f/Radius;
            // Clockwise seen from above, the way he has always walked it.
            return c+new Vector2(r.x*Mathf.Cos(a)+r.y*Mathf.Sin(a),-r.x*Mathf.Sin(a)+r.y*Mathf.Cos(a));
        }
        void Advance(float ds)
        {
            if(ds<=0) return;
            var target=Lure.HasValue?new Vector2(Lure.Value.x,Lure.Value.z):LoopTarget();
            float want=PursuitTurn(target);
            // He leans into a new heading rather than snapping to it.
            turn=Mathf.MoveTowards(turn,want,ds*(Lure.HasValue?.8f:.35f));
            if(track.Count==0||Distance-track[track.Count-1].d>=.5f) track.Add(new Sample{d=Distance,p=pos,yaw=yaw});
            // Keep about 60 m of walked track: plenty for the trailing feet.
            int drop=0;while(drop<track.Count-2&&Distance-track[drop+1].d>60) drop++;
            if(drop>0) track.RemoveRange(0,drop);
            pos=Arc(pos,yaw,turn,ds);yaw+=turn*ds;Distance+=ds;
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
            restYaw = restRotation.eulerAngles.y;
            pos=new Vector2(origin.x,origin.z);yaw=restYaw;turn=LoopTurn;
            motion=GetComponent<MossbackMotion>();
        }
        void Start()
        {
            // The outer feet and swinging head sweep a wider arc than the spine.
            var center=LoopCentre;
            foreach(var prop in FindObjectsByType<PropCollisionPolicy>(FindObjectsSortMode.None))
            {
                if (!prop.transform.parent || prop.transform.parent.name!="Forest clearing") continue;
                if (!prop.name.Contains("tree") && !prop.name.Contains("rock")) continue;
                var radial=Vector3.ProjectOnPlane(prop.transform.position-center,Vector3.up);
                if(radial.magnitude>89 || radial.magnitude<12) continue;
                prop.gameObject.SetActive(false);
            }
        }
        // Ground under a point, including the lake basin.
        public static float GroundAt(Vector3 p)
        {
            var terrain=Terrain.activeTerrain;
            return terrain ? terrain.SampleHeight(p)+terrain.transform.position.y : -5.5f;
        }
        void Update()
        {
            clock += Time.deltaTime;
            reactionPulse=Mathf.Max(0,reactionPulse-Time.deltaTime);
            float warning=Expedition.Instance ? Expedition.Instance.WarningRemaining : 0;
            var game=Expedition.Instance;
            bool walking=game && game.IsPlaying && warning<=0 && reactionPulse<=0 && (!motion || motion.reactionWeight<.01f);
            float pace=PaceTarget<0?1:PaceTarget;
            Pace=Mathf.MoveTowards(Pace,walking?pace:0,Time.deltaTime*.65f);
            Advance(Time.deltaTime*Pace*SpeedScale*Stride/4f);
            float gait=Distance/Stride*Mathf.PI*2;
            float breath=Mathf.Sin(clock*Mathf.PI*2/Mathf.Max(2,breathSeconds));
            float warningBlend=warning>0 ? Mathf.Clamp01((4-warning)/2) : 0;
            float shake=motion?0:Mathf.Sin(clock*18)*reactionPulse*1.3f;
            float roll=Mathf.Sin(clock*.48f)*weightShiftDegrees+Mathf.Sin(clock*9)*warningBlend*.18f+shake;
            float pitch=Mathf.Sin(clock*.31f)*.12f-warningBlend*.22f+shake*.3f-SitPitch;
            var scale=Vector3.Scale(restScale,new Vector3(1+breath*breathAmount*.35f,1+breath*breathAmount,1+breath*breathAmount*.2f));
            var rotation=Heading(Distance)*Quaternion.Euler(pitch,Mathf.Sin(clock*.19f)*.45f,roll);
            if(motion) rotation*=Quaternion.AngleAxis(motion.bodyRoll,new Vector3(.38f,0,.92f));
            // Pivot breathing and weight shifts at ground level, not at the torso centre.
            var footPivot=new Vector3(0,-5.5f,0);
            var groundPivot=RoutePoint(Distance,footPivot);
            groundPivot.y=GroundAt(groundPivot)-Sink;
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
