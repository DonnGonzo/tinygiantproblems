"""Pose-correction of the original Mossback scan into a neutral, symmetric walking stance.
Pure numpy; imported by the Blender build script and usable from plain Python."""
import numpy as np
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def rotz(P,c,ang):
    c=np.asarray(c);d=P[:,:2]-c[:2];C,S=np.cos(ang),np.sin(ang)
    out=P.copy();out[:,0]=c[0]+C*d[:,0]-S*d[:,1];out[:,1]=c[1]+S*d[:,0]+C*d[:,1];return out
def rot_axis(P,c,axis,ang):
    # Rodrigues, per-vertex angle
    axis=np.asarray(axis,float);axis/=np.linalg.norm(axis);v=P-c
    ang=np.broadcast_to(ang,(len(P),))[:,None];C,S=np.cos(ang),np.sin(ang)
    return c+v*C+np.cross(axis,v)*S+axis*(v@axis)[:,None]*(1-C)
PARAMS=dict(body_yaw=-3.7,body_dx=-0.7,head_yaw=36.5,head_roll=-4.0,head_pivot=(-1.0,-8.0,8.0),head_y0=-6.5,head_y1=-10.5,
            tail_yaw=-24.0,tail_pivot=(0.0,9.5),tail_y0=10.0,tail_y1=15.5,head_dx=0.12)
FEET_SRC=None
def straighten(P,p=PARAMS,feet=None,report=None):
    P=P.copy()
    # 1. whole body: align symmetry plane with x=0
    P=rotz(P,(0,0),np.radians(p['body_yaw']));P[:,0]+=p['body_dx']
    # 2. head + bib: yaw and roll about the neck, faded over the neck
    y,z=P[:,1],P[:,2]
    w=ss(-p['head_y0'],-p['head_y1'],-y)*ss(-2.5,0.5,z)
    hp=np.array(p['head_pivot'],float)
    Q=rot_axis(P,hp,(0,0,1),w*np.radians(p['head_yaw']))
    Q=rot_axis(Q,hp,(0,-1,0),w*np.radians(p['head_roll']))
    if p.get('head_dx') is not None: Q[:,0]+=w*p['head_dx']
    P=Q
    # 3. tail
    w=ss(p['tail_y0'],p['tail_y1'],P[:,1])
    P=rot_axis(P,np.array([p['tail_pivot'][0],p['tail_pivot'][1],4.0]),(0,0,1),w*np.radians(p['tail_yaw']))
    # 4. feet: shear the lower legs onto a symmetric stance
    if feet is not None:
        F=np.array(feet,float)  # 4x2 current foot centres (after steps 1-3): FR, FL, HL, HR order free
        fore=F[F[:,1]<0];hind=F[F[:,1]>=0]
        tgt=[]
        for grp in (fore,hind):
            yy=grp[:,1].mean();xx=np.abs(grp[:,0]).mean()
            for f in grp: tgt.append((np.sign(f[0])*xx,yy))
        src=np.vstack([fore,hind]);tgt=np.array(tgt)
        for s,t in zip(src,tgt):
            r=np.hypot(P[:,0]-s[0],P[:,1]-s[1])
            w=(1-ss(3.6,5.2,r))*(1-ss(-3.8,-0.6,P[:,2]))
            P[:,:2]+=w[:,None]*(t-s)
        if report is not None: report['feet_src']=src;report['feet_tgt']=tgt
    return P
