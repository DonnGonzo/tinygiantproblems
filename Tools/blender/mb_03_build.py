"""Stage 3: decimate the straightened scan, build the 21-joint armature (names match
MossbackSkeleton in Unity), compute skin weights and a skinned contact proxy."""
import bpy, sys, math, numpy as np, bmesh
UV_ANGLE=84
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
from mb_straighten import ss
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=ROOT+"/tmp/mb_straight.blend")
sc=bpy.context.scene
src=bpy.data.objects['MossbackSource']
def dup(o,name):
    d=o.copy();d.data=o.data.copy();d.name=name;d.data.name=name;sc.collection.objects.link(d);return d
def activate(o):
    for x in bpy.context.selected_objects:x.select_set(False)
    o.select_set(True);bpy.context.view_layer.objects.active=o
def apply_mod(o,m):
    activate(o);bpy.ops.object.modifier_apply(modifier=m.name)
# --- render mesh -------------------------------------------------------------
body=dup(src,'Mossback')
activate(body);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0005);bpy.ops.object.mode_set(mode='OBJECT')
m=body.modifiers.new('dec','DECIMATE');m.ratio=110000/len(src.data.polygons);m.use_collapse_triangulate=True
apply_mod(body,m)
# UVs: the face gets ~2x texel density; head and body are projected separately so
# no island straddles the boundary before the head islands are scaled up.
import bmesh
activate(body);bpy.ops.object.mode_set(mode='EDIT')
bm=bmesh.from_edit_mesh(body.data)
def is_head(f):
    c=f.calc_center_median();return c.y<-9.0 and c.z>3.0
for f in bm.faces:f.select_set(is_head(f))
bmesh.update_edit_mesh(body.data)
bpy.ops.uv.smart_project(angle_limit=math.radians(UV_ANGLE),island_margin=0.0015,area_weight=0.0,scale_to_bounds=False)
bm=bmesh.from_edit_mesh(body.data)
for f in bm.faces:f.select_set(not is_head(f))
bmesh.update_edit_mesh(body.data)
bpy.ops.uv.smart_project(angle_limit=math.radians(UV_ANGLE),island_margin=0.0015,area_weight=0.0,scale_to_bounds=False)
bm=bmesh.from_edit_mesh(body.data)
for f in bm.faces:f.select_set(True)
bmesh.update_edit_mesh(body.data);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale()
bm=bmesh.from_edit_mesh(body.data);uvl=bm.loops.layers.uv.active
for f in bm.faces:
    k=2.0 if is_head(f) else 1.0
    for l in f.loops:l[uvl].uv*=k
for f in bm.faces:f.select_set(True)
bmesh.update_edit_mesh(body.data)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(margin=0.0015,rotate=True,scale=True)
bpy.ops.object.mode_set(mode='OBJECT')
print('BODY tris',len(body.data.polygons),'verts',len(body.data.vertices))
# --- watertight proxy for heat weights and collision --------------------------
proxy=dup(src,'WeightProxy');proxy.data.materials.clear()
m=proxy.modifiers.new('rm','REMESH');m.mode='VOXEL';m.voxel_size=0.22;m.adaptivity=0;apply_mod(proxy,m)
m=proxy.modifiers.new('sm','SMOOTH');m.factor=.5;m.iterations=4;apply_mod(proxy,m)
m=proxy.modifiers.new('dec','DECIMATE');m.ratio=min(1,60000/len(proxy.data.polygons));apply_mod(proxy,m)
contact=dup(proxy,'MossbackContact')
m=contact.modifiers.new('dec','DECIMATE');m.ratio=6000/len(contact.data.polygons);apply_mod(contact,m)
print('PROXY',len(proxy.data.polygons),'CONTACT',len(contact.data.polygons))
# --- armature -------------------------------------------------------------------
FOOT_Z=GROUND+0.27
FX,FY,HX,HY=4.65,-7.11,4.85,7.10
J=[('Spine',None,(0,0,4.0),(0,-4,4.0)),
   ('Neck','Spine',(0,-7.4,6.6),(0,-10.6,8.4)),
   ('Head','Neck',(0,-10.6,8.6),(0,-14.5,9.0)),
   ('Jaw','Head',(0,-11.4,6.9),(0,-15.6,6.3)),
   ('Ear L','Head',(4.3,-9.6,10.6),(6.3,-10.2,11.6)),
   ('Ear R','Head',(-4.3,-8.4,10.6),(-6.3,-8.6,11.6)),
   ('Tail base','Spine',(0,10.4,2.6),(0,14.2,4.2)),
   ('Tail middle','Tail base',(0,14.2,4.2),(0,17.0,6.4)),
   ('Tail tip','Tail middle',(0,17.0,6.4),(0,19.0,8.4))]
for side,label,x,y in [(1,'Fore L',FX,FY),(-1,'Fore R',FX,FY),(1,'Hind L',HX,HY),(-1,'Hind R',HX,HY)]:
    X=side*x
    ky=y+(0.4 if label.startswith('Fore') else -0.4)   # slight rest bend so IK has a clear knee direction
    J+=[(label+' hip','Spine',(X,y,1.0),(X,ky,-2.2)),(label+' knee',label+' hip',(X,ky,-2.2),(X,y,FOOT_Z)),(label+' foot',label+' knee',(X,y,FOOT_Z),(X,y-1.6,FOOT_Z))]
