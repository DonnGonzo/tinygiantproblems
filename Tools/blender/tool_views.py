# Ortho views of the hand tools in Unity prefab space (OBJ scaled like the
# GiantTiny prefabs). Grid lines every 0.1 Unity units; writes tmp/toolview_<name>.png
import bpy, sys, os, math
from mathutils import Vector
ROOT = "D:/Unity Games/tiny-giant-problems"
ART = ROOT + "/Assets/_TinyGiantProblems/Art/Imported/GiantTiny/"
TOOLS = {  # name: (scale, offset unity xyz)
    "pest-vacuum": (0.5099778, (-0.0102, 0.3301, -0.0167)),
    "grooming-brush": (0.5111, (-0.0098, 0.1450, 0.0100)),
    "soothing-sprayer": (0.5107, (-0.0099, 0.4236, 0.0042)),
    "multi-grabber-tool": (0.5106, (-0.0096, 0.2276, 0.0102)),
    "portable-scanner": (0.5088, (-0.0097, 0.3651, -0.0271)),
    "snack-launcher": (0.5105, (-0.0099, 0.4078, -0.0167)),
    "rope-launcher": (1.0351, (-0.0142, 0.3199, 0.0579)),
}
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(TOOLS)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x = sc.render.resolution_y = 600
sc.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.82, 0.85, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
for name in only:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    s, off = TOOLS[name]
    bpy.ops.wm.obj_import(filepath=ART + f"{name}/{name}.obj")
    objs = [o for o in bpy.context.selected_objects if o.type == 'MESH']
    img = bpy.data.images.load(ART + f"{name}/BaseColor.png")
    mat = bpy.data.materials.new("m"); mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage"); tex.image = img
    mat.node_tree.links.new(tex.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs[0])
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(mat)
        # Blender (x,y,z) -> Unity (-x, z, -y); place so Unity = s*obj + off.
        o.scale = (s, s, s)
        o.location = (-off[0], -off[2], off[1])
    # Unity point (ux,uy,uz) -> Blender (-ux, -uz, uy)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); sc.collection.objects.link(sun)
    sun.rotation_euler = (0.6, 0.3, 0.8); sun.data.energy = 3
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 1.2
    views = {  # label: blender location, look target (Unity centre 0,.5,0 -> Blender (0,0,.5))
        "front": ((0, -5, 0.5)),
        "side": ((-5, 0, 0.5)),
        "top": ((0, 0, 5.5)),
    }
    for label, loc in views.items():
        cam.location = loc
        d = Vector((0, 0, 0.5)) - Vector(loc)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        if label == "top":
            cam.rotation_euler = (0, 0, math.pi)
        sc.render.filepath = f"{ROOT}/tmp/toolview_{name}_{label}.png"
        bpy.ops.render.render(write_still=True)
