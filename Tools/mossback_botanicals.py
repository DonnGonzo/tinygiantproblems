"""Build a reusable flowering rosette alongside the supplied Mossback reference."""
import bpy, math, struct
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
parts=[]
def leaf(slot,a,length,width,rise,z):
    points=[]; faces=[]
    for i in range(6):
        t=i/5
        w=width*(.04+math.sin(math.pi*t)**(.55 if slot>=2 else .95))
        for j in range(4):
            x=t*length
            y=[0,w,0,-w][j]
            h=z+rise*t+math.sin(math.pi*t)*length*.18+[.42,0,-.2,0][j]*w
            points.append((x*math.cos(a)-y*math.sin(a),y*math.cos(a)+x*math.sin(a),h))
            if i:
                k=i*4+j;l=i*4+(j+1)%4
                faces.append((k-4,k,l,l-4))
    faces.extend([(3,2,1,0),(20,21,22,23)])
    m=bpy.data.meshes.new('Folded leaf' if slot<2 else 'Buttercup')
    m.from_pydata(points,[],faces);m.update();m.calc_loop_triangles()
    o=bpy.data.objects.new(m.name,m);bpy.context.collection.objects.link(o)
    m.materials.append(colors[slot]);parts.append((slot,m))
colors=[]
for name,col in zip(['Fern','Lime','Cream','Pollen'],[(.05,.19,.02),(.31,.54,.04),(1,.8,.42),(1,.25,.01)]):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*col,1);colors.append(mat)
for i in range(8):leaf(i%2,i*2.4,1-.06*i,.24,.34+i*.078,0)
for i in range(6):leaf(2,i*math.pi/3,.52,.17,.16,.68)
for i in range(4):leaf(3,i*math.pi/2,.16,.1,.24,.68)
leaf(0,0,.05,.065,.74,0)
with open(root/'Assets/_TinyGiantProblems/Resources/GuildArt/Buttercup.bytes','wb') as f:
    f.write(struct.pack('<i',len(parts)))
    for slot,m in parts:
        f.write(struct.pack('<iii',slot,len(m.vertices),len(m.loop_triangles)))
        for v in m.vertices:f.write(struct.pack('<3f',*v.co))
        for t in m.loop_triangles:f.write(struct.pack('<3i',*t.vertices))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.join() if bpy.context.active_object else None
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.import_scene.gltf(filepath=str(root/'GiantTiny/mossback.glb'))
for obj in bpy.context.selected_objects:obj.hide_set(True);obj.hide_render=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'SourceAssets/MossbackBotanicals.blend'))
