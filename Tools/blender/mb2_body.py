"""Mossback v2, stage 2 (Blender): game mesh, UVs and baked skin textures.

Reads tmp/mb2_body.npz (marching-cubes sculpt, ~1.2M tris), paints the skin
colours on the sculpt, decimates a game mesh, unwraps it and bakes colour and
normal maps from the sculpt. Saves tmp/mb2_body.blend.
"""
import bpy, sys, math, numpy as np
sys.path.append(r"D:/Unity Games/tiny-giant-problems/Tools/blender")
from mb2_common import *

TEX = 4096
ART = ROOT + "/Assets/_TinyGiantProblems/Art/MossbackBlender"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
d = np.load(ROOT + "/tmp/mb2_body.npz")
hi = mesh_from_arrays('Sculpt', d['v'], d['f'])   # marching cubes already winds outward
hi.data.shade_smooth()
inner = d['inner']


# --- procedural skin colour on the sculpt ----------------------------------------
def hash3(i, j, k):
    h = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


def vnoise(P, f):
    Q = P * f; I = np.floor(Q).astype(np.int64); T = Q - I; T = T * T * (3 - 2 * T)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (T[:, 0] if dx else 1 - T[:, 0]) * (T[:, 1] if dy else 1 - T[:, 1]) * (T[:, 2] if dz else 1 - T[:, 2])
                out = out + w * hash3(I[:, 0] + dx, I[:, 1] + dy, I[:, 2] + dz)
    return out


def fbm(P, f, octaves=4):
    s, a, tot = 0, 1, 0
    for _ in range(octaves):
        s = s + a * vnoise(P, f); tot += a; a *= .5; f *= 2.03
    return s / tot


P = verts(hi); N = normals(hi)
x, y, z = P[:, 0], P[:, 1], P[:, 2]
n1 = fbm(P, .35); n2 = fbm(P + 17, 1.6); n3 = fbm(P - 5, 6.0, 2)
C = np.zeros((len(P), 3))
moss_dark = np.array([.13, .22, .07]); moss = np.array([.24, .38, .11]); moss_hi = np.array([.38, .52, .16])
C[:] = moss_dark + (moss - moss_dark) * n1[:, None] + (moss_hi - moss) * np.clip(n2 - .45, 0, 1)[:, None] * 1.6
# muzzle: pale sage like the original, slightly warmer on the nose pad
muzzle = (1 - ss(.75, 1.0, np.sqrt((x / 4.6) ** 2 + ((z - 7.6) / 3.6) ** 2))) * ss(12.6, 14.0, -y)
sage = np.array([.56, .58, .40]) + (np.array([.66, .64, .48]) - np.array([.56, .58, .40])) * n2[:, None]
C = C * (1 - muzzle[:, None]) + sage * muzzle[:, None]
# soft freckles of darker sage on the snout
C *= (1 - .05 * muzzle * np.clip(n3 - .6, 0, 1) * 4)[:, None]
# face around the eyes: blend green into sage
for s in (1, -1):
    de = np.linalg.norm(P - np.array(eye_center(s)), axis=1)
    m = 1 - ss(1.4, 2.6, de)
    C = C * (1 - m[:, None] * .6) + np.array([.45, .48, .30]) * m[:, None] * .6
# chest and belly: cream
cream = np.array([.80, .74, .58]) + .08 * (n2[:, None] - .5)
belly = np.maximum(ss(-.15, -.55, N[:, 2]) * (1 - ss(1.0, 3.5, z)), (1 - ss(3.0, 5.5, z)) * ss(2.0, 5.0, -y) * (1 - ss(4.5, 6.5, np.abs(x))))
belly *= 1 - muzzle
C = C * (1 - belly[:, None]) + cream * belly[:, None]
# feet: toenails cream, soles dark
for k in range(4):
    lx, ly = leg_xy(k)
    r = np.hypot(x - lx, y - (ly - 0.7))
    toe = ss(1.55, 1.95, r) * (1 - ss(-4.45, -4.1, z)) * ss(0.6, 1.4, -(y - (ly - 0.7)))
    C = C * (1 - toe[:, None]) + np.array([.86, .80, .66]) * toe[:, None]
