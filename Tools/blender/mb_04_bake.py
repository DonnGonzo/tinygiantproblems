"""Stage 4: bake the original scan's textures and surface detail onto the game mesh (Cycles GPU)."""
import bpy, sys, os
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
bpy.ops.wm.open_mainfile(filepath=ROOT+"/tmp/mb_built.blend")
OUT=ROOT+"/tmp/mb_tex";os.makedirs(OUT,exist_ok=True)
sc=bpy.context.scene;sc.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX','CUDA'):
    try:
        prefs.compute_device_type=t;prefs.get_devices()
        if any(d.type==t for d in prefs.devices):break
    except Exception as e:print('dev',t,e)
for d in prefs.devices:d.use=d.type!='CPU'
sc.cycles.device='GPU';print('DEVICE',prefs.compute_device_type,[d.name for d in prefs.devices if d.use])
src=bpy.data.objects['MossbackSource'];body=bpy.data.objects['Mossback']
smat=src.data.materials[0];nt=smat.node_tree
imgs={n.image.name:n for n in nt.nodes if n.type=='TEX_IMAGE'}
base_node=[n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image.name=='Image_0'][0]
orm_node=[n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image.name=='Image_1'][0]
out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]
orig_surface=out.inputs['Surface'].links[0].from_socket
emit=nt.nodes.new('ShaderNodeEmission')
# target material
mat=bpy.data.materials.new('MossbackBaked');mat.use_nodes=True;tn=mat.node_tree
bsdf=tn.nodes['Principled BSDF']
def target(name,size,color):
    im=bpy.data.images.new(name,size,size,alpha=False,float_buffer=False);im.colorspace_settings.name='sRGB' if color else 'Non-Color'
    n=tn.nodes.new('ShaderNodeTexImage');n.image=im;n.name=name;return n
T={'BaseColor':target('MB_BaseColor',4096,True),'ORM':target('MB_ORM',2048,False),'Normal':target('MB_Normal',4096,False)}
tn.links.new(T['BaseColor'].outputs[0],bsdf.inputs['Base Color'])
body.data.materials.clear();body.data.materials.append(mat)
for o in sc.objects:o.select_set(False)
src.hide_set(False);src.hide_render=False;src.select_set(True);body.select_set(True);bpy.context.view_layer.objects.active=body
bk=sc.render.bake;bk.use_selected_to_active=True;bk.cage_extrusion=0.12;bk.max_ray_distance=0.45;bk.margin=10;bk.margin_type='EXTEND'
def bake(kind,tgt,samples):
    for n in tn.nodes:n.select=False
    tn.nodes.active=T[tgt];T[tgt].select=True;sc.cycles.samples=samples
    bpy.ops.object.bake(type=kind)
    T[tgt].image.filepath_raw=f"{OUT}/{tgt}.png";T[tgt].image.file_format='PNG';T[tgt].image.save()
    print('BAKED',tgt)
nt.links.new(base_node.outputs[0],emit.inputs[0]);nt.links.new(emit.outputs[0],out.inputs['Surface']);bake('EMIT','BaseColor',4)
nt.links.new(orm_node.outputs[0],emit.inputs[0]);bake('EMIT','ORM',2)
nt.links.new(orig_surface,out.inputs['Surface']);bk.normal_space='TANGENT';bake('NORMAL','Normal',8)
# final preview material on the game mesh
tn.links.new(T['Normal'].outputs[0],(nm:=tn.nodes.new('ShaderNodeNormalMap')).inputs['Color']);tn.links.new(nm.outputs[0],bsdf.inputs['Normal'])
sep=tn.nodes.new('ShaderNodeSeparateColor');tn.links.new(T['ORM'].outputs[0],sep.inputs[0]);tn.links.new(sep.outputs[1],bsdf.inputs['Roughness']);tn.links.new(sep.outputs[2],bsdf.inputs['Metallic'])
for n in T.values():n.image.filepath=n.image.filepath_raw;n.image.source='FILE'
src.hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=ROOT+"/tmp/mb_baked.blend")