arm=bpy.data.armatures.new('MossbackRig');rig=bpy.data.objects.new('MossbackRig',arm);sc.collection.objects.link(rig)
arm.display_type='STICK';rig.show_in_front=True
activate(rig);bpy.ops.object.mode_set(mode='EDIT')
for n,p,h,t in J:
    b=arm.edit_bones.new(n);b.head=h;b.tail=t;b.roll=0
    if p:b.parent=arm.edit_bones[p];b.use_connect=False
bpy.ops.object.mode_set(mode='OBJECT')
names=[j[0] for j in J]
# --- skin weights: explicit anatomical fields + surface smoothing ------------
EYES=np.array([[2.5,-12.5,9.7],[-2.5,-12.5,9.7]])
EARS=np.array([[5.6,-10.0,11.2],[-5.6,-8.5,11.2]])
LEGS=[(FX,FY),(-FX,FY),(HX,HY),(-HX,HY)]
def fields(P):
    x,y,z=P[:,0],P[:,1],P[:,2];n=len(P);W=np.zeros((n,len(names)),np.float64)
    legsum=np.zeros(n)
    for k,(lx,ly) in enumerate(LEGS):
        r=np.hypot(x-lx,y-ly);leg=(1-ss(3.4,5.1,r))*(1-ss(-1.6,1.0,z))
        foot=1-ss(-4.7,-3.3,z);hip=ss(-3.0,-1.2,z);knee=np.clip(1-foot-hip,0,1)
        b=9+3*k;W[:,b]=leg*hip;W[:,b+1]=leg*knee;W[:,b+2]=leg*foot;legsum+=leg
    legsum=np.clip(legsum,0,1);free=1-legsum
    front=ss(5.8,8.8,-y)*free
    neck=front*(1-ss(8.6,11.2,-y));head=front-neck
    jaw=head*(1-ss(6.0,7.1,z))*ss(11.0,12.6,-y)*(1-ss(3.6,5.0,np.abs(x)))
    ears=[]
    for e in EARS:
        d=np.linalg.norm(P-e,axis=1);ears.append(head*(1-ss(1.4,2.6,d)))
    lock=np.zeros(n)
    for e in EYES:lock=np.maximum(lock,1-ss(1.3,2.2,np.linalg.norm(P-e,axis=1)))
    jaw*=1-lock
    for k in range(2):ears[k]*=1-lock
    W[:,3]=jaw;W[:,4]=ears[0];W[:,5]=ears[1];W[:,2]=np.clip(head-jaw-ears[0]-ears[1],0,1);W[:,1]=neck
    tail=ss(9.0,11.8,y)*free
    t0=tail*(1-ss(12.8,15.6,y));t2=tail*ss(15.8,18.2,y);t1=np.clip(tail-t0-t2,0,1)
    W[:,6]=t0;W[:,7]=t1;W[:,8]=t2
    W[:,0]=np.clip(1-W[:,1:].sum(1),0,1)
    return W
def adjacency(o):
    E=np.zeros(len(o.data.edges)*2,np.int64);o.data.edges.foreach_get('vertices',E);return E.reshape(-1,2)
def smooth(W,E,n,iters,keep=None):
    deg=np.bincount(E.ravel(),minlength=n).astype(np.float64)[:,None]+1e-9
    for _ in range(iters):
        A=np.zeros_like(W);np.add.at(A,E[:,0],W[E[:,1]]);np.add.at(A,E[:,1],W[E[:,0]])
        Wn=.5*W+.5*A/deg
        Wn[deg[:,0]<.5]=W[deg[:,0]<.5]
        if keep is not None:Wn[keep]=W[keep]
        W=Wn
    return W
def limit4(W):
    idx=np.argsort(-W,1)[:,4:];np.put_along_axis(W,idx,0,1);return W/W.sum(1,keepdims=True)
def skin(o,iters):
    P=verts(o);W=fields(P)
    lock=np.zeros(len(P),bool)
    for e in EYES:lock|=np.linalg.norm(P-e,axis=1)<1.3
    W=smooth(W,adjacency(o),len(P),iters,keep=lock)
    # coincident vertices (UV seams) must share weights or the skin tears
    key=np.round(P/1e-4).astype(np.int64);_,inv=np.unique(key,axis=0,return_inverse=True);inv=inv.ravel()
    S=np.zeros((inv.max()+1,W.shape[1]));np.add.at(S,inv,W);cnt=np.bincount(inv)[:,None];W=(S/cnt)[inv]
    W=limit4(np.clip(W,0,None))
    o.vertex_groups.clear()
    for j,n in enumerate(names):
        g=o.vertex_groups.new(name=n)
        nz=np.nonzero(W[:,j]>1e-4)[0]
        for i in nz:g.add([int(i)],float(W[i,j]),'REPLACE')
    o.parent=rig;md=o.modifiers.new('Armature','ARMATURE');md.object=rig
    return W
Wb=skin(body,6);Wc=skin(contact,3)
bpy.data.objects.remove(proxy)
print('weights ok',Wb.shape,Wc.shape)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+"/tmp/mb_built.blend")
