using UnityEngine;

namespace TinyGiantProblems
{
    [DefaultExecutionOrder(10)]
    public sealed class MossbackSkeleton : MonoBehaviour
    {
        public CreatureFrame creature;
        public Transform[] joints;
        public SkinnedMeshRenderer body, physicsSkin;
        public MeshCollider bodyCollider;
        public Mesh collisionRestMesh;
        public Vector3[] restPositions;
        public float animationSpeed=1;
        [Range(0,1)] public float motionAmount=1;
        Mesh collisionPose;
        float nextCollision;
        MossbackMotion motion;
        Mesh meadow;
        float thanksAt = -10, attention = 1, lastClock;
        int previousJobs;
        MossbackWalker walker;
        void Awake()
        {
            walker = gameObject.AddComponent<MossbackWalker>();
            if (walker.Install(this)) gameObject.AddComponent<MossbackFurSim>();
        }
        void Start()
        {
            var game = Expedition.Instance;
            if (!game) return;
            Physics.SyncTransforms();
            MossbackSurface.Stand(creature.transform, game.player.checkpoint, new Vector2(0,-6.5f), .12f);
            foreach (var job in game.jobs) { MossbackSurface.Drop(creature.transform,job.transform,.08f); SkinPin.PinBelow(job.transform,this); }
            MossbackSurface.Drop(creature.transform,game.extraction,.08f);
            SkinPin.PinBelow(game.extraction,this);
            SkinPin.PinBelow(game.player.checkpoint,this);
        }
        void OnDestroy() { if (meadow) Destroy(meadow); }
        public float AnimationTime => creature.clock*animationSpeed;
        // A big happy smile, as after finished care (used when silly junk is pulled out).
        public void Delight() { if (creature) thanksAt = creature.clock; }

