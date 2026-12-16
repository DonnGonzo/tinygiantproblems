# Preview renders of the guild house blend. Args after --: names to render (default all).
import bpy, sys, math
from mathutils import Vector
ROOT = "D:/Unity Games/tiny-giant-problems"
bpy.ops.wm.open_mainfile(filepath=ROOT + "/SourceAssets/GuildHouse/GuildHouse.blend")
sc = bpy.context.scene
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
sc.render.engine = 'CYCLES'
sc.cycles.device = 'GPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
except Exception as e:
    print("gpu", e)
sc.cycles.samples = 96
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'
world = bpy.data.worlds.new("sky")
sc.world = world
world.use_nodes = True
nt = world.node_tree
bg = nt.nodes["Background"]
try:
    sky = nt.nodes.new("ShaderNodeTexSky")
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .35
except Exception:
    bg.inputs[0].default_value = (.6, .75, .9, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN'))
sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
sun.data.energy = 4.5
sun.data.angle = math.radians(3)
# Ground.
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.6))
g = bpy.context.object
gm = bpy.data.materials.new("grass"); gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.18, .32, .1, 1)
g.data.materials.append(gm)
# Interior point lights like the game's.
for loc, e in (((0, 4.2, 6.6), 900), ((-8.4, 0, 3.1), 500), ((8.4, 0, 3.1), 500), ((-5, -4.6, 3.1), 400), ((0, -5.9, 1.2), 350), ((0, -1, 10.5), 500), ((9, 3, 6.8), 300), ((-9, 3, 6.8), 300)):
    L = bpy.data.objects.new("pl", bpy.data.lights.new("pl", 'POINT'))
    L.data.energy = e
    L.data.color = (1, .82, .6)
    L.data.shadow_soft_size = .4
    L.location = loc  # Blender coords (x, z_unity, y)
    sc.collection.objects.link(L)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam


def look(eye_u, at_u, lens=28):
    e = Vector((eye_u[0], eye_u[2], eye_u[1]))
    a = Vector((at_u[0], at_u[2], at_u[1]))
    cam.location = e
    cam.rotation_euler = (a - e).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens


def hide(prefixes, on=True):
    for o in bpy.data.objects:
        if o.type == 'MESH' and any(o.name.startswith(p + "__") for p in prefixes):
            o.hide_render = on


SHOTS = {
    "exterior": (lambda: (hide(["StepModule"]), look((24, 9, 30), (0, 5, 0), 30)), []),
    "exterior_side": (lambda: look((34, 12, -14), (2, 6, 0), 30), []),
    "interior": (lambda: look((0, 7.5, 7.3), (0, 2.8, -4), 18), ["FrontWall", "Porch"]),
    "interior_high": (lambda: look((-2, 12, 7.6), (1, 3, -3), 18), ["FrontWall", "Porch", "Roof", "Chimney"]),
    "locker": (lambda: look((-4.5, 2.6, 2.6), (-10, 1.9, -.3), 30), ["FrontWall"]),
    "sell": (lambda: look((4.5, 2.6, 2.6), (10, 1.9, -.3), 30), ["FrontWall"]),
    "wardrobe": (lambda: look((-3.2, 2.4, -.8), (-5.2, 1.6, -6.2), 28), ["FrontWall"]),
    "fireplace": (lambda: look((1.8, 2.0, -2.2), (0, 1.2, -7.3), 30), ["FrontWall"]),
}
want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(SHOTS)
for name in want:
    setup, hidden = SHOTS[name]
    hide(["FrontWall", "Porch", "Roof", "Chimney", "StepModule"], False)
    hide(hidden)
    setup()
    sc.render.filepath = f"{ROOT}/tmp/house_{name}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", name)
