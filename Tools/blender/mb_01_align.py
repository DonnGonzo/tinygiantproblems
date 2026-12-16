import bpy, sys, math, numpy as np
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=ROOT+"/GiantTiny/mossback.glb")
o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]
bpy.context.view_layer.objects.active=o;o.select_set(True)
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM');bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
for e in [x for x in bpy.context.scene.objects if x!=o]: bpy.data.objects.remove(e)
o.name='MossbackSource'
P=verts(o)
hip=np.array([(-0.06804157+-0.23159835)/2,(0.20631936+-0.01772536)/2])
sho=np.array([(0.28582683+0.05017732)/2,(-0.08031465-0.24004588)/2])
d=sho-hip;ang=math.atan2(d[1],d[0])
rot=-math.pi/2-ang   # map body forward to -Y
c,s=math.cos(rot),math.sin(rot);R=np.array([[c,-s],[s,c]])
mid=(hip+sho)/2
xy=(P[:,:2]-mid)@R.T
P=np.column_stack([xy,P[:,2]-P[:,2].min()])*SCALE
P[:,2]+=GROUND
set_verts(o,P)
print('rot deg',math.degrees(rot),'bounds',P.min(0),P.max(0))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+"/tmp/mb_aligned.blend")