sole = 1 - ss(GROUND + .05, GROUND + .25, z)
C = C * (1 - sole[:, None]) + np.array([.18, .14, .10]) * sole[:, None]
# mouth cavity, lips and nostrils
inside = ss(.02, -.25, inner) * ss(10.0, 11.5, -y)
deep = ss(-.25, -1.0, inner)
mouth_col = np.array([.62, .25, .28]) * (1 - deep[:, None] * .55)
nostril = inside * ss(7.6, 8.0, z)
C = C * (1 - inside[:, None]) + mouth_col * inside[:, None]
C = C * (1 - nostril[:, None]) + np.array([.08, .06, .05]) * nostril[:, None]
lip = (1 - ss(.08, .35, np.abs(z - mouth_z(x, y)))) * ss(12.0, 13.0, -y) * (1 - inside)
C *= (1 - .35 * lip)[:, None]
# cavity occlusion from depth
C *= (1 - .25 * ss(0, -1.5, inner) * ss(10.0, 11.5, -y))[:, None]

C = np.clip(C, 0, 1) ** 2.2    # palette above is authored in sRGB
col = hi.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
col.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
mh = bpy.data.materials.new('SculptEmit'); mh.use_nodes = True
nt = mh.node_tree; nt.nodes.clear()
a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'
e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(a.outputs['Color'], e.inputs['Color']); nt.links.new(e.outputs[0], o.inputs[0])
hi.data.materials.append(mh)
print('painted', len(P))

# --- game mesh ---------------------------------------------------------------------
lo = hi.copy(); lo.data = hi.data.copy(); lo.name = lo.data.name = 'Mossback'
sc.collection.objects.link(lo)
lo.data.color_attributes.remove(lo.data.color_attributes['Col'])
lo.data.materials.clear()
m = lo.modifiers.new('dec', 'DECIMATE'); m.ratio = 140000 / len(lo.data.polygons); m.use_collapse_triangulate = True
apply_mod(lo, m)
print('game mesh tris', len(lo.data.polygons), 'verts', len(lo.data.vertices))

# UVs: the face gets twice the texel density
import bmesh
activate(lo); bpy.ops.object.mode_set(mode='EDIT')
bm = bmesh.from_edit_mesh(lo.data)
def is_face(f):
    c = f.calc_center_median(); return c.y < -9.5 and c.z > 3.0
for f in bm.faces: f.select_set(is_face(f))
bmesh.update_edit_mesh(lo.data)
bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=0.002, area_weight=0.0, scale_to_bounds=False)
bm = bmesh.from_edit_mesh(lo.data)
for f in bm.faces: f.select_set(not is_face(f))
bmesh.update_edit_mesh(lo.data)
bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=0.002, area_weight=0.0, scale_to_bounds=False)
bm = bmesh.from_edit_mesh(lo.data)
for f in bm.faces: f.select_set(True)
bmesh.update_edit_mesh(lo.data)
bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
bm = bmesh.from_edit_mesh(lo.data); uvl = bm.loops.layers.uv.active
for f in bm.faces:
    k = 2.0 if is_face(f) else 1.0
    for l in f.loops: l[uvl].uv *= k
bmesh.update_edit_mesh(lo.data)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(margin=0.002, rotate=True, scale=True)
bpy.ops.object.mode_set(mode='OBJECT')
lo.data.shade_smooth()
print('unwrapped')

# --- bake ------------------------------------------------------------------------------
sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for dev in prefs.devices: dev.use = True
sc.cycles.samples = 4
imgC = bpy.data.images.new('MossbackV2_Color', TEX, TEX, alpha=False)
imgN = bpy.data.images.new('MossbackV2_Normal', TEX, TEX, alpha=False, float_buffer=False)
imgN.colorspace_settings.name = 'Non-Color'
ml = bpy.data.materials.new('MossbackSkin'); ml.use_nodes = True
nt = ml.node_tree; bsdf = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = imgC
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = imgN
nm = nt.nodes.new('ShaderNodeNormalMap')
nt.links.new(tc.outputs['Color'], bsdf.inputs['Base Color'])
nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
bsdf.inputs['Roughness'].default_value = .72
lo.data.materials.append(ml)
bk = sc.render.bake
bk.use_selected_to_active = True; bk.cage_extrusion = 0.12; bk.max_ray_distance = 0.4; bk.margin = 8
for o in sc.objects: o.select_set(False)
hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
nt.nodes.active = tc
bpy.ops.object.bake(type='EMIT')
print('baked colour')
nt.nodes.active = tn
bk.normal_space = 'TANGENT'
bpy.ops.object.bake(type='NORMAL')
print('baked normal')
for img, nm_ in ((imgC, 'MossbackV2_Color'), (imgN, 'MossbackV2_Normal')):
    img.filepath_raw = f"{ART}/{nm_}.png"; img.file_format = 'PNG'; img.save()
    img.filepath = img.filepath_raw

bpy.data.objects.remove(hi)
bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/tmp/mb2_body.blend")
print('saved body stage')