        void OnEnable()
        {
            collisionPose=new Mesh {name="Mossback animated collision"};
            collisionPose.MarkDynamic();
            nextCollision=0;
            if(creature) motion=creature.GetComponent<MossbackMotion>();
        }
        void OnDisable()
        {
            if(bodyCollider) bodyCollider.sharedMesh=collisionRestMesh;
            if(collisionPose) Destroy(collisionPose);
        }
        void Update()
        {
            var game = Expedition.Instance;
            int jobs = game ? game.Completed : 0;
            if (creature.clock < lastClock || jobs < previousJobs) thanksAt = -10;
            else if (jobs > previousJobs) thanksAt = creature.clock;
            previousJobs = jobs;
            lastClock = creature.clock;
            bool reacting = (game && game.WarningRemaining > 0) || (motion && motion.reactionWeight > .01f);
            // Let the warning finish before acknowledging care completed during it.
            if (reacting && creature.clock - thanksAt < 4.6f) thanksAt = creature.clock;
            attention = Mathf.MoveTowards(attention, reacting ? 0 : 1, Time.deltaTime * (reacting ? 4 : 1));
            Pose(AnimationTime);
            if(Time.unscaledTime>=nextCollision)
            {
                RefreshCollision();
                nextCollision=Time.unscaledTime+(motion && motion.reactionWeight>.1f?0:.05f);
            }
            Physics.SyncTransforms();
        }
        public void RefreshCollision()
        {
            if(!collisionPose) collisionPose=new Mesh {name="Mossback animated collision"};
            // Include scale compensation for the creature's existing 3x parent.
            physicsSkin.BakeMesh(collisionPose,true);
            bodyCollider.sharedMesh=null;
            bodyCollider.sharedMesh=collisionPose;
        }
        public void Pose(float t)
        {
            if(joints==null || joints.Length<21) return;
            ResetPose();
            float a=motionAmount;
            float alert=creature.reactionPulse;
            if(!motion && creature) motion=creature.GetComponent<MossbackMotion>();
            // Slow attentive look, small nods and closed-mouth chewing.
            joints[1].localRotation=Quaternion.Euler(Mathf.Sin(t*.43f)*1.2f*a,Mathf.Sin(t*.26f)*2.4f*a,0);
            joints[2].localRotation=Quaternion.Euler(Mathf.Sin(t*.57f+.5f)*1.8f*a,Mathf.Sin(t*.31f+1)*3.5f*a,Mathf.Sin(t*.39f)*.7f*a);
            var jawAxis=Vector3.right;
            float chewing=(.5f+.5f*Mathf.Sin(t*2.5f))*(.4f+.6f*Mathf.Pow(.5f+.5f*Mathf.Sin(t*.23f),2));
            joints[3].localRotation=Quaternion.AngleAxis(chewing*2.2f*a,jawAxis);
            joints[4].localRotation=Quaternion.Euler(0,0,(Mathf.Sin(t*.9f)*2+EarFlick(t,0)*12+alert*4)*a);
            joints[5].localRotation=Quaternion.Euler(0,0,-(Mathf.Sin(t*.85f+1)*2+EarFlick(t,4)*12+alert*4)*a);
            joints[6].localRotation=Quaternion.Euler(Mathf.Sin(t*.45f)*3*a,Mathf.Sin(t*.6f)*5*a,0);
            joints[7].localRotation=Quaternion.Euler(0,Mathf.Sin(t*.6f-.6f)*7*a,Mathf.Sin(t*.5f)*2*a);
            joints[8].localRotation=Quaternion.Euler(0,Mathf.Sin(t*.6f-1.1f)*9*a,0);
            if(motion)
            {
                joints[1].localRotation=Quaternion.AngleAxis(motion.neckYaw*a,Vector3.up)*Quaternion.AngleAxis(motion.neckNod*a,jawAxis);
                joints[2].localRotation=Quaternion.AngleAxis(motion.headYaw*a,Vector3.up)*Quaternion.AngleAxis(motion.headNod*a,jawAxis)*Quaternion.AngleAxis(motion.headRoll*a,Vector3.forward);
                // jawOpen idles around 1-4 and reaches 7-8 in the sneeze; the real mouth opens wider.
                float j=motion.jawOpen;
                joints[3].localRotation=Quaternion.AngleAxis((j<4?Mathf.Max(0,j-3)*1.2f:1.2f+(j-4)*4.5f)*a,jawAxis);
                joints[4].localRotation*=Quaternion.Euler(0,0,motion.earFlap*a);
                joints[5].localRotation*=Quaternion.Euler(0,0,-motion.earFlap*a);
                joints[6].localRotation*=Quaternion.Euler(0,motion.tailWhip*.25f*a,0);
                joints[7].localRotation*=Quaternion.Euler(0,motion.tailWhip*.55f*a,0);
                joints[8].localRotation*=Quaternion.Euler(0,motion.tailWhip*a,0);
            }
            if (Application.isPlaying) Expressions(t, a * attention);
            float beat=creature.Distance/CreatureFrame.Stride*Mathf.PI*2;
            joints[1].localRotation*=Quaternion.Euler(2.6f*creature.Pace*Mathf.Sin(beat*2-.5f),0,0);
            joints[2].localRotation*=Quaternion.Euler(1.5f*creature.Pace*Mathf.Sin(beat*2-1),0,0);
            for(int leg=0;leg<4;leg++) PoseLeg(leg,t,a);
            if (Application.isPlaying) Face(t, a);
        }

