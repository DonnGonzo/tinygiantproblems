"""Eevee beauty previews. args: blend outprefix [views] ; views: comma list of name:az:el:dist:tx:ty:tz:lens"""
import bpy, sys, math
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]);out=a[1]
sc=render_setup((1400,1000))
for o in list(sc.objects):
    if o.type in('LIGHT','CAMERA'):bpy.data.objects.remove(o)
add_sun(3.2,(55,0,40));
f=bpy.data.lights.new('Fill','SUN');f.energy=.8;fo=bpy.data.objects.new('Fill',f);sc.collection.objects.link(fo);fo.rotation_euler=(math.radians(70),0,math.radians(220))
ground=None
if '--noground' not in a:
    bpy.ops.mesh.primitive_plane_add(size=400,location=(0,0,-5.5));ground=bpy.context.object
    m=bpy.data.materials.new('G');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.32,.42,.22,1);ground.data.materials.append(m)
views=a[2] if len(a)>2 and not a[2].startswith('--') else "q:-35:18:46:0:0:4:50,s:-90:6:46:0:0:4:50,f:0:8:40:0:0:5:50,r:150:20:46:0:0:4:50"
for v in views.split(','):
    n,az,el,d,tx,ty,tz,lens=v.split(':');az,el,d=math.radians(float(az)),math.radians(float(el)),float(d)
    t=(float(tx),float(ty),float(tz))
    loc=(t[0]+d*math.sin(az)*math.cos(el),t[1]-d*math.cos(az)*math.cos(el),t[2]+d*math.sin(el))
    camera(loc,t,float(lens));render(f'{out}_{n}.png')
