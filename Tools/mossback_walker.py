"""Blender 5: generate the original Mossback walker and Unity mesh streams."""
import bpy, math, random, struct
from math import sin,cos,pi
from mathutils import Vector, Euler
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'Assets/_TinyGiantProblems/Resources/GuildArt'
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(827)
palette=['526634','70853e','93aa4d','354d32','90623e','d6ab70','503c31','211c20','ffefbc','ba7554','b7c85d','493a32']
joints=[(0,4,0),(0,5,10),(0,5.7,14),(0,4.4,16),(-3,7,15),(3,7,15),(0,3,-11),(0,2,-15),(0,3,-18)]
parents=[-1,0,1,2,2,2,0,6,7]
names=['Spine','Neck','Head','Jaw','Ear.L','Ear.R','Tail','Tail.1','Tail.2']
for z in (8,-7):
 for x in (-4.25,4.25):
  n=len(joints);joints.extend([(x,1,z),(x,-1.8,z),(x,-5.23,z)])
  names.extend([str(n)+k for k in ['Hip','Knee','Foot']]);parents.extend([0,n,n+1])
def xyz(p):return (p[0],-p[2],p[1])
def build(proxy):
 verts=[];faces=[];slots=[];bones=[]
 def shape(b,c,p,r,rot=(0,0,0),kind='',solid=False):
  if proxy and not solid:return
  N,H=((40,24) if proxy and b==0 else (16,10) if proxy else (40,24)) if solid else ((12,8) if kind=='lock' else (22,14))
  base=len(verts);mat=Euler(rot).to_matrix()
  for j in range(H+1):
   a=pi*j/H;v=cos(a)
   for i in range(N if 0<j<H else 1):
    u=i*2*pi/N
    x=sin(a)*cos(u);y=v;z=sin(a)*sin(u)
    if kind=='lock':
     x*=1+.72*v;z=z*(1+.35*v)+.12*v*v
    if kind=='body':
     x*=1+.055*sin(z*7);y=math.copysign(abs(y)**.70,y)
    if kind=='sole':y=max(-.7,y)
    q=mat@Vector((x*r[0],y*r[1],z*r[2]))+Vector(p)
    if proxy and b==0:
     q.x+=x*.64
     q.y+=max(0,y)*(.025+.54*min(1,max(0,(abs(q.x)-1.25)/1.55)))
    if not proxy and b==0 and kind=='lock':
     point=Vector(xyz(q))
     near,normal,_,dist=envelope.find_nearest(point)
     if (point-near).dot(normal)>.035:
      point=near+normal*(.035+.025*math.tanh(dist))
     verts.append(tuple(point))
    else:verts.append(xyz(q))
    bones.append(b)
  for j in range(H):
   for i in range(N):
    def at(k,h):return base if k==0 else base+1+(k-1)*N+(h%N if k<H else 0)
    f=list(dict.fromkeys([at(j,i),at(j,i+1),at(j+1,i+1),at(j+1,i)]))
    faces.append(f);slots.append(c)
 shape(0,0,(0,3.85,0),(8.3,6.55,15),kind='body',solid=True)
 shape(0,0,(0,4.5,7),(7.3,6.1,8.1),solid=True)
 shape(1,3,(0,5.1,12),(5.7,4.55,5),solid=True)
 shape(2,4,(0,5.85,15.65),(5.05,4.08,4.25),solid=True)
 shape(3,4,(0,3.48,18.24),(3.33,1.19,2.1),solid=True)
 shape(2,6,(0,4.05,18.9),(3.29,.39,1.99))
 shape(2,5,(0,4.99,18.92),(3.76,1.64,2.33),solid=True)
 for s in (-1,1):
  shape(2,6,(s*1.48,5.56,20.91),(.64,.42,.24),(0,s*.24,s*.26))
  shape(2,7,(s*1.48,5.58,21.04),(.42,.26,.16),(0,s*.24,s*.26))
  for j in range(3):shape(2,4,(s*(2.05+.27*j),4.97+.19*(j%2),20.84-.16*j),(.086,.086,.08))
  shape(2,6,(s*2.52,7.05,18.69),(1.06,1.08,.64))
  shape(2,8,(s*2.52,7.05,18.82),(.83,.83,.50))
  shape(2,7,(s*2.43,7.03,19.12),(.65,.69,.37))
  shape(2,8,(s*2.43-.22,7.33,19.43),(.145,.16,.085))
  shape(2,3,(s*2.69,8.12,18.32),(1.19,.32,.49),(0,s*.28,-s*.15))
  ear=4 if s<0 else 5
  shape(ear,0,(s*5.29,7.26,15.3),(2.39,1.09,.96),(0,s*.12,s*.27),solid=True)
  shape(ear,9,(s*5.55,7.31,15.96),(1.66,.63,.35),(0,s*.12,s*.27))
  for k in range(9):
   shape(2,[0,1,3][k%3],(s*(4.02+.25*sin(k)),7.7-k*.44,16.6+.69*sin(k*.58)),(.94,1.4,.61),(.3,s*.4,s*.48),'lock')
 for k in range(13):
  x=(k-6)*.64
  shape(2,[0,1,2][k%3],(x,9.25-.061*x*x,17.33+.46*cos(k)),(1.03,1.67,.68),(-.72,0,x*.14),'lock')
 for s in (-1,1):
  for row in range(6):
   for i in range(25):
    z=-12+i*.98+rng.uniform(-.38,.38)
    a=.52+row*.245+rng.uniform(-.09,.09)
    d=math.sqrt(1-(z/15)**2)
    x=s*8.3*d*sin(a)*(1+.055*sin(z/15*7))
    y=3.85+6.55*max(.001,d*cos(a))**.7 if a<pi/2 else 3.85-6.55*abs(d*cos(a))**.7
    shape(0,rng.choice([0,1,2,10] if row<2 else [0,1,3]),(x,y,z),(1.04,1.68+rng.random()*.58,.49),(a-1.57,s*1.32,s*rng.uniform(-.12,.12)),'lock')
 for s in (-1,1):
  for k in range(19):
   a=.24+k*.128
   shape(1,[0,1,2,3][k%4],(s*5.18*sin(a),5.2+4.34*cos(a),12.9+rng.uniform(-.4,.4)),(1.14,1.78,.73),(a-1.57,s*1.24,0),'lock')
 for k in range(4):
  b=9+k*3;x,_,z=joints[b]
  shape(b,3,(x,.38,z),(2.42,3.44,2.66),solid=True)
  shape(b+1,4,(x,-2.85,z),(1.83,2.36,2.04),solid=True)
  shape(b+2,11,(x,-4.45,z+.34),(2.08,1.5,2.35),kind='sole',solid=True)
  for j in [-1,0,1]:shape(b+2,5,(x+j*1.08,-4.94,z+2.26-.29*abs(j)),(.58,.7,.55),kind='sole')
  for j in range(12):
   u=j*2*pi/12
   shape(b,[0,3,1][j%3],(x+2.04*cos(u),-.58,z+2.28*sin(u)),(.77,1.47,.75),(.15,0,.1*cos(u)),'lock')
 for k in range(3):shape(6+k,3,(0,2.4+k*.25,-12.8-2.83*k),(1.22-k*.18,1.23-k*.17,2.66),solid=True)
 for i in range(9):shape(8,i%3,(1.08*cos(i*.7),3.33+sin(i*.7),-19.3),(.84,1.94,.77),(1.12,0,.2*cos(i)),'lock')
 mesh=bpy.data.meshes.new('Contact' if proxy else 'Mossback')
 mesh.from_pydata(verts,[],faces);mesh.update()
 for m in materials:mesh.materials.append(m)
 for f,c in zip(mesh.polygons,slots):f.material_index=c;f.use_smooth=True
 mesh.calc_loop_triangles()
 obj=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(obj)
 for j,name in enumerate(names):obj.vertex_groups.new(name=name).add([i for i,b in enumerate(bones) if b==j],1,'REPLACE')
 obj.hide_render=proxy;obj.hide_set(proxy)
 with open(out/(mesh.name+'.bytes'),'wb') as f:
  f.write(struct.pack('<ii',len(verts),len(mesh.loop_triangles)))
  for v,b in zip(mesh.vertices,bones):
   p=v.co;n=v.normal
   f.write(struct.pack('<6fi',p.x,p.z,-p.y,n.x,n.z,-n.y,b))
  for tri in mesh.loop_triangles:f.write(struct.pack('<4i',tri.material_index,*tri.vertices))
 return obj
