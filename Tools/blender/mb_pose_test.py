import bpy, sys, math
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
from mathutils import Euler, Quaternion, Vector
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]);out=a[1]
rig=bpy.data.objects['MossbackRig'];pb=rig.pose.bones
def rot(n,axis,deg):
    b=pb[n];b.rotation_mode='QUATERNION'
    # rotate about an armature-space axis
    M=rig.data.bones[n].matrix_local.to_3x3()
    ax=(M.inverted()@Vector(axis)).normalized()
    b.rotation_quaternion=Quaternion(ax,math.radians(deg))@b.rotation_quaternion
rot('Neck',(0,0,1),12);rot('Head',(0,0,1),18);rot('Head',(1,0,0),-8)
rot('Jaw',(1,0,0),-10)
rot('Ear L',(0,1,0),-25);rot('Ear R',(0,1,0),20)
rot('Tail base',(0,0,1),15);rot('Tail middle',(0,0,1),15);rot('Tail tip',(0,0,1),15)
rot('Fore L hip',(1,0,0),-28);rot('Fore L knee',(1,0,0),45)
rot('Hind R hip',(1,0,0),20);rot('Hind R knee',(1,0,0),-30)
bpy.context.view_layer.update()
rig.hide_render=True
bpy.data.objects['MossbackContact'].hide_render=True
bpy.data.objects['MossbackSource'].hide_render=True
for o in bpy.data.objects:
    if o.name.startswith('MossbackSource'): o.hide_render=True
bpy.ops.wm.save_as_mainfile(filepath=out+'_posed.blend')
