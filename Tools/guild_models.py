"""Run with Blender -b -t 4 -P Tools/guild_models.py. Coordinates below are Unity metres."""
import bpy, math, struct
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
root=Path(__file__).resolve().parents[1]
out=root/'Assets/_TinyGiantProblems/Resources/GuildArt'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
colors=['125963','186776','602343','e69c26','ce821b','b66a20','e5af57','221e27','266c69','35857b','215856','643b26','ffbe54','507b39','de6850']
mats=[]
for i,h in enumerate(colors):
 m=bpy.data.materials.new(str(i)+'_'+h)
 m.diffuse_color=[(int(h[j:j+2],16)/255)**2.2 for j in (0,2,4)]+[1]
 mats.append(m)
def V(p):return Vector((p[0],-p[2],p[1]))
def finish(o,c,b):
 o.data.materials.append(mats[c])
 o['joint']=b
 o.name=group+'_'+str(b)
 objects.append(o)
 return o
def oval(c,b,p,r):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=V(p))
 o=bpy.context.object
 o.scale=r[0],r[2],r[1]
 for f in o.data.polygons:f.use_smooth=True
 return finish(o,c,b)
def box(c,b,p,r,d=.012):
 bpy.ops.mesh.primitive_cube_add(size=1,location=V(p))
 o=bpy.context.object
 o.dimensions=r[0],r[2],r[1]
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 mod=o.modifiers.new('Soft edges','BEVEL');mod.width=d;mod.segments=3
 bpy.ops.object.modifier_apply(modifier=mod.name)
 return finish(o,c,b)
def tube(c,b,rows):
 # x,height,depth,radius,depth radius, tilt in frontal plane
 verts=[];faces=[];n=28
 for k,(x,y,z,r,t,a) in enumerate(rows):
  for j in range(n):
   u=2*pi*j/n
   verts.append(V((x+r*cos(u)*cos(a),y-r*cos(u)*sin(a),z+t*sin(u))))
   i=k*n+j;l=k*n+(j+1)%n
   if k:faces.append((i-n,i,l,l-n))
 faces.extend([tuple(range(n)),tuple(reversed(range(len(verts)-n,len(verts))))])
 mesh=bpy.data.meshes.new(group);mesh.from_pydata(verts,[],faces);mesh.update()
 for f in mesh.polygons:f.use_smooth=len(f.vertices)==4
 o=bpy.data.objects.new(group,mesh);bpy.context.collection.objects.link(o)
 return finish(o,c,b)
def export(offset):
 bpy.context.view_layer.update()
 with open(out/(group+'.bytes'),'wb') as f:
  f.write(struct.pack('<i',len(objects)))
  for o in objects:
   m=o.data;m.calc_loop_triangles();mat=o.matrix_world;norm=mat.to_3x3().inverted().transposed()
   f.write(struct.pack('<4i',mats.index(m.materials[0])-offset,o['joint'],len(m.vertices),len(m.loop_triangles)))
   for v in m.vertices:
    p=mat@v.co;n=(norm@v.normal).normalized()
    f.write(struct.pack('<6f',p.x,p.z,-p.y,n.x,n.z,-n.y))
   for tri in m.loop_triangles:f.write(struct.pack('<3i',*tri.vertices))
 for o in objects:o.location.x+=offsetX
 objects.clear()
group='Pip';objects=[];offsetX=0
oval(2,0,(0,.295,0),(.163,.077,.119))
tube(1,1,[(0,y,0,r,t,0) for y,r,t in [(.332,.147,.115),(.37,.171,.134),(.41,.175,.138),(.5,.163,.12),(.56,.176,.115),(.592,.125,.102),(.612,.084,.08)]])
oval(1,2,(0,.591,0),(.19,.047,.15))
oval(0,3,(0,.713,0),(.193,.149,.166))
tube(0,3,[(0,.674,0,.199,.165,0),(0,.71,0,.206,.173,0),(0,.785,0,.201,.17,0),(.008,.85,-.008,.186,.152,.09),(.032,.905,-.018,.143,.125,.29),(.085,.943,-.03,.081,.091,.72),(.157,.936,-.043,.061,.065,1.88),(.221,.882,-.05,.046,.048,2.45),(.244,.815,-.052,.024,.029,2.94),(.245,.79,-.052,.006,.007,3.1)])
oval(6,4,(.245,.792,-.052),(.022,.022,.022))
oval(0,3,(0,.698,0),(.214,.055,.182))
box(6,3,(0,.745,.18),(.09,.017,.023))
for x,r in [(-.079,.063),(.079,.081)]:
 oval(6,3,(x,.747,.16),(r,r,.043))
 oval(7,3,(x,.747,.177),(r*.83,r*.83,.039))
 oval(6,3,(x-.019,.77,.212),(.007,.008,.009))
for y in [.447,.505,.558]:oval(6,2,(0,y,.135-(y-.447)*.19),(.015,.015,.009))
tube(5,0,[(0,y,0,.18,.144,0) for y in [.351,.398]])
box(6,0,(0,.375,.147),(.083,.063,.021))
box(5,0,(0,.375,.16),(.054,.037,.01))
box(5,0,(-.135,.352,.104),(.085,.098,.066),.018)
box(5,0,(-.135,.377,.134),(.09,.046,.022))
oval(6,0,(-.135,.366,.147),(.009,.009,.005))
for s in [-1,1]:
 a=5 if s<0 else 8;l=11 if s<0 else 14
 oval(1,a,(s*.189,.531,0),(.069,.099,.077)).rotation_euler.y=-s*.41
 oval(1,a+1,(s*.235,.464,.01),(.068,.082,.074))
 oval(1,a+1,(s*.246,.435,.014),(.081,.036,.082)).rotation_euler.y=-s*.3
 oval(3,a+2,(s*.259,.41,.022),(.069,.032,.067))
 oval(3,a+2,(s*.269,.36,.03),(.063,.076,.056))
 oval(3,a+2,(s*.222,.36,.071),(.028,.044,.029)).rotation_euler.y=s*.38
 oval(2,l,(s*.11,.237,0),(.109,.126,.119))
 oval(2,l+1,(s*.126,.163,.005),(.092,.071,.098))
 oval(4,l+1,(s*.138,.108,.008),(.087,.073,.084))
 oval(4,l+1,(s*.133,.139,.006),(.098,.033,.099))
 oval(4,l+2,(s*.14,.062,.05),(.098,.061,.132))
 box(4,l+2,(s*.14,.021,.048),(.19,.042,.253),.02)
export(0)
group='Shingle';offsetX=2
for j in range(8):
 box([0,1,0,2,1,0,0,1][j]+8,0,((j-3.5)*.36,0,0),(.355,.085,.81),.04)
export(8)
group='Lantern';offsetX=5
oval(12,0,(0,0,0),(.135,.192,.135))
for s in [-1,1]:
 oval(11,0,(0,s*.165,0),(.16,.045,.16))
 for t in [-1,1]:box(11,0,(s*.092,0,t*.092),(.023,.33,.023))
oval(11,0,(0,.215,0),(.06,.064,.06))
export(8)
group='Planter';offsetX=8
box(11,0,(0,0,0),(1.86,.23,.35),.045)
box(11,0,(0,.105,0),(1.92,.065,.39),.025)
for i in range(9):
 x=(i-4)*.197
 oval(13,0,(x,.172,0),(.16,.121,.142))
 oval(14 if i%2 else 12,0,(x,.256+.035*sin(i*2),.08),(.077,.074,.076))
export(8)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'SourceAssets/GuildWorkshop.blend'))