materials=[]
for h in palette:
 m=bpy.data.materials.new(h);m.diffuse_color=tuple((int(h[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,);materials.append(m)
from mathutils.bvhtree import BVHTree
collision=build(True)
envelope=BVHTree.FromPolygons([v.co for v in collision.data.vertices],[f.vertices[:] for f in collision.data.polygons if f.material_index==0])
objs=[build(False),collision]
arm=bpy.data.armatures.new('Walker');rig=bpy.data.objects.new('Walker',arm);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for i,p in enumerate(joints):
 b=arm.edit_bones.new(names[i]);b.head=xyz(p);b.tail=b.head+Vector((0,0,.8))
 if i:b.parent=arm.edit_bones[names[parents[i]]]
bpy.ops.object.mode_set(mode='OBJECT')
for o in objs:o.modifiers.new('Walker','ARMATURE').object=rig
scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=96;scene.render.fps=24
for frame in range(1,98):
 u=(frame-1)/96
 rig.location.y=-u*5.6;rig.keyframe_insert('location',frame=frame)
 for k,offset in enumerate([.75,.25,0,.5]):
  a=(u+offset)%1;t=min(1,a/.34);lift=sin(pi*t)**2
  step=5.6*(t*t*(3-2*t)-a-.33)
  for n in range(3):
   b=rig.pose.bones[names[9+3*k+n]]
   b.location=arm.bones[b.name].matrix_local.to_3x3().inverted()@Vector((0,-step*[.13,.38,.49][n],lift*[.06,.32,.42][n]))
   b.keyframe_insert('location',frame=frame)
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'SourceAssets/MossbackWalker.blend'))
