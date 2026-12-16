"""Render frames of an action. args: blend action outprefix frames(comma) az el dist [w h]"""
import bpy, sys, math
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]);action,out=a[1],a[2];frames=[int(x) for x in a[3].split(',')]
az,el,d=map(float,a[4:7]);w,h=(int(a[7]),int(a[8])) if len(a)>8 else (960,600)
sc=render_setup((w,h))
for o in list(sc.objects):
    if o.type in('LIGHT','CAMERA'):bpy.data.objects.remove(o)
    elif o.name.startswith('MossbackSource') or o.name=='MossbackContact':o.hide_render=True
add_sun(3.2,(55,0,40))
f=bpy.data.lights.new('Fill','SUN');f.energy=.8;fo=bpy.data.objects.new('Fill',f);sc.collection.objects.link(fo);fo.rotation_euler=(math.radians(70),0,math.radians(220))
bpy.ops.mesh.primitive_plane_add(size=400,location=(0,0,-5.5));g=bpy.context.object
m=bpy.data.materials.new('G');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.32,.42,.22,1);g.data.materials.append(m)
rig=bpy.data.objects['MossbackRig'];rig.hide_render=True;rig.animation_data.action=bpy.data.actions[action]
azr,elr=math.radians(az),math.radians(el);t=(0,0,3)
camera((d*math.sin(azr)*math.cos(elr),-d*math.cos(azr)*math.cos(elr),3+d*math.sin(elr)),t,50)
for fr in frames:
    sc.frame_set(fr);render(f'{out}_{fr:03d}.png')
