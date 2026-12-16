import bpy, sys, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
path,outprefix=argv[0],argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
if path.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=path)
else: bpy.ops.import_scene.gltf(filepath=path)
sc=bpy.context.scene
objs=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
mn=Vector((1e9,)*3);mx=Vector((-1e9,)*3)
for o in objs:
    for c in o.bound_box:
        w=o.matrix_world@Vector(c);mn=Vector(map(min,mn,w));mx=Vector(map(max,mx,w))
c=(mn+mx)/2;size=max(mx-mn)
sc.render.engine='BLENDER_WORKBENCH'
sc.display.shading.light='STUDIO';sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=1200;sc.render.resolution_y=1200
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(cam);sc.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=size*1.05
for name,d in [('top',(0,0,1)),('front',(1,0,0)),('side',(0,-1,0)),('back',(-1,0,0)),('bottom',(0,0,-1))]:
    d=Vector(d);cam.location=c+d*size*2
    cam.rotation_euler=(-d).to_track_quat('-Z','Y' if name not in('top','bottom') else 'X').to_euler()
    cam.data.clip_end=size*5
    sc.render.filepath=f'{outprefix}_{name}.png';bpy.ops.render.render(write_still=True)
print('BOUNDS',tuple(mn),tuple(mx))
