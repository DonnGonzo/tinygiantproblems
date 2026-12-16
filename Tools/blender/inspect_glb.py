import bpy, sys, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
path,outprefix=argv[0],argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
mn=Vector((1e9,)*3);mx=Vector((-1e9,)*3)
for o in objs:
    for c in o.bound_box:
        w=o.matrix_world@Vector(c);mn=Vector(map(min,mn,w));mx=Vector(map(max,mx,w))
    me=o.data
    print('OBJ',o.name,len(me.vertices),len(me.polygons),[m.name for m in me.materials],'uv',len(me.uv_layers),'mods',[m.type for m in o.modifiers])
for o in bpy.context.scene.objects:
    if o.type=='ARMATURE':print('ARM',o.name,[b.name for b in o.data.bones])
print('BOUNDS',tuple(mn),tuple(mx))
for m in bpy.data.materials:
    imgs=[n.image.name+str(tuple(n.image.size)) for n in (m.node_tree.nodes if m.node_tree else []) if n.type=='TEX_IMAGE' and n.image]
    print('MAT',m.name,imgs)
c=(mn+mx)/2;size=(mx-mn).length
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE'
sc.render.resolution_x=1280;sc.render.resolution_y=800
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(.6,.65,.7,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.0
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN'));sc.collection.objects.link(sun);sun.rotation_euler=(math.radians(50),0,math.radians(30));sun.data.energy=3
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(cam);sc.camera=cam
for i,(az,el) in enumerate([(35,20),(90,5),(180,15),(0,10),(300,45)]):
    a=math.radians(az);e=math.radians(el)
    cam.location=c+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*size*1.1
    d=c-cam.location;cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f'{outprefix}_{i}.png';bpy.ops.render.render(write_still=True)
