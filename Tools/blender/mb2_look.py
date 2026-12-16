"""Quick look renders for the Mossback v2 stages.

blender -b -P mb2_look.py -- <source> <out prefix> [views...]
  source: a .npz from mb2_sdf.py (rendered as clay) or a .blend (rendered as is)
  views : q (front three-quarter), s (side), f (face), b (back three-quarter), t (top)
"""
import bpy, sys, math, numpy as np
from mathutils import Vector

ROOT = r"D:/Unity Games/tiny-giant-problems"
args = sys.argv[sys.argv.index('--') + 1:]
src, out = args[0], args[1]
views = args[2:] or ['q', 's', 'f']

if src.endswith('.blend'):
    bpy.ops.wm.open_mainfile(filepath=src)
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o)
        elif 'Contact' in o.name: o.hide_render = True
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = np.load(src)
    me = bpy.data.meshes.new('clay')
    me.vertices.add(len(d['v'])); me.vertices.foreach_set('co', d['v'].ravel())
    f = d['f']
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3)); me.polygons.foreach_set('loop_total', np.full(len(f), 3))
    me.update(); me.validate()
    # marching cubes winds inward for this spacing; face out
    me.flip_normals()
    me.shade_smooth()
    o = bpy.data.objects.new('clay', me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new('clay'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.55, .6, .45, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .6
    me.materials.append(m)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'GPU'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for dev in prefs.devices: dev.use = True
sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1200, 900
sc.view_settings.view_transform = 'AgX'
if not sc.world: sc.world = bpy.data.worlds.new('W')
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (.62, .7, .8, 1); bg.inputs[1].default_value = .9
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sun.data.energy = 3.2; sun.data.angle = math.radians(6)
sun.rotation_euler = (math.radians(48), 0, math.radians(-30)); sc.collection.objects.link(sun)
if 'Ground' not in bpy.data.objects:
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -5.5))
    g = bpy.context.object; g.name = 'Ground'
    gm = bpy.data.materials.new('ground'); gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.32, .42, .25, 1)
    g.data.materials.append(gm)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_end = 1000
VIEWS = {
    'q': ((-30, -46, 16), (0, -1, 4), 40),
    's': ((-62, 2, 6), (0, 1, 3.5), 40),
    'f': ((-7, -34, 11), (0, -14, 8.5), 50),
    'b': ((34, 40, 22), (0, 2, 4), 40),
    't': ((0, 1, 70), (0, 1, 0), 35),
    'm': ((-3, -26, 8), (0, -15, 7.5), 70),
}
for v in views:
    loc, tgt, lens = VIEWS[v]
    cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    sc.render.filepath = f"{ROOT}/tmp/{out}_{v}.png"
    bpy.ops.render.render(write_still=True)
