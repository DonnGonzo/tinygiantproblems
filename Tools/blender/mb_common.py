"""Shared helpers for the Mossback Blender pipeline (run inside Blender)."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
ROOT=r"D:/Unity Games/tiny-giant-problems"
SCALE=35.0
GROUND=-5.5
def verts(o):
    P=np.zeros(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',P);return P.reshape(-1,3)
def set_verts(o,P):
    o.data.vertices.foreach_set('co',P.astype(np.float32).ravel());o.data.update()
def render_setup(res=(1400,1000),engine='BLENDER_EEVEE'):
    sc=bpy.context.scene;sc.render.engine=engine
    sc.render.resolution_x,sc.render.resolution_y=res
    sc.render.film_transparent=False
    if not sc.world:
        sc.world=bpy.data.worlds.new('World')
    w=sc.world;w.use_nodes=True
    bg=w.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.55,.62,.7,1);bg.inputs[1].default_value=.8
    return sc
def add_sun(energy=3.5,rot=(50,0,35)):
    l=bpy.data.lights.new('Sun','SUN');l.energy=energy;l.angle=math.radians(8)
    o=bpy.data.objects.new('Sun',l);bpy.context.scene.collection.objects.link(o)
    o.rotation_euler=[math.radians(a) for a in rot];return o
def camera(loc,target,lens=50,ortho=None):
    cam=bpy.context.scene.camera
    if not cam:
        cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam'));bpy.context.scene.collection.objects.link(cam);bpy.context.scene.camera=cam
    cam.location=Vector(loc);cam.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens;cam.data.clip_end=2000;cam.data.clip_start=.05
    if ortho: cam.data.type='ORTHO';cam.data.ortho_scale=ortho
    else: cam.data.type='PERSP'
    return cam
def render(path):
    bpy.context.scene.render.filepath=path;bpy.ops.render.render(write_still=True)