        // ---- eyes, lids and mouth -------------------------------------------------------
        Vector2 gaze, gazeTarget;
        float nextSaccade, nextBlink = 2, blinkStart = -10, nextYawn = 40, yawnStart = -100;
        bool doubleBlink;
        void Face(float t, float a)
        {
            if (!walker || !walker.EyeL) return;
            var head = joints[2];
            float now = creature.clock;
            // Where to look: the technician when close and in front, otherwise wander.
            var game = Expedition.Instance;
            bool watching = false;
            if (game && game.player)
            {
                var target = game.player.transform.position + Vector3.up * 1.2f;
                var local = head.InverseTransformPoint(target);
                float dist = (target - head.position).magnitude / creature.transform.lossyScale.y;
                if (local.z > 2 && dist < 26)
                {
                    float yaw = Mathf.Atan2(local.x, local.z) * Mathf.Rad2Deg;
                    float pitch = -Mathf.Atan2(local.y - 1.5f, new Vector2(local.x, local.z).magnitude) * Mathf.Rad2Deg;
                    gazeTarget = new Vector2(Mathf.Clamp(yaw, -26, 26), Mathf.Clamp(pitch, -16, 18));
                    watching = true;
                }
            }
            if (!watching && now >= nextSaccade)
            {
                gazeTarget = new Vector2(Random.Range(-16f, 16f), Random.Range(-6f, 8f));
                nextSaccade = now + Random.Range(1.2f, 3.8f);
            }
            if (now < nextSaccade - 10) nextSaccade = now;   // clock was reset
            gaze = Vector2.MoveTowards(gaze, gazeTarget, Time.deltaTime * 160);
            // Blinks every few seconds, sometimes twice; the lids droop while resting.
            if (now < blinkStart) { blinkStart = -10; nextBlink = now + 2; }
            if (now >= nextBlink)
            {
                blinkStart = now;
                doubleBlink = Random.value < .2f;
                nextBlink = now + (doubleBlink ? .38f : Random.Range(2.6f, 6.5f));
            }
            float b = now - blinkStart;
            float blink = b < .07f ? b / .07f : b < .19f ? 1 - (b - .07f) / .12f : 0;
            // An occasional big yawn: mouth wide open, eyes squeezed, head up.
            if (now < yawnStart) { yawnStart = -100; nextYawn = now + 40; }
            if (now >= nextYawn && attention > .9f) { yawnStart = now; nextYawn = now + Random.Range(45f, 80f); }
            float y = now - yawnStart;
            float yawn = y < 0 || y > 3.4f ? 0 : Mathf.SmoothStep(0, 1, Mathf.Min(y / 1.1f, (3.4f - y) / .9f, 1));
            float happy = Envelope(creature.clock - thanksAt, 4.6f, .85f);
            float sneezeSquint = motion ? Mathf.Clamp01((motion.jawOpen - 4) / 3) : 0;
            float lid = Mathf.Max(blink, yawn * .85f, sneezeSquint * .8f, happy * .35f) * 58;
            float lidRest = 4 + 6 * (1 - attention);    // a little sleepy when distracted
            var right = Vector3.right;
            walker.LidL.localRotation = walker.LidR.localRotation = Quaternion.AngleAxis(Mathf.Max(lid, lidRest) * a, right);
            var look = Quaternion.AngleAxis(gaze.x * a * (1 - yawn), Vector3.up) * Quaternion.AngleAxis(gaze.y * a * (1 - yawn), right);
            walker.EyeL.localRotation = walker.EyeR.localRotation = look;
            // Mouth: yawns and a happy open smile on top of the chewing and reactions.
            float open = yawn * 30 + happy * (9 + 3 * Mathf.Sin(creature.clock * 7));
            joints[3].localRotation *= Quaternion.AngleAxis(open * a, right);
            joints[2].localRotation *= Quaternion.AngleAxis(-yawn * 9 * a, right);
            joints[1].localRotation *= Quaternion.AngleAxis(-yawn * 4 * a, right);
        }
        static float Envelope(float t, float duration, float ease)
        {
            return Mathf.SmoothStep(0,1,Mathf.Clamp01(Mathf.Min(t,duration-t)/ease));
        }
        void Expressions(float t, float strength)
        {
            float elapsed=creature.clock-thanksAt;
            float happy=Envelope(elapsed,4.6f,.85f);
            float sniffTime=Mathf.Repeat(t+32,37);
            float sniff=Envelope(sniffTime,5.4f,1.35f)*(1-happy);
            float rest=Envelope(Mathf.Repeat(t+36,59),9,3)*(1-happy)*(1-sniff);
            float nose=sniff*Mathf.Sin(sniffTime*5.4f);
            float nod=happy*Mathf.Sin(elapsed*3.8f);
            var pitch=Vector3.right;
            var roll=Vector3.forward;
            joints[1].localRotation*=Quaternion.AngleAxis(strength*(rest*5+sniff*3-happy*3),pitch);
            joints[2].localRotation*=Quaternion.AngleAxis(strength*(rest*8+sniff*5+nose*2.3f+nod*6-happy*4),pitch)
                *Quaternion.AngleAxis(strength*(sniff*6-rest*4+nod*2),roll);
            joints[3].localRotation*=Quaternion.AngleAxis(strength*(sniff+nose+happy*2),pitch);
            joints[4].localRotation*=Quaternion.Euler(0,0,strength*(sniff*9-rest*8+nod*6));
            joints[5].localRotation*=Quaternion.Euler(0,0,strength*(rest*8-sniff*4-happy*6*Mathf.Sin(elapsed*3.8f-.7f)));
            for(int j=0;j<3;j++)
                joints[6+j].localRotation*=Quaternion.Euler(0,strength*(5+3*j)*
                    (happy*Mathf.Sin(elapsed*5-j*.65f)+.45f*sniff*Mathf.Sin(t*2-j*.55f)),0);
        }
        public void ResetPose()
        {
            for(int i=0;i<joints.Length;i++) {joints[i].localPosition=restPositions[i];joints[i].localRotation=Quaternion.identity;}
        }
        static float EarFlick(float t,float offset)
        {
            float phase=Mathf.Repeat(t+offset,11);
            return phase<.65f ? Mathf.Sin(phase/.65f*Mathf.PI*2)*Mathf.Sin(phase/.65f*Mathf.PI) : 0;
        }
        void PoseLeg(int leg,float t,float amount)
        {
            int n=9+leg*3;var hip=joints[n];var knee=joints[n+1];var foot=joints[n+2];
            var hipPoint=transform.InverseTransformPoint(hip.position);
            var kneePoint=transform.InverseTransformPoint(knee.position);
            var footPoint=transform.InverseTransformPoint(foot.position);
            float upper=Vector3.Distance(hipPoint,kneePoint),lower=Vector3.Distance(kneePoint,footPoint);
            // A lateral sequence walk. During stance the target stays at a
            // fixed point on the route, including through a turn.
            float stride=CreatureFrame.Stride;
            float offset=leg==0?.75f:leg==1?.25f:leg==2?0:.5f;
            float phase=Mathf.Repeat(creature.Distance/stride+offset,1);
            float swing=Mathf.Clamp01(phase/.34f);
            float lift=Mathf.Pow(Mathf.Sin(Mathf.PI*swing),2)*creature.Pace;
            float planted=creature.Distance+stride*(Mathf.SmoothStep(0,1,swing)-phase-.33f);
            Vector3 world=transform.TransformPoint(footPoint);
            if(Application.isPlaying)
            {
                var local=creature.transform.InverseTransformPoint(world);
                world=creature.RoutePoint(planted,local);
            }
            var terrain=Terrain.activeTerrain;
            float ground=terrain ? terrain.SampleHeight(world)+terrain.transform.position.y : -5.5f;
            float sole=walker ? walker.SoleHeight[leg] : .27f;
            world.y=ground+(sole+lift*.9f*amount)*creature.transform.lossyScale.y;
            var target=transform.InverseTransformPoint(world);
            var delta=target-hipPoint;float distance=delta.magnitude;
            // Small extension accommodates the uneven stance in the supplied mesh.
            float extension=Mathf.Max(1,distance/(upper+lower-.02f));upper*=extension;lower*=extension;
            var direction=delta.normalized;
            var bend=Vector3.ProjectOnPlane(leg<2?Vector3.back:Vector3.forward,direction).normalized;
            float along=(upper*upper-lower*lower+distance*distance)/(2*Mathf.Max(.001f,distance));
            float height=Mathf.Sqrt(Mathf.Max(0,upper*upper-along*along));
            var solvedKnee=hipPoint+direction*along+bend*height;
            hip.rotation=transform.rotation*Quaternion.FromToRotation(Vector3.down,solvedKnee-hipPoint);
            knee.position=transform.TransformPoint(solvedKnee);
            knee.rotation=transform.rotation*Quaternion.FromToRotation(Vector3.down,target-solvedKnee);
            foot.position=transform.TransformPoint(target);
            foot.rotation=Application.isPlaying?creature.Heading(planted):Quaternion.identity;
        }
    }
}
