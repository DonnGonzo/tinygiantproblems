"""Ortho views with known mapping. args: blend outprefix cx cy cz size"""
import bpy, sys, math
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb_common import *
from mathutils import Vector, Euler
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]);out=a[1];cx,cy,cz,size=map(float,a[2:6])
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=sc.render.resolution_y=1000
cam=bpy.data.objects.new('GridCam',bpy.data.cameras.new('GridCam'));sc.collection.objects.link(cam);sc.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=size;cam.data.clip_end=1000
views={'top':((cx,cy,cz+200),(0,0,0)),            # image right=+X, up=+Y
       'side':((cx+200,cy,cz),(90,0,90)),         # from +X: image right=+Y, up=+Z
       'front':((cx,cy-200,cz),(90,0,0)),         # from -Y: image right=+X, up=+Z
       'bottom':((cx,cy,cz-200),(180,0,0))}       # image right=+X, up=-Y
for n,(loc,rot) in views.items():
    if len(a)>6 and n not in a[6].split(','): continue
    cam.location=loc;cam.rotation_euler=Euler([math.radians(r) for r in rot])
    sc.render.filepath=f'{out}_{n}.png';bpy.ops.render.render(write_still=True)
